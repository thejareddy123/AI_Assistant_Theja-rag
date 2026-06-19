from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.models.message import MessageRole


class ChatRequest(BaseModel):
    """What the client sends when asking a question"""
    user_id: int
    session_id: int
    message: str = Field(..., min_length=1, max_length=5000)


class MessageResponse(BaseModel):
    id: int
    session_id: int
    role: MessageRole
    content: str
    context_used: Optional[str]
    token_count: Optional[int]
    model_used: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    """What we send back after processing a chat message"""
    user_message: MessageResponse
    ai_response: MessageResponse
    session_id: int
