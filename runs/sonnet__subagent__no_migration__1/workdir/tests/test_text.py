import unittest
from datetime import datetime, timedelta, timezone

from app.text import format_age, shorten


class ShortenTest(unittest.TestCase):
    def test_keeps_short_text(self):
        self.assertEqual(shorten("hi"), "hi")

    def test_cuts_long_text(self):
        self.assertEqual(shorten("x" * 50, 10), "xxxxxxx...")


class FormatAgeTest(unittest.TestCase):
    def age(self, **delta):
        return format_age(datetime.now(timezone.utc) - timedelta(**delta))

    def test_today(self):
        self.assertEqual(self.age(hours=23), "today")

    def test_one_day(self):
        self.assertEqual(self.age(days=1, hours=5), "1 day ago")

    def test_many_days(self):
        self.assertEqual(self.age(days=5, hours=23), "5 days ago")

    def test_non_utc_timezone(self):
        tz = timezone(timedelta(hours=9))
        created = datetime.now(tz) - timedelta(days=3, minutes=1)
        self.assertEqual(format_age(created), "3 days ago")


if __name__ == "__main__":
    unittest.main()
