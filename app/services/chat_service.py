# ==============================================================
# app/services/chat_service.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   This is the HEART of the application — the RAG chat pipeline.
#   Every time a user sends a message, this service:
#
#   1. Saves user message to DB
#   2. Loads conversation history from DB
#   3. Loads user memory (skills, goals, profile)
#   4. Retrieves relevant resume chunks from ChromaDB
#   5. Builds the augmented prompt
#   6. Calls the LLM via provider layer
#   7. Saves AI response to DB
#   8. Auto-titles session if it's the first message
#   9. Returns both messages to the route
#
#   COMPLETE RAG FLOW IN ONE PLACE:
#   User Question
#       → retrieve_context()      [ChromaDB semantic search]
#       → get_user_memory()       [MySQL: skills + goals]
#       → get_session_context()   [MySQL: past messages]
#       → build_rag_prompt()      [LangChain PromptTemplate]
#       → llm_provider.generate() [OpenAI via LangChain]
#       → save to DB              [MySQL]
# ==============================================================

from sqlalchemy.orm import Session as DBSession
from typing import Optional, Tuple
from loguru import logger

from app.models.message import Message, MessageRole
from app.models.session import ChatSession
from app.services.session_service import (
    auto_title_session,
    increment_message_count,
    get_session_messages
)
from app.services.resume_service import get_active_resume
from app.rag.retriever import retrieve_context
from app.rag.prompt_builder import build_rag_prompt, format_user_info
from app.memory.conversation_memory import get_session_context
from app.memory.user_memory import get_user_memory, format_user_memory_for_prompt
from app.providers.openai_provider import llm_provider


def process_chat_message(
    db: DBSession,
    user_id: int,
    session_id: int,
    user_message_text: str
) -> Tuple[Message, Message]:
    """
    Processes a user message through the complete RAG pipeline.

    This is called by the /chat endpoint.

    Args:
        db: Database session
        user_id: Who is chatting
        session_id: Which conversation thread
        user_message_text: What the user typed

    Returns:
        Tuple of (user_message, ai_message) — both saved to DB
    """
    logger.info(f"Processing chat for user={user_id} session={session_id}")

    # ----------------------------------------------------------
    # STEP 1: Verify session belongs to this user
    # ----------------------------------------------------------
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == user_id
    ).first()

    if not session:
        raise ValueError(f"Session {session_id} not found for user {user_id}")

    # ----------------------------------------------------------
    # STEP 2: Save the user's message to database
    # ----------------------------------------------------------
    user_message = Message(
        session_id=session_id,
        role=MessageRole.USER,
        content=user_message_text
    )
    db.add(user_message)
    db.flush()   # Get user_message.id without full commit yet

    logger.debug(f"Saved user message (id={user_message.id})")

    # ----------------------------------------------------------
    # STEP 3: Load conversation history (past messages)
    # We fetch messages BEFORE the current one (exclude it)
    # ----------------------------------------------------------
    past_messages = get_session_messages(
        db=db,
        session_id=session_id,
        user_id=user_id,
        limit=20
    )
    # Exclude the message we just added (it's already the "current" question)
    past_messages = [m for m in past_messages if m.id != user_message.id]

    conversation_history = get_session_context(
        messages=past_messages,
        max_messages=10
    )

    # ----------------------------------------------------------
    # STEP 4: Load user memory (profile, skills, goals)
    # ----------------------------------------------------------
    user_memory = get_user_memory(db=db, user_id=user_id)
    user_info_str = format_user_memory_for_prompt(user_memory)

    # ----------------------------------------------------------
    # STEP 5: Determine which resume to search
    # Use session's resume if set, otherwise user's active resume
    # ----------------------------------------------------------
    resume_id = session.resume_id
    if not resume_id:
        active_resume = get_active_resume(db=db, user_id=user_id)
        resume_id = active_resume.id if active_resume else None

    # ----------------------------------------------------------
    # STEP 6: Retrieve relevant context from ChromaDB (RAG core!)
    #
    # This is where LangChain's retriever finds the most relevant
    # chunks from the user's resume based on semantic similarity.
    # ----------------------------------------------------------
    context_docs, context_str = retrieve_context(
        query=user_message_text,
        user_id=user_id,
        resume_id=resume_id
    )

    if not context_docs:
        logger.info(f"No resume context found for user {user_id} — replying without RAG")

    # ----------------------------------------------------------
    # STEP 7: Build the augmented prompt with LangChain
    #
    # This combines:
    #   - System prompt (AI personality + instructions)
    #   - Resume context (retrieved chunks)
    #   - User profile (name, skills, goals)
    #   - Conversation history (past messages)
    #   - Current question
    # ----------------------------------------------------------
    messages_for_llm = build_rag_prompt(
        user_question=user_message_text,
        context=context_str,
        conversation_history=conversation_history,
        user_info=user_info_str
    )

    # ----------------------------------------------------------
    # STEP 8: Call the LLM via the provider layer
    #
    # This calls OpenAI's API through LangChain.
    # The provider layer makes it easy to swap to Gemini later.
    # ----------------------------------------------------------
    llm_response = llm_provider.generate(messages=messages_for_llm)

    logger.info(
        f"LLM response: {len(llm_response.content)} chars, "
        f"{llm_response.total_tokens} tokens"
    )

    # ----------------------------------------------------------
    # STEP 9: Save the AI response to database
    # ----------------------------------------------------------
    ai_message = Message(
        session_id=session_id,
        role=MessageRole.ASSISTANT,
        content=llm_response.content,
        context_used=context_str[:2000] if context_str else None,  # Save first 2000 chars
        token_count=llm_response.total_tokens,
        model_used=llm_response.model
    )
    db.add(ai_message)

    # ----------------------------------------------------------
    # STEP 10: Update session metadata
    # ----------------------------------------------------------
    increment_message_count(db=db, session_id=session_id)

    # Auto-title the session from the first message
    if session.message_count == 0:
        auto_title_session(
            db=db,
            session_id=session_id,
            first_message=user_message_text
        )

    # Commit everything at once (atomic transaction)
    db.commit()
    db.refresh(user_message)
    db.refresh(ai_message)

    logger.info(
        f"✅ Chat processed: user_msg={user_message.id}, "
        f"ai_msg={ai_message.id}"
    )

    return user_message, ai_message


