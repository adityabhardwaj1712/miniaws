"""
api/v1/endpoints/scripts.py — Script CRUD + execution endpoints.
"""

import logging
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.script import ExecutionLog, Script
from app.models.server import Server
from app.models.user import User
from app.schemas.script import (
    ExecutionLogResponse,
    ScriptCreate,
    ScriptExecuteRequest,
    ScriptResponse,
    ScriptUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=List[ScriptResponse])
async def list_scripts(
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> List[ScriptResponse]:
    """List all scripts owned by the current user."""
    result = await db.execute(select(Script).where(Script.user_id == user.id))
    return [ScriptResponse.model_validate(s) for s in result.scalars().all()]


@router.post("", response_model=ScriptResponse, status_code=201)
async def create_script(
    body: ScriptCreate,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> ScriptResponse:
    """Create a new script."""
    script = Script(user_id=user.id, **body.model_dump())
    db.add(script)
    await db.commit()
    await db.refresh(script)
    return ScriptResponse.model_validate(script)


@router.get("/{script_id}", response_model=ScriptResponse)
async def get_script(
    script_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> ScriptResponse:
    """Get a script by ID."""
    result = await db.execute(select(Script).where(Script.id == script_id, Script.user_id == user.id))
    script = result.scalar_one_or_none()
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    return ScriptResponse.model_validate(script)


@router.put("/{script_id}", response_model=ScriptResponse)
async def update_script(
    script_id: int,
    body: ScriptUpdate,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> ScriptResponse:
    """Update a script."""
    result = await db.execute(select(Script).where(Script.id == script_id, Script.user_id == user.id))
    script = result.scalar_one_or_none()
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(script, field, value)
    await db.commit()
    await db.refresh(script)
    return ScriptResponse.model_validate(script)


@router.delete("/{script_id}", status_code=204)
async def delete_script(
    script_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a script."""
    result = await db.execute(select(Script).where(Script.id == script_id, Script.user_id == user.id))
    script = result.scalar_one_or_none()
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    await db.delete(script)
    await db.commit()


@router.post("/{script_id}/execute", response_model=ExecutionLogResponse)
async def execute_script(
    script_id: int,
    body: ScriptExecuteRequest,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> ExecutionLogResponse:
    """Execute a script on a target server. Runs via SSH if configured."""
    # Verify script ownership
    result = await db.execute(select(Script).where(Script.id == script_id, Script.user_id == user.id))
    script = result.scalar_one_or_none()
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")

    # Verify server ownership
    result = await db.execute(select(Server).where(Server.id == body.server_id, Server.user_id == user.id))
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    # Create execution log
    log = ExecutionLog(
        script_id=script.id,
        server_id=server.id,
        user_id=user.id,
        started_at=datetime.now(timezone.utc),
    )

    # Attempt SSH execution
    try:
        from app.services.ssh_service import execute_remote_command
        exit_code, output, error = await execute_remote_command(server, script.content)
        log.exit_code = exit_code
        log.output = output
        log.error = error
    except Exception as e:
        log.exit_code = -1
        log.error = str(e)

    log.completed_at = datetime.now(timezone.utc)
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return ExecutionLogResponse.model_validate(log)
