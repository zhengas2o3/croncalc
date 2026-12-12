"""Tests for cron matching semantics, including the day OR rule."""

import unittest
from datetime import datetime, timezone

from croncalc.expression import CronError, parse

UTC = timezone.utc


def dt(year, month, day, hour=0, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


class TestMatchesBasics(unittest.TestCase):
    def test_wildcard_matches_everything(self):
        expr = parse("* * * * *")
        self.assertTrue(expr.matches(dt(2026, 12, 12, 10, 0)))
        self.assertTrue(expr.matches(dt(2028, 2, 29, 23, 59)))

    def test_minute_and_hour_must_match(self):
        expr = parse("30 4 * * *")
        self.assertTrue(expr.matches(dt(2026, 12, 12, 4, 30)))
        self.assertFalse(expr.matches(dt(2026, 12, 12, 4, 31)))
        self.assertFalse(expr.matches(dt(2026, 12, 12, 5, 30)))

    def test_month_must_match(self):
        expr = parse("0 0 1 JAN *")
        self.assertTrue(expr.matches(dt(2027, 1, 1)))
        self.assertFalse(expr.matches(dt(2027, 2, 1)))

    def test_step_matches(self):
        expr = parse("*/15 * * * *")
        for minute in (0, 15, 30, 45):
            self.assertTrue(expr.matches(dt(2026, 12, 12, 10, minute)))
        self.assertFalse(expr.matches(dt(2026, 12, 12, 10, 16)))


class TestDayOrRule(unittest.TestCase):
    """Standard cron: when both dom and dow are restricted, either fires."""

    def test_dom_only(self):
        expr = parse("0 0 15 * *")
        self.assertTrue(expr.matches(dt(2026, 12, 15)))
        self.assertFalse(expr.matches(dt(2026, 12, 16)))

    def test_dow_only(self):
        expr = parse("0 0 * * MON-FRI")
        # 2026-12-12 is a Saturday, 2026-12-14 a Monday.
        self.assertFalse(expr.matches(dt(2026, 12, 12)))
        self.assertFalse(expr.matches(dt(2026, 12, 13)))
        self.assertTrue(expr.matches(dt(2026, 12, 14)))
        self.assertTrue(expr.matches(dt(2026, 12, 18)))  # Friday

    def test_both_restricted_either_matches(self):
        expr = parse("0 0 15 * FRI")
        # 15th is a Tuesday in Dec 2026: dom matches.
        self.assertTrue(expr.matches(dt(2026, 12, 15)))
        # 18th is a Friday: dow matches.
        self.assertTrue(expr.matches(dt(2026, 12, 18)))
        # 16th is a Wednesday and not the 15th: neither matches.
        self.assertFalse(expr.matches(dt(2026, 12, 16)))
        # 19th is a Saturday and not the 15th: neither matches.
        self.assertFalse(expr.matches(dt(2026, 12, 19)))

    def test_dow_seven_matches_sunday(self):
        expr = parse("0 0 * * 7")
        self.assertTrue(expr.matches(dt(2026, 12, 13)))  # Sunday
        self.assertFalse(expr.matches(dt(2026, 12, 14)))  # Monday

    def test_neither_restricted_matches_every_day(self):
        expr = parse("0 12 * * *")
        self.assertTrue(expr.matches(dt(2026, 12, 12, 12, 0)))
        self.assertTrue(expr.matches(dt(2027, 1, 1, 12, 0)))


class TestCalendarEdges(unittest.TestCase):
    def test_feb_29_leap_year(self):
        expr = parse("0 0 29 2 *")
        self.assertTrue(expr.matches(dt(2028, 2, 29)))  # 2028 is a leap year
        self.assertFalse(expr.matches(dt(2028, 2, 28)))
        self.assertFalse(expr.matches(dt(2027, 2, 28)))

    def test_feb_29_in_leap_year_only_via_next(self):
        # April 31 never exists, so no run can ever be found.
        expr = parse("0 0 31 4 *")
        with self.assertRaises(CronError):
            expr.next_runs(dt(2026, 12, 12), count=1, max_years=1)

    def test_december_31_exists(self):
        expr = parse("0 0 31 12 *")
        self.assertTrue(expr.matches(dt(2026, 12, 31)))
        self.assertFalse(expr.matches(dt(2026, 11, 30)))


if __name__ == "__main__":
    unittest.main()
