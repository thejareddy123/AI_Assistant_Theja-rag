# ==============================================================
# main.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   This is the entry point of the entire application.
#   It creates the FastAPI app, connects everything together,
#   and starts the server.
#
#   WHAT HAPPENS WHEN YOU RUN: uvicorn main:app --reload
#     1. Python imports this file
#     2. FastAPI app is created
#     3. All routers are registered (routes connected)
#     4. Static files and templates are set up
#     5. on_startup event fires:
#        - Checks DB connection
#        - Creates all tables
#        - Creates demo user
#     6. Server starts listening on http://localhost:8000
#
# DATA FLOW INTO APP:
#   Browser/Client → FastAPI → Router → Service → DB/LLM → Response
# ==============================================================

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config.settings import settings
from app.config.database import check_database_connection, create_tables


# ----------------------------------------------------------
# LIFESPAN: Code that runs at startup and shutdown
# @asynccontextmanager makes this work with FastAPI's lifecycle
# ----------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup and shutdown logic for the application.

    STARTUP (before 'yield'):
        - Check DB connection
        - Create DB tables
        - Create demo user
        - Log ready message

    SHUTDOWN (after 'yield'):
        - Cleanup tasks (if any)
    """
    # ── STARTUP ────────────────────────────────────────────
    logger.info(f"🚀 Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"   Debug mode: {settings.debug}")
    logger.info(f"   OpenAI Model: {settings.openai_model}")

    # 1. Check database connectivity
    db_ok = check_database_connection()
    if not db_ok:
        logger.error(
            "❌ Cannot connect to MySQL. "
            "Check DATABASE_URL in .env and ensure MySQL is running."
        )
        # Don't crash — app still starts but DB features won't work

    # 2. Create all database tables (if they don't exist)
    if db_ok:
        create_tables()

    # 3. Ensure required directories exist
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.chroma_db_dir, exist_ok=True)
    logger.info(f"   Upload dir: {settings.upload_dir}/")
    logger.info(f"   ChromaDB dir: {settings.chroma_db_dir}/")

    # 4. Create demo user (so app works out of the box)
    if db_ok:
        _create_demo_user()

    logger.info("✅ Application startup complete!")
    logger.info("   Open in browser: http://localhost:8000")
    logger.info("   API docs:        http://localhost:8000/docs")

    yield   # ← Application runs here

    # ── SHUTDOWN ───────────────────────────────────────────
    logger.info("👋 Application shutting down...")


def _create_demo_user():
    """
    Creates the demo user if they don't exist.
    This lets you use the app immediately without a login screen.

    In production: Replace with real user authentication.
    """
    try:
        from app.config.database import SessionLocal
        from app.services.memory_service import get_or_create_user

        db = SessionLocal()
        try:
            user = get_or_create_user(
                db=db,
                name="Demo User",
                email="demo@careerbot.ai"
            )
            logger.info(f"   Demo user ready: {user.email} (id={user.id})")
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"Could not create demo user: {e}")


# ----------------------------------------------------------
# FASTAPI APPLICATION INSTANCE
# This `app` object is what uvicorn runs.
# ----------------------------------------------------------
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered Career Assistant with RAG, LangChain, and ChromaDB",
    docs_url="/docs",        # Swagger UI at /docs
    redoc_url="/redoc",      # ReDoc UI at /redoc
    lifespan=lifespan
)


# ----------------------------------------------------------
# CORS MIDDLEWARE
# Allows the frontend (browser) to call our API.
# Without this, browser blocks API calls from other origins.
# ----------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # In production: list specific domains
    allow_credentials=True,
    allow_methods=["*"],           # Allow GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],
)


# ----------------------------------------------------------
# STATIC FILES
# Serves files from the static/ directory.
# CSS: /static/css/style.css
# JS:  /static/js/app.js
# ----------------------------------------------------------
app.mount("/static", StaticFiles(directory="static"), name="static")


# ----------------------------------------------------------
# REGISTER ROUTERS
# Each router handles a group of related endpoints.
# include_router() adds all routes from that module.
# ----------------------------------------------------------
from app.routes import pages, resume, chat, session, skills, goals

app.include_router(pages.router)       # HTML pages (/, /dashboard, etc.)
app.include_router(resume.router)      # /api/resume/*
app.include_router(chat.router)        # /api/chat/*
app.include_router(session.router)     # /api/sessions/*
app.include_router(skills.router)      # /api/skills/*
app.include_router(goals.router)       # /api/goals/*


# ----------------------------------------------------------
# HEALTH CHECK ENDPOINT
# Used to verify the API is running.
# Call: GET /health
# ----------------------------------------------------------
@app.get("/health", tags=["health"])
def health_check():
    """Quick health check endpoint."""
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "model": settings.openai_model
    }


# ----------------------------------------------------------
# RUN DIRECTLY (for development)
# Run with: python main.py
# OR better: uvicorn main:app --reload --port 8000
# ----------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,           # Auto-restart on code changes
        log_level="info"
    )
