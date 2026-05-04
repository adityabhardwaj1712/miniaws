"""
services/webhook_service.py — HTTP webhook dispatcher for alert notifications.
"""

import logging

import httpx

logger = logging.getLogger(__name__)


async def send_webhook(url: str, rule, current_value: float) -> None:
    """POST alert data to a webhook URL."""
    payload = {
        "event": "alert_triggered",
        "server_id": rule.server_id,
        "metric": rule.metric,
        "operator": rule.operator,
        "threshold": rule.threshold,
        "current_value": current_value,
        "severity": rule.severity,
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
        logger.info("Webhook sent to %s (status %d)", url, resp.status_code)
    except Exception as e:
        logger.error("Webhook to %s failed: %s", url, e)
