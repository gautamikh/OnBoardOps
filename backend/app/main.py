import logging

import psycopg
from fastapi import FastAPI, HTTPException
from app.onboarding import router as onboarding_router
from app.database import get_connection
from app.planning import router as planning_router
from app.saved_plans import router as saved_plans_router
from app.reviews import router as reviews_router
from app.employee_planning import router as employee_planning_router

logger = logging.getLogger("uvicorn.error")

app = FastAPI(
    title="OnboardOps API",
    description="AI-assisted employee onboarding",
    version="0.1.0",
)


app.include_router(onboarding_router)
app.include_router(planning_router)
app.include_router(saved_plans_router)
app.include_router(reviews_router)
app.include_router(employee_planning_router)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "onboardops-api"}


@app.get("/ready")
def readiness_check():
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1").fetchone()
    except psycopg.Error as exc:
        logger.warning(
            "Database readiness check failed: %s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from exc

    return {"status": "ready", "database": "connected"}

from fastapi.responses import JSONResponse
from app.policies import router as policies_router
from app.execution import router as execution_router
from app.ollama_client import ModelUnavailable

app.include_router(policies_router)
app.include_router(execution_router)


@app.exception_handler(ModelUnavailable)
async def model_error(request, exc):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(psycopg.Error)
async def storage_error(request, exc):
    logger.warning("Storage failed: %s", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "Storage unavailable. Check services and apply database migrations."})
