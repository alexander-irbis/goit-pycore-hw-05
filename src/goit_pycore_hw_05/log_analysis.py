"""Analyse log files.

Usage::

    poetry run python -m goit_pycore_hw_05.log_analysis <logfile> [--level LEVEL]

Expected log format::

    YYYY-MM-DD HH:MM:SS LEVEL Message text.
"""

import argparse
import random
import re
import sys
import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import NamedTuple, TextIO

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")
FILTER_LEVELS = (*LOG_LEVELS, "BROKEN")


class _Theme(NamedTuple):
    """Semantic color theme for log output."""

    debug: str
    info: str
    warning: str
    error: str
    broken: str
    timestamp: str
    numeric: str
    reset: str


def _theme(colorize: bool) -> _Theme:
    if not colorize:
        return _Theme("", "", "", "", "", "", "", "")
    try:
        from colorama import Fore, Style, just_fix_windows_console
    except ImportError:
        return _Theme("", "", "", "", "", "", "", "")
    just_fix_windows_console()
    return _Theme(
        debug=Fore.CYAN,
        info=Fore.GREEN,
        warning=Fore.YELLOW,
        error=Fore.RED,
        broken=Fore.MAGENTA,
        timestamp=Style.DIM,
        numeric=Style.BRIGHT + Fore.WHITE,
        reset=Style.RESET_ALL,
    )


_NUMERIC_TOKEN_RE = re.compile(r"\S*\d\S*")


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


def filter_by_severity(
    entries: Iterable[LogToken],
    min_level: str,
) -> Iterator[LogToken]:
    """Yield log entries at *min_level* or higher severity.

    Severity order follows ``LOG_LEVELS``.  ``ParseError`` tokens are
    always passed through.
    """
    threshold = LOG_LEVELS.index(min_level.upper())
    for token in entries:
        if isinstance(token, ParseError):
            yield token
        elif LOG_LEVELS.index(token.level) >= threshold:
            yield token


def load_logs(path: Path) -> Iterator[LogToken]:
    """Read and parse all log tokens from *path*."""
    with path.open() as f:
        yield from parse_lines(iter_lines(f))


def follow_lines(path: Path, poll: float = 0.5) -> Iterator[tuple[int, str]]:
    """Yield new lines appended to *path* (like ``tail -f``).

    Opens the file, seeks to the end, then polls for new content
    every *poll* seconds.
    """
    with path.open() as f:
        f.seek(0, 2)  # seek to end
        line_no = sum(1 for _ in path.open())  # count existing lines
        while True:
            line = f.readline()
            if line:
                line_no += 1
                stripped = line.strip()
                if stripped:
                    yield line_no, stripped
            else:
                time.sleep(poll)


def simulate_lines(path: Path) -> Iterator[tuple[int, str]]:
    """Yield lines from *path* in random-sized batches with delays.

    Reads 1–5 lines at a time, then sleeps 0.3–1.0 s, simulating a
    live log stream.
    """
    with path.open() as f:
        batch_remaining = 0
        for line_no, raw_line in enumerate(f, start=1):
            if batch_remaining <= 0:
                if line_no > 1:
                    time.sleep(random.uniform(0.3, 1.0))
                batch_remaining = random.randint(1, 5)
            stripped = raw_line.strip()
            if stripped:
                yield line_no, stripped
                batch_remaining -= 1


class TokenCounter:
    """Pass-through iterator that counts tokens by level as they flow through."""

    def __init__(self, tokens: Iterable[LogToken]) -> None:
        self._tokens = tokens
        self.counts: dict[str, int] = {level: 0 for level in LOG_LEVELS}

    def __iter__(self) -> Iterator[LogToken]:
        for token in self._tokens:
            if isinstance(token, ParseError):
                self.counts["BROKEN"] = self.counts.get("BROKEN", 0) + 1
            else:
                self.counts[token.level] = self.counts.get(token.level, 0) + 1
            yield token

    @property
    def total(self) -> int:
        return sum(self.counts.values())


