# app/services/skill_service.py
# Business logic for skill tracking

from sqlalchemy.orm import Session
from typing import List, Optional
from loguru import logger

from app.models.skill import Skill, SkillLevel, SkillCategory
from app.schemas.skill import SkillCreate, SkillUpdate


def create_skill(db: Session, skill_data: SkillCreate) -> Skill:
    """Creates a new skill for a user."""
    # Check for duplicate
    existing = db.query(Skill).filter(
        Skill.user_id == skill_data.user_id,
        Skill.name == skill_data.name
    ).first()

    if existing:
        raise ValueError(f"Skill '{skill_data.name}' already exists for this user")

    skill = Skill(
        user_id=skill_data.user_id,
        name=skill_data.name,
        level=skill_data.level,
        category=skill_data.category,
        years_experience=skill_data.years_experience,
        notes=skill_data.notes,
        source="manual"
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    logger.info(f"Created skill '{skill.name}' for user {skill.user_id}")
    return skill


def get_user_skills(
    db: Session,
    user_id: int,
    category: Optional[str] = None
) -> List[Skill]:
    """Returns all skills for a user, optionally filtered by category."""
    query = db.query(Skill).filter(Skill.user_id == user_id)
    if category:
        query = query.filter(Skill.category == category)
    return query.order_by(Skill.category, Skill.name).all()


def update_skill(
    db: Session,
    skill_id: int,
    user_id: int,
    skill_data: SkillUpdate
) -> Optional[Skill]:
    """Updates a skill. Only the owner can update."""
    skill = db.query(Skill).filter(
        Skill.id == skill_id,
        Skill.user_id == user_id
    ).first()

    if not skill:
        return None

    for field, value in skill_data.model_dump(exclude_unset=True).items():
        setattr(skill, field, value)

    db.commit()
    db.refresh(skill)
    return skill


def delete_skill(db: Session, skill_id: int, user_id: int) -> bool:
    """Deletes a skill. Returns True if deleted, False if not found."""
    skill = db.query(Skill).filter(
        Skill.id == skill_id,
        Skill.user_id == user_id
    ).first()

    if not skill:
        return False

    db.delete(skill)
    db.commit()
    logger.info(f"Deleted skill {skill_id} for user {user_id}")
    return True
