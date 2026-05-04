"""
schemas/script.py — Script and execution log schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "ScriptCreate",
    "ScriptUpdate",
    "ScriptResponse",
    "ScriptExecuteRequest",
    "ExecutionLogResponse",
]


class ScriptCreate(BaseModel):
    """Create a new script."""
    name: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    language: str = Field(default="bash", pattern="^(bash|python)$")
    is_template: bool = False


class ScriptUpdate(BaseModel):
    """Update a script."""
    name: Optional[str] = None
    content: Optional[str] = None
    language: Optional[str] = None
    is_template: Optional[bool] = None


class ScriptResponse(BaseModel):
    """Script response."""
    id: int
    user_id: int
    name: str
    content: str
    language: str
    is_template: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ScriptExecuteRequest(BaseModel):
    """Execute a script on a server."""
    server_id: int


class ExecutionLogResponse(BaseModel):
    """Execution log response."""
    id: int
    script_id: int
    server_id: int
    user_id: int
    started_at: datetime
    completed_at: Optional[datetime] = None
    exit_code: Optional[int] = None
    output: Optional[str] = None
    error: Optional[str] = None

    model_config = {"from_attributes": True}
