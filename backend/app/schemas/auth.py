"""
schemas/auth.py — Auth request/response schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

__all__ = [
    "UserRegister",
    "UserLogin",
    "TokenResponse",
    "RefreshRequest",
    "UserResponse",
]


class UserRegister(BaseModel):
    """Registration request."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="user", pattern="^(admin|user)$")


class UserLogin(BaseModel):
    """Login request."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """JWT token pair response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Token refresh request."""
    refresh_token: str


class UserResponse(BaseModel):
    """User profile response."""
    id: int
    email: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}
