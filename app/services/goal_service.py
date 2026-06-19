# app/services/goal_service.py
# Business logic for career goals

from sqlalchemy.orm import Session
from typing import List, Optional
from loguru import logger

from app.models.goal import Goal
from app.schemas.goal import GoalCreate, GoalUpdate


def create_goal(db: Session, goal_data: GoalCreate) -> Goal:
    """Creates a new career goal for a user."""
    goal = Goal(
        user_id=goal_data.user_id,
        title=goal_data.title,
        description=goal_data.description,
        goal_type=goal_data.goal_type,
        target_date=goal_data.target_date,
        priority=goal_data.priority,
        notes=goal_data.notes,
        is_active=True
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    logger.info(f"Created goal '{goal.title}' for user {goal.user_id}")
    return goal


def get_user_goals(db: Session, user_id: int, active_only: bool = True) -> List[Goal]:
    """Returns goals for a user."""
    query = db.query(Goal).filter(Goal.user_id == user_id)
    if active_only:
        query = query.filter(Goal.is_active == True)
    return query.order_by(Goal.priority, Goal.created_at.desc()).all()


def update_goal(
    db: Session,
    goal_id: int,
    user_id: int,
    goal_data: GoalUpdate
) -> Optional[Goal]:
    """Updates a goal. Only the owner can update."""
    goal = db.query(Goal).filter(
        Goal.id == goal_id,
        Goal.user_id == user_id
    ).first()

    if not goal:
        return None

    for field, value in goal_data.model_dump(exclude_unset=True).items():
        setattr(goal, field, value)

    db.commit()
    db.refresh(goal)
    return goal


def delete_goal(db: Session, goal_id: int, user_id: int) -> bool:
    """Deletes a goal."""
    goal = db.query(Goal).filter(
        Goal.id == goal_id,
        Goal.user_id == user_id
    ).first()

    if not goal:
        return False

    db.delete(goal)
    db.commit()
    logger.info(f"Deleted goal {goal_id} for user {user_id}")
    return True


def save_roadmap_to_goal(
    db: Session,
    goal_id: int,
    user_id: int,
    roadmap: str
) -> Optional[Goal]:
    """Saves a generated roadmap to a goal."""
    goal = db.query(Goal).filter(
        Goal.id == goal_id,
        Goal.user_id == user_id
    ).first()

    if not goal:
        return None

    goal.roadmap = roadmap
    db.commit()
    db.refresh(goal)
    return goal
