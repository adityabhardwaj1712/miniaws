"""
api/v1/endpoints/scaling.py — Auto-scaling evaluation and event log.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.metric import Metric
from app.models.scale_event import ScaleEvent
from app.models.server import Server
from app.models.user import User
from app.schemas.scaling import ScaleEvaluateRequest, ScaleEventResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/events", response_model=List[ScaleEventResponse])
async def list_scale_events(
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> List[ScaleEventResponse]:
    """List auto-scaling events for the current user."""
    result = await db.execute(
        select(ScaleEvent).where(ScaleEvent.user_id == user.id).order_by(ScaleEvent.timestamp.desc()).limit(100)
    )
    return [ScaleEventResponse.model_validate(e) for e in result.scalars().all()]


@router.post("/evaluate")
async def evaluate_scaling(
    body: ScaleEvaluateRequest,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Evaluate auto-scaling based on average CPU across all user servers.
    If avg CPU > high threshold: simulate scale_up.
    If avg CPU < low threshold: simulate scale_down.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=body.lookback_minutes)

    # Get user server IDs
    srv_result = await db.execute(select(Server.id).where(Server.user_id == user.id))
    server_ids = [row[0] for row in srv_result.all()]
    if not server_ids:
        return {"action": "none", "reason": "No servers found", "avg_cpu": 0}

    # Calculate avg CPU
    avg_result = await db.execute(
        select(func.avg(Metric.cpu_pct))
        .where(Metric.server_id.in_(server_ids), Metric.timestamp >= cutoff)
    )
    avg_cpu = avg_result.scalar() or 0.0

    action = "none"
    reason = f"Avg CPU {avg_cpu:.1f}% within normal range"

    if avg_cpu > body.cpu_threshold_high:
        action = "scale_up"
        reason = f"Avg CPU {avg_cpu:.1f}% exceeds {body.cpu_threshold_high}%"
    elif avg_cpu < body.cpu_threshold_low:
        action = "scale_down"
        reason = f"Avg CPU {avg_cpu:.1f}% below {body.cpu_threshold_low}%"

    if action != "none":
        event = ScaleEvent(
            user_id=user.id,
            action=action,
            reason=reason,
            timestamp=datetime.now(timezone.utc),
            metadata_json={"avg_cpu": avg_cpu, "server_count": len(server_ids)},
        )
        db.add(event)
        await db.commit()
        logger.info("Scale event: %s - %s", action, reason)

    return {"action": action, "reason": reason, "avg_cpu": round(avg_cpu, 2)}
