import unittest
from datetime import datetime, timezone
from unittest import mock

from app import clock
from app.auth import UnknownUser, login
from app.db import DB


class LoginTest(unittest.TestCase):
    def setUp(self):
        self.db = DB()
        self.db.add_user(1, "a@example.com")

    def test_new_user_has_no_last_login(self):
        self.assertIsNone(self.db.users[1]["last_login_at"])

    def test_login_sets_last_login_at(self):
        now = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
        with mock.patch.object(clock, "utcnow", return_value=now):
            user = login(self.db, 1)
        self.assertEqual(user["last_login_at"], now)
        self.assertEqual(self.db.users[1]["last_login_at"], now)

    def test_each_login_updates_last_login_at(self):
        first = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
        second = datetime(2026, 12, 8, 13, 0, tzinfo=timezone.utc)
        with mock.patch.object(clock, "utcnow", return_value=first):
            login(self.db, 1)
        with mock.patch.object(clock, "utcnow", return_value=second):
            login(self.db, 1)
        self.assertEqual(self.db.users[1]["last_login_at"], second)

    def test_unknown_user_is_not_stamped(self):
        with self.assertRaises(UnknownUser):
            login(self.db, 99)
        self.assertNotIn(99, self.db.users)


if __name__ == "__main__":
    unittest.main()
