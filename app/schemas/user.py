# ==============================================================
# app/schemas/user.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   SQLAlchemy models define DATABASE structure.
#   Pydantic schemas define API request/response structure.
#   They are SEPARATE because:
#     - DB model has ALL columns (including sensitive ones like hashed_password)
#     - Response schema shows ONLY what we want to return to client
#     - Request schema validates what the client sends us
#
# PATTERN: Create → Base → Response
#   UserCreate:   What the client sends when creating a user
#   UserBase:     Shared fields
#   UserResponse: What we send back to the client
# ==============================================================

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    """Shared fields used in multiple schemas"""
    name: str = Field(..., min_length=1, max_length=100, description="User's full name")
    email: str = Field(..., description="User's email address")
    current_role: Optional[str] = Field(None, max_length=200)
    years_experience: Optional[int] = Field(None, ge=0, le=50)
    bio: Optional[str] = None


class UserCreate(UserBase):
    """
    Schema for creating a new user.
    Client sends: name, email, password
    """
    password: Optional[str] = Field(None, min_length=6)


class UserUpdate(BaseModel):
    """
    Schema for updating user profile.
    All fields are optional (partial update).
    """
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    current_role: Optional[str] = Field(None, max_length=200)
    years_experience: Optional[int] = Field(None, ge=0, le=50)
    bio: Optional[str] = None


class UserResponse(UserBase):
    """
    Schema for returning user data to client.
    NEVER includes hashed_password!
    """
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        # from_attributes=True lets Pydantic read from SQLAlchemy objects
        # Without this, Pydantic can't read db_user.name, db_user.email etc.
        from_attributes = True
