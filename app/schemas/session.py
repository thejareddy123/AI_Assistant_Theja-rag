from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class SessionCreate(BaseModel):
    user_id: int
    title: str = Field(default="New Conversation", max_length=255)
    description: Optional[str] = None
    resume_id: Optional[int] = None


class SessionUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None


class SessionResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: Optional[str]
    resume_id: Optional[int]
    is_active: bool
    message_count: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
