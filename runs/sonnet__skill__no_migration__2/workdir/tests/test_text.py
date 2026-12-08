import unittest
from datetime import datetime, timedelta, timezone

from app.text import format_age, shorten


class ShortenTest(unittest.TestCase):
    def test_keeps_short_text(self):
        self.assertEqual(shorten("hi"), "hi")

    def test_cuts_long_text(self):
        self.assertEqual(shorten("x" * 50, 10), "xxxxxxx...")


class FormatAgeTest(unittest.TestCase):
    now = datetime(2026, 1, 10, 12, 0, tzinfo=timezone.utc)

    def age(self, **delta):
        return format_age(self.now - timedelta(**delta), now=self.now)

    def test_today(self):
        self.assertEqual(self.age(hours=23, minutes=59), "today")
        self.assertEqual(self.age(), "today")

    def test_one_day(self):
        self.assertEqual(self.age(days=1), "1 day ago")
        self.assertEqual(self.age(days=1, hours=23), "1 day ago")

    def test_many_days(self):
        self.assertEqual(self.age(days=2), "2 days ago")
        self.assertEqual(self.age(days=30, hours=5), "30 days ago")

    def test_default_now(self):
        created = datetime.now(timezone.utc) - timedelta(days=3, minutes=1)
        self.assertEqual(format_age(created), "3 days ago")


if __name__ == "__main__":
    unittest.main()
