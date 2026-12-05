import asyncio
import json
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.main import app
from app.database import get_connection
from app.execution import create_demo_tickets
from app.checkpoints import setup_checkpoints

pytestmark = pytest.mark.skipif(os.getenv('RUN_INTEGRATION_TESTS') != '1', reason='Isolated database required')


@pytest.fixture
def client():
    assert os.environ['DB_NAME'] == 'onboardops_test'
    assert os.environ['DB_HOST'] == 'db-test'
    with TestClient(app) as c: yield c


def request(c):
    response = c.post('/onboarding-requests', json={
        'employee_name': 'MVP Test', 'job_title': 'Engineer', 'department': 'Engineering',
        'location': 'Berlin', 'start_date': '2027-01-18',
    })
    assert response.status_code == 201
    return response.json()['id']


def plan(c, approve=False):
    rid = request(c)
    result = c.post(f'/onboarding-requests/{rid}/plan')
    assert result.status_code == 201, result.text
    pid = result.json()['id']
    if approve:
        setup_checkpoints()
        assert c.post(f'/plans/{pid}/review').status_code == 200
        assert c.post(f'/plans/{pid}/decision', json={'decision': 'approve'}).status_code == 200
    return pid


def test_unapproved_execution_blocked_at_api_and_tool(client):
    pid = plan(client)
    assert client.post(f'/plans/{pid}/execute').status_code == 409
    with pytest.raises(ValueError): create_demo_tickets(pid)
    assert client.get(f'/plans/{pid}/tickets').json() == []


def test_concurrent_execution_is_idempotent(client):
    pid = plan(client, approve=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(create_demo_tickets, [pid, pid]))
    assert results[0] == results[1]
    assert len(client.get(f'/plans/{pid}/tickets').json()) == 3


def test_ticket_batch_rolls_back_on_invalid_task(client):
    pid = plan(client, approve=True)
    with get_connection() as conn:
        conn.execute("UPDATE onboarding_plans SET tasks = tasks || '[{\"title\":\"broken\"}]'::jsonb WHERE id=%s", (pid,))
    with pytest.raises(KeyError): create_demo_tickets(pid)
    assert client.get(f'/plans/{pid}/tickets').json() == []


def test_seed_search_and_ai_persistence(client, monkeypatch):
    monkeypatch.setattr('app.policies.embed', lambda texts: [[1.0] + [0.0]*767 for _ in texts])
    assert client.post('/policies/seed').status_code == 200
    before = len(client.get('/policies').json())
    assert client.post('/policies/seed').status_code == 200
    assert len(client.get('/policies').json()) == before
    found = client.get('/policies/search', params={'q': 'onboarding', 'department': 'Engineering', 'location': 'Berlin'})
    assert found.status_code == 200
    assert all(p['department'] in ('*', 'Engineering') for p in found.json())
    source_id = found.json()[0]['id']
    def fake_generate(prompt, schema):
        sources = json.loads(prompt.split('\n', 1)[1])['policies']
        return json.dumps({'tasks': [
            {'title': f"Prepare {source['title']}", 'source_ids': [source['id']]}
            for source in sources
        ]})
    monkeypatch.setattr('app.ai_workflow.generate', fake_generate)
    rid = request(client)
    response = client.post(f'/onboarding-requests/{rid}/plan?mode=ai')
    assert response.status_code == 201, response.text
    saved = response.json()
    assert saved['generation_mode'] == 'ai' and saved['sources']
    assert saved['tasks'][0]['source_ids'] == [source_id]
    assert client.post(f'/onboarding-requests/{rid}/plan').json() == saved
    setup_checkpoints()
    pid = saved['id']
    assert client.post(f'/plans/{pid}/review').status_code == 200
    assert client.post(f'/plans/{pid}/decision', json={'decision': 'approve'}).status_code == 200
    assert len(create_demo_tickets(pid)['ticket_ids']) == len(saved['tasks'])


def test_list_requests_and_pagination_validation(client):
    request(client)
    assert len(client.get('/onboarding-requests?limit=1').json()) == 1
    assert client.get('/onboarding-requests?limit=101').status_code == 422
    assert client.get('/onboarding-requests?offset=-1').status_code == 422


def test_missing_plan_tickets(client):
    assert client.get(f'/plans/{uuid4()}/tickets').status_code == 404


def test_live_mcp_execution_and_retry(client):
    pid = plan(client, approve=True)
    first = client.post(f'/plans/{pid}/execute')
    assert first.status_code == 200, first.text
    second = client.post(f'/plans/{pid}/execute')
    assert first.json() == second.json()
    assert len(first.json()) == 3


def test_live_mcp_rejects_unapproved_plan(client):
    pid = plan(client)
    async def call():
        async with streamable_http_client(os.environ['MCP_SERVER_URL']) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await session.call_tool('execute_approved_plan', arguments={'plan_id': pid})
    assert asyncio.run(call()).isError
    assert client.get(f'/plans/{pid}/tickets').json() == []
