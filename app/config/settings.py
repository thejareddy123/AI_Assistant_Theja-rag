# ==============================================================
# app/config/settings.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Instead of reading os.environ everywhere in your code,
#   we load all settings ONCE here and import `settings`
#   anywhere we need config values.
#
#   Think of it as the "single source of truth" for all config.
#
# HOW IT CONNECTS:
#   .env file → Settings class → imported by database.py,
#   services, providers, RAG modules
#
# BEGINNER TIP:
#   pydantic-settings automatically reads from .env file.
#   If a variable is missing, it raises a clear error.
# ==============================================================

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache  # Ensures settings loaded only once


class Settings(BaseSettings):
    """
    All application settings loaded from .env file.
    
    BaseSettings automatically:
    1. Reads values from .env file
    2. Validates types (str, int, float, bool)
    3. Raises clear errors if required values are missing
    """
    
    # ----------------------------------------------------------
    # OPENAI SETTINGS
    # ----------------------------------------------------------
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o-mini")
    openai_embedding_model: str = Field(default="text-embedding-3-small")
    openai_max_tokens: int = Field(default=2000)
    openai_temperature: float = Field(default=0.7)
    
    # ----------------------------------------------------------
    # DATABASE SETTINGS
    # ----------------------------------------------------------
    database_url: str = Field(..., description="Full MySQL connection URL")
    db_host: str = Field(default="localhost")
    db_port: int = Field(default=3306)
    db_user: str = Field(default="root")
    db_password: str = Field(default="")
    db_name: str = Field(default="career_assistant_db")
    
    # ----------------------------------------------------------
    # APPLICATION SETTINGS
    # ----------------------------------------------------------
    app_name: str = Field(default="AI Career Assistant")
    app_version: str = Field(default="1.0.0")
    debug: bool = Field(default=True)
    secret_key: str = Field(default="change-me-in-production")
    
    # ----------------------------------------------------------
    # FILE UPLOAD SETTINGS
    # ----------------------------------------------------------
    upload_dir: str = Field(default="uploads")
    max_file_size_mb: int = Field(default=10)
    allowed_extensions: str = Field(default="pdf,txt,docx")
    
    # ----------------------------------------------------------
    # CHROMADB SETTINGS
    # ----------------------------------------------------------
    chroma_db_dir: str = Field(default="chroma_db")
    chroma_collection_name: str = Field(default="resume_embeddings")
    
    # ----------------------------------------------------------
    # RAG SETTINGS
    # ----------------------------------------------------------
    chunk_size: int = Field(default=1000)
    chunk_overlap: int = Field(default=200)
    retriever_k: int = Field(default=4)
    
    # ----------------------------------------------------------
    # HELPER PROPERTIES
    # These are computed from other settings (not in .env)
    # ----------------------------------------------------------
    
    @property
    def allowed_extensions_list(self) -> list[str]:
        """Convert 'pdf,txt,docx' string to ['pdf', 'txt', 'docx'] list"""
        return [ext.strip() for ext in self.allowed_extensions.split(",")]
    
    @property
    def max_file_size_bytes(self) -> int:
        """Convert MB to bytes for file size validation"""
        return self.max_file_size_mb * 1024 * 1024
    
    class Config:
        """Tell pydantic-settings WHERE to read the .env file"""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False  # OPENAI_API_KEY and openai_api_key both work


# --------------------------------------------------------------
# @lru_cache EXPLANATION FOR BEGINNERS:
#   Without cache: get_settings() creates a NEW Settings object
#                  every time it's called (re-reads .env each time)
#   With cache:    get_settings() reads .env ONCE, then returns
#                  the same object every time = much faster
# --------------------------------------------------------------
@lru_cache()
def get_settings() -> Settings:
    """
    Returns the Settings singleton.
    Called with get_settings() wherever config is needed.
    """
    return Settings()


# Create a module-level instance for easy importing
# Usage in other files: from app.config.settings import settings
settings = get_settings()
