# ==============================================================
# app/models/message.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Stores every single message in a chat session.
#   Both user messages AND AI responses are stored here.
#   This is how we rebuild conversation history.
#
# RELATIONSHIPS:
#   Message belongs to ChatSession
# ==============================================================

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.config.database import Base


# Python Enum for message roles
# Using an enum prevents typos like "Usr" or "assistnt"
class MessageRole(str, enum.Enum):
    USER = "user"           # Message from the human
    ASSISTANT = "assistant" # Message from the AI
    SYSTEM = "system"       # System instructions (rarely stored)


class Message(Base):
    """
    Represents one message in a chat session.
    
    TABLE: messages
    
    EXAMPLE ROWS:
        id=1, role="user",      content="What skills do I have?"
        id=2, role="assistant", content="Based on your resume, you have..."
        id=3, role="user",      content="What jobs should I apply for?"
        id=4, role="assistant", content="Given your Python skills..."
    """
    
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Which session this message belongs to
    session_id = Column(
        Integer,
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # "user" or "assistant" or "system"
    # Enum column ensures only valid values are stored
    role = Column(
        Enum(MessageRole),
        nullable=False
    )
    
    # The actual message text
    content = Column(
        Text,
        nullable=False
    )
    
    # The RAG context that was used to generate this response
    # (stored for debugging and transparency)
    context_used = Column(
        Text,
        nullable=True  # Only filled for assistant messages
    )
    
    # Token count for cost tracking (optional but useful)
    token_count = Column(
        Integer,
        nullable=True
    )
    
    # Model used for this specific response
    model_used = Column(
        String(100),
        nullable=True
    )
    
    created_at = Column(DateTime, server_default=func.now())
    
    # ----------------------------------------------------------
    # RELATIONSHIPS
    # ----------------------------------------------------------
    
    # Many Messages → One Session
    session = relationship("ChatSession", back_populates="messages")
    
    def __repr__(self) -> str:
        # Show first 50 chars of content for readability
        preview = self.content[:50] if self.content else ""
        return f"<Message id={self.id} role={self.role} content='{preview}...'>"
