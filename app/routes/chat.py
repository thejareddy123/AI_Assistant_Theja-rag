# app/routes/chat.py
# Chat API endpoints — the main AI interaction layer

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from loguru import logger

from app.config.database import get_db
from app.schemas.message import ChatRequest, ChatResponse, MessageResponse
from app.services.chat_service import (
    process_chat_message,
    generate_roadmap,
    generate_interview_questions,
    suggest_career_paths
)
from pydantic import BaseModel

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/message", response_model=ChatResponse)
def send_message(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Main chat endpoint. Processes a user message through the full RAG pipeline.

    REQUEST BODY (JSON):
        {
            "user_id": 1,
            "session_id": 5,
            "message": "What are my strongest technical skills?"
        }

    RESPONSE:
        {
            "user_message": {...},
            "ai_response": {...},
            "session_id": 5
        }

    WHAT HAPPENS INSIDE:
        1. Save user message to DB
        2. Retrieve relevant resume chunks from ChromaDB
        3. Load conversation history from DB
        4. Build augmented prompt with LangChain
        5. Call OpenAI via provider layer
        6. Save AI response to DB
        7. Return both messages
    """
    logger.info(
        f"Chat message: user={request.user_id} "
        f"session={request.session_id} "
        f"msg='{request.message[:50]}...'"
    )

    try:
        user_msg, ai_msg = process_chat_message(
            db=db,
            user_id=request.user_id,
            session_id=request.session_id,
            user_message_text=request.message
        )

        return ChatResponse(
            user_message=MessageResponse.model_validate(user_msg),
            ai_response=MessageResponse.model_validate(ai_msg),
            session_id=request.session_id
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


# ── Specialized AI Feature Endpoints ─────────────────────────

class RoadmapRequest(BaseModel):
    user_id: int
    goal_title: str
    goal_id: int | None = None


@router.post("/roadmap")
def get_roadmap(request: RoadmapRequest, db: Session = Depends(get_db)):
    """
    Generates a learning roadmap for a career goal using RAG.
    Optionally saves the roadmap back to the goal record.
    """
    try:
        roadmap = generate_roadmap(db, request.user_id, request.goal_title)

        # If goal_id provided, save roadmap to goal
        if request.goal_id:
            from app.services.goal_service import save_roadmap_to_goal
            save_roadmap_to_goal(db, request.goal_id, request.user_id, roadmap)

        return {"success": True, "roadmap": roadmap}

    except Exception as e:
        logger.error(f"Roadmap generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class InterviewRequest(BaseModel):
    user_id: int
    job_role: str


@router.post("/interview-prep")
def get_interview_questions(request: InterviewRequest, db: Session = Depends(get_db)):
    """
    Generates interview questions and model answers based on the user's
    resume and the target job role.
    """
    try:
        questions = generate_interview_questions(db, request.user_id, request.job_role)
        return {"success": True, "interview_prep": questions}
    except Exception as e:
        logger.error(f"Interview prep error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class CareerPathRequest(BaseModel):
    user_id: int


@router.post("/career-paths")
def get_career_paths(request: CareerPathRequest, db: Session = Depends(get_db)):
    """
    Suggests career paths based on user's resume, skills, and goals.
    """
    try:
        paths = suggest_career_paths(db, request.user_id)
        return {"success": True, "career_paths": paths}
    except Exception as e:
        logger.error(f"Career path error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
