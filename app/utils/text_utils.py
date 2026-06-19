# app/utils/text_utils.py
# Text cleaning and helper utilities

import re
from typing import Optional


def clean_text(text: str) -> str:
    """Remove extra whitespace, fix line endings."""
    if not text:
        return ""
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Remove excessive blank lines (more than 2 in a row)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove trailing whitespace from each line
    lines = [line.rstrip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to max_length characters, adding suffix if truncated."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def generate_session_title(first_message: str, max_length: int = 50) -> str:
    """
    Generates a short title for a chat session from the first message.
    
    EXAMPLE:
        Input:  "What programming skills should I learn to become a data scientist?"
        Output: "What programming skills should I learn to..."
    """
    cleaned = clean_text(first_message)
    return truncate_text(cleaned, max_length)


def count_words(text: str) -> int:
    """Returns word count of text."""
    return len(text.split()) if text else 0


def extract_bullet_points(text: str) -> list[str]:
    """
    Extracts bullet points from markdown-style text.
    
    EXAMPLE:
        Input:  "- Python\n- JavaScript\n- SQL"
        Output: ["Python", "JavaScript", "SQL"]
    """
    lines = text.split("\n")
    bullets = []
    for line in lines:
        line = line.strip()
        # Match lines starting with -, *, or •
        if line.startswith(("-", "*", "•")):
            # Remove the bullet character and clean up
            bullet_text = line.lstrip("-*•").strip()
            if bullet_text:
                bullets.append(bullet_text)
    return bullets
