# app/routes/resume.py
# API endpoints for resume upload and management

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from loguru import logger

from app.config.database import get_db
from app.schemas.resume import ResumeResponse, ResumeUploadResponse
from app.services.resume_service import (
    upload_and_process_resume,
    get_user_resumes,
    get_active_resume,
    delete_resume
)

router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    user_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload and process a resume file.

    WHAT HAPPENS:
        1. File received by FastAPI (multipart/form-data)
        2. Bytes read into memory
        3. resume_service processes it end-to-end
        4. Returns resume metadata

    FORM DATA (not JSON):
        user_id: int
        file: PDF/TXT/DOCX file
    """
    logger.info(f"Resume upload request: user={user_id}, file={file.filename}")

    try:
        # Read the file bytes
        file_content = await file.read()

        # Process through the full pipeline
        resume = upload_and_process_resume(
            db=db,
            user_id=user_id,
            file_content=file_content,
            original_filename=file.filename or "resume.pdf"
        )

        return ResumeUploadResponse(
            success=True,
            message=f"Resume '{resume.original_filename}' uploaded and processed successfully! "
                    f"Created {resume.chunk_count} searchable chunks.",
            resume=ResumeResponse.model_validate(resume)
        )

    except ValueError as e:
        # Validation errors (wrong file type, too large)
        logger.warning(f"Resume upload validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error(f"Resume upload failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process resume: {str(e)}"
        )


@router.get("/list", response_model=List[ResumeResponse])
def list_resumes(
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Returns all resumes for a user."""
    resumes = get_user_resumes(db, user_id)
    return [ResumeResponse.model_validate(r) for r in resumes]


@router.get("/active", response_model=ResumeResponse)
def get_active_resume_route(
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Returns the user's active (primary) resume."""
    resume = get_active_resume(db, user_id)
    if not resume:
        raise HTTPException(status_code=404, detail="No active resume found. Please upload one.")
    return ResumeResponse.model_validate(resume)


@router.delete("/{resume_id}")
def delete_resume_route(
    resume_id: int,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    """Deletes a resume (file, DB record, and ChromaDB embeddings)."""
    success = delete_resume(db, user_id, resume_id)
    if not success:
        raise HTTPException(status_code=404, detail="Resume not found")
    return {"success": True, "message": "Resume deleted successfully"}
