"""Small text helpers."""
from datetime import datetime, timedelta

from app import clock


def shorten(text: str, limit: int = 40) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def format_age(created_at: datetime) -> str:
    age = clock.utcnow() - created_at
    if age < timedelta(days=1):
        return "today"
    days = age.days
    if days == 1:
        return "1 day ago"
    return f"{days} days ago"
