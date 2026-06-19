# app/routes/goals.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List

from app.config.database import get_db
from app.schemas.goal import GoalCreate, GoalUpdate, GoalResponse
from app.services.goal_service import (
    create_goal, get_user_goals, update_goal, delete_goal
)

router = APIRouter(prefix="/api/goals", tags=["goals"])


@router.post("", response_model=GoalResponse)
def add_goal(data: GoalCreate, db: Session = Depends(get_db)):
    """Creates a new career goal."""
    goal = create_goal(db, data)
    return GoalResponse.model_validate(goal)


@router.get("", response_model=List[GoalResponse])
def list_goals(
    user_id: int = Query(...),
    active_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    """Lists all goals for a user."""
    goals = get_user_goals(db, user_id, active_only=active_only)
    return [GoalResponse.model_validate(g) for g in goals]


@router.put("/{goal_id}", response_model=GoalResponse)
def edit_goal(
    goal_id: int,
    data: GoalUpdate,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Updates a goal."""
    goal = update_goal(db, goal_id, user_id, data)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    return GoalResponse.model_validate(goal)


@router.delete("/{goal_id}")
def remove_goal(
    goal_id: int,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Deletes a goal."""
    success = delete_goal(db, goal_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Goal not found")
    return {"success": True, "message": "Goal deleted"}
