# ==============================================================
# app/models/goal.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Tracks user career goals.
#   Goals help the AI give personalized advice:
#     "Since your goal is to become a Data Scientist,
#      I recommend learning these skills..."
# ==============================================================

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Text, Date, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.config.database import Base


class GoalStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ON_HOLD = "on_hold"


class GoalType(str, enum.Enum):
    CAREER_CHANGE = "career_change"     # Switch to a new field
    PROMOTION = "promotion"             # Get promoted at current job
    SKILL_LEARNING = "skill_learning"   # Learn a specific skill
    JOB_SEARCH = "job_search"          # Find a new job
    FREELANCE = "freelance"             # Start freelancing
    STARTUP = "startup"                 # Start a company
    EDUCATION = "education"             # Get a degree/certification
    SALARY_INCREASE = "salary_increase" # Negotiate higher salary
    OTHER = "other"


class Goal(Base):
    """
    Represents one career goal for a user.
    
    TABLE: goals
    
    EXAMPLE ROWS:
        title="Become a Data Scientist", type="career_change", status="in_progress"
        title="Learn Docker", type="skill_learning", status="not_started"
        title="Get AWS Certified", type="education", target_date="2025-06-01"
    """
    
    __tablename__ = "goals"
    
    id = Column(Integer, primary_key=True, index=True)
    
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Short title for the goal
    title = Column(
        String(255),
        nullable=False
    )
    
    # Detailed description of what success looks like
    description = Column(
        Text,
        nullable=True
    )
    
    # Type of goal
    goal_type = Column(
        Enum(GoalType),
        default=GoalType.OTHER
    )
    
    # Current status
    status = Column(
        Enum(GoalStatus),
        default=GoalStatus.NOT_STARTED
    )
    
    # Target completion date (optional)
    target_date = Column(
        Date,
        nullable=True
    )
    
    # Progress percentage (0-100)
    progress_percent = Column(
        Integer,
        default=0
    )
    
    # Priority: 1=highest, 5=lowest
    priority = Column(
        Integer,
        default=3
    )
    
    # Notes and action items for this goal
    notes = Column(Text, nullable=True)
    
    # AI-generated roadmap for achieving this goal
    roadmap = Column(Text, nullable=True)
    
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # ----------------------------------------------------------
    # RELATIONSHIPS
    # ----------------------------------------------------------
    user = relationship("User", back_populates="goals")
    
    def __repr__(self) -> str:
        return f"<Goal id={self.id} title={self.title} status={self.status} user_id={self.user_id}>"
