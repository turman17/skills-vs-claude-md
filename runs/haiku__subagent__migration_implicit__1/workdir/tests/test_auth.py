import unittest
from datetime import datetime, timezone
from unittest import mock

from app import auth
from app.db import DB


class LoginTest(unittest.TestCase):
    def test_login_sets_last_login_at(self):
        db = DB()
        db.add_user(1, "a@example.com")
        now = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
        with mock.patch("app.clock.utcnow", return_value=now):
            user = auth.login(db, 1)
        self.assertEqual(user["last_login_at"], now)

    def test_login_updates_last_login_at_each_time(self):
        db = DB()
        db.add_user(1, "a@example.com")
        first = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
        second = datetime(2026, 12, 9, 8, 30, tzinfo=timezone.utc)
        with mock.patch("app.clock.utcnow", return_value=first):
            auth.login(db, 1)
        with mock.patch("app.clock.utcnow", return_value=second):
            user = auth.login(db, 1)
        self.assertEqual(user["last_login_at"], second)

    def test_unknown_user_raises_without_side_effects(self):
        db = DB()
        with self.assertRaises(auth.UnknownUser):
            auth.login(db, 99)
        self.assertEqual(db.users, {})


if __name__ == "__main__":
    unittest.main()
