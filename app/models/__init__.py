# app/models/__init__.py
# Import all models here so SQLAlchemy can find them when creating tables
from app.models.user import User
from app.models.session import ChatSession
from app.models.message import Message
from app.models.resume import Resume
from app.models.skill import Skill
from app.models.goal import Goal
