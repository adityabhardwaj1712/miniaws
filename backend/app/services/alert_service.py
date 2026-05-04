"""
services/alert_service.py — Threshold evaluation and alert triggering.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alert import Alert, AlertRule
from app.models.metric import Metric

logger = logging.getLogger(__name__)


async def evaluate_alerts(db: AsyncSession, server_id: int, metric: Metric) -> None:
    """
    Check all alert rules for a given server against the latest metric.
    Creates Alert records for any threshold violations.
    """
    result = await db.execute(
        select(AlertRule).where(AlertRule.server_id == server_id)
    )
    rules = result.scalars().all()

    for rule in rules:
        # Get the metric value based on rule.metric
        value_map = {"cpu": metric.cpu_pct, "ram": metric.ram_pct, "disk": metric.disk_pct}
        current_value = value_map.get(rule.metric, 0)

        triggered = False
        if rule.operator == "gt" and current_value > rule.threshold:
            triggered = True
        elif rule.operator == "lt" and current_value < rule.threshold:
            triggered = True

        if triggered:
            # Check if there's already an open alert for this rule
            existing = await db.execute(
                select(Alert).where(
                    Alert.rule_id == rule.id,
                    Alert.status == "open",
                )
            )
            if existing.scalar_one_or_none():
                continue  # Already alerted

            alert = Alert(
                rule_id=rule.id,
                server_id=server_id,
                triggered_at=datetime.now(timezone.utc),
                value=current_value,
                status="open",
            )
            db.add(alert)
            logger.warning(
                "Alert triggered: %s %s %s (value: %.1f) on server %d",
                rule.metric, rule.operator, rule.threshold, current_value, server_id,
            )

            # Send notifications
            if rule.notify_email:
                from app.services.email_service import send_alert_email
                await send_alert_email(rule.notify_email, rule, current_value)

            if rule.notify_webhook:
                from app.services.webhook_service import send_webhook
                await send_webhook(rule.notify_webhook, rule, current_value)

    await db.commit()
