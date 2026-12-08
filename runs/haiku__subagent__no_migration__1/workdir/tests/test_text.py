import unittest
from datetime import timedelta, timezone

from app.clock import utcnow
from app.text import format_age, shorten


class ShortenTest(unittest.TestCase):
    def test_keeps_short_text(self):
        self.assertEqual(shorten("hi"), "hi")

    def test_cuts_long_text(self):
        self.assertEqual(shorten("x" * 50, 10), "xxxxxxx...")


class FormatAgeTest(unittest.TestCase):
    def test_just_created_is_today(self):
        self.assertEqual(format_age(utcnow()), "today")

    def test_less_than_a_day_old_is_today(self):
        self.assertEqual(format_age(utcnow() - timedelta(hours=23)), "today")

    def test_one_day_old(self):
        self.assertEqual(format_age(utcnow() - timedelta(days=1)), "1 day ago")

    def test_one_day_and_a_bit_is_still_one_day(self):
        self.assertEqual(
            format_age(utcnow() - timedelta(days=1, hours=23)), "1 day ago"
        )

    def test_many_days_old(self):
        self.assertEqual(format_age(utcnow() - timedelta(days=2)), "2 days ago")
        self.assertEqual(format_age(utcnow() - timedelta(days=30)), "30 days ago")

    def test_accepts_non_utc_aware_datetimes(self):
        tz = timezone(timedelta(hours=-5))
        created_at = (utcnow() - timedelta(days=3)).astimezone(tz)
        self.assertEqual(format_age(created_at), "3 days ago")

    def test_future_timestamp_is_today(self):
        self.assertEqual(format_age(utcnow() + timedelta(hours=1)), "today")


if __name__ == "__main__":
    unittest.main()
