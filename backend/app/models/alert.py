"""
models/alert.py — Alert rules and triggered alert records.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class AlertRule(Base, TimestampMixin):
    """Defines a threshold-based alert rule for a server metric."""

    __tablename__ = "alert_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    server_id: Mapped[int] = mapped_column(ForeignKey("servers.id", ondelete="CASCADE"))
    metric: Mapped[str] = mapped_column(String(20))       # cpu | ram | disk
    operator: Mapped[str] = mapped_column(String(5))       # gt | lt
    threshold: Mapped[float] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String(20), default="warning")  # warning | critical
    notify_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notify_webhook: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Alert(Base):
    """A triggered alert instance linked to a rule."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey("alert_rules.id", ondelete="CASCADE"))
    server_id: Mapped[int] = mapped_column(ForeignKey("servers.id", ondelete="CASCADE"))
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    value: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open | resolved
