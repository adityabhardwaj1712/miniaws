"""
tasks/__init__.py — Celery app configuration.
"""

from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "minicloud",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "collect-metrics-every-60s": {
            "task": "app.tasks.metric_collector.collect_all_metrics",
            "schedule": 60.0,
        },
        "check-alerts-every-60s": {
            "task": "app.tasks.alert_checker.check_all_alerts",
            "schedule": 60.0,
        },
    },
)

celery_app.conf.imports = ["app.tasks.alert_checker", "app.tasks.metric_collector", "app.tasks.anomaly_checker"]
