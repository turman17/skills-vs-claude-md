"""Tiny in-memory stand-in for the real database layer."""


class DB:
    def __init__(self):
        self.users: dict[int, dict] = {}

    def add_user(self, user_id: int, email: str) -> None:
        self.users[user_id] = {"id": user_id, "email": email, "last_login_at": None}
