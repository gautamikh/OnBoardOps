import logging
from datetime import date, datetime
from typing import Literal
from uuid import UUID, uuid4

import psycopg
from fastapi import APIRouter, HTTPException, Response
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from app.database import get_connection
from app.workflow import onboarding_graph


logger = logging.getLogger("uvicorn.error")

router = APIRouter(
    prefix="/onboarding-requests",
    tags=["Saved plans"],
)


class SavedTask(BaseModel):
    title: str
    owner_team: str
    due_date: date
    source_ids: list[str] = Field(default_factory=list)


class SavedPlan(BaseModel):
    id: UUID
    request_id: UUID
    status: Literal["draft", "approved", "rejected"]
    tasks: list[SavedTask]
    created_at: datetime
    generation_mode: str = "rules"
    sources: list[dict] = Field(default_factory=list)
    model_name: str | None = None


@router.post("/{request_id}/plan", response_model=SavedPlan)
def generate_saved_plan(request_id: UUID, response: Response, mode: Literal["rules", "ai"] = "rules"):
    # Model/network work must not hold an open transaction or a row lock.
    with get_connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        request = cursor.execute(
            "SELECT employee_name,job_title,department,location,start_date FROM onboarding_requests WHERE id=%s",
            (request_id,),
        ).fetchone()
        if request is None:
            raise HTTPException(404, "Onboarding request not found")
        existing = cursor.execute("SELECT * FROM onboarding_plans WHERE request_id=%s", (request_id,)).fetchone()
    if existing:
        response.status_code = 200
        return existing
    if mode == "ai":
        from app.ai_workflow import ai_graph
        result = ai_graph.invoke({"request": request})
    else:
        result = onboarding_graph.invoke({"request": request})
    result["tasks"] = [SavedTask.model_validate(task).model_dump(mode="json") for task in result["tasks"]]
    with get_connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        plan = cursor.execute("""
            INSERT INTO onboarding_plans (id,request_id,tasks,generation_mode,sources,model_name)
            VALUES (%s,%s,%s,%s,%s,%s)
            ON CONFLICT (request_id) DO NOTHING RETURNING *
        """, (uuid4(), request_id, Jsonb(result["tasks"]), mode,
              Jsonb(result.get("sources", [])), result.get("model_name"))).fetchone()
        created = plan is not None
        if plan is None:
            plan = cursor.execute("SELECT * FROM onboarding_plans WHERE request_id=%s", (request_id,)).fetchone()
    response.status_code = 201 if created else 200
    return plan


@router.get("/{request_id}/plan", response_model=SavedPlan)
def get_saved_plan(request_id: UUID):
    try:
        with get_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT * FROM onboarding_plans
                    WHERE request_id = %s
                    """,
                    (request_id,),
                )
                plan = cursor.fetchone()

    except psycopg.OperationalError as exc:
        logger.warning("Read plan failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from exc

    if plan is None:
        raise HTTPException(
            status_code=404,
            detail="Saved plan not found",
        )

    return plan