"""
schemas/team.py — Team RBAC schemas.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

__all__ = ["TeamCreate", "TeamUpdate", "TeamResponse", "TeamMemberResponse", "InviteMember", "UpdateRole"]

class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=255, pattern="^[a-z0-9-]+$")

class TeamUpdate(BaseModel):
    name: Optional[str] = None

class TeamResponse(BaseModel):
    id: int
    name: str
    slug: str
    owner_id: int
    created_at: datetime
    model_config = {"from_attributes": True}

class TeamMemberResponse(BaseModel):
    id: int
    team_id: int
    user_id: int
    role: str
    joined_at: datetime
    email: Optional[str] = None
    model_config = {"from_attributes": True}

class InviteMember(BaseModel):
    email: str
    role: str = Field(default="member", pattern="^(admin|member|viewer)$")

class UpdateRole(BaseModel):
    role: str = Field(pattern="^(admin|member|viewer)$")
