"""
services/email_service.py — Async SMTP email sender for alert notifications.
"""

import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


async def send_alert_email(to_email: str, rule, current_value: float) -> None:
    """Send an alert notification email via SMTP."""
    if not settings.SMTP_USER:
        logger.warning("SMTP not configured, skipping email to %s", to_email)
        return

    msg = EmailMessage()
    msg["Subject"] = f"[MiniCloud Alert] {rule.metric.upper()} {rule.operator} {rule.threshold}%"
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email
    msg.set_content(
        f"Alert triggered on server {rule.server_id}:\n\n"
        f"Metric: {rule.metric}\n"
        f"Condition: {rule.operator} {rule.threshold}%\n"
        f"Current Value: {current_value:.1f}%\n"
        f"Severity: {rule.severity}\n\n"
        f"— MiniCloud Platform"
    )

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            start_tls=True,
        )
        logger.info("Alert email sent to %s", to_email)
    except Exception as e:
        logger.error("Failed to send alert email to %s: %s", to_email, e)