_STATS_LEVELS = (*reversed(LOG_LEVELS), "BROKEN")
# leading blank line + header + separator + 5 levels + TOTAL
_STATS_HEIGHT = len(_STATS_LEVELS) + 4


def _format_stats(counts: dict[str, int], total: int, theme: _Theme) -> str:
    """Format level counts as a summary table."""
    level_color = {
        "DEBUG": theme.debug,
        "INFO": theme.info,
        "WARNING": theme.warning,
        "ERROR": theme.error,
        "BROKEN": theme.broken,
    }
    lines = [
        "Рівень логування | Кількість",
        "-----------------|----------",
    ]
    for level in _STATS_LEVELS:
        count = counts.get(level, 0)
        color = level_color.get(level, "")
        lines.append(f"{color}{level:<16s}{theme.reset} | {count}")
    lines.append(f"{'TOTAL':<16s} | {total}")
    return "\n".join(lines)


def _erase_table(file: TextIO) -> None:
    """Move cursor up over the stats table and erase to end of screen."""
    file.write(f"\033[{_STATS_HEIGHT}A\033[J")


def _draw_table(
    counts: dict[str, int], total: int, theme: _Theme, file: TextIO
) -> None:
    """Write the stats table (with a leading blank line) to *file*."""
    file.write("\n" + _format_stats(counts, total, theme) + "\n")
    file.flush()


def _highlight_numbers(text: str, theme: _Theme) -> str:
    """Wrap words containing digits with the numeric color."""
    if not theme.numeric:
        return text
    return _NUMERIC_TOKEN_RE.sub(
        lambda m: f"{theme.numeric}{m.group()}{theme.reset}",
        text,
    )


def _format_token(token: LogToken, theme: _Theme) -> str:
    """Format a single token for display."""
    if isinstance(token, ParseError):
        return (
            f"{theme.broken}[line {token.line_no}] "
            f"PARSE ERROR: {token.reason}{theme.reset}"
        )
    level_color = {
        "DEBUG": theme.debug,
        "INFO": theme.info,
        "WARNING": theme.warning,
        "ERROR": theme.error,
    }.get(token.level, "")
    message = _highlight_numbers(token.message, theme)
    return (
        f"{theme.timestamp}{token.timestamp}{theme.reset} "
        f"{level_color}{token.level:<7s}{theme.reset} "
        f"{message}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyse log files.")
    parser.add_argument("logfile", type=Path, help="path to the log file")
    filtering = parser.add_mutually_exclusive_group()
    filtering.add_argument(
        "--level",
        choices=[lv.lower() for lv in FILTER_LEVELS],
        type=str.lower,
        help="show only entries of this level",
    )
    filtering.add_argument(
        "--severity",
        choices=[lv.lower() for lv in LOG_LEVELS],
        type=str.lower,
        help="show entries at this level or higher",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--follow", "-f", action="store_true", help="watch file for new lines"
    )
    mode.add_argument(
        "--simulate", action="store_true", help="replay file with random delays"
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="disable colored output",
    )
    args = parser.parse_args()

    colorize = not args.no_color
    theme = _theme(colorize)
    live_table = colorize and sys.stdout.isatty()

    try:
        if args.follow:
            tokens = parse_lines(follow_lines(args.logfile))
        elif args.simulate:
            tokens = parse_lines(simulate_lines(args.logfile))
        else:
            tokens = load_logs(args.logfile)

        counter = TokenCounter(tokens)

        visible: Iterable[LogToken] = counter
        if args.level:
            visible = filter_by_level(counter, args.level)
        elif args.severity:
            visible = filter_by_severity(counter, args.severity)

        table_drawn = False
        for token in visible:
            if live_table and table_drawn:
                _erase_table(sys.stdout)
            print(_format_token(token, theme))
            if live_table:
                _draw_table(counter.counts, counter.total, theme, sys.stdout)
                table_drawn = True
    except KeyboardInterrupt:
        print()
        return
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    if not live_table:
        print()
        print(_format_stats(counter.counts, counter.total, theme))


if __name__ == "__main__":
    main()
