"""
services/ai_runbook_service.py — AI-powered runbook generation using Claude.
"""

import json
import logging
from typing import Dict, List, Optional
import os

from app.models.alert import Alert

logger = logging.getLogger(__name__)


async def suggest_runbook(alert: Alert, server_context: dict) -> dict:
    """
    Call an LLM (e.g., Claude) to suggest runbook steps based on an alert.
    Note: Mock implementation for now unless API key is provided.
    """
    # In a real implementation, you would use the anthropic SDK here.
    # For this platform, we'll return a structured mock or simple heuristic if no key.
    
    # Simple heuristic based on metric
    steps = []
    
    if alert.metric == "disk":
        steps = [
            {"order": 1, "step_type": "script", "config": {"script_name": "Clear Temp Files", "content": "rm -rf /tmp/* && apt-get clean"}},
            {"order": 2, "step_type": "wait", "config": {"seconds": 10}},
            {"order": 3, "step_type": "condition", "config": {"expression": "disk_pct < 90"}},
            {"order": 4, "step_type": "approval", "config": {"message": "Disk still full, approve manual intervention"}},
        ]
    elif alert.metric == "cpu":
        steps = [
            {"order": 1, "step_type": "script", "config": {"script_name": "Restart Worker Service", "content": "systemctl restart celery-worker"}},
            {"order": 2, "step_type": "wait", "config": {"seconds": 30}},
        ]
    elif alert.metric == "ram":
        steps = [
            {"order": 1, "step_type": "script", "config": {"script_name": "Clear Cache", "content": "sync; echo 1 > /proc/sys/vm/drop_caches"}},
        ]
    else:
        steps = [
            {"order": 1, "step_type": "approval", "config": {"message": f"Review {alert.metric} alert"}},
        ]

    return {
        "name": f"Auto-remediation: {alert.metric.upper()} Alert on Server #{alert.server_id}",
        "description": f"AI suggested runbook for {alert.metric} > {alert.value}",
        "trigger_type": "alert",
        "trigger_config": {"alert_id": alert.id},
        "steps": steps
    }
