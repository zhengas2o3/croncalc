"""Command-line interface for croncalc."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python 3.9 fallback
    from backports.zoneinfo import ZoneInfo  # type: ignore

from .describe import describe
from .expression import CronError, parse

PROG = "croncalc"


def _local_tz():
    return datetime.now().astimezone().tzinfo


def _resolve_tz(name):
    if name is None:
        return _local_tz()
    try:
        return ZoneInfo(name)
    except Exception:
        raise CronError("unknown timezone %r" % name) from None


def _parse_datetime(text, tz):
    """Parse 'YYYY-MM-DD HH:MM' (or ISO with T / seconds) in ``tz``."""
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        raise CronError(
            "invalid datetime %r (expected 'YYYY-MM-DD HH:MM')" % text
        ) from None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=tz)
    return moment


def _load_expression(text):
    try:
        return parse(text)
    except CronError as exc:
        print("%s: %s" % (PROG, exc), file=sys.stderr)
        return None


def _fail(message, code=1):
    print("%s: %s" % (PROG, message), file=sys.stderr)
    return code


def _cmd_next(args):
    expr = _load_expression(args.expression)
    if expr is None:
        return 1
    if args.count < 1:
        return _fail("--count must be at least 1")
    try:
        tz = _resolve_tz(args.tz)
    except CronError as exc:
        return _fail(str(exc))
    if args.from_ is not None:
        try:
            start = _parse_datetime(args.from_, tz)
        except CronError as exc:
            return _fail(str(exc))
    else:
        start = datetime.now(tz)
    try:
        runs = expr.next_runs(start, count=args.count)
    except CronError as exc:
        return _fail(str(exc))
    for run in runs:
        print(run.strftime("%Y-%m-%d %H:%M %a"))
    return 0


def _cmd_describe(args):
    expr = _load_expression(args.expression)
    if expr is None:
        return 1
    print(describe(expr))
    return 0


def _cmd_validate(args):
    expr = _load_expression(args.expression)
    if expr is None:
        return 1
    print("OK: %s" % args.expression)
    return 0


def _cmd_matches(args):
    expr = _load_expression(args.expression)
    if expr is None:
        return 2
    try:
        tz = _resolve_tz(args.tz)
    except CronError as exc:
        return _fail(str(exc), code=2)
    try:
        moment = _parse_datetime(args.at, tz)
    except CronError as exc:
        return _fail(str(exc), code=2)
    if expr.matches(moment):
        print("yes")
        return 0
    print("no")
    return 1


def build_parser():
    parser = argparse.ArgumentParser(
        prog=PROG,
        description=(
            "Parse cron expressions, explain them in plain English, "
            "and calculate upcoming run times."
        ),
    )
    parser.add_argument("--version", action="version", version="croncalc 0.1.0")
    sub = parser.add_subparsers(dest="command", required=True)

    p_next = sub.add_parser(
        "next", help="print the next run times of an expression")
    p_next.add_argument("expression", help="cron expression or @shortcut")
    p_next.add_argument("--count", type=int, default=5, metavar="N",
                        help="how many run times to print (default: 5)")
    p_next.add_argument("--from", dest="from_", default=None,
                        metavar="DATETIME",
                        help="start from this time ('YYYY-MM-DD HH:MM', "
                             "default: now)")
    p_next.add_argument("--tz", default=None, metavar="NAME",
                        help="timezone name, e.g. Asia/Shanghai "
                             "(default: local time)")
    p_next.set_defaults(func=_cmd_next)

    p_describe = sub.add_parser(
        "describe", help="explain an expression in plain English")
    p_describe.add_argument("expression", help="cron expression or @shortcut")
    p_describe.set_defaults(func=_cmd_describe)

    p_validate = sub.add_parser(
        "validate", help="check an expression (exit 0 if valid)")
    p_validate.add_argument("expression", help="cron expression or @shortcut")
    p_validate.set_defaults(func=_cmd_validate)

    p_matches = sub.add_parser(
        "matches", help="test whether an expression fires at a datetime")
    p_matches.add_argument("expression", help="cron expression or @shortcut")
    p_matches.add_argument("--at", required=True, metavar="DATETIME",
                           help="datetime to test ('YYYY-MM-DD HH:MM')")
    p_matches.add_argument("--tz", default=None, metavar="NAME",
                           help="timezone name (default: local time)")
    p_matches.set_defaults(func=_cmd_matches)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
