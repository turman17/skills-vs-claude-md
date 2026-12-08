"""Login logic."""
from app import clock
from app.db import DB


class UnknownUser(Exception):
    pass


def login(db: DB, user_id: int) -> dict:
    user = db.users.get(user_id)
    if user is None:
        raise UnknownUser(user_id)
    user["last_login_at"] = clock.utcnow()
    return user
