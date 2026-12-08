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
        patcher = mock.patch("app.text.utcnow", return_value=NOW)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_same_moment_is_today(self):
        self.assertEqual(format_age(NOW), "today")

    def test_under_one_day_is_today(self):
        self.assertEqual(format_age(NOW - timedelta(hours=23, minutes=59)), "today")

    def test_future_timestamp_is_today(self):
        self.assertEqual(format_age(NOW + timedelta(hours=1)), "today")

    def test_exactly_one_day(self):
        self.assertEqual(format_age(NOW - timedelta(days=1)), "1 day ago")

    def test_one_day_and_a_bit_is_still_one_day(self):
        self.assertEqual(format_age(NOW - timedelta(days=1, hours=5)), "1 day ago")

    def test_many_days(self):
        self.assertEqual(format_age(NOW - timedelta(days=30)), "30 days ago")

    def test_whole_days_round_down(self):
        self.assertEqual(format_age(NOW - timedelta(days=3, hours=23)), "3 days ago")

    def test_non_utc_timezone(self):
        created = datetime(2026, 12, 6, 7, 0, tzinfo=timezone(timedelta(hours=-5)))
        self.assertEqual(format_age(created), "2 days ago")


if __name__ == "__main__":
    unittest.main()