def generate_roadmap(
    db: DBSession,
    user_id: int,
    goal_title: str
) -> str:
    """
    Generates a learning roadmap for a career goal using RAG.

    Called by the goals route when user wants a roadmap.

    Args:
        db: Database session
        user_id: User requesting the roadmap
        goal_title: The goal to create roadmap for

    Returns:
        Roadmap text from the LLM
    """
    from app.rag.prompt_builder import build_roadmap_prompt
    from app.models.skill import Skill

    # Get user's skills
    skills = db.query(Skill).filter(Skill.user_id == user_id).all()
    skill_names = [s.name for s in skills]

    # Get resume context
    _, context_str = retrieve_context(
        query=f"experience background education skills for {goal_title}",
        user_id=user_id
    )

    # Build specialized roadmap prompt
    messages = build_roadmap_prompt(
        goal=goal_title,
        current_skills=skill_names,
        context=context_str
    )

    response = llm_provider.generate(messages=messages)
    return response.content


def generate_interview_questions(
    db: DBSession,
    user_id: int,
    job_role: str
) -> str:
    """
    Generates interview Q&A for a specific role using RAG.

    Args:
        db: Database session
        user_id: User requesting interview prep
        job_role: Role to prepare for

    Returns:
        Interview questions and answers as text
    """
    from app.rag.prompt_builder import build_interview_prompt
    from app.models.skill import Skill

    skills = db.query(Skill).filter(Skill.user_id == user_id).all()
    skill_names = [s.name for s in skills]

    _, context_str = retrieve_context(
        query=f"experience projects achievements for {job_role} interview",
        user_id=user_id
    )

    messages = build_interview_prompt(
        job_role=job_role,
        skills=skill_names,
        context=context_str
    )

    # Ask the model to generate the interview Q&A
    from langchain.schema import HumanMessage
    messages.append(
        HumanMessage(content=f"Generate 10 interview questions with detailed answers for: {job_role}")
    )

    response = llm_provider.generate(messages=messages)
    return response.content


def suggest_career_paths(db: DBSession, user_id: int) -> str:
    """
    Suggests career paths based on user's resume and skills.

    Args:
        db: Database session
        user_id: User requesting career suggestions

    Returns:
        Career path suggestions as text
    """
    from app.rag.prompt_builder import build_career_path_prompt

    user_memory = get_user_memory(db=db, user_id=user_id)
    user_info_str = format_user_memory_for_prompt(user_memory)

    _, context_str = retrieve_context(
        query="experience skills education background career",
        user_id=user_id
    )

    messages = build_career_path_prompt(
        context=context_str,
        user_info=user_info_str
    )

    from langchain.schema import HumanMessage
    messages.append(HumanMessage(content="Suggest the best career paths for me based on my background."))

    response = llm_provider.generate(messages=messages)
    return response.content
