"""
tasks/anomaly_checker.py — Periodic Celery task for AI anomaly detection.
Runs every 15 minutes, checks all active servers, saves to anomalies table.
"""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.dependencies import async_session
from app.models.anomaly import Anomaly
from app.models.server import Server
from app.services.anomaly_service import detect_anomalies
from app.tasks import celery_app

logger = logging.getLogger(__name__)


async def _check_anomalies() -> int:
    """Run anomaly detection on all active servers for cpu, ram, disk."""
    total_found = 0
    async with async_session() as db:
        result = await db.execute(select(Server).where(Server.status == "up"))
        servers = result.scalars().all()

        for server in servers:
            for metric in ["cpu", "ram", "disk"]:
                try:
                    anomalies = await detect_anomalies(db, server.id, metric, lookback_hours=6)
                    for a in anomalies:
                        # Check if this anomaly already exists (avoid duplicates)
                        existing = await db.execute(
                            select(Anomaly).where(
                                Anomaly.server_id == server.id,
                                Anomaly.metric == metric,
                                Anomaly.timestamp == a.timestamp,
                            )
                        )
                        if existing.scalar_one_or_none():
                            continue

                        anomaly = Anomaly(
                            server_id=server.id,
                            metric=metric,
                            timestamp=a.timestamp,
                            value=a.value,
                            expected_value=a.expected,
                            lower_bound=a.lower_bound,
                            upper_bound=a.upper_bound,
                            severity=a.severity,
                            confidence_score=a.confidence,
                        )
                        db.add(anomaly)
                        total_found += 1

                        # Trigger alert service for critical anomalies
                        if a.severity == "critical":
                            logger.warning(
                                "Critical anomaly: server=%d metric=%s value=%.1f expected=%.1f",
                                server.id, metric, a.value, a.expected,
                            )
                except Exception as e:
                    logger.error("Anomaly check failed for server %d/%s: %s", server.id, metric, e)

        await db.commit()
    return total_found


@celery_app.task(name="app.tasks.anomaly_checker.check_anomalies")
def check_anomalies() -> str:
    """Celery task wrapper for anomaly detection."""
    count = asyncio.run(_check_anomalies())
    return f"Found {count} new anomalies"
