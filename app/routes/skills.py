# app/routes/skills.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.config.database import get_db
from app.schemas.skill import SkillCreate, SkillUpdate, SkillResponse
from app.services.skill_service import (
    create_skill, get_user_skills, update_skill, delete_skill
)

router = APIRouter(prefix="/api/skills", tags=["skills"])


@router.post("", response_model=SkillResponse)
def add_skill(data: SkillCreate, db: Session = Depends(get_db)):
    """Adds a new skill to the user's profile."""
    try:
        skill = create_skill(db, data)
        return SkillResponse.model_validate(skill)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=List[SkillResponse])
def list_skills(
    user_id: int = Query(...),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Lists all skills for a user, optionally filtered by category."""
    skills = get_user_skills(db, user_id, category)
    return [SkillResponse.model_validate(s) for s in skills]


@router.put("/{skill_id}", response_model=SkillResponse)
def edit_skill(
    skill_id: int,
    data: SkillUpdate,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Updates a skill's details."""
    skill = update_skill(db, skill_id, user_id, data)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return SkillResponse.model_validate(skill)


@router.delete("/{skill_id}")
def remove_skill(
    skill_id: int,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Deletes a skill."""
    success = delete_skill(db, skill_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Skill not found")
    return {"success": True, "message": "Skill deleted"}
