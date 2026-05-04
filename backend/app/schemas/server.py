"""
schemas/server.py — Server request/response schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "ServerCreate",
    "ServerUpdate",
    "ServerResponse",
]


class ServerCreate(BaseModel):
    """Create a new server entry."""
    name: str = Field(min_length=1, max_length=255)
    ip: str = Field(min_length=1, max_length=45)
    port: int = Field(default=22, ge=1, le=65535)
    connection_type: str = Field(default="agent", pattern="^(ssh|agent)$")
    ssh_user: Optional[str] = None
    ssh_key: Optional[str] = None  # plaintext key, will be encrypted before storage
    tags: Optional[dict] = None


class ServerUpdate(BaseModel):
    """Update a server entry."""
    name: Optional[str] = None
    ip: Optional[str] = None
    port: Optional[int] = None
    connection_type: Optional[str] = None
    ssh_user: Optional[str] = None
    ssh_key: Optional[str] = None
    tags: Optional[dict] = None


class ServerResponse(BaseModel):
    """Server response (never includes SSH key)."""
    id: int
    user_id: int
    name: str
    ip: str
    port: int
    connection_type: str
    ssh_user: Optional[str] = None
    status: str
    tags: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}
