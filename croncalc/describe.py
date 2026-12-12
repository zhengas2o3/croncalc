"""Plain-English descriptions of parsed cron expressions."""

from __future__ import annotations

_MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]

_DOW_NAMES = [
    "Sunday", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday",
]


def _runs(values):
    """Sorted values -> list of (start, end) inclusive consecutive runs."""
    ordered = sorted(values)
    runs = []
    start = prev = ordered[0]
    for value in ordered[1:]:
        if value == prev + 1:
            prev = value
        else:
            runs.append((start, prev))
            start = prev = value
    runs.append((start, prev))
    return runs


def _join(items):
    """Join words English-style: 'a', 'a and b', 'a, b and c'."""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return "%s and %s" % (items[0], items[1])
    return "%s and %s" % (", ".join(items[:-1]), items[-1])


def _step_of(values, low, high):
    """Return the step if ``values`` is exactly low..high in that step."""
    ordered = sorted(values)
    if len(ordered) < 2:
        return None
    step = ordered[1] - ordered[0]
    if step < 1 or ordered[0] != low:
        return None
    if ordered == list(range(low, high + 1, step)):
        return step
    return None


def _ordinal(number):
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return "%d%s" % (number, suffix)


def _describe_named_set(values, low, high, names):
    """Describe a set of values using names, e.g. months or weekdays."""
    parts = []
    for start, end in _runs(values):
        if start == end:
            parts.append(names[start])
        else:
            parts.append("%s through %s" % (names[start], names[end]))
    return _join(parts)


def _describe_time(expr):
    minutes = expr.minutes
    hours = expr.hours
    full_minutes = minutes == frozenset(range(0, 60))
    full_hours = hours == frozenset(range(0, 24))

    if full_minutes and full_hours:
        return "Every minute"
    if len(minutes) == 1 and len(hours) == 1:
        return "At %02d:%02d" % (next(iter(hours)), next(iter(minutes)))
    if len(minutes) == 1 and full_hours:
        return "At minute %02d of every hour" % next(iter(minutes))
    if full_minutes and len(hours) == 1:
        return "Every minute during hour %02d" % next(iter(hours))

    minute_step = _step_of(minutes, 0, 59)
    hour_step = _step_of(hours, 0, 23)
    if minute_step and full_hours:
        return "Every %d minutes" % minute_step
    if hour_step and minutes == frozenset({0}):
        return "Every %d hours" % hour_step
    if minute_step and len(hours) == 1:
        return "Every %d minutes during hour %02d" % (
            minute_step, next(iter(hours)))
    if hour_step and len(minutes) == 1:
        return "Every %d hours at minute %02d" % (
            hour_step, next(iter(minutes)))

    if len(minutes) == 1:
        minute = next(iter(minutes))
        times = ["%02d:%02d" % (hour, minute) for hour in sorted(hours)]
        return "At %s" % _join(times)
    if len(hours) == 1:
        hour = next(iter(hours))
        mins = _join("%02d" % minute for minute in sorted(minutes))
        return "At minute %s of hour %02d" % (mins, hour)
    return "At minutes %s of hours %s" % (
        _join(str(m) for m in sorted(minutes)),
        _join(str(h) for h in sorted(hours)),
    )


def _describe_months(expr):
    if expr.months == frozenset(range(1, 13)):
        return ""
    step = _step_of(expr.months, 1, 12)
    if step:
        return "every %d months" % step
    return "in %s" % _describe_named_set(
        expr.months, 1, 12, {i + 1: name for i, name in enumerate(_MONTH_NAMES)}
    )


def _describe_dom(expr):
    parts = []
    for start, end in _runs(expr.days_of_month):
        if start == end:
            parts.append("the %s" % _ordinal(start))
        else:
            parts.append(
                "the %s through the %s" % (_ordinal(start), _ordinal(end))
            )
    return "on %s of the month" % _join(parts)


def _describe_dow(expr):
    return "on %s" % _describe_named_set(
        expr.days_of_week, 0, 6, {i: name for i, name in enumerate(_DOW_NAMES)}
    )


def describe(expr):
    """Return a one-sentence plain-English description of ``expr``."""
    parts = [_describe_time(expr)]
    month_part = _describe_months(expr)
    if month_part:
        parts.append(month_part)
    if expr.dom_restricted and expr.dow_restricted:
        parts.append(
            "%s or %s (either date rule triggers a run)"
            % (_describe_dom(expr), _describe_dow(expr))
        )
    elif expr.dom_restricted:
        parts.append(_describe_dom(expr))
    elif expr.dow_restricted:
        parts.append(_describe_dow(expr))
    return ", ".join(parts)
