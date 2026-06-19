# app/routes/session.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from loguru import logger

from app.config.database import get_db
from app.schemas.session import SessionCreate, SessionResponse, SessionUpdate
from app.schemas.message import MessageResponse
from app.services.session_service import (
    create_session,
    get_user_sessions,
    get_session_with_messages,
    update_session_title,
    delete_session,
    get_session_messages
)

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse)
def create_new_session(data: SessionCreate, db: Session = Depends(get_db)):
    """Creates a new chat session for a user."""
    session = create_session(
        db=db,
        user_id=data.user_id,
        title=data.title,
        resume_id=data.resume_id
    )
    return SessionResponse.model_validate(session)


@router.get("", response_model=List[SessionResponse])
def list_sessions(user_id: int = Query(...), db: Session = Depends(get_db)):
    """Returns all sessions for a user, newest first."""
    sessions = get_user_sessions(db, user_id)
    return [SessionResponse.model_validate(s) for s in sessions]


@router.get("/{session_id}/messages", response_model=List[MessageResponse])
def get_messages(
    session_id: int,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Returns all messages in a session (chronological order)."""
    messages = get_session_messages(db, session_id, user_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return [MessageResponse.model_validate(m) for m in messages]


@router.put("/{session_id}", response_model=SessionResponse)
def update_session(
    session_id: int,
    data: SessionUpdate,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Updates a session title."""
    if not data.title:
        raise HTTPException(status_code=400, detail="Title is required")
    session = update_session_title(db, session_id, user_id, data.title)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionResponse.model_validate(session)


@router.delete("/{session_id}")
def remove_session(
    session_id: int,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Deletes a session and all its messages."""
    success = delete_session(db, session_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"success": True, "message": "Session deleted"}
