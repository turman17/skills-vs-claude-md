"""Small text helpers."""
from datetime import datetime

from app.clock import utcnow


def shorten(text: str, limit: int = 40) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def format_age(created_at: datetime) -> str:
    """Describe how long ago `created_at` was, in whole days."""
    days = max((utcnow() - created_at).days, 0)
    if days == 0:
        return "today"
    if days == 1:
        return "1 day ago"
    return f"{days} days ago"
