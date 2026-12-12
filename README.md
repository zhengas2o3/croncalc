# croncalc

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-100%20passing-brightgreen.svg)](#testing)
[![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#installation)

A small, dependency-free cron expression parser and next-run calculator.
Give it a 5-field cron expression and it tells you when it fires next,
explains it in plain English, validates it, or tests it against a
specific datetime. It handles the standard cron features — ranges,
steps, lists, month and weekday names, `@daily`-style shortcuts — with
the classic day-of-month / day-of-week OR rule, and it works with
timezones via the standard library `zoneinfo` module. It is useful for
debugging schedules, sanity-checking a crontab before deploying it, and
scripting around cron expressions without pulling in a dependency.

## Features

- **Full 5-field parsing**: `*`, ranges (`1-5`), steps (`*/15`,
  `2-30/5`), lists (`1,3,5`) and combinations of all three.
- **Names**: month names (`JAN`-`DEC`) and weekday names (`SUN`-`SAT`),
  case-insensitive, including in ranges (`MON-FRI`, `MAR-JUN`).
- **Shortcuts**: `@yearly`, `@annually`, `@monthly`, `@weekly`,
  `@daily`, `@midnight`, `@hourly`.
- **Correct day semantics**: the standard OR rule — when both
  day-of-month and day-of-week are restricted, a run fires when either
  matches. Feb 29 and month lengths are handled by the real calendar.
- **Four subcommands**: `next`, `describe`, `validate`, `matches`.
- **Timezones**: `--tz` with any IANA timezone name (`zoneinfo` only).
- **Zero dependencies**: pure Python 3.9+ standard library.

## Installation

```bash
pip install .
```

Or, to keep it isolated:

```bash
pipx install .
```

No third-party packages are required. Clone the repository and run the
tests with:

```bash
python3 -m unittest discover -s tests
```

## Quickstart

When does the weekday 09:00 job run next? Today is Saturday
2026-12-12, so the next run is Monday morning:

```bash
$ python3 -m croncalc next "0 9 * * MON-FRI" --from "2026-12-12 10:00" --tz Asia/Shanghai --count 3
2026-12-14 09:00 Mon
2026-12-15 09:00 Tue
2026-12-16 09:00 Wed
```

Explain an expression in plain English, and check the leap-day job:

```bash
$ python3 -m croncalc describe "0 9 * * MON-FRI"
At 09:00, on Monday through Friday

$ python3 -m croncalc describe "30 2 29 2 *"
At 02:30, in February, on the 29th of the month
```

Validate expressions and test a specific moment (exit code 0 means
"yes", 1 means "no"):

```bash
$ python3 -m croncalc validate "*/15 * * * *"
OK: */15 * * * *

$ python3 -m croncalc matches "0 9 * * MON-FRI" --at "2026-12-14 09:00" --tz Asia/Shanghai
yes

$ python3 -m croncalc validate "0 0 * 13 *"
croncalc: month value 13 out of range 1-12
```

## Usage

### `next` — upcoming run times

```bash
python3 -m croncalc next "0 9 * * MON-FRI" --from "2026-12-12 10:00" --tz Asia/Shanghai --count 3
```

```
2026-12-14 09:00 Mon
2026-12-15 09:00 Tue
2026-12-16 09:00 Wed
```

Options: `--count N` (default: 5), `--from "YYYY-MM-DD HH:MM"`
(default: now), `--tz NAME` (default: local time). Run times are
strictly after the start time — a run exactly at `--from` is skipped,
and the following one is returned. Shortcuts work too:

```bash
$ python3 -m croncalc next "@monthly" --from "2026-12-12 10:00" --tz UTC --count 2
2027-01-01 00:00 Fri
2027-02-01 00:00 Mon
```

### `describe` — plain-English explanation

```bash
python3 -m croncalc describe "0 0 15 * FRI"
```

```
At 00:00, on the 15th of the month or on Friday (either date rule triggers a run)
```

```bash
python3 -m croncalc describe "*/15 * * * *"
```

```
Every 15 minutes
```

### `validate` — check an expression

```bash
python3 -m croncalc validate "0 0 * * MON-FRI"   # exit 0
python3 -m croncalc validate "*/0 * * * *"        # exit 1: step must be at least 1
```

Prints `OK: <expression>` on success, or a clear error on stderr and
exit code 1 on failure (out-of-range values, wrong field count, unknown
names, step 0, unknown `@shortcut`).

### `matches` — test one datetime

```bash
python3 -m croncalc matches "0 9 * * MON-FRI" --at "2026-12-14 09:00" --tz UTC
```

Prints `yes` (exit 0) or `no` (exit 1); an invalid expression exits 2.

## Cron semantics

| Feature | Example | Meaning |
| ------- | ------- | ------- |
| Wildcard | `* * * * *` | Every minute |
| Range | `0 9-17 * * *` | 09:00–17:00 |
| Step | `*/15 * * * *` | Every 15 minutes |
| Step from value | `0 0/6 * * *` | 00:00, 06:00, 12:00, 18:00 |
| List | `0 8,12,18 * * *` | 08:00, 12:00, 18:00 |
| Names | `0 9 * * MON-FRI` | Weekday mornings |
| Shortcut | `@daily` | Same as `0 0 * * *` |

**Day-of-month vs day-of-week (the OR rule).** When both fields are
restricted, a run fires when *either* matches; when only one is
restricted, that one decides. So `0 0 15 * FRI` fires on the 15th of
every month *and* on every Friday — from Friday 2026-12-11 the next
runs are Tuesday 2026-12-15 (the 15th) and Friday 2026-12-18.

**Day of week.** `0` and `7` both mean Sunday. Weekday names are
case-insensitive (`mon`, `Mon`, `MON` all work).

**Calendar.** Runs are computed by walking the real calendar day by
day, so month lengths and leap years are exact: `0 0 29 2 *` fires on
2028-02-29, and `0 0 31 4 *` (April 31) can never fire.

**Timezones.** `--tz` takes any IANA name (`Asia/Shanghai`,
`Europe/London`, `UTC`). Datetimes are wall-clock times in that zone;
`--from` without a timezone is read in the given (or local) zone.

## Project structure

```
croncalc/
├── croncalc/
│   ├── __init__.py      # public API: parse, describe, CronExpression
│   ├── __main__.py      # `python -m croncalc`
│   ├── cli.py           # argparse CLI (next/describe/validate/matches)
│   ├── describe.py      # plain-English descriptions
│   └── expression.py    # parsing, matching, next-run calculation
├── tests/
│   ├── test_parser.py    # parsing, names, shortcuts, error messages
│   ├── test_matching.py  # matching + the day OR rule + calendar edges
│   ├── test_next.py      # next-run dates (hand-verified with `date`)
│   ├── test_describe.py  # description wording
│   └── test_cli.py       # CLI smoke tests incl. `python -m croncalc`
├── LICENSE
├── README.md
└── pyproject.toml
```

## Testing

```bash
python3 -m unittest discover -s tests
```

100 tests, all passing. They include hand-verified next-run dates
(checked against the `date` command: 2026-12-12 is a Saturday, so
`0 9 * * MON-FRI` next runs Monday 2026-12-14 09:00; `0 0 29 2 *`
next runs 2028-02-29), the day OR rule (`0 0 15 * FRI` fires on both
the 15th and Fridays), Feb 29 handling, timezone cases in UTC,
Asia/Shanghai and Europe/London, invalid-expression errors (out of
range, wrong field count, bad names, step 0), and CLI exit codes for
`validate` (0/1) and `matches` (0/1/2).

## Roadmap

- `list` subcommand: print a small calendar of run times for a month.
- `--json` output for `next` and `describe` for scripting.
- Optional seconds field (`* * * * * *`) behind a flag.
- Support for `@reboot`-style special strings is deliberately out of
  scope — croncalc calculates run times, and reboot has none.

## License

MIT — see [LICENSE](LICENSE).
