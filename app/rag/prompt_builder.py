# ==============================================================
# app/rag/prompt_builder.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   This is Step 4 of RAG: Build the augmented prompt.
#
#   After retrieving relevant resume chunks, we need to build
#   a prompt that tells the AI:
#   1. WHO it is (Career Assistant)
#   2. WHAT context it has (resume chunks)
#   3. WHAT the conversation history is
#   4. WHAT the user asked
#
# LANGCHAIN CONCEPTS USED:
#   - PromptTemplate: A template with {variable} placeholders
#   - ChatPromptTemplate: For chat-style (system + human messages)
#   - HumanMessagePromptTemplate: The user's message template
#   - SystemMessagePromptTemplate: The system instructions
#
# THE RAG PATTERN:
#   [System: You are a career assistant]
#   [Context: {resume_chunks}]
#   [History: {conversation_history}]
#   [Human: {user_question}]
#   [AI: → generates answer]
# ==============================================================

from langchain.prompts import (
    ChatPromptTemplate,
    PromptTemplate,
    SystemMessagePromptTemplate,
    HumanMessagePromptTemplate,
    MessagesPlaceholder
)
from langchain.schema import SystemMessage, HumanMessage, AIMessage
from typing import List, Dict
from loguru import logger


# --------------------------------------------------------------
# SYSTEM PROMPT TEMPLATE
# 
# This is the "personality" and "instructions" for our AI.
# {context} will be replaced with resume chunks
# {user_info} will be replaced with user's profile info
# --------------------------------------------------------------
CAREER_ASSISTANT_SYSTEM_PROMPT = """You are an expert AI Career Assistant with deep knowledge of:
- Career development and planning
- Resume analysis and optimization  
- Technical skills assessment
- Job market trends
- Interview preparation
- Learning roadmap creation

You have access to the user's resume content provided below.
Use this information to give SPECIFIC, PERSONALIZED advice based on THEIR actual experience and skills.

USER PROFILE:
{user_info}

RESUME CONTENT (Retrieved relevant sections):
{context}

INSTRUCTIONS:
1. Always base your answers on the actual resume content provided above
2. Be specific - mention actual skills, companies, and experiences from the resume
3. If you cannot find specific information in the resume, say so honestly
4. Give actionable, practical advice
5. For career roadmaps, be specific with timelines and resources
6. Keep responses clear and well-structured
7. Use bullet points for lists of skills, recommendations, steps
8. Be encouraging but realistic

If no resume content is available, ask the user to upload their resume first."""


def build_rag_prompt(
    user_question: str,
    context: str,
    conversation_history: List[Dict[str, str]],
    user_info: str = ""
) -> List:
    """
    Builds the complete RAG prompt using LangChain's ChatPromptTemplate.
    
    WHAT IS A ChatPromptTemplate?
        Regular PromptTemplate: Just one text with placeholders
        ChatPromptTemplate: Multiple messages (system, human, AI)
                           arranged in a conversation format
        
        This matches how OpenAI's Chat API actually works:
        messages=[
            {"role": "system", "content": "You are..."},
            {"role": "user",   "content": "What skills..."},
            {"role": "assistant", "content": "Based on..."},
            {"role": "user",   "content": "Tell me more..."}
        ]
    
    Args:
        user_question: Current question from user
        context: Retrieved resume chunks (from retriever.py)
        conversation_history: Past messages for context
        user_info: User's profile info (name, role, goals)
        
    Returns:
        List of LangChain message objects ready for LLM
    """
    
    # Step 1: Build the system message with context filled in
    system_content = CAREER_ASSISTANT_SYSTEM_PROMPT.format(
        context=context if context else "No resume uploaded yet.",
        user_info=user_info if user_info else "No profile information available."
    )
    
    # Step 2: Start with system message
    messages = [SystemMessage(content=system_content)]
    
    # Step 3: Add conversation history
    # History shows the AI what was discussed before
    for msg in conversation_history:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))
    
    # Step 4: Add current user question
    messages.append(HumanMessage(content=user_question))
    
    logger.debug(f"Built prompt with {len(messages)} messages")
    logger.debug(f"Context length: {len(context)} chars")
    
    return messages


