"""Cron expression parsing, matching and next-run calculation.

Pure Python standard library. Supports the standard 5-field format
``minute hour day-of-month month day-of-week`` plus the shortcuts
``@yearly``, ``@annually``, ``@monthly``, ``@weekly``, ``@daily``,
``@midnight`` and ``@hourly``.

Day-of-month vs day-of-week follows the classic cron OR rule: when both
fields are restricted, a run fires when *either* matches; when only one
is restricted, that one decides; when neither is restricted, every day
matches.
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta

__all__ = ["CronError", "CronExpression", "parse", "SHORTCUTS"]

SHORTCUTS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}

MONTH_NAMES = {
    name: number
    for number, name in enumerate(
        ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
         "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"],
        start=1,
    )
}

DOW_NAMES = {
    name: number
    for number, name in enumerate(
        ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    )
}

# (field name, minimum, maximum, name table or None)
_FIELD_SPECS = [
    ("minute", 0, 59, None),
    ("hour", 0, 23, None),
    ("day of month", 1, 31, None),
    ("month", 1, 12, MONTH_NAMES),
    ("day of week", 0, 7, DOW_NAMES),
]


class CronError(ValueError):
    """Raised when a cron expression cannot be parsed or has no next run."""


def _parse_value(token, field_name, low, high, names):
    """Parse one atom of a field: a number or a (case-insensitive) name."""
    if names is not None:
        named = names.get(token.upper())
        if named is not None:
            return named
    try:
        value = int(token, 10)
    except ValueError:
        if names is not None:
            valid = ", ".join(sorted(names))
            raise CronError(
                "invalid %s value %r (expected %d-%d or one of %s)"
                % (field_name, token, low, high, valid)
            ) from None
        raise CronError(
            "invalid %s value %r (expected a number %d-%d)"
            % (field_name, token, low, high)
        ) from None
    if not low <= value <= high:
        raise CronError(
            "%s value %d out of range %d-%d" % (field_name, value, low, high)
        )
    return value


def _parse_field(text, field_name, low, high, names):
    """Parse one cron field into a set of integers.

    Supports ``*``, ranges (``1-5``), steps (``*/15``, ``2-30/5``),
    lists (``1,3,5``) and names (``JAN``, ``MON``).
    """
    values = set()
    for item in text.split(","):
        item = item.strip()
        if not item:
            raise CronError("empty item in %s field %r" % (field_name, text))
        step = 1
        base = item
        if "/" in item:
            base, step_text = item.split("/", 1)
            if not base:
                raise CronError(
                    "missing range before '/' in %s field %r" % (field_name, text)
                )
            try:
                step = int(step_text, 10)
            except ValueError:
                raise CronError(
                    "invalid step %r in %s field (expected a number >= 1)"
                    % (step_text, field_name)
                ) from None
            if step < 1:
                raise CronError(
                    "step must be at least 1 in %s field (got %d)"
                    % (field_name, step)
                )
        if base == "*":
            start, end = low, high
        elif "-" in base:
            first, last = base.split("-", 1)
            start = _parse_value(first, field_name, low, high, names)
            end = _parse_value(last, field_name, low, high, names)
            if start > end:
                raise CronError(
                    "reversed range %r in %s field" % (base, field_name)
                )
        else:
            start = _parse_value(base, field_name, low, high, names)
            # A lone value with a step (e.g. "0/6") steps from that
            # value up to the field maximum, as in standard cron.
            end = high if "/" in item else start
        values.update(range(start, end + 1, step))
    return values


class CronExpression:
    """A parsed 5-field cron expression."""

    def __init__(self, source, minutes, hours, days_of_month, months,
                 days_of_week):
        self.source = source
        self.minutes = frozenset(minutes)
        self.hours = frozenset(hours)
        self.days_of_month = frozenset(days_of_month)
        self.months = frozenset(months)
        # Day of week: 0 and 7 both mean Sunday; normalise to 0-6.
        self.days_of_week = frozenset(
            0 if day == 7 else day for day in days_of_week
        )
        self.dom_restricted = self.days_of_month != frozenset(range(1, 32))
        self.dow_restricted = self.days_of_week != frozenset(range(0, 7))

    def __repr__(self):  # pragma: no cover - debugging aid
        return "CronExpression(%r)" % (self.source,)

    def _day_matches(self, day):
        """Apply the day-of-month / day-of-week OR rule for a date."""
        dom_match = day.day in self.days_of_month
        # datetime.weekday(): Monday=0 .. Sunday=6; cron: Sunday=0.
        dow_match = (day.weekday() + 1) % 7 in self.days_of_week
        if self.dom_restricted and self.dow_restricted:
            return dom_match or dow_match
        if self.dom_restricted:
            return dom_match
        if self.dow_restricted:
            return dow_match
        return True

    def matches(self, moment):
        """Return True if the expression fires at the given datetime."""
        if moment.minute not in self.minutes:
            return False
        if moment.hour not in self.hours:
            return False
        if moment.month not in self.months:
            return False
        return self._day_matches(moment.date())

    def next_runs(self, start, count=5, max_years=8):
        """Return the next ``count`` run times strictly after ``start``.

        Walks day by day (so month lengths and Feb 29 are handled by the
        real calendar) and checks the matching hour/minute pairs within
        each day. Raises CronError if no run is found within ``max_years``.
        """
        if count < 1:
            raise ValueError("count must be at least 1 (got %d)" % count)
        start = start.replace(second=0, microsecond=0)
        day_times = sorted(
            (hour, minute) for hour in self.hours for minute in self.minutes
        )
        results = []
        day = start.date()
        # Day budget: 8 years plus a small margin covers any max_years cap.
        for _ in range(max_years * 366 + 2):
            if len(results) >= count:
                break
            if day.month in self.months and self._day_matches(day):
                for hour, minute in day_times:
                    candidate = datetime(
                        day.year, day.month, day.day, hour, minute,
                        tzinfo=start.tzinfo,
                    )
                    if candidate > start:
                        results.append(candidate)
                        if len(results) >= count:
                            break
            day += timedelta(days=1)
        if len(results) < count:
            raise CronError(
                "no %d run(s) found within %d years of %s for %r"
                % (count, max_years, start.isoformat(), self.source)
            )
        return results

    def next_run(self, start):
        """Return the single next run time strictly after ``start``."""
        return self.next_runs(start, count=1)[0]


def parse(expression):
    """Parse a cron expression string into a :class:`CronExpression`.

    Raises :class:`CronError` with a clear message for anything invalid:
    wrong field count, out-of-range values, unknown names, step 0, or an
    unknown ``@shortcut``.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise CronError("empty cron expression")
    text = expression.strip()
    if text.startswith("@"):
        parts = text.split()
        if len(parts) != 1:
            raise CronError(
                "shortcut %r must stand alone (got %r)" % (parts[0], expression)
            )
        shortcut = parts[0].lower()
        if shortcut not in SHORTCUTS:
            raise CronError(
                "unknown shortcut %r (expected one of %s)"
                % (parts[0], ", ".join(sorted(SHORTCUTS)))
            )
        text = SHORTCUTS[shortcut]
    fields = text.split()
    if len(fields) != 5:
        raise CronError(
            "expected 5 fields (minute hour day-of-month month day-of-week), "
            "got %d in %r" % (len(fields), expression)
        )
    parsed = [
        _parse_field(field, name, low, high, names)
        for field, (name, low, high, names) in zip(fields, _FIELD_SPECS)
    ]
    return CronExpression(expression, *parsed)


def days_in_month(year, month):
    """Return the number of days in a month (leap-year aware)."""
    return calendar.monthrange(year, month)[1]
