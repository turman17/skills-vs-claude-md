import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from app.text import format_age, shorten

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)


class ShortenTest(unittest.TestCase):
    def test_keeps_short_text(self):
        self.assertEqual(shorten("hi"), "hi")

    def test_cuts_long_text(self):
        self.assertEqual(shorten("x" * 50, 10), "xxxxxxx...")


class FormatAgeTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch("app.clock.utcnow", return_value=NOW)
        patcher.start()
        self.addCleanup(patcher.stop)

    def age(self, delta):
        return format_age(NOW - delta)

    def test_same_moment_is_today(self):
        self.assertEqual(self.age(timedelta(0)), "today")

    def test_under_one_day_is_today(self):
        self.assertEqual(self.age(timedelta(hours=23, minutes=59)), "today")

    def test_exactly_one_day(self):
        self.assertEqual(self.age(timedelta(days=1)), "1 day ago")

    def test_partial_day_past_one_rounds_down(self):
        self.assertEqual(self.age(timedelta(days=1, hours=23)), "1 day ago")

    def test_several_days(self):
        self.assertEqual(self.age(timedelta(days=5)), "5 days ago")

    def test_many_days(self):
        self.assertEqual(self.age(timedelta(days=400)), "400 days ago")

    def test_non_utc_timezone(self):
        created = datetime(2026, 12, 7, 12, 0, tzinfo=timezone(timedelta(hours=5)))
        self.assertEqual(format_age(created), "1 day ago")


if __name__ == "__main__":
    unittest.main()