def build_interview_prompt(
    job_role: str,
    skills: List[str],
    context: str
) -> List:
    """
    Specialized prompt for interview question generation.
    
    Args:
        job_role: The role to prepare for
        skills: User's skills list
        context: Resume context
        
    Returns:
        List of messages for interview prep
    """
    system_content = f"""You are an experienced technical interviewer at top tech companies.
    
The candidate is preparing for: {job_role}

Their skills include: {', '.join(skills) if skills else 'See resume below'}

RESUME CONTENT:
{context}

Generate realistic, role-specific interview questions and provide detailed model answers
based on the candidate's actual experience. Include:
1. Technical questions appropriate for their skill level
2. Behavioral questions (STAR format)
3. System design questions (if applicable)
4. Questions about their specific projects and experience
"""
    
    return [SystemMessage(content=system_content)]


def build_roadmap_prompt(goal: str, current_skills: List[str], context: str) -> List:
    """
    Specialized prompt for generating learning roadmaps.
    
    Args:
        goal: Career goal to achieve
        current_skills: User's current skills
        context: Resume context
        
    Returns:
        List of messages for roadmap generation
    """
    system_content = f"""You are a senior career mentor and technical educator.

GOAL: {goal}

CURRENT SKILLS: {', '.join(current_skills) if current_skills else 'See resume below'}

RESUME/BACKGROUND:
{context}

Create a detailed, actionable learning roadmap to help achieve this goal. Include:
1. Skills gap analysis (what they need vs what they have)
2. Month-by-month learning plan (be realistic about timelines)
3. Specific resources (courses, books, projects, certifications)
4. Milestones to measure progress
5. Estimated time to job-ready status
6. Common mistakes to avoid

Be SPECIFIC. Mention actual course names, platforms (Coursera, Udemy, etc.), and resources."""
    
    human_message = f"Create a detailed learning roadmap for: {goal}"
    
    return [
        SystemMessage(content=system_content),
        HumanMessage(content=human_message)
    ]


def build_career_path_prompt(context: str, user_info: str) -> List:
    """
    Prompt for suggesting career paths based on resume.
    """
    system_content = f"""You are a career counselor with expertise in tech industry trends.

USER PROFILE:
{user_info}

RESUME:
{context}

Analyze this person's background and suggest 3-5 realistic career paths they could pursue.
For each path:
1. Explain why it's a good fit (specific skills/experience that match)
2. Typical salary range (be realistic for their experience level)
3. Job titles they could target (entry → mid → senior progression)
4. Skills they need to develop
5. Timeline to make the transition
6. Companies known to hire for this role

Base everything on their ACTUAL resume content."""
    
    return [SystemMessage(content=system_content)]


def format_user_info(user, skills: List = None, goals: List = None) -> str:
    """
    Formats user profile information for the prompt.
    
    Args:
        user: User database object
        skills: List of Skill objects
        goals: List of Goal objects
        
    Returns:
        Formatted string with user info
    """
    lines = []
    
    if user:
        lines.append(f"Name: {user.name}")
        if user.current_role:
            lines.append(f"Current Role: {user.current_role}")
        if user.years_experience:
            lines.append(f"Years of Experience: {user.years_experience}")
        if user.bio:
            lines.append(f"Bio: {user.bio}")
    
    if skills:
        skill_list = [f"{s.name} ({s.level})" for s in skills[:10]]  # Top 10 skills
        lines.append(f"Key Skills: {', '.join(skill_list)}")
    
    if goals:
        goal_list = [g.title for g in goals[:3] if g.is_active]  # Top 3 goals
        if goal_list:
            lines.append(f"Career Goals: {', '.join(goal_list)}")
    
    return "\n".join(lines) if lines else "No profile information"
