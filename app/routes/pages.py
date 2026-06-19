# ==============================================================
# app/routes/pages.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Serves HTML pages using Jinja2 templates.
#   These are the actual web pages the user sees in the browser.
#
#   DIFFERENCE FROM API ROUTES:
#     API routes  → return JSON  (used by JavaScript fetch)
#     Page routes → return HTML  (loaded in browser tab)
# ==============================================================

from fastapi import APIRouter, Request, Depends, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional

from app.config.database import get_db
from app.services.memory_service import get_user_by_id, get_or_create_user
from app.services.session_service import get_user_sessions
from app.services.skill_service import get_user_skills
from app.services.goal_service import get_user_goals
from app.services.resume_service import get_user_resumes, get_active_resume

# Router with no prefix — these are top-level pages
router = APIRouter(tags=["pages"])

# Jinja2Templates tells FastAPI where to find HTML template files
templates = Jinja2Templates(directory="templates")

# For MVP we use a hardcoded demo user ID
# In production this would come from session/JWT auth
DEMO_USER_ID = 1
DEMO_USER_NAME = "Demo User"
DEMO_USER_EMAIL = "demo@careerbot.ai"


def get_demo_user(db: Session) -> object:
    """Gets or creates the demo user. Used by all page routes."""
    return get_or_create_user(db, DEMO_USER_NAME, DEMO_USER_EMAIL)


@router.get("/", response_class=HTMLResponse)
async def index_page(
    request: Request,
    session_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Renders the main chat page (index.html).

    TEMPLATE VARIABLES passed to Jinja2:
        request: Required by Jinja2/FastAPI
        user: Current user object
        sessions: List of all user's chat sessions
        current_session: The active session (if session_id provided)
        messages: Messages in the current session
        active_resume: User's active resume
    """
    user = get_demo_user(db)
    sessions = get_user_sessions(db, user.id)
    active_resume = get_active_resume(db, user.id)

    current_session = None
    messages = []

    if session_id:
        from app.services.session_service import get_session_with_messages
        current_session = get_session_with_messages(db, session_id, user.id)
        if current_session:
            messages = current_session.messages

    return templates.TemplateResponse("index.html", {
        "request": request,
        "user": user,
        "sessions": sessions,
        "current_session": current_session,
        "messages": messages,
        "active_resume": active_resume,
        "page": "chat"
    })


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request, db: Session = Depends(get_db)):
    """
    Renders the career dashboard (dashboard.html).
    Shows overview: skills count, goals count, resume status.
    """
    user = get_demo_user(db)
    skills = get_user_skills(db, user.id)
    goals = get_user_goals(db, user.id)
    resumes = get_user_resumes(db, user.id)
    sessions = get_user_sessions(db, user.id, limit=5)  # Recent 5

    # Group skills by category for the dashboard chart
    skill_categories = {}
    for skill in skills:
        cat = skill.category.value if hasattr(skill.category, 'value') else skill.category
        skill_categories[cat] = skill_categories.get(cat, 0) + 1

    # Goal status summary
    goal_summary = {"not_started": 0, "in_progress": 0, "completed": 0}
    for goal in goals:
        status = goal.status.value if hasattr(goal.status, 'value') else str(goal.status)
        if status in goal_summary:
            goal_summary[status] += 1

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user": user,
        "skills": skills,
        "goals": goals,
        "resumes": resumes,
        "recent_sessions": sessions,
        "skill_categories": skill_categories,
        "goal_summary": goal_summary,
        "total_skills": len(skills),
        "total_goals": len(goals),
        "has_resume": len(resumes) > 0,
        "page": "dashboard"
    })


@router.get("/skills", response_class=HTMLResponse)
async def skills_page(request: Request, db: Session = Depends(get_db)):
    """Renders the skills management page (skills.html)."""
    user = get_demo_user(db)
    skills = get_user_skills(db, user.id)

    # Separate by category for display
    technical = [s for s in skills if str(s.category).endswith("technical")]
    soft = [s for s in skills if str(s.category).endswith("soft")]
    other = [s for s in skills if s not in technical and s not in soft]

    return templates.TemplateResponse("skills.html", {
        "request": request,
        "user": user,
        "skills": skills,
        "technical_skills": technical,
        "soft_skills": soft,
        "other_skills": other,
        "page": "skills"
    })


@router.get("/goals", response_class=HTMLResponse)
async def goals_page(request: Request, db: Session = Depends(get_db)):
    """Renders the career goals page (goals.html)."""
    user = get_demo_user(db)
    goals = get_user_goals(db, user.id, active_only=False)

    active_goals = [g for g in goals if g.is_active]
    completed_goals = [g for g in goals if not g.is_active or
                       (hasattr(g.status, 'value') and g.status.value == "completed")]

    return templates.TemplateResponse("goals.html", {
        "request": request,
        "user": user,
        "goals": goals,
        "active_goals": active_goals,
        "completed_goals": completed_goals,
        "page": "goals"
    })
