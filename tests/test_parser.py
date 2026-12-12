"""Tests for cron expression parsing."""

import unittest

from croncalc.expression import CronError, parse


class TestParseBasics(unittest.TestCase):
    def test_wildcard(self):
        expr = parse("* * * * *")
        self.assertEqual(expr.minutes, frozenset(range(0, 60)))
        self.assertEqual(expr.hours, frozenset(range(0, 24)))
        self.assertEqual(expr.days_of_month, frozenset(range(1, 32)))
        self.assertEqual(expr.months, frozenset(range(1, 13)))
        self.assertEqual(expr.days_of_week, frozenset(range(0, 7)))

    def test_single_values(self):
        expr = parse("30 4 15 6 3")
        self.assertEqual(expr.minutes, frozenset({30}))
        self.assertEqual(expr.hours, frozenset({4}))
        self.assertEqual(expr.days_of_month, frozenset({15}))
        self.assertEqual(expr.months, frozenset({6}))
        self.assertEqual(expr.days_of_week, frozenset({3}))

    def test_ranges(self):
        expr = parse("0 9-17 * * 1-5")
        self.assertEqual(expr.hours, frozenset(range(9, 18)))
        self.assertEqual(expr.days_of_week, frozenset(range(1, 6)))

    def test_steps(self):
        expr = parse("*/15 * * * *")
        self.assertEqual(expr.minutes, frozenset({0, 15, 30, 45}))
        expr = parse("2-30/5 * * * *")
        self.assertEqual(expr.minutes, frozenset({2, 7, 12, 17, 22, 27}))

    def test_step_from_value(self):
        expr = parse("0 0/6 * * *")
        self.assertEqual(expr.hours, frozenset({0, 6, 12, 18}))

    def test_lists(self):
        expr = parse("0 0 * * 1,3,5")
        self.assertEqual(expr.days_of_week, frozenset({1, 3, 5}))
        expr = parse("0,30 * * * *")
        self.assertEqual(expr.minutes, frozenset({0, 30}))

    def test_mixed_list(self):
        expr = parse("0 8,12,18 * * *")
        self.assertEqual(expr.hours, frozenset({8, 12, 18}))

    def test_month_names(self):
        expr = parse("0 0 1 JAN,APR,JUL *")
        self.assertEqual(expr.months, frozenset({1, 4, 7}))

    def test_month_names_case_insensitive(self):
        expr = parse("0 0 1 jan-dec *")
        self.assertEqual(expr.months, frozenset(range(1, 13)))

    def test_month_name_range(self):
        expr = parse("0 0 * MAR-JUN *")
        self.assertEqual(expr.months, frozenset({3, 4, 5, 6}))

    def test_dow_names(self):
        expr = parse("0 9 * * MON-FRI")
        self.assertEqual(expr.days_of_week, frozenset({1, 2, 3, 4, 5}))

    def test_dow_names_case_insensitive(self):
        expr = parse("0 0 * * sun,sat")
        self.assertEqual(expr.days_of_week, frozenset({0, 6}))

    def test_dow_seven_is_sunday(self):
        expr = parse("0 0 * * 7")
        self.assertEqual(expr.days_of_week, frozenset({0}))

    def test_dow_range_to_seven(self):
        expr = parse("0 0 * * 5-7")
        self.assertEqual(expr.days_of_week, frozenset({5, 6, 0}))


class TestParseShortcuts(unittest.TestCase):
    def test_yearly(self):
        expr = parse("@yearly")
        self.assertEqual((expr.minutes, expr.hours, expr.days_of_month,
                          expr.months),
                         (frozenset({0}), frozenset({0}), frozenset({1}),
                          frozenset({1})))

    def test_annually_same_as_yearly(self):
        self.assertEqual(parse("@annually").source, "@annually")
        self.assertEqual(parse("@annually").months, frozenset({1}))

    def test_monthly(self):
        expr = parse("@monthly")
        self.assertEqual(expr.days_of_month, frozenset({1}))
        self.assertEqual(expr.months, frozenset(range(1, 13)))

    def test_weekly(self):
        self.assertEqual(parse("@weekly").days_of_week, frozenset({0}))

    def test_daily_and_midnight(self):
        for shortcut in ("@daily", "@midnight"):
            expr = parse(shortcut)
            self.assertEqual(expr.minutes, frozenset({0}))
            self.assertEqual(expr.hours, frozenset({0}))

    def test_hourly(self):
        expr = parse("@hourly")
        self.assertEqual(expr.minutes, frozenset({0}))
        self.assertEqual(expr.hours, frozenset(range(0, 24)))

    def test_shortcut_case_insensitive(self):
        self.assertEqual(parse("@DAILY").hours, frozenset({0}))


class TestParseErrors(unittest.TestCase):
    def assert_invalid(self, expression):
        with self.assertRaises(CronError):
            parse(expression)

    def test_empty(self):
        self.assert_invalid("")
        self.assert_invalid("   ")

    def test_wrong_field_count(self):
        self.assert_invalid("* * * *")
        self.assert_invalid("* * * * * *")
        self.assert_invalid("0 0")

    def test_minute_out_of_range(self):
        self.assert_invalid("60 * * * *")
        self.assert_invalid("-1 * * * *")

    def test_hour_out_of_range(self):
        self.assert_invalid("0 24 * * *")

    def test_dom_out_of_range(self):
        self.assert_invalid("0 0 0 * *")
        self.assert_invalid("0 0 32 * *")

    def test_month_out_of_range(self):
        self.assert_invalid("0 0 * 0 *")
        self.assert_invalid("0 0 * 13 *")

    def test_dow_out_of_range(self):
        self.assert_invalid("0 0 * * 8")

    def test_step_zero(self):
        self.assert_invalid("*/0 * * * *")
        self.assert_invalid("0 0 * * */0")

    def test_bad_month_name(self):
        self.assert_invalid("0 0 * FOO *")

    def test_bad_dow_name(self):
        self.assert_invalid("0 0 * * FUNDAY")

    def test_bad_number(self):
        self.assert_invalid("xx * * * *")

    def test_reversed_range(self):
        self.assert_invalid("5-1 * * * *")

    def test_unknown_shortcut(self):
        self.assert_invalid("@reboot")
        self.assert_invalid("@everyday")

    def test_shortcut_with_extra_fields(self):
        self.assert_invalid("@daily * * * *")

    def test_question_mark_not_supported(self):
        self.assert_invalid("0 0 ? * *")

    def test_error_message_mentions_field(self):
        with self.assertRaises(CronError) as ctx:
            parse("0 0 * 13 *")
        self.assertIn("month", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
