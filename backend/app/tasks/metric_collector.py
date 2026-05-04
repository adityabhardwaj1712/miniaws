"""
tasks/metric_collector.py — Periodic task to poll server status.
Marks servers as 'down' if no metrics received recently.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.dependencies import async_session
from app.models.metric import Metric
from app.models.server import Server
from app.tasks import celery_app

logger = logging.getLogger(__name__)


async def _collect() -> None:
    """Check each server for recent metrics and update status."""
    async with async_session() as db:
        result = await db.execute(select(Server))
        servers = result.scalars().all()
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=2)

        for server in servers:
            last_metric = await db.execute(
                select(Metric)
                .where(Metric.server_id == server.id, Metric.timestamp >= cutoff)
                .limit(1)
            )
            if not last_metric.scalar_one_or_none():
                if server.status != "down":
                    server.status = "down"
                    logger.warning("Server %s (%s) marked as DOWN", server.name, server.ip)

        await db.commit()


@celery_app.task(name="app.tasks.metric_collector.collect_all_metrics")
def collect_all_metrics() -> str:
    """Celery task wrapper for metric collection."""
    asyncio.run(_collect())
    return "done"
