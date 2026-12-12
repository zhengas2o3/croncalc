"""Tests for plain-English descriptions."""

import unittest

from croncalc.describe import describe
from croncalc.expression import parse


def described(expression):
    return describe(parse(expression))


class TestDescribeTime(unittest.TestCase):
    def test_every_minute(self):
        self.assertEqual(described("* * * * *"), "Every minute")

    def test_every_15_minutes(self):
        self.assertEqual(described("*/15 * * * *"), "Every 15 minutes")

    def test_fixed_time(self):
        self.assertEqual(described("30 4 * * *"), "At 04:30")

    def test_hourly_shortcut(self):
        self.assertEqual(described("@hourly"),
                         "At minute 00 of every hour")

    def test_daily_shortcut(self):
        self.assertEqual(described("@daily"), "At 00:00")

    def test_every_6_hours(self):
        self.assertEqual(described("0 */6 * * *"), "Every 6 hours")

    def test_minute_of_every_hour(self):
        self.assertEqual(described("5 * * * *"),
                         "At minute 05 of every hour")

    def test_multiple_hours(self):
        self.assertEqual(described("30 2,14 * * *"), "At 02:30 and 14:30")


class TestDescribeDays(unittest.TestCase):
    def test_weekday_range(self):
        self.assertEqual(described("0 9 * * MON-FRI"),
                         "At 09:00, on Monday through Friday")

    def test_single_weekday(self):
        self.assertEqual(described("0 0 * * 0"), "At 00:00, on Sunday")

    def test_weekday_list(self):
        self.assertEqual(described("0 0 * * MON,WED,FRI"),
                         "At 00:00, on Monday, Wednesday and Friday")

    def test_day_of_month(self):
        self.assertEqual(described("0 0 1 * *"),
                         "At 00:00, on the 1st of the month")

    def test_day_of_month_range(self):
        self.assertEqual(described("0 12 1-15 * *"),
                         "At 12:00, on the 1st through the 15th of the month")

    def test_day_of_month_list(self):
        self.assertEqual(described("0 0 1,15 * *"),
                         "At 00:00, on the 1st and the 15th of the month")

    def test_both_dom_and_dow_notes_or_rule(self):
        text = described("0 0 15 * FRI")
        self.assertEqual(
            text,
            "At 00:00, on the 15th of the month or on Friday "
            "(either date rule triggers a run)",
        )


class TestDescribeMonths(unittest.TestCase):
    def test_month_name(self):
        self.assertEqual(described("0 0 1 JAN *"),
                         "At 00:00, in January, on the 1st of the month")

    def test_leap_day(self):
        self.assertEqual(described("30 2 29 2 *"),
                         "At 02:30, in February, on the 29th of the month")

    def test_month_range(self):
        self.assertEqual(described("0 0 1 MAR-JUN *"),
                         "At 00:00, in March through June, "
                         "on the 1st of the month")


if __name__ == "__main__":
    unittest.main()
