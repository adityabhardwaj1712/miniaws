"""
api/v1/endpoints/metrics.py — Metric ingestion (agent) and query endpoints.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_or_apikey, get_db
from app.models.metric import Metric
from app.models.server import Server
from app.models.user import User
from app.schemas.metric import MetricIngest, MetricResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/ingest", status_code=201)
async def ingest_metrics(
    body: MetricIngest,
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Ingest a metric snapshot from the agent.
    Authenticates via API key. Updates server status to 'up'.
    """
    # Verify server belongs to user
    result = await db.execute(
        select(Server).where(Server.id == body.server_id, Server.user_id == user.id)
    )
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    metric = Metric(
        server_id=body.server_id,
        timestamp=datetime.now(timezone.utc),
        cpu_pct=body.cpu_pct,
        ram_pct=body.ram_pct,
        disk_pct=body.disk_pct,
        load_avg=body.load_avg,
        uptime_sec=body.uptime_sec,
    )
    db.add(metric)

    # Mark server as up since we received data
    server.status = "up"
    await db.commit()
    return {"status": "ok"}


@router.get("/{server_id}", response_model=List[MetricResponse])
async def get_metrics(
    server_id: int,
    from_time: Optional[datetime] = Query(None, alias="from"),
    to_time: Optional[datetime] = Query(None, alias="to"),
    limit: int = Query(default=100, ge=1, le=1000),
    user: User = Depends(get_current_user_or_apikey),
    db: AsyncSession = Depends(get_db),
) -> List[MetricResponse]:
    """
    Query metric history for a server.
    Defaults to last 1 hour if no time range specified.
    """
    # Verify server access
    result = await db.execute(
        select(Server).where(Server.id == server_id, Server.user_id == user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Server not found")

    if not from_time:
        from_time = datetime.now(timezone.utc) - timedelta(hours=1)
    if not to_time:
        to_time = datetime.now(timezone.utc)

    stmt = (
        select(Metric)
        .where(
            Metric.server_id == server_id,
            Metric.timestamp >= from_time,
            Metric.timestamp <= to_time,
        )
        .order_by(Metric.timestamp.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    return [MetricResponse.model_validate(m) for m in result.scalars().all()]
