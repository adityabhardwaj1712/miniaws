"""
schemas/runbook.py — Runbook automation schemas.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

__all__ = ["RunbookCreate", "RunbookResponse", "RunbookStepCreate", "RunbookExecutionResponse", "RunbookStepLogResponse"]


class RunbookStepCreate(BaseModel):
    order: int
    step_type: str = Field(pattern="^(script|wait|condition|approval)$")
    config: dict = {}

class RunbookCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_type: str = Field(default="manual", pattern="^(manual|alert|schedule)$")
    trigger_config: Optional[dict] = None
    steps: List[RunbookStepCreate] = []

class RunbookResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: Optional[str] = None
    trigger_type: str
    trigger_config: Optional[dict] = None
    created_at: datetime
    model_config = {"from_attributes": True}

class RunbookStepLogResponse(BaseModel):
    id: int
    execution_id: int
    step_id: int
    status: str
    output: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    model_config = {"from_attributes": True}

class RunbookExecutionResponse(BaseModel):
    id: int
    runbook_id: int
    triggered_by: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    context: Optional[dict] = None
    model_config = {"from_attributes": True}
