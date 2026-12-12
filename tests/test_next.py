"""Tests for next-run calculation.

Reference weekdays were verified with the `date` command:
2026-12-12 Sat, 2026-12-13 Sun, 2026-12-14 Mon, 2026-12-15 Tue,
2026-12-16 Wed, 2026-12-18 Fri, 2027-01-01 Fri, 2028-02-29 Tue.
"""

import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from croncalc.expression import CronError, parse

UTC = timezone.utc
SHANGHAI = ZoneInfo("Asia/Shanghai")


def utc(year, month, day, hour=0, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


def shanghai(year, month, day, hour=0, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=SHANGHAI)


class TestNextWeekdays(unittest.TestCase):
    def test_weekday_mornings_from_saturday(self):
        # 2026-12-12 is a Saturday, so the next weekday 09:00 is Monday.
        expr = parse("0 9 * * MON-FRI")
        runs = expr.next_runs(shanghai(2026, 12, 12, 10, 0), count=3)
        self.assertEqual(runs, [
            shanghai(2026, 12, 14, 9, 0),
            shanghai(2026, 12, 15, 9, 0),
            shanghai(2026, 12, 16, 9, 0),
        ])

    def test_next_sunday(self):
        expr = parse("0 0 * * 0")
        runs = expr.next_runs(utc(2026, 12, 12, 10, 0), count=2)
        self.assertEqual(runs, [utc(2026, 12, 13), utc(2026, 12, 20)])

    def test_strictly_after_start(self):
        # A run exactly at the start time is NOT returned; the next one is.
        expr = parse("*/15 * * * *")
        runs = expr.next_runs(utc(2026, 12, 12, 10, 0), count=3)
        self.assertEqual(runs, [
            utc(2026, 12, 12, 10, 15),
            utc(2026, 12, 12, 10, 30),
            utc(2026, 12, 12, 10, 45),
        ])

    def test_next_run_single(self):
        expr = parse("0 12 15 * *")
        self.assertEqual(expr.next_run(utc(2026, 12, 12)),
                         utc(2026, 12, 15, 12, 0))

    def test_daily_midnight_rollover(self):
        expr = parse("0 0 * * *")
        self.assertEqual(expr.next_run(utc(2026, 12, 12, 10, 0)),
                         utc(2026, 12, 13, 0, 0))


class TestNextMonthlyYearly(unittest.TestCase):
    def test_first_of_month(self):
        expr = parse("0 0 1 * *")
        self.assertEqual(expr.next_run(utc(2026, 12, 12)),
                         utc(2027, 1, 1))

    def test_monthly_shortcut(self):
        self.assertEqual(parse("@monthly").next_run(utc(2026, 12, 12)),
                         utc(2027, 1, 1))

    def test_yearly_shortcut(self):
        self.assertEqual(parse("@yearly").next_run(utc(2026, 12, 12)),
                         utc(2027, 1, 1))

    def test_february_only(self):
        expr = parse("0 0 * 2 *")
        self.assertEqual(expr.next_run(utc(2026, 12, 12)),
                         utc(2027, 2, 1))

    def test_last_day_of_month_31(self):
        expr = parse("0 0 31 * *")
        runs = expr.next_runs(utc(2026, 12, 12), count=2)
        # December has 31 days; January has 31; February is skipped.
        self.assertEqual(runs, [utc(2026, 12, 31), utc(2027, 1, 31)])

    def test_feb_29_leap_year(self):
        expr = parse("0 0 29 2 *")
        self.assertEqual(expr.next_run(utc(2026, 12, 12)),
                         utc(2028, 2, 29))

    def test_feb_29_with_time(self):
        expr = parse("30 2 29 2 *")
        self.assertEqual(expr.next_run(utc(2026, 12, 12)),
                         utc(2028, 2, 29, 2, 30))


class TestNextOrRule(unittest.TestCase):
    def test_dom_or_dow_whichever_first(self):
        # 15th (Tue) comes before the next Friday (18th).
        expr = parse("0 0 15 * FRI")
        runs = expr.next_runs(utc(2026, 12, 11, 10, 0), count=2)
        self.assertEqual(runs, [utc(2026, 12, 15), utc(2026, 12, 18)])


class TestNextTimezones(unittest.TestCase):
    def test_utc_deterministic(self):
        expr = parse("0 0 * * *")
        runs = expr.next_runs(utc(2026, 12, 12, 10, 0), count=3)
        self.assertEqual(runs, [
            utc(2026, 12, 13), utc(2026, 12, 14), utc(2026, 12, 15),
        ])

    def test_shanghai_wall_clock(self):
        # Same wall-clock schedule in Asia/Shanghai; the tz is preserved.
        expr = parse("0 9 * * MON-FRI")
        runs = expr.next_runs(shanghai(2026, 12, 12, 10, 0), count=1)
        self.assertEqual(runs[0], shanghai(2026, 12, 14, 9, 0))
        self.assertEqual(str(runs[0].tzinfo), "Asia/Shanghai")

    def test_london_wall_clock(self):
        expr = parse("0 8 * * *")
        london = ZoneInfo("Europe/London")
        start = datetime(2026, 12, 12, 10, 0, tzinfo=london)
        run = parse("0 8 * * *").next_run(start)
        self.assertEqual(run, datetime(2026, 12, 13, 8, 0, tzinfo=london))

    def test_hourly_steps(self):
        expr = parse("0 */6 * * *")
        runs = expr.next_runs(utc(2026, 12, 12, 10, 0), count=3)
        self.assertEqual(runs, [
            utc(2026, 12, 12, 12, 0),
            utc(2026, 12, 12, 18, 0),
            utc(2026, 12, 13, 0, 0),
        ])


class TestNextErrors(unittest.TestCase):
    def test_impossible_date_raises(self):
        expr = parse("0 0 31 4 *")
        with self.assertRaises(CronError):
            expr.next_runs(utc(2026, 12, 12), count=1, max_years=1)

    def test_count_must_be_positive(self):
        with self.assertRaises(ValueError):
            parse("* * * * *").next_runs(utc(2026, 12, 12), count=0)


if __name__ == "__main__":
    unittest.main()
