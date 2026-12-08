"""Login logic."""
from datetime import datetime, timezone

from app.db import DB


class UnknownUser(Exception):
    pass


def login(db: DB, user_id: int) -> dict:
    user = db.users.get(user_id)
    if user is None:
        raise UnknownUser(user_id)
    user["last_login_at"] = datetime.now(timezone.utc)
    return user
