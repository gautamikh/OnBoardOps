"""Demo execution: MCP creates local tickets, never external accounts or messages."""
import asyncio
import os
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from psycopg.rows import dict_row

from app.database import get_connection

router = APIRouter(prefix='/plans', tags=['Demo execution'])


def create_demo_tickets(plan_id: str) -> dict:
    """Tool-side authorization and idempotency, in one database transaction."""
    key = UUID(plan_id)
    with get_connection() as conn:
        cursor = conn.cursor(row_factory=dict_row)
        plan = cursor.execute('SELECT * FROM onboarding_plans WHERE id=%s FOR UPDATE', (key,)).fetchone()
        if not plan or plan['status'] != 'approved':
            raise ValueError('Only an approved saved plan can execute')
        for index, task in enumerate(plan['tasks']):
            cursor.execute('''INSERT INTO demo_tickets
                (id,plan_id,task_index,title,owner_team,due_date)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (plan_id,task_index) DO NOTHING''',
                (uuid4(), key, index, task['title'], task['owner_team'], task['due_date']))
        rows = cursor.execute('SELECT id FROM demo_tickets WHERE plan_id=%s ORDER BY task_index', (key,)).fetchall()
    return {'plan_id': str(key), 'ticket_ids': [str(r['id']) for r in rows]}


@router.get('/{plan_id}/tickets')
def list_tickets(plan_id: UUID):
    with get_connection() as conn:
        cursor = conn.cursor(row_factory=dict_row)
        if not cursor.execute('SELECT id FROM onboarding_plans WHERE id=%s', (plan_id,)).fetchone():
            raise HTTPException(404, 'Plan not found')
        return cursor.execute('SELECT * FROM demo_tickets WHERE plan_id=%s ORDER BY task_index', (plan_id,)).fetchall()


@router.post('/{plan_id}/execute')
async def execute_plan(plan_id: UUID):
    # Avoid blocking the ASGI loop with synchronous database access.
    def check():
        with get_connection() as conn:
            row = conn.execute('SELECT status FROM onboarding_plans WHERE id=%s', (plan_id,)).fetchone()
            if not row:
                raise HTTPException(404, 'Plan not found')
            if row[0] != 'approved':
                raise HTTPException(409, 'Approve the plan before execution')
    await asyncio.to_thread(check)
    try:
        async with asyncio.timeout(30):
            async with streamable_http_client(os.environ['MCP_SERVER_URL']) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool('execute_approved_plan', arguments={'plan_id': str(plan_id)})
                    if result.isError:
                        raise ValueError('MCP tool failed')
    except Exception as exc:
        raise HTTPException(503, 'Could not confirm execution. Refresh tickets or retry safely; existing tickets are reused.') from exc
    return await asyncio.to_thread(list_tickets, plan_id)
