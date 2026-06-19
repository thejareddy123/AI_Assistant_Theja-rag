from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.models.skill import SkillLevel, SkillCategory


class SkillCreate(BaseModel):
    user_id: int
    name: str = Field(..., min_length=1, max_length=100)
    level: SkillLevel = SkillLevel.INTERMEDIATE
    category: SkillCategory = SkillCategory.TECHNICAL
    years_experience: Optional[int] = Field(None, ge=0, le=50)
    notes: Optional[str] = None


class SkillUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    level: Optional[SkillLevel] = None
    category: Optional[SkillCategory] = None
    years_experience: Optional[int] = Field(None, ge=0, le=50)
    notes: Optional[str] = None


class SkillResponse(BaseModel):
    id: int
    user_id: int
    name: str
    level: SkillLevel
    category: SkillCategory
    source: str
    years_experience: Optional[int]
    notes: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True
