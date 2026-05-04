"""
schemas/apikey.py — API key management schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "ApiKeyCreate",
    "ApiKeyResponse",
    "ApiKeyCreatedResponse",
]


class ApiKeyCreate(BaseModel):
    """Request to create a new API key."""
    name: str = Field(default="default", min_length=1, max_length=100)
    expires_in_days: Optional[int] = Field(default=None, ge=1, le=365)


class ApiKeyResponse(BaseModel):
    """API key metadata (never includes the actual key)."""
    id: int
    name: str
    last_used: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ApiKeyCreatedResponse(BaseModel):
    """Response when a new API key is created (only time the key is shown)."""
    id: int
    name: str
    api_key: str  # shown only once
    expires_at: Optional[datetime] = None
