from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ResumeResponse(BaseModel):
    id: int
    user_id: int
    original_filename: str
    file_type: str
    file_size: Optional[int]
    chunk_count: Optional[int]
    is_processed: bool
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class ResumeUploadResponse(BaseModel):
    """Response after uploading a resume"""
    success: bool
    message: str
    resume: Optional[ResumeResponse]
