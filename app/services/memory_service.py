# app/services/memory_service.py
# Manages user profile creation and updates (the "user memory" layer)

from sqlalchemy.orm import Session
from typing import Optional
from loguru import logger

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


def get_or_create_user(
    db: Session,
    name: str,
    email: str
) -> User:
    """
    Gets an existing user by email, or creates a new one.

    WHY?
        For our MVP we keep auth simple — users are identified by email.
        If the email exists, we return that user.
        If not, we create a new account.

    Args:
        db: Database session
        name: User's display name
        email: User's email (unique identifier)

    Returns:
        User database object
    """
    # Check if user already exists
    user = db.query(User).filter(User.email == email).first()

    if user:
        logger.info(f"Returning existing user: {email}")
        return user

    # Create new user
    user = User(name=name, email=email)
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info(f"Created new user: {email} (id={user.id})")
    return user


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Fetches a user by their ID."""
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Fetches a user by their email."""
    return db.query(User).filter(User.email == email).first()


def update_user_profile(
    db: Session,
    user_id: int,
    update_data: UserUpdate
) -> Optional[User]:
    """
    Updates a user's profile fields.

    Only updates fields that are provided (partial update).

    Args:
        db: Database session
        user_id: User to update
        update_data: Fields to update (Pydantic model)

    Returns:
        Updated User object, or None if not found
    """
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        logger.warning(f"User {user_id} not found for update")
        return None

    # model_dump(exclude_unset=True) returns only fields the user
    # actually provided — skips fields that were left as None defaults
    updates = update_data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    logger.info(f"Updated profile for user {user_id}")
    return user


def get_all_users(db: Session, limit: int = 100) -> list:
    """Returns all users (for admin/debug purposes)."""
    return db.query(User).filter(User.is_active == True).limit(limit).all()
