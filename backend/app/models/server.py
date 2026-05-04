"""
models/server.py — Server ORM model for managed infrastructure.
"""

from typing import Optional

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Server(Base, TimestampMixin):
    """A monitored server/instance."""

    __tablename__ = "servers"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    ip: Mapped[str] = mapped_column(String(45), nullable=False)
    port: Mapped[int] = mapped_column(Integer, default=22)
    connection_type: Mapped[str] = mapped_column(String(10), default="agent")  # ssh | agent
    ssh_user: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    ssh_key_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="unknown")  # up | down | unknown
    tags: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
