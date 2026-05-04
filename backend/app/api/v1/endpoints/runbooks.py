"""
api/v1/endpoints/runbooks.py — Runbook automation endpoints.
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.runbook import Runbook, RunbookExecution, RunbookStep, RunbookStepLog
from app.models.alert import Alert
from app.models.user import User
from app.schemas.runbook import RunbookCreate, RunbookExecutionResponse, RunbookResponse, RunbookStepLogResponse
from app.services.runbook_service import execute_runbook
from app.services.ai_runbook_service import suggest_runbook

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=List[RunbookResponse])
async def list_runbooks(user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Runbook).where(Runbook.user_id == user.id))
    return [RunbookResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=RunbookResponse, status_code=201)
async def create_runbook(body: RunbookCreate, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    runbook = Runbook(user_id=user.id, name=body.name, description=body.description, trigger_type=body.trigger_type, trigger_config=body.trigger_config or {})
    db.add(runbook)
    await db.commit()
    await db.refresh(runbook)
    for s in body.steps:
        db.add(RunbookStep(runbook_id=runbook.id, order=s.order, step_type=s.step_type, config=s.config))
    await db.commit()
    return RunbookResponse.model_validate(runbook)


@router.delete("/{runbook_id}", status_code=204)
async def delete_runbook(runbook_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Runbook).where(Runbook.id == runbook_id, Runbook.user_id == user.id))
    rb = result.scalar_one_or_none()
    if not rb: raise HTTPException(status_code=404, detail="Not found")
    await db.delete(rb)
    await db.commit()


@router.post("/{runbook_id}/execute", response_model=RunbookExecutionResponse)
async def run_runbook(runbook_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Runbook).where(Runbook.id == runbook_id, Runbook.user_id == user.id))
    if not result.scalar_one_or_none(): raise HTTPException(status_code=404, detail="Not found")
    exe = await execute_runbook(db, runbook_id, f"user:{user.id}")
    return RunbookExecutionResponse.model_validate(exe)


@router.get("/{runbook_id}/executions", response_model=List[RunbookExecutionResponse])
async def list_executions(runbook_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RunbookExecution).where(RunbookExecution.runbook_id == runbook_id).order_by(RunbookExecution.started_at.desc()).limit(50))
    return [RunbookExecutionResponse.model_validate(e) for e in result.scalars().all()]


@router.post("/executions/{execution_id}/approve-step")
async def approve_step(execution_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    exe = await db.get(RunbookExecution, execution_id)
    if not exe or exe.status != "awaiting_approval": raise HTTPException(status_code=400, detail="No pending approval")
    result = await db.execute(select(RunbookStepLog).where(RunbookStepLog.execution_id == execution_id, RunbookStepLog.status == "pending"))
    sl = result.scalar_one_or_none()
    if sl:
        from datetime import datetime, timezone
        sl.status = "completed"
        sl.output = f"Approved by user:{user.id}"
        sl.completed_at = datetime.now(timezone.utc)
    exe.status = "running"
    await db.commit()
    return {"status": "approved"}

@router.post("/ai-suggest")
async def ai_suggest_runbook(alert_id: int, user: User = Depends(get_current_user_or_apikey), db: AsyncSession = Depends(get_db)):
    """Suggest runbook steps based on an alert."""
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
        
    suggestion = await suggest_runbook(alert, {"cpu_pct": 95, "ram_pct": 80})
    return suggestion

