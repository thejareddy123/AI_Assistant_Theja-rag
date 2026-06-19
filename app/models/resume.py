# ==============================================================
# app/models/resume.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Tracks metadata about uploaded resumes.
#   The actual PDF is saved in uploads/ folder.
#   The actual text chunks are in ChromaDB.
#   This table is the bridge: it records what was uploaded
#   and where the embeddings are stored.
#
# RELATIONSHIPS:
#   Resume belongs to User
# ==============================================================

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.config.database import Base


class Resume(Base):
    """
    Stores metadata about an uploaded resume.
    
    TABLE: resumes
    
    NOTE: The actual file is in: uploads/{user_id}/{filename}
          The actual embeddings are in: ChromaDB (chroma_db/)
          This table just records: what file, who uploaded it,
          was it processed successfully?
    """
    
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Which user uploaded this resume
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Original filename (e.g., "John_Resume_2024.pdf")
    original_filename = Column(
        String(255),
        nullable=False
    )
    
    # Stored filename (we rename to avoid conflicts)
    stored_filename = Column(
        String(255),
        nullable=False
    )
    
    # Full path to the file on disk
    file_path = Column(
        String(500),
        nullable=False
    )
    
    # File type: "pdf", "txt", "docx"
    file_type = Column(
        String(20),
        nullable=False
    )
    
    # File size in bytes
    file_size = Column(
        Integer,
        nullable=True
    )
    
    # Extracted text content (stored for quick access)
    extracted_text = Column(
        Text(length=65535),  # MySQL TEXT can hold ~65KB
        nullable=True
    )
    
    # How many chunks were created from this resume
    chunk_count = Column(
        Integer,
        nullable=True,
        default=0
    )
    
    # ChromaDB collection name where embeddings are stored
    chroma_collection = Column(
        String(255),
        nullable=True
    )
    
    # Was this resume successfully processed and embedded?
    is_processed = Column(
        Boolean,
        default=False
    )
    
    # Is this the user's primary/active resume?
    is_active = Column(
        Boolean,
        default=True
    )
    
    # Optional: resume parsing results (JSON as text)
    parsed_skills = Column(Text, nullable=True)
    parsed_experience = Column(Text, nullable=True)
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # ----------------------------------------------------------
    # RELATIONSHIPS
    # ----------------------------------------------------------
    
    # Many Resumes → One User
    user = relationship("User", back_populates="resumes")
    
    def __repr__(self) -> str:
        return f"<Resume id={self.id} filename={self.original_filename} user_id={self.user_id}>"
