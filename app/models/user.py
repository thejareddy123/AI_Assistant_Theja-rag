# ==============================================================
# app/models/user.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Defines the `users` database table using SQLAlchemy ORM.
#   Instead of writing SQL like:
#     CREATE TABLE users (id INT PRIMARY KEY, name VARCHAR(100)...)
#   We write Python classes, and SQLAlchemy creates the SQL for us.
#
# RELATIONSHIPS:
#   User → has many Sessions
#   User → has many Resumes
#   User → has many Skills
#   User → has many Goals
# ==============================================================

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func  # For server-side timestamps

from app.config.database import Base


class User(Base):
    """
    Represents a user of the AI Career Assistant.
    
    TABLE: users
    """
    
    # The actual MySQL table name
    __tablename__ = "users"
    
    # ----------------------------------------------------------
    # COLUMNS
    # Column(Type, primary_key, nullable, unique, default, index)
    # ----------------------------------------------------------
    
    id = Column(
        Integer,
        primary_key=True,    # Auto-incrementing ID (1, 2, 3...)
        index=True           # Makes lookups by ID faster
    )
    
    name = Column(
        String(100),
        nullable=False       # Name is required
    )
    
    email = Column(
        String(255),
        unique=True,         # No two users can have same email
        nullable=False,
        index=True           # Fast lookup by email
    )
    
    # Hashed password (never store plain text passwords!)
    # For this project, we keep auth simple but the column is ready
    hashed_password = Column(
        String(255),
        nullable=True        # Optional for MVP (no auth required)
    )
    
    # User's current job title or desired role
    current_role = Column(
        String(200),
        nullable=True
    )
    
    # Years of experience
    years_experience = Column(
        Integer,
        nullable=True,
        default=0
    )
    
    # Career summary / about me
    bio = Column(
        Text,
        nullable=True
    )
    
    is_active = Column(
        Boolean,
        default=True         # User is active by default
    )
    
    # Timestamps - func.now() uses the database server's time
    created_at = Column(
        DateTime,
        server_default=func.now()   # Set when row is created
    )
    
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()         # Updated automatically when row changes
    )
    
    # ----------------------------------------------------------
    # RELATIONSHIPS
    # These tell SQLAlchemy how tables connect.
    # "back_populates" creates the reverse link.
    # lazy="dynamic" means related data loads only when accessed.
    # ----------------------------------------------------------
    
    # One User → Many Sessions
    sessions = relationship(
        "ChatSession",
        back_populates="user",
        cascade="all, delete-orphan"  # Delete sessions if user deleted
    )
    
    # One User → Many Resumes
    resumes = relationship(
        "Resume",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    # One User → Many Skills
    skills = relationship(
        "Skill",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    # One User → Many Goals
    goals = relationship(
        "Goal",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        """String representation for debugging"""
        return f"<User id={self.id} name={self.name} email={self.email}>"
