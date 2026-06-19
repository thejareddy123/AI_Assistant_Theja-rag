# ==============================================================
# app/models/session.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   A "session" is one conversation thread with the AI.
#   Like WhatsApp chats - you can have multiple chat threads.
#   Each session has its own history and context.
#
# RELATIONSHIPS:
#   Session belongs to User
#   Session → has many Messages
# ==============================================================

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.config.database import Base


class ChatSession(Base):
    """
    Represents a single chat session (conversation thread).
    
    TABLE: chat_sessions
    
    EXAMPLE:
        Session 1: "Career advice for Python developer"
        Session 2: "Interview prep for Google"
        Session 3: "Resume review"
    """
    
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key: Links this session to a specific user
    # ForeignKey("users.id") means: this value must exist in users.id
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),  # Delete sessions if user deleted
        nullable=False,
        index=True
    )
    
    # Short title for the conversation (auto-generated from first message)
    title = Column(
        String(255),
        nullable=False,
        default="New Conversation"
    )
    
    # Optional description
    description = Column(
        Text,
        nullable=True
    )
    
    # Which resume is associated with this session
    # (a user can have multiple resumes)
    resume_id = Column(
        Integer,
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True
    )
    
    # Is this the currently active session?
    is_active = Column(Boolean, default=True)
    
    # Total number of messages (for quick count without querying)
    message_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # ----------------------------------------------------------
    # RELATIONSHIPS
    # ----------------------------------------------------------
    
    # Many Sessions → One User (the reverse of User.sessions)
    user = relationship("User", back_populates="sessions")
    
    # One Session → Many Messages
    messages = relationship(
        "Message",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="Message.created_at"  # Messages ordered by time
    )
    
    # Session's associated resume
    resume = relationship("Resume", foreign_keys=[resume_id])
    
    def __repr__(self) -> str:
        return f"<ChatSession id={self.id} title={self.title} user_id={self.user_id}>"
