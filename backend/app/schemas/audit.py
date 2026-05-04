"""
schemas/audit.py — Audit log schemas.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

__all__ = ["AuditLogResponse"]


class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    team_id: Optional[int] = None
    action: str
    resource_type: str
    resource_id: Optional[int] = None
    ip_address: Optional[str] = None
    request_id: Optional[str] = None
    changes: Optional[dict] = None
    timestamp: datetime
    model_config = {"from_attributes": True}
