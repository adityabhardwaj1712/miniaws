"""
api/v1/endpoints/anomalies.py — AI anomaly detection endpoints.
"""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.anomaly import Anomaly
from app.models.server import Server
from app.models.user import User
from app.schemas.anomaly import AnomalyResponse, AnomalySummary

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/{server_id}", response_model=List[AnomalyResponse])
async def get_anomalies(
    server_id: int,
    hours: int = Query(default=24, ge=1, le=168),
    severity: str = Query(default=None),
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> List[AnomalyResponse]:
    """Get detected anomalies for a server, optionally filtered by severity."""
    # Verify ownership
    result = await db.execute(select(Server).where(Server.id == server_id, Server.user_id == user.id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Server not found")

    from datetime import datetime, timedelta, timezone
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    stmt = select(Anomaly).where(
        Anomaly.server_id == server_id,
        Anomaly.timestamp >= cutoff,
    ).order_by(Anomaly.timestamp.desc())

    if severity:
        stmt = stmt.where(Anomaly.severity == severity)

    result = await db.execute(stmt.limit(500))
    return [AnomalyResponse.model_validate(a) for a in result.scalars().all()]


@router.get("/summary/all", response_model=AnomalySummary)
async def anomaly_summary(
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> AnomalySummary:
    """Get anomaly counts by severity across all user servers."""
    server_ids_q = select(Server.id).where(Server.user_id == user.id)
    server_result = await db.execute(server_ids_q)
    server_ids = [r[0] for r in server_result.all()]
    if not server_ids:
        return AnomalySummary(total=0, critical=0, high=0, medium=0, low=0, unresolved=0)

    base = select(func.count(Anomaly.id)).where(Anomaly.server_id.in_(server_ids))

    total = (await db.execute(base)).scalar() or 0
    critical = (await db.execute(base.where(Anomaly.severity == "critical"))).scalar() or 0
    high = (await db.execute(base.where(Anomaly.severity == "high"))).scalar() or 0
    medium = (await db.execute(base.where(Anomaly.severity == "medium"))).scalar() or 0
    low = (await db.execute(base.where(Anomaly.severity == "low"))).scalar() or 0
    unresolved = (await db.execute(base.where(Anomaly.is_resolved == False))).scalar() or 0

    return AnomalySummary(total=total, critical=critical, high=high, medium=medium, low=low, unresolved=unresolved)


@router.post("/{anomaly_id}/resolve")
async def resolve_anomaly(
    anomaly_id: int,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Mark an anomaly as resolved."""
    result = await db.execute(
        select(Anomaly)
        .join(Server, Anomaly.server_id == Server.id)
        .where(Anomaly.id == anomaly_id, Server.user_id == user.id)
    )
    anomaly = result.scalar_one_or_none()
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")
    anomaly.is_resolved = True
    await db.commit()
    return {"status": "resolved"}
