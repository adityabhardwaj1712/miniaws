"""
tasks/alert_checker.py — Periodic task to evaluate alert rules against latest metrics.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.dependencies import async_session
from app.models.alert import AlertRule
from app.models.metric import Metric
from app.services.alert_service import evaluate_alerts
from app.tasks import celery_app

logger = logging.getLogger(__name__)


async def _check() -> None:
    """Evaluate all alert rules against latest metrics."""
    async with async_session() as db:
        result = await db.execute(select(AlertRule))
        rules = result.scalars().all()

        server_ids = set(r.server_id for r in rules)
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=2)

        for sid in server_ids:
            metric_result = await db.execute(
                select(Metric)
                .where(Metric.server_id == sid, Metric.timestamp >= cutoff)
                .order_by(Metric.timestamp.desc())
                .limit(1)
            )
            latest = metric_result.scalar_one_or_none()
            if latest:
                await evaluate_alerts(db, sid, latest)


@celery_app.task(name="app.tasks.alert_checker.check_all_alerts")
def check_all_alerts() -> str:
    """Celery task wrapper for alert checking."""
    asyncio.run(_check())
    return "done"
