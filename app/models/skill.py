# ==============================================================
# app/models/skill.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Tracks user skills - both extracted from resume and
#   manually added by the user.
#   Skills are used to:
#     - Personalize AI responses
#     - Generate learning roadmaps
#     - Suggest career paths
# ==============================================================

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.config.database import Base


class SkillLevel(str, enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class SkillCategory(str, enum.Enum):
    TECHNICAL = "technical"       # Python, SQL, AWS
    SOFT = "soft"                 # Communication, Leadership
    TOOL = "tool"                 # VS Code, Jira, Figma
    DOMAIN = "domain"             # Finance, Healthcare, E-commerce
    LANGUAGE = "language"         # English, Hindi, Spanish


class Skill(Base):
    """
    Represents one skill in a user's skill set.
    
    TABLE: skills
    
    EXAMPLE ROWS:
        name="Python", level="advanced", category="technical", source="resume"
        name="Communication", level="intermediate", category="soft", source="manual"
        name="AWS", level="beginner", category="technical", source="goal"
    """
    
    __tablename__ = "skills"
    
    id = Column(Integer, primary_key=True, index=True)
    
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Skill name (e.g., "Python", "Machine Learning", "Git")
    name = Column(
        String(100),
        nullable=False
    )
    
    # How good is the user at this skill?
    level = Column(
        Enum(SkillLevel),
        default=SkillLevel.INTERMEDIATE
    )
    
    # What type of skill?
    category = Column(
        Enum(SkillCategory),
        default=SkillCategory.TECHNICAL
    )
    
    # Where did this skill come from?
    # "resume" = extracted from uploaded resume
    # "manual" = user added it manually
    # "ai" = AI suggested based on conversation
    source = Column(
        String(50),
        default="manual"
    )
    
    # Years of experience with this skill
    years_experience = Column(
        Integer,
        nullable=True,
        default=0
    )
    
    # Optional notes about this skill
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # ----------------------------------------------------------
    # RELATIONSHIPS
    # ----------------------------------------------------------
    user = relationship("User", back_populates="skills")
    
    def __repr__(self) -> str:
        return f"<Skill id={self.id} name={self.name} level={self.level} user_id={self.user_id}>"
