from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from app.models.goal import GoalStatus, GoalType


class GoalCreate(BaseModel):
    user_id: int
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    goal_type: GoalType = GoalType.OTHER
    target_date: Optional[date] = None
    priority: int = Field(default=3, ge=1, le=5)
    notes: Optional[str] = None


class GoalUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    goal_type: Optional[GoalType] = None
    status: Optional[GoalStatus] = None
    target_date: Optional[date] = None
    progress_percent: Optional[int] = Field(None, ge=0, le=100)
    priority: Optional[int] = Field(None, ge=1, le=5)
    notes: Optional[str] = None
    roadmap: Optional[str] = None


class GoalResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: Optional[str]
    goal_type: GoalType
    status: GoalStatus
    target_date: Optional[date]
    progress_percent: int
    priority: int
    notes: Optional[str]
    roadmap: Optional[str]
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
