"""
schemas/scaling.py — Auto-scaling event schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

__all__ = [
    "ScaleEvaluateRequest",
    "ScaleEventResponse",
]


class ScaleEvaluateRequest(BaseModel):
    """Request to evaluate auto-scaling conditions."""
    cpu_threshold_high: float = 80.0
    cpu_threshold_low: float = 20.0
    lookback_minutes: int = 10


class ScaleEventResponse(BaseModel):
    """Scale event log entry."""
    id: int
    user_id: int
    action: str
    reason: str
    timestamp: datetime
    metadata_json: Optional[dict] = None

    model_config = {"from_attributes": True}
