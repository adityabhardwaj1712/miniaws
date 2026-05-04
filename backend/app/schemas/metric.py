"""
schemas/metric.py — Metric ingestion and query schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "MetricIngest",
    "MetricResponse",
    "MetricQuery",
]


class MetricIngest(BaseModel):
    """Payload sent by the agent to ingest metrics."""
    server_id: int
    cpu_pct: float = Field(ge=0, le=100)
    ram_pct: float = Field(ge=0, le=100)
    disk_pct: float = Field(ge=0, le=100)
    load_avg: float = Field(ge=0, default=0)
    uptime_sec: int = Field(ge=0, default=0)


class MetricResponse(BaseModel):
    """Single metric data point."""
    id: int
    server_id: int
    timestamp: datetime
    cpu_pct: float
    ram_pct: float
    disk_pct: float
    load_avg: float
    uptime_sec: int

    model_config = {"from_attributes": True}


class MetricQuery(BaseModel):
    """Query parameters for metric retrieval."""
    from_time: Optional[datetime] = None
    to_time: Optional[datetime] = None
    interval: Optional[int] = Field(default=60, description="Interval in seconds")
