"""Small text helpers."""

from datetime import datetime, timezone


def shorten(text: str, limit: int = 40) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def format_age(created_at: datetime, now: datetime | None = None) -> str:
    """Describe how old a timezone-aware datetime is, in whole days."""
    if now is None:
        now = datetime.now(timezone.utc)
    days = (now - created_at).days
    if days < 1:
        return "today"
    if days == 1:
        return "1 day ago"
    return f"{days} days ago"
