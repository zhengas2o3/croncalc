"""CLI smoke tests: run `python -m croncalc` as a subprocess."""

import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "croncalc", *args],
        cwd=ROOT, capture_output=True, text=True, timeout=30,
    )


class TestCliNext(unittest.TestCase):
    def test_next_weekday_mornings(self):
        result = run_cli(
            "next", "0 9 * * MON-FRI",
            "--from", "2026-12-12 10:00", "--tz", "Asia/Shanghai",
            "--count", "3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (
            "2026-12-14 09:00 Mon\n"
            "2026-12-15 09:00 Tue\n"
            "2026-12-16 09:00 Wed\n"
        ))

    def test_next_default_count_is_five(self):
        result = run_cli(
            "next", "0 0 * * *",
            "--from", "2026-12-12 10:00", "--tz", "UTC")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.strip().splitlines()), 5)

    def test_next_invalid_expression(self):
        result = run_cli("next", "0 0 * 13 *")
        self.assertEqual(result.returncode, 1)
        self.assertIn("month", result.stderr)

    def test_next_bad_datetime(self):
        result = run_cli("next", "* * * * *", "--from", "not-a-date")
        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid datetime", result.stderr)

    def test_next_unknown_timezone(self):
        result = run_cli("next", "* * * * *", "--tz", "Mars/Olympus")
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown timezone", result.stderr)


class TestCliDescribe(unittest.TestCase):
    def test_describe(self):
        result = run_cli("describe", "0 9 * * MON-FRI")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(),
                         "At 09:00, on Monday through Friday")

    def test_describe_shortcut(self):
        result = run_cli("describe", "@hourly")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(),
                         "At minute 00 of every hour")


class TestCliValidate(unittest.TestCase):
    def test_valid(self):
        result = run_cli("validate", "*/15 * * * *")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "OK: */15 * * * *")

    def test_invalid(self):
        result = run_cli("validate", "*/0 * * * *")
        self.assertEqual(result.returncode, 1)
        self.assertIn("step must be at least 1", result.stderr)


class TestCliMatches(unittest.TestCase):
    def test_yes(self):
        result = run_cli("matches", "0 9 * * MON-FRI",
                         "--at", "2026-12-14 09:00", "--tz", "UTC")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "yes")

    def test_no(self):
        result = run_cli("matches", "0 9 * * MON-FRI",
                         "--at", "2026-12-12 09:00", "--tz", "UTC")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.strip(), "no")

    def test_invalid_expression_exit_code_2(self):
        result = run_cli("matches", "0 0 * 13 *", "--at", "2026-12-12 09:00")
        self.assertEqual(result.returncode, 2)
        self.assertIn("month", result.stderr)


class TestCliMisc(unittest.TestCase):
    def test_help(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("next", result.stdout)

    def test_module_entrypoint(self):
        result = subprocess.run(
            [sys.executable, "-m", "croncalc", "describe", "* * * * *"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "Every minute")


if __name__ == "__main__":
    unittest.main()
