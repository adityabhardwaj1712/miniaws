"""
schemas/vault.py — Vault and secrets schemas.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

__all__ = ["VaultCreate", "VaultResponse", "SecretCreate", "SecretResponse", "SecretValueResponse"]


class VaultCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    team_id: Optional[int] = None

class VaultResponse(BaseModel):
    id: int
    name: str
    team_id: Optional[int] = None
    user_id: int
    created_at: datetime
    model_config = {"from_attributes": True}

class SecretCreate(BaseModel):
    key: str = Field(min_length=1, max_length=255)
    value: str = Field(min_length=1)

class SecretResponse(BaseModel):
    id: int
    vault_id: int
    key: str
    version: int
    created_at: datetime
    model_config = {"from_attributes": True}

class SecretValueResponse(BaseModel):
    id: int
    key: str
    value: str
    version: int
