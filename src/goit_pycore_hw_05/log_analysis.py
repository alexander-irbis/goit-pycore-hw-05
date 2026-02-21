"""Analyse log files.

Usage::

    poetry run python -m goit_pycore_hw_05.log_analysis <logfile> [--level LEVEL]

Expected log format::

    YYYY-MM-DD HH:MM:SS LEVEL Message text.
"""

import argparse
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TextIO

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")
FILTER_LEVELS = (*LOG_LEVELS, "BROKEN")


@dataclass(frozen=True, slots=True)
class LogEntry:
    """A single parsed log record."""

    timestamp: datetime
    level: str
    message: str


@dataclass(frozen=True, slots=True)
class ParseError:
    """A line that could not be parsed."""

    line_no: int
    raw: str
    reason: str


type LogToken = LogEntry | ParseError


def parse_log_line(line: str) -> LogEntry:
    """Parse a single log line into a ``LogEntry``.

    Expects the format ``YYYY-MM-DD HH:MM:SS LEVEL Message text.``
    """
    # "2024-01-22 08:30:01 INFO User logged in successfully."
    #  ^--- 19 chars ---^ ^  ^ ^--- rest is message ---^
    timestamp = datetime.strptime(line[:19], "%Y-%m-%d %H:%M:%S")
    rest = line[20:]
    level, message = rest.split(" ", maxsplit=1)
    return LogEntry(timestamp=timestamp, level=level, message=message)


def iter_lines(f: TextIO) -> Iterator[tuple[int, str]]:
    """Yield non-empty stripped lines from an open text file.

    Skips blank/whitespace-only lines.  Preserves 1-based physical line
    numbers for error reporting.
    """
    for line_no, raw_line in enumerate(f, start=1):
        line = raw_line.strip()
        if line:
            yield line_no, line


def parse_lines(
    lines: Iterable[tuple[int, str]],
) -> Iterator[LogToken]:
    """Parse a stream of ``(line_no, line)`` pairs.

    Valid lines become ``LogEntry``; broken lines become ``ParseError``.
    """
    for line_no, line in lines:
        try:
            yield parse_log_line(line)
        except (ValueError, IndexError) as exc:
            yield ParseError(line_no=line_no, raw=line, reason=str(exc))


def filter_by_level(
    entries: Iterable[LogToken],
    level: str,
) -> Iterator[LogToken]:
    """Yield tokens matching *level* (case-insensitive).

    The special level ``BROKEN`` selects ``ParseError`` tokens.
    """
    level_upper = level.upper()
    for token in entries:
        if level_upper == "BROKEN":
            if isinstance(token, ParseError):
                yield token
        elif isinstance(token, LogEntry) and token.level == level_upper:
            yield token


def load_logs(path: Path) -> Iterator[LogToken]:
    """Read and parse all log tokens from *path*."""
    with path.open() as f:
        yield from parse_lines(iter_lines(f))


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyse log files.")
    parser.add_argument("logfile", type=Path, help="path to the log file")
    parser.add_argument(
        "--level",
        choices=[lv.lower() for lv in FILTER_LEVELS],
        type=str.lower,
        help="show only entries of this level",
    )
    args = parser.parse_args()

    tokens = load_logs(args.logfile)
    if args.level:
        tokens = filter_by_level(tokens, args.level)

    for token in tokens:
        if isinstance(token, ParseError):
            print(f"[line {token.line_no}] PARSE ERROR: {token.reason}")
        else:
            print(f"{token.timestamp} {token.level} {token.message}")


if __name__ == "__main__":
    main()
