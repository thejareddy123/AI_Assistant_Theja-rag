# ==============================================================
# app/services/resume_service.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Contains all business logic for resume handling.
#   Routes call this service; service does the actual work.
#
#   COMPLETE RESUME UPLOAD FLOW:
#   1. Route receives uploaded file (route layer)
#   2. Save file to disk (file_utils.py)
#   3. Save resume metadata to MySQL (this file)
#   4. Extract text from file (document_processor.py)
#   5. Split into chunks (document_processor.py)
#   6. Embed and store in ChromaDB (vector_store.py)
#   7. Auto-extract skills (user_memory.py)
#   8. Update resume record as "processed" (this file)
#   9. Return success response
# ==============================================================

from sqlalchemy.orm import Session
from typing import Optional
from loguru import logger

from app.models.resume import Resume
from app.models.skill import Skill, SkillLevel, SkillCategory
from app.utils.file_utils import save_uploaded_file, delete_file
from app.rag.document_processor import process_document, extract_text_preview
from app.rag.vector_store import add_documents_to_vector_store, delete_resume_from_vector_store
from app.memory.user_memory import extract_skills_from_text
from app.config.settings import settings


def upload_and_process_resume(
    db: Session,
    user_id: int,
    file_content: bytes,
    original_filename: str
) -> Resume:
    """
    Complete resume upload and processing pipeline.
    
    This is the main function called by the resume route.
    It orchestrates all the steps from file save to embedding.
    
    Args:
        db: Database session
        user_id: User uploading the resume
        file_content: Raw bytes of the uploaded file
        original_filename: Original file name
        
    Returns:
        Resume database object
        
    Raises:
        ValueError: If file type/size invalid
        Exception: If processing fails
    """
    logger.info(f"Starting resume upload for user {user_id}: {original_filename}")
    
    # ----------------------------------------------------------
    # STEP 1: Save file to disk
    # ----------------------------------------------------------
    file_info = save_uploaded_file(file_content, original_filename, user_id)
    
    # ----------------------------------------------------------
    # STEP 2: Deactivate previous active resume
    # Each user should have ONE active resume at a time
    # ----------------------------------------------------------
    db.query(Resume).filter(
        Resume.user_id == user_id,
        Resume.is_active == True
    ).update({"is_active": False})
    
    # ----------------------------------------------------------
    # STEP 3: Create resume record in database
    # ----------------------------------------------------------
    resume = Resume(
        user_id=user_id,
        original_filename=original_filename,
        stored_filename=file_info["stored_filename"],
        file_path=file_info["file_path"],
        file_type=file_info["file_type"],
        file_size=file_info["file_size"],
        chroma_collection=settings.chroma_collection_name,
        is_processed=False,  # Will update after processing
        is_active=True
    )
    db.add(resume)
    db.flush()  # Get the resume.id without committing yet
    
    logger.info(f"Resume record created with ID: {resume.id}")
    
    # ----------------------------------------------------------
    # STEP 4: Extract text preview for database storage
    # ----------------------------------------------------------
    extracted_text = extract_text_preview(file_info["file_path"], max_chars=5000)
    resume.extracted_text = extracted_text
    
    # ----------------------------------------------------------
    # STEP 5: Process document for RAG (Load → Chunk → Embed)
    # ----------------------------------------------------------
    chunks = process_document(
        file_path=file_info["file_path"],
        user_id=user_id,
        resume_id=resume.id
    )
    
    # ----------------------------------------------------------
    # STEP 6: Store embeddings in ChromaDB
    # ----------------------------------------------------------
    chunk_count = add_documents_to_vector_store(
        chunks=chunks,
        user_id=user_id,
        resume_id=resume.id
    )
    
    # ----------------------------------------------------------
    # STEP 7: Update resume record as successfully processed
    # ----------------------------------------------------------
    resume.chunk_count = chunk_count
    resume.is_processed = True
    
    # ----------------------------------------------------------
    # STEP 8: Auto-extract and save skills from resume
    # ----------------------------------------------------------
    if extracted_text:
        _auto_extract_and_save_skills(db, user_id, extracted_text)
    
    # Commit everything to database
    db.commit()
    db.refresh(resume)
    
    logger.info(
        f"✅ Resume processed successfully: {chunk_count} chunks, "
        f"ID={resume.id}, user={user_id}"
    )
    
    return resume


def _auto_extract_and_save_skills(db: Session, user_id: int, text: str) -> None:
    """
    Automatically extracts skills from resume text and saves them.
    
    WHY?
        After uploading a resume, users shouldn't have to manually
        type all their skills. The AI can extract them automatically!
    
    Private function (starts with _) - only called within this file.
    """
    logger.info(f"Auto-extracting skills for user {user_id}")
    
    try:
        # Use AI to extract skill names from resume text
        skill_names = extract_skills_from_text(text)
        
        if not skill_names:
            logger.warning("No skills extracted from resume")
            return
        
        # Get existing skill names to avoid duplicates
        existing_skill_names = {
            s.name.lower()
            for s in db.query(Skill).filter(Skill.user_id == user_id).all()
        }
        
        # Add new skills that don't already exist
        skills_added = 0
        for skill_name in skill_names:
            if skill_name.lower() not in existing_skill_names:
                skill = Skill(
                    user_id=user_id,
                    name=skill_name,
                    level=SkillLevel.INTERMEDIATE,  # Default level
                    category=SkillCategory.TECHNICAL,  # Default category
                    source="resume"  # Marked as extracted from resume
                )
                db.add(skill)
                skills_added += 1
        
        logger.info(f"Auto-extracted and saved {skills_added} new skills")
        
    except Exception as e:
        # Don't fail the entire upload if skill extraction fails
        logger.error(f"Error auto-extracting skills: {e}")


def get_user_resumes(db: Session, user_id: int) -> list:
    """Returns all resumes for a user, newest first."""
    return db.query(Resume).filter(
        Resume.user_id == user_id
    ).order_by(Resume.created_at.desc()).all()


def get_active_resume(db: Session, user_id: int) -> Optional[Resume]:
    """Returns the user's currently active (primary) resume."""
    return db.query(Resume).filter(
        Resume.user_id == user_id,
        Resume.is_active == True,
        Resume.is_processed == True
    ).first()


def delete_resume(db: Session, user_id: int, resume_id: int) -> bool:
    """
    Deletes a resume: database record, file on disk, ChromaDB embeddings.
    """
    resume = db.query(Resume).filter(
        Resume.id == resume_id,
        Resume.user_id == user_id
    ).first()
    
    if not resume:
        return False
    
    # Delete from ChromaDB
    delete_resume_from_vector_store(user_id, resume_id)
    
    # Delete file from disk
    delete_file(resume.file_path)
    
    # Delete from database
    db.delete(resume)
    db.commit()
    
    logger.info(f"Deleted resume {resume_id} for user {user_id}")
    return True
