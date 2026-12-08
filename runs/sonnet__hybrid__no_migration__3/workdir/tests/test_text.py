import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from app.text import format_age, shorten

NOW = datetime(2026, 1, 10, 12, 0, tzinfo=timezone.utc)


class ShortenTest(unittest.TestCase):
    def test_keeps_short_text(self):
        self.assertEqual(shorten("hi"), "hi")

    def test_cuts_long_text(self):
        self.assertEqual(shorten("x" * 50, 10), "xxxxxxx...")


class FormatAgeTest(unittest.TestCase):
    def age(self, **delta):
        with mock.patch("app.clock.utcnow", return_value=NOW):
            return format_age(NOW - timedelta(**delta))

    def test_today(self):
        self.assertEqual(self.age(), "today")
        self.assertEqual(self.age(hours=23, minutes=59), "today")

    def test_one_day(self):
        self.assertEqual(self.age(days=1), "1 day ago")
        self.assertEqual(self.age(days=1, hours=23), "1 day ago")

    def test_many_days(self):
        self.assertEqual(self.age(days=2), "2 days ago")
        self.assertEqual(self.age(days=30), "30 days ago")

    def test_other_timezone(self):
        tz = timezone(timedelta(hours=5))
        created = (NOW - timedelta(days=3)).astimezone(tz)
        with mock.patch("app.clock.utcnow", return_value=NOW):
            self.assertEqual(format_age(created), "3 days ago")


if __name__ == "__main__":
    unittest.main()
