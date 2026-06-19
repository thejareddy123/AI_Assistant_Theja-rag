# ==============================================================
# app/utils/file_utils.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Helper functions for handling uploaded files.
#   Keeps file-related code in one place (DRY principle).
#   Used by resume_service.py.
# ==============================================================

import os
import uuid
from pathlib import Path
from loguru import logger

from app.config.settings import settings


def ensure_upload_directory(user_id: int) -> str:
    """
    Creates the upload directory for a user if it doesn't exist.
    Structure: uploads/{user_id}/
    
    Args:
        user_id: The user's ID
        
    Returns:
        Path to the user's upload directory
    """
    user_dir = os.path.join(settings.upload_dir, str(user_id))
    Path(user_dir).mkdir(parents=True, exist_ok=True)
    return user_dir


def generate_unique_filename(original_filename: str) -> str:
    """
    Generates a unique filename to prevent conflicts.
    
    WHY?
        Two users might upload a file named "resume.pdf".
        Without unique names, the second upload overwrites the first!
    
    EXAMPLE:
        original: "John_Resume.pdf"
        stored:   "a3f2b1c4-d5e6-7890-abcd-ef1234567890_John_Resume.pdf"
    
    Args:
        original_filename: The name of the uploaded file
        
    Returns:
        Unique filename string
    """
    unique_id = str(uuid.uuid4())
    # Sanitize original filename (remove spaces, special chars)
    safe_name = "".join(c for c in original_filename if c.isalnum() or c in "._-")
    return f"{unique_id}_{safe_name}"


def get_file_extension(filename: str) -> str:
    """
    Returns the file extension in lowercase without the dot.
    
    EXAMPLES:
        "resume.PDF" → "pdf"
        "cv.Txt"     → "txt"
    """
    return Path(filename).suffix.lower().lstrip(".")


def validate_file_extension(filename: str) -> bool:
    """
    Checks if the file type is allowed.
    
    Returns:
        True if allowed, False otherwise
    """
    extension = get_file_extension(filename)
    return extension in settings.allowed_extensions_list


def validate_file_size(file_size: int) -> bool:
    """
    Checks if the file size is within the allowed limit.
    
    Args:
        file_size: Size in bytes
        
    Returns:
        True if within limit, False otherwise
    """
    return file_size <= settings.max_file_size_bytes


def save_uploaded_file(
    file_content: bytes,
    original_filename: str,
    user_id: int
) -> dict:
    """
    Saves an uploaded file to disk and returns file info.
    
    COMPLETE FLOW:
    1. Validate extension
    2. Validate size
    3. Create user directory
    4. Generate unique filename
    5. Write to disk
    6. Return metadata
    
    Args:
        file_content: The file bytes (from UploadFile.read())
        original_filename: Original file name from user
        user_id: User who uploaded it
        
    Returns:
        Dict with: stored_filename, file_path, file_size, file_type
        
    Raises:
        ValueError: If file type or size is invalid
    """
    # Validate file type
    if not validate_file_extension(original_filename):
        ext = get_file_extension(original_filename)
        raise ValueError(
            f"File type '{ext}' not allowed. "
            f"Allowed types: {', '.join(settings.allowed_extensions_list)}"
        )
    
    # Validate file size
    file_size = len(file_content)
    if not validate_file_size(file_size):
        size_mb = file_size / (1024 * 1024)
        raise ValueError(
            f"File size {size_mb:.1f}MB exceeds limit of {settings.max_file_size_mb}MB"
        )
    
    # Create directory and generate unique filename
    user_dir = ensure_upload_directory(user_id)
    stored_filename = generate_unique_filename(original_filename)
    file_path = os.path.join(user_dir, stored_filename)
    
    # Write file to disk
    with open(file_path, "wb") as f:
        f.write(file_content)
    
    logger.info(f"Saved file: {file_path} ({file_size} bytes)")
    
    return {
        "stored_filename": stored_filename,
        "file_path": file_path,
        "file_size": file_size,
        "file_type": get_file_extension(original_filename)
    }


def delete_file(file_path: str) -> bool:
    """
    Deletes a file from disk.
    
    Returns:
        True if deleted, False if file not found
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Deleted file: {file_path}")
            return True
        logger.warning(f"File not found for deletion: {file_path}")
        return False
    except Exception as e:
        logger.error(f"Error deleting file {file_path}: {e}")
        return False
