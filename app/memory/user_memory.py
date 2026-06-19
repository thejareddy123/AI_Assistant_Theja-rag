# ==============================================================
# app/memory/user_memory.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Builds a "user memory" object that summarizes everything
#   the system knows about the user.
#
#   This goes into the system prompt so the AI can give
#   personalized responses without the user repeating themselves.
#
#   "User Memory" includes:
#     - Profile (name, role, years of experience)
#     - Skills (Python-advanced, SQL-intermediate...)
#     - Goals (Become Data Scientist, Get AWS cert...)
#     - Resume summary (what they do, where they worked)
#
#   DIFFERENCE FROM CONVERSATION MEMORY:
#     Conversation Memory: What was said in THIS chat session
#     User Memory: Persistent facts about the user (across sessions)
# ==============================================================

from typing import Optional, List
from loguru import logger
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.skill import Skill
from app.models.goal import Goal
from app.models.resume import Resume


def get_user_memory(db: Session, user_id: int) -> dict:
    """
    Retrieves all persistent memory about a user.
    
    This is called before each AI interaction to give the AI
    full context about who it's talking to.
    
    Args:
        db: Database session
        user_id: The user to get memory for
        
    Returns:
        Dictionary with all user context
    """
    # Fetch user from database
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning(f"User {user_id} not found for memory retrieval")
        return {}
    
    # Fetch skills
    skills = db.query(Skill).filter(
        Skill.user_id == user_id
    ).order_by(Skill.created_at.desc()).all()
    
    # Fetch active goals
    goals = db.query(Goal).filter(
        Goal.user_id == user_id,
        Goal.is_active == True
    ).order_by(Goal.priority).all()
    
    # Fetch most recent active resume
    resume = db.query(Resume).filter(
        Resume.user_id == user_id,
        Resume.is_active == True,
        Resume.is_processed == True
    ).order_by(Resume.created_at.desc()).first()
    
    memory = {
        "user_id": user_id,
        "name": user.name,
        "email": user.email,
        "current_role": user.current_role,
        "years_experience": user.years_experience,
        "bio": user.bio,
        "skills": [
            {
                "name": s.name,
                "level": s.level.value if hasattr(s.level, 'value') else s.level,
                "category": s.category.value if hasattr(s.category, 'value') else s.category,
                "years": s.years_experience
            }
            for s in skills
        ],
        "goals": [
            {
                "title": g.title,
                "type": g.goal_type.value if hasattr(g.goal_type, 'value') else g.goal_type,
                "status": g.status.value if hasattr(g.status, 'value') else g.status,
                "priority": g.priority
            }
            for g in goals
        ],
        "has_resume": resume is not None,
        "resume_id": resume.id if resume else None,
        "resume_filename": resume.original_filename if resume else None,
    }
    
    logger.debug(f"User memory loaded for user {user_id}: "
                 f"{len(skills)} skills, {len(goals)} goals, resume={resume is not None}")
    
    return memory


def format_user_memory_for_prompt(memory: dict) -> str:
    """
    Formats user memory into a readable string for the AI prompt.
    
    WHY FORMAT IT?
        The AI reads text, not Python dicts.
        We convert the dict to a clear, structured text block.
    
    Args:
        memory: Dict from get_user_memory()
        
    Returns:
        Formatted string describing the user
    """
    if not memory:
        return "No user profile available."
    
    lines = []
    
    # Basic profile
    if memory.get("name"):
        lines.append(f"Name: {memory['name']}")
    
    if memory.get("current_role"):
        lines.append(f"Current/Target Role: {memory['current_role']}")
    
    if memory.get("years_experience") is not None:
        lines.append(f"Years of Experience: {memory['years_experience']}")
    
    if memory.get("bio"):
        lines.append(f"Background: {memory['bio']}")
    
    # Skills section
    skills = memory.get("skills", [])
    if skills:
        # Group by category for readability
        technical = [s for s in skills if s.get("category") == "technical"]
        soft = [s for s in skills if s.get("category") == "soft"]
        other = [s for s in skills if s.get("category") not in ("technical", "soft")]
        
        if technical:
            skill_str = ", ".join([f"{s['name']} ({s['level']})" for s in technical[:8]])
            lines.append(f"Technical Skills: {skill_str}")
        
        if soft:
            skill_str = ", ".join([s['name'] for s in soft[:5]])
            lines.append(f"Soft Skills: {skill_str}")
    else:
        lines.append("Skills: Not yet added (user should add skills)")
    
    # Goals section
    goals = memory.get("goals", [])
    if goals:
        goal_strs = []
        for g in goals[:3]:  # Show top 3 goals
            status = g.get("status", "not_started")
            goal_strs.append(f"{g['title']} (Status: {status})")
        lines.append(f"Career Goals: {' | '.join(goal_strs)}")
    
    # Resume status
    if memory.get("has_resume"):
        lines.append(f"Resume: Uploaded ({memory.get('resume_filename', 'file')})")
    else:
        lines.append("Resume: Not yet uploaded")
    
    return "\n".join(lines)


def extract_skills_from_text(text: str) -> List[str]:
    """
    Uses the AI to extract skills from resume text.
    This is called after a resume is uploaded to auto-populate skills.
    
    Args:
        text: Resume text content
        
    Returns:
        List of skill names found in the text
    """
    from app.providers.openai_provider import llm_provider
    
    prompt = f"""Extract all technical and professional skills from this resume text.
Return ONLY a comma-separated list of skills, nothing else.
Include: programming languages, frameworks, tools, databases, soft skills, certifications.

RESUME TEXT:
{text[:3000]}

SKILLS (comma-separated):"""
    
    try:
        response = llm_provider.generate_simple(prompt)
        # Split by comma and clean up
        skills = [s.strip() for s in response.split(",") if s.strip()]
        # Remove duplicates and limit to 30 skills
        skills = list(dict.fromkeys(skills))[:30]
        logger.info(f"Extracted {len(skills)} skills from resume")
        return skills
    except Exception as e:
        logger.error(f"Error extracting skills: {e}")
        return []
