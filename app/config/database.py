# ==============================================================
# app/config/database.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Sets up the database connection using SQLAlchemy ORM.
#   All database models and services import from here.
#
# KEY CONCEPTS FOR BEGINNERS:
#   - Engine: The actual database connection
#   - SessionLocal: A factory that creates database sessions
#   - Base: Parent class for all our database models
#   - Session: Like a "transaction" - open, do work, close
#
# DATA FLOW:
#   .env → settings.py → database.py → models → services
# ==============================================================

from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from loguru import logger

from app.config.settings import settings


# --------------------------------------------------------------
# ENGINE: The heart of database connectivity
#
# create_engine() creates a connection pool to MySQL.
# pool_pre_ping=True: Tests connection before using it
#                     (avoids "MySQL server has gone away" errors)
# echo=True in debug: Prints every SQL query to console
#                     (very helpful for learning!)
# --------------------------------------------------------------
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,           # Test connection before each use
    pool_recycle=3600,            # Recreate connections after 1 hour
    echo=settings.debug,          # Print SQL queries in debug mode
    connect_args={
        "charset": "utf8mb4"      # Support emojis and all Unicode
    }
)


# --------------------------------------------------------------
# SESSION FACTORY
#
# SessionLocal is NOT a session itself - it's a factory.
# Every time you call SessionLocal(), you get a NEW session.
#
# autocommit=False: We manually call session.commit()
#                   This gives us control over transactions
# autoflush=False:  We manually call session.flush()
#                   Prevents premature writes to DB
# --------------------------------------------------------------
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)


# --------------------------------------------------------------
# BASE CLASS
#
# All our database model classes (User, Session, Message...)
# will inherit from Base.
# Base keeps track of all models so SQLAlchemy can create tables.
# --------------------------------------------------------------
Base = declarative_base()


# --------------------------------------------------------------
# DEPENDENCY INJECTION FUNCTION
#
# FastAPI uses this to automatically manage DB sessions.
# The `yield` keyword makes it a "generator" - FastAPI calls
# next() to get the session, then cleanup after request.
#
# USAGE in routes:
#   def my_route(db: Session = Depends(get_db)):
#       users = db.query(User).all()
# --------------------------------------------------------------
def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a database session.
    
    Usage:
        from fastapi import Depends
        from app.config.database import get_db
        
        @router.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()  # Create a new session
    try:
        yield db          # Give the session to the route function
        db.commit()       # Auto-commit if no errors
    except Exception as e:
        db.rollback()     # Undo any changes if there was an error
        logger.error(f"Database error: {e}")
        raise             # Re-raise the error so FastAPI handles it
    finally:
        db.close()        # Always close the session (free connection)


def create_tables() -> None:
    """
    Creates all database tables defined in our models.
    
    Called once at application startup (in main.py).
    SQLAlchemy reads all classes that inherit from Base
    and creates the corresponding MySQL tables.
    
    IMPORTANT: Models must be imported BEFORE calling this
    so SQLAlchemy knows about them!
    """
    # Import all models here so Base knows about them
    # (circular import safe because we import inside function)
    from app.models import user, session, message, resume, skill, goal
    
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created successfully")


def check_database_connection() -> bool:
    """
    Tests if the database connection is working.
    Called at startup to give early warning if DB is down.
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))  # Simple test query
        logger.info("✅ Database connection successful")
        return True
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False
