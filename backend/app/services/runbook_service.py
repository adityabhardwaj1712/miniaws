"""
services/runbook_service.py — Runbook execution engine.
Handles script, wait, condition, and approval step types.
"""

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.runbook import RunbookExecution, RunbookStep, RunbookStepLog
from app.models.script import Script
from app.models.server import Server

logger = logging.getLogger(__name__)


def evaluate_condition(expression: str, context: dict) -> bool:
    """
    Safely evaluate a simple metric condition expression.
    Supports: cpu_pct, ram_pct, disk_pct with <, >, ==, !=, <=, >=
    Example: "cpu_pct < 80"
    """
    # Whitelist allowed tokens for safety
    allowed_pattern = r"^(cpu_pct|ram_pct|disk_pct|load_avg|uptime_sec)\s*(>|<|>=|<=|==|!=)\s*[\d.]+$"
    if not re.match(allowed_pattern, expression.strip()):
        raise ValueError(f"Invalid condition expression: {expression}")

    # Replace metric names with context values
    safe_expr = expression.strip()
    for key in ["cpu_pct", "ram_pct", "disk_pct", "load_avg", "uptime_sec"]:
        if key in safe_expr:
            safe_expr = safe_expr.replace(key, str(context.get(key, 0)))

    # Evaluate safely — only numeric comparisons
    try:
        return bool(eval(safe_expr, {"__builtins__": {}}, {}))
    except Exception as e:
        logger.error("Condition evaluation failed: %s — %s", expression, e)
        return False


async def execute_step(
    step: RunbookStep,
    context: dict,
    db: AsyncSession,
    step_log: RunbookStepLog,
) -> bool:
    """
    Execute a single runbook step. Returns True if step succeeded.

    Step types:
    - script: Execute a script on a server via SSH
    - wait: Sleep for N seconds
    - condition: Evaluate a metric condition, skip remaining if false
    - approval: Pause execution and await manual approval
    """
    step_log.status = "running"
    step_log.started_at = datetime.now(timezone.utc)
    await db.commit()

    try:
        if step.step_type == "script":
            script_id = step.config.get("script_id")
            server_id = step.config.get("server_id")
            if not script_id or not server_id:
                step_log.output = "Missing script_id or server_id in config"
                step_log.status = "failed"
                return False

            script = await db.get(Script, script_id)
            server = await db.get(Server, server_id)
            if not script or not server:
                step_log.output = "Script or server not found"
                step_log.status = "failed"
                return False

            from app.services.ssh_service import execute_remote_command
            exit_code, output, error = await execute_remote_command(server, script.content)
            step_log.output = output[:10000] if output else error[:10000] if error else "No output"
            step_log.status = "completed" if exit_code == 0 else "failed"
            return exit_code == 0

        elif step.step_type == "wait":
            seconds = step.config.get("seconds", 10)
            step_log.output = f"Waiting {seconds} seconds..."
            await db.commit()
            await asyncio.sleep(min(seconds, 300))  # Cap at 5 minutes
            step_log.status = "completed"
            return True

        elif step.step_type == "condition":
            expression = step.config.get("expression", "")
            result = evaluate_condition(expression, context)
            step_log.output = f"Condition '{expression}' evaluated to {result}"
            step_log.status = "completed" if result else "skipped"
            return result

        elif step.step_type == "approval":
            step_log.output = "Awaiting manual approval..."
            step_log.status = "pending"
            await db.commit()
            # Execution pauses here — external approval needed
            return False  # Will be resumed via approve endpoint

        else:
            step_log.output = f"Unknown step type: {step.step_type}"
            step_log.status = "failed"
            return False

    except Exception as e:
        step_log.output = f"Error: {str(e)}"
        step_log.status = "failed"
        logger.error("Runbook step %d failed: %s", step.id, e)
        return False
    finally:
        step_log.completed_at = datetime.now(timezone.utc)
        await db.commit()


async def execute_runbook(
    db: AsyncSession,
    runbook_id: int,
    triggered_by: str,
    context: Optional[dict] = None,
) -> RunbookExecution:
    """
    Execute a full runbook — runs steps in order.
    Stops on failure or approval-required steps.
    """
    execution = RunbookExecution(
        runbook_id=runbook_id,
        triggered_by=triggered_by,
        status="running",
        started_at=datetime.now(timezone.utc),
        context=context or {},
    )
    db.add(execution)
    await db.commit()
    await db.refresh(execution)

    # Load steps in order
    result = await db.execute(
        select(RunbookStep)
        .where(RunbookStep.runbook_id == runbook_id)
        .order_by(RunbookStep.order)
    )
    steps = result.scalars().all()

    for step in steps:
        step_log = RunbookStepLog(
            execution_id=execution.id,
            step_id=step.id,
            status="pending",
        )
        db.add(step_log)
        await db.commit()
        await db.refresh(step_log)

        success = await execute_step(step, context or {}, db, step_log)

        if step.step_type == "approval" and not success:
            execution.status = "awaiting_approval"
            await db.commit()
            return execution

        if not success and step.step_type != "condition":
            execution.status = "failed"
            execution.completed_at = datetime.now(timezone.utc)
            await db.commit()
            return execution

    execution.status = "completed"
    execution.completed_at = datetime.now(timezone.utc)
    await db.commit()
    return execution
