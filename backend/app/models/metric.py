"""
models/metric.py — Time-series metric storage for server health.
"""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Metric(Base):
    """Single metric snapshot from a server at a point in time."""

    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    server_id: Mapped[int] = mapped_column(ForeignKey("servers.id", ondelete="CASCADE"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    cpu_pct: Mapped[float] = mapped_column(Float, default=0.0)
    ram_pct: Mapped[float] = mapped_column(Float, default=0.0)
    disk_pct: Mapped[float] = mapped_column(Float, default=0.0)
    load_avg: Mapped[float] = mapped_column(Float, default=0.0)
    uptime_sec: Mapped[int] = mapped_column(Integer, default=0)
