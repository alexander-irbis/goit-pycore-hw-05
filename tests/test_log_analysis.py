from datetime import datetime
from io import StringIO
from pathlib import Path

import pytest

from goit_pycore_hw_05.log_analysis import (
    LogEntry,
    ParseError,
    _format_token,
    _highlight_numbers,
    _theme,
    filter_by_level,
    iter_lines,
    load_logs,
    parse_lines,
    parse_log_line,
)

SAMPLE_LINES = [
    "2024-01-22 08:30:01 INFO User logged in successfully.",
    "2024-01-22 08:45:23 DEBUG Attempting to connect to the database.",
    "2024-01-22 09:00:45 ERROR Database connection failed.",
    "2024-01-22 09:15:10 INFO Data export completed.",
    "2024-01-22 10:30:55 WARNING Disk usage above 80%.",
    "2024-01-22 11:05:00 DEBUG Starting data backup process.",
    "2024-01-22 11:30:15 ERROR Backup process failed.",
    "2024-01-22 12:00:00 INFO User logged out.",
    "2024-01-22 12:45:05 DEBUG Checking system health.",
    "2024-01-22 13:30:30 INFO Scheduled maintenance.",
]


# -- parse_log_line ------------------------------------------------------------


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        pytest.param(
            "2024-01-22 08:30:01 INFO User logged in successfully.",
            LogEntry(
                timestamp=datetime(2024, 1, 22, 8, 30, 1),
                level="INFO",
                message="User logged in successfully.",
            ),
            id="info",
        ),
        pytest.param(
            "2024-01-22 09:00:45 ERROR Database connection failed.",
            LogEntry(
                timestamp=datetime(2024, 1, 22, 9, 0, 45),
                level="ERROR",
                message="Database connection failed.",
            ),
            id="error",
        ),
        pytest.param(
            "2024-01-22 10:30:55 WARNING Disk usage above 80%.",
            LogEntry(
                timestamp=datetime(2024, 1, 22, 10, 30, 55),
                level="WARNING",
                message="Disk usage above 80%.",
            ),
            id="warning",
        ),
        pytest.param(
            "2024-01-22 08:45:23 DEBUG Attempting to connect to the database.",
            LogEntry(
                timestamp=datetime(2024, 1, 22, 8, 45, 23),
                level="DEBUG",
                message="Attempting to connect to the database.",
            ),
            id="debug",
        ),
    ],
)
def test_parse_log_line(line: str, expected: LogEntry):
    assert parse_log_line(line) == expected


def test_log_entry_is_frozen():
    entry = parse_log_line(SAMPLE_LINES[0])
    with pytest.raises(AttributeError):
        entry.level = "DEBUG"  # type: ignore[misc]


# -- iter_lines ----------------------------------------------------------------


def test_iter_lines_skips_blank_and_preserves_line_numbers():
    f = StringIO("first line\n\n  \t\n  second line  \n")
    assert list(iter_lines(f)) == [
        (1, "first line"),
        (4, "second line"),
    ]


def test_iter_lines_empty_file():
    assert list(iter_lines(StringIO(""))) == []


# -- parse_lines ---------------------------------------------------------------


def test_parse_lines_yields_entries_and_errors():
    lines = [
        (1, "2024-01-22 08:30:01 INFO OK."),
        (2, "this is garbage"),
        (3, "2024-01-22 09:00:45 ERROR Fail."),
    ]
    result = list(parse_lines(iter(lines)))
    assert len(result) == 3
    assert isinstance(result[0], LogEntry)
    assert result[0].level == "INFO"
    assert isinstance(result[1], ParseError)
    assert result[1].line_no == 2
    assert result[1].raw == "this is garbage"
    assert isinstance(result[2], LogEntry)
    assert result[2].level == "ERROR"


def test_parse_error_is_frozen():
    result = list(parse_lines(iter([(1, "garbage")])))
    assert len(result) == 1
    err = result[0]
    assert isinstance(err, ParseError)
    with pytest.raises(AttributeError):
        err.line_no = 99  # type: ignore[misc]


# -- filter_by_level -----------------------------------------------------------


def test_filter_by_level():
    entries = [parse_log_line(line) for line in SAMPLE_LINES]
    errors = list(filter_by_level(entries, "error"))
    assert len(errors) == 2
    assert all(isinstance(e, LogEntry) and e.level == "ERROR" for e in errors)


def test_filter_by_level_case_insensitive():
    entries = [parse_log_line(line) for line in SAMPLE_LINES]
    assert list(filter_by_level(entries, "WARNING")) == list(
        filter_by_level(entries, "warning")
    )


def test_filter_by_level_no_matches():
    entries = [parse_log_line(SAMPLE_LINES[0])]  # INFO only
    assert list(filter_by_level(entries, "error")) == []


