import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from app.text import format_age, shorten

NOW = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)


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

    def test_just_created_is_today(self):
        self.assertEqual(format_age(NOW), "today")

    def test_under_one_day_is_today(self):
        self.assertEqual(format_age(NOW - timedelta(hours=23, minutes=59)), "today")

    def test_exactly_one_day_is_one_day_ago(self):
        self.assertEqual(format_age(NOW - timedelta(days=1)), "1 day ago")

    def test_partial_day_past_one_rounds_down(self):
        self.assertEqual(format_age(NOW - timedelta(days=1, hours=23)), "1 day ago")

    def test_multiple_days(self):
        self.assertEqual(format_age(NOW - timedelta(days=5)), "5 days ago")

    def test_whole_days_round_down(self):
        self.assertEqual(format_age(NOW - timedelta(days=3, hours=20)), "3 days ago")

    def test_non_utc_aware_datetime(self):
        tz = timezone(timedelta(hours=-5))
        created_at = (NOW - timedelta(days=2)).astimezone(tz)
        self.assertEqual(format_age(created_at), "2 days ago")


if __name__ == "__main__":
    unittest.main()
