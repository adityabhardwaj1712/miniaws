"""
schemas/alert.py — Alert rule and alert history schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "AlertRuleCreate",
    "AlertRuleUpdate",
    "AlertRuleResponse",
    "AlertResponse",
]


class AlertRuleCreate(BaseModel):
    """Create an alert rule."""
    server_id: int
    metric: str = Field(pattern="^(cpu|ram|disk)$")
    operator: str = Field(pattern="^(gt|lt)$")
    threshold: float = Field(ge=0, le=100)
    severity: str = Field(default="warning", pattern="^(warning|critical)$")
    notify_email: Optional[str] = None
    notify_webhook: Optional[str] = None


class AlertRuleUpdate(BaseModel):
    """Update an alert rule."""
    metric: Optional[str] = None
    operator: Optional[str] = None
    threshold: Optional[float] = None
    severity: Optional[str] = None
    notify_email: Optional[str] = None
    notify_webhook: Optional[str] = None


class AlertRuleResponse(BaseModel):
    """Alert rule response."""
    id: int
    server_id: int
    metric: str
    operator: str
    threshold: float
    severity: str
    notify_email: Optional[str] = None
    notify_webhook: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertResponse(BaseModel):
    """Triggered alert response."""
    id: int
    rule_id: int
    server_id: int
    triggered_at: datetime
    resolved_at: Optional[datetime] = None
    value: float
    status: str

    model_config = {"from_attributes": True}