def test_filter_by_level_excludes_parse_errors():
    tokens = [
        parse_log_line("2024-01-22 08:30:01 INFO OK."),
        ParseError(line_no=2, raw="garbage", reason="bad format"),
        parse_log_line("2024-01-22 09:00:45 ERROR Fail."),
    ]
    result = list(filter_by_level(tokens, "error"))
    assert len(result) == 1
    assert isinstance(result[0], LogEntry)
    assert result[0].level == "ERROR"


def test_filter_by_level_broken():
    tokens = [
        parse_log_line("2024-01-22 08:30:01 INFO OK."),
        ParseError(line_no=2, raw="garbage", reason="bad format"),
        parse_log_line("2024-01-22 09:00:45 ERROR Fail."),
    ]
    result = list(filter_by_level(tokens, "broken"))
    assert len(result) == 1
    assert isinstance(result[0], ParseError)


# -- load_logs (integration) ---------------------------------------------------


def test_load_logs_reads_sample_file(tmp_path):
    log_file = tmp_path / "test.log"
    log_file.write_text("\n".join(SAMPLE_LINES) + "\n")
    tokens = list(load_logs(log_file))
    assert len(tokens) == 10
    assert all(isinstance(t, LogEntry) for t in tokens)


def test_load_logs_preserves_broken_lines_as_parse_errors(tmp_path):
    log_file = tmp_path / "test.log"
    log_file.write_text(
        "2024-01-22 08:30:01 INFO OK.\ngarbage\n2024-01-22 09:00:45 ERROR Fail.\n"
    )
    tokens = list(load_logs(log_file))
    assert len(tokens) == 3
    assert isinstance(tokens[0], LogEntry)
    assert isinstance(tokens[1], ParseError)
    assert isinstance(tokens[2], LogEntry)


def test_load_logs_matches_sample_data_file():
    tokens = list(load_logs(Path("data/sample.log")))
    assert len(tokens) == 10
    assert all(isinstance(t, LogEntry) for t in tokens)
    assert tokens[0].level == "INFO"
    assert tokens[-1].message == "Scheduled maintenance."


# -- _theme / _format_token ----------------------------------------------------

NO_COLOR = _theme(colorize=False)


def test_theme_no_color_returns_empty_strings():
    assert all(v == "" for v in NO_COLOR)


def test_theme_colorize_returns_ansi_codes():
    theme = _theme(colorize=True)
    assert all(v != "" for v in theme)
    assert "\x1b[" in theme.error  # ANSI escape


def test_format_token_log_entry_no_color():
    entry = parse_log_line("2024-01-22 08:30:01 INFO User logged in.")
    result = _format_token(entry, NO_COLOR)
    assert "2024-01-22 08:30:01" in result
    assert "INFO" in result
    assert "User logged in." in result


def test_format_token_parse_error_no_color():
    err = ParseError(line_no=5, raw="garbage", reason="bad format")
    result = _format_token(err, NO_COLOR)
    assert "[line 5]" in result
    assert "PARSE ERROR" in result
    assert "bad format" in result


def test_format_token_log_entry_with_color():
    theme = _theme(colorize=True)
    entry = parse_log_line("2024-01-22 09:00:45 ERROR Fail.")
    result = _format_token(entry, theme)
    assert "\x1b[" in result  # contains ANSI codes
    assert "ERROR" in result
    assert "Fail." in result


def test_format_token_level_alignment():
    results = [_format_token(parse_log_line(line), NO_COLOR) for line in SAMPLE_LINES]
    # message column starts at the same position for all entries
    msg_starts = [
        r.index(parse_log_line(raw).message) for r, raw in zip(results, SAMPLE_LINES)
    ]
    assert len(set(msg_starts)) == 1


# -- _highlight_numbers --------------------------------------------------------


def test_highlight_numbers_no_color_passthrough():
    assert (
        _highlight_numbers("Disk usage above 80%.", NO_COLOR) == "Disk usage above 80%."
    )


def test_highlight_numbers_wraps_only_numeric_token():
    theme = _theme(colorize=True)
    n, r = theme.numeric, theme.reset
    result = _highlight_numbers("Disk usage above 80%.", theme)
    assert result == f"Disk usage above {n}80%.{r}"


def test_highlight_numbers_multiple_tokens():
    theme = _theme(colorize=True)
    n, r = theme.numeric, theme.reset
    result = _highlight_numbers("id=2d9a and port 8080 open", theme)
    assert result == f"{n}id=2d9a{r} and port {n}8080{r} open"


def test_highlight_numbers_no_digits():
    theme = _theme(colorize=True)
    assert _highlight_numbers("no numbers here", theme) == "no numbers here"


def test_highlight_numbers_every_open_has_matching_reset():
    theme = _theme(colorize=True)
    result = _highlight_numbers("a 1 b 2x c 3.14 d", theme)
    assert result.count(theme.numeric) == result.count(theme.reset)
