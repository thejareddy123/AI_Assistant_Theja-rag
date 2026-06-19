# ==============================================================
# app/services/session_service.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Manages chat sessions (conversation threads).
#   A session is like one WhatsApp chat thread.
#   Users can have multiple sessions (one per topic/resume).
#
#   RESPONSIBILITIES:
#   - Create new sessions
#   - List all sessions for a user
#   - Get session with its messages
#   - Update session title
#   - Delete session
# ==============================================================

from sqlalchemy.orm import Session as DBSession
from typing import List, Optional
from loguru import logger

from app.models.session import ChatSession
from app.models.message import Message
from app.utils.text_utils import generate_session_title


def create_session(
    db: DBSession,
    user_id: int,
    title: str = "New Conversation",
    resume_id: Optional[int] = None
) -> ChatSession:
    """
    Creates a new chat session for a user.

    Args:
        db: Database session
        user_id: The user creating the session
        title: Optional title (auto-generated later from first message)
        resume_id: Optional resume to link to this session

    Returns:
        New ChatSession object
    """
    session = ChatSession(
        user_id=user_id,
        title=title,
        resume_id=resume_id,
        is_active=True,
        message_count=0
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    logger.info(f"Created session {session.id} for user {user_id}")
    return session


def get_user_sessions(
    db: DBSession,
    user_id: int,
    limit: int = 20
) -> List[ChatSession]:
    """
    Returns all sessions for a user, newest first.

    Args:
        db: Database session
        user_id: User to fetch sessions for
        limit: Maximum sessions to return

    Returns:
        List of ChatSession objects
    """
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == user_id)
        .order_by(ChatSession.updated_at.desc())
        .limit(limit)
        .all()
    )


def get_session_with_messages(
    db: DBSession,
    session_id: int,
    user_id: int
) -> Optional[ChatSession]:
    """
    Returns a session along with all its messages.
    Verifies the session belongs to the user (security check).

    Args:
        db: Database session
        session_id: Session to fetch
        user_id: Must match session.user_id

    Returns:
        ChatSession with messages loaded, or None if not found
    """
    session = (
        db.query(ChatSession)
        .filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id   # Security: only owner can access
        )
        .first()
    )

    if not session:
        logger.warning(f"Session {session_id} not found for user {user_id}")
        return None

    return session


def update_session_title(
    db: DBSession,
    session_id: int,
    user_id: int,
    new_title: str
) -> Optional[ChatSession]:
    """Updates the title of a session."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == user_id
    ).first()

    if not session:
        return None

    session.title = new_title[:255]   # Enforce column max length
    db.commit()
    db.refresh(session)
    return session


def auto_title_session(
    db: DBSession,
    session_id: int,
    first_message: str
) -> None:
    """
    Auto-generates a session title from the first user message.
    Called after the very first message in a new session.

    EXAMPLE:
        first_message = "What skills do I need to become a data scientist?"
        title         = "What skills do I need to become a da..."
    """
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if session and session.title in ("New Conversation", ""):
        session.title = generate_session_title(first_message, max_length=60)
        db.commit()
        logger.info(f"Auto-titled session {session_id}: '{session.title}'")


def increment_message_count(db: DBSession, session_id: int) -> None:
    """Increments the message counter on a session by 1."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if session:
        session.message_count = (session.message_count or 0) + 1
        db.commit()


def delete_session(db: DBSession, session_id: int, user_id: int) -> bool:
    """
    Deletes a session and all its messages (cascade).

    Returns:
        True if deleted, False if not found
    """
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == user_id
    ).first()

    if not session:
        return False

    db.delete(session)   # Messages deleted automatically via cascade
    db.commit()
    logger.info(f"Deleted session {session_id} for user {user_id}")
    return True


def get_session_messages(
    db: DBSession,
    session_id: int,
    user_id: int,
    limit: int = 50
) -> List[Message]:
    """
    Returns messages for a session, oldest first (chronological order).

    Args:
        db: Database session
        session_id: Session to fetch messages for
        user_id: Owner of the session (security check)
        limit: Maximum messages to return

    Returns:
        List of Message objects in chronological order
    """
    # First verify the session belongs to the user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == user_id
    ).first()

    if not session:
        return []

    return (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .limit(limit)
        .all()
    )
