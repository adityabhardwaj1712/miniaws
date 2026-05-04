"""
models/runbook.py — Runbook automation engine models.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Runbook(Base, TimestampMixin):
    """A runbook containing ordered steps for automation."""

    __tablename__ = "runbooks"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trigger_type: Mapped[str] = mapped_column(String(20), default="manual")  # manual | alert | schedule
    trigger_config: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)


class RunbookStep(Base):
    """A single step within a runbook."""

    __tablename__ = "runbook_steps"

    id: Mapped[int] = mapped_column(primary_key=True)
    runbook_id: Mapped[int] = mapped_column(ForeignKey("runbooks.id", ondelete="CASCADE"), index=True)
    order: Mapped[int] = mapped_column(Integer)
    step_type: Mapped[str] = mapped_column(String(20))  # script | wait | condition | approval
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    # config examples:
    # script: {"script_id": 1, "server_id": 2}
    # wait: {"seconds": 30}
    # condition: {"expression": "cpu_pct < 80"}
    # approval: {"notify_email": "admin@co.com", "timeout_minutes": 30}


class RunbookExecution(Base):
    """A single execution of a runbook."""

    __tablename__ = "runbook_executions"

    id: Mapped[int] = mapped_column(primary_key=True)
    runbook_id: Mapped[int] = mapped_column(ForeignKey("runbooks.id", ondelete="CASCADE"), index=True)
    triggered_by: Mapped[str] = mapped_column(String(50))  # user:{id} | alert:{id} | schedule
    status: Mapped[str] = mapped_column(String(20), default="running")  # running | completed | failed | awaiting_approval
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    context: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)


class RunbookStepLog(Base):
    """Log of a single step execution within a runbook run."""

    __tablename__ = "runbook_step_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("runbook_executions.id", ondelete="CASCADE"), index=True)
    step_id: Mapped[int] = mapped_column(ForeignKey("runbook_steps.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | running | completed | failed | skipped
    output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
