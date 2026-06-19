# ==============================================================
# app/memory/conversation_memory.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Manages the conversation history for each chat session.
#   Without memory, every AI response is completely independent -
#   the AI would forget what was said 2 messages ago!
#
#   TYPES OF MEMORY:
#   1. Short-term: Last N messages (what we use here)
#   2. Long-term: Stored in database (our Message table)
#
#   DATA FLOW:
#     DB messages → conversation_memory.py → prompt_builder.py → LLM
#
# BEGINNER ANALOGY:
#   Imagine calling customer support where the agent has to read
#   your entire file before each response. This file manages
#   which part of "the file" to include each time.
# ==============================================================

from typing import List, Dict, Optional
from loguru import logger

from app.models.message import MessageRole


# Maximum number of past messages to include in each prompt
# Too few: AI loses context of earlier parts of conversation
# Too many: Prompt becomes too long → expensive + slow
MAX_HISTORY_MESSAGES = 10


def build_conversation_history(
    messages: List,
    max_messages: int = MAX_HISTORY_MESSAGES
) -> List[Dict[str, str]]:
    """
    Converts database Message objects into the format
    our prompt_builder.py expects.
    
    RAW DB MESSAGES (SQLAlchemy objects):
        [<Message role=user content="What skills...">,
         <Message role=assistant content="Based on your resume...">,
         ...]
    
    CONVERTED FORMAT (for prompt):
        [{"role": "user", "content": "What skills..."},
         {"role": "assistant", "content": "Based on your..."},
         ...]
    
    Args:
        messages: List of Message SQLAlchemy objects from DB
        max_messages: Maximum number of messages to include
                      (we take the MOST RECENT ones)
    Returns:
        List of dicts with role and content keys
    """
    
    if not messages:
        return []
    
    # Take only the most recent messages
    # Example: if we have 50 messages and max=10,
    # we take messages 41-50 (the last 10)
    recent_messages = messages[-max_messages:]
    
    # Convert SQLAlchemy objects to simple dicts
    history = []
    for msg in recent_messages:
        # msg.role is a MessageRole enum (e.g., MessageRole.USER)
        # msg.role.value converts enum to string (e.g., "user")
        history.append({
            "role": msg.role.value if hasattr(msg.role, 'value') else str(msg.role),
            "content": msg.content
        })
    
    logger.debug(f"Built conversation history: {len(history)} messages")
    return history


def summarize_old_history(messages: List) -> str:
    """
    For VERY long conversations, summarize old messages instead
    of including them all.
    
    WHY?
        If a user has 100 messages, we can't send all 100 to OpenAI
        (too expensive + hits token limits).
        
        Instead:
        - Messages 1-90: Summarize into one paragraph
        - Messages 91-100: Include in full
    
    This function creates the summary using the LLM itself!
    
    Args:
        messages: All historical messages (the old ones to summarize)
        
    Returns:
        A text summary of the conversation so far
    """
    if not messages:
        return ""
    
    # Build a simple text representation of the messages
    history_text = "\n".join([
        f"{msg.role.value}: {msg.content[:200]}..."
        for msg in messages
    ])
    
    # Use LLM to summarize (import here to avoid circular imports)
    from app.providers.openai_provider import llm_provider
    
    summary_prompt = f"""Please summarize this conversation history in 2-3 sentences.
Focus on: what the user asked about, key information from their resume, 
career goals mentioned, and any important context.

CONVERSATION:
{history_text}

SUMMARY:"""
    
    try:
        summary = llm_provider.generate_simple(summary_prompt)
        return f"[Previous conversation summary: {summary}]"
    except Exception as e:
        logger.error(f"Error summarizing history: {e}")
        return ""


def get_session_context(
    messages: List,
    use_summary: bool = False,
    max_messages: int = MAX_HISTORY_MESSAGES
) -> List[Dict[str, str]]:
    """
    Gets the appropriate conversation context for a session.
    
    SMART CONTEXT STRATEGY:
        < 10 messages: Include all of them
        >= 10 messages: Include last 10 (or summarize older ones)
    
    Args:
        messages: All messages in the session
        use_summary: If True, summarize very old messages
        max_messages: How many recent messages to include
        
    Returns:
        List of message dicts for prompt
    """
    total_messages = len(messages)
    
    if total_messages <= max_messages:
        # Conversation is short enough to include everything
        return build_conversation_history(messages, max_messages)
    
    if use_summary and total_messages > max_messages * 2:
        # Conversation is very long - summarize the old part
        old_messages = messages[:-max_messages]
        recent_messages = messages[-max_messages:]
        
        summary = summarize_old_history(old_messages)
        
        # Start with summary as a system-like message, then add recent
        context = []
        if summary:
            context.append({"role": "system", "content": summary})
        
        context.extend(build_conversation_history(recent_messages, max_messages))
        return context
    
    # Default: just use recent messages
    return build_conversation_history(messages, max_messages)
