"""
schemas/anomaly.py — Anomaly detection schemas.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

__all__ = ["AnomalyResponse", "AnomalySummary"]


class AnomalyResponse(BaseModel):
    id: int
    server_id: int
    metric: str
    timestamp: datetime
    value: float
    expected_value: float
    lower_bound: float
    upper_bound: float
    severity: str
    confidence_score: float
    is_resolved: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class AnomalySummary(BaseModel):
    total: int
    critical: int
    high: int
    medium: int
    low: int
    unresolved: int
