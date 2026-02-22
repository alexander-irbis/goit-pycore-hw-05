from datetime import datetime
from io import StringIO
from pathlib import Path

import pytest

from goit_pycore_hw_05.log_analysis import (
    _STATS_HEIGHT,
    LogEntry,
    ParseError,
    TokenCounter,
    _draw_table,
    _erase_table,
    _format_stats,
    _format_token,
    _highlight_numbers,
    _theme,
    filter_by_level,
    filter_by_severity,
    follow_lines,
    iter_lines,
    load_logs,
    parse_lines,
    parse_log_line,
    simulate_lines,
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


# -- filter_by_severity --------------------------------------------------------


def test_filter_by_severity_warning_and_above():
    entries = [parse_log_line(line) for line in SAMPLE_LINES]
    result = list(filter_by_severity(entries, "warning"))
    assert len(result) == 3
    levels = {e.level for e in result if isinstance(e, LogEntry)}
    assert levels == {"WARNING", "ERROR"}


def test_filter_by_severity_debug_passes_all():
    entries = [parse_log_line(line) for line in SAMPLE_LINES]
    assert list(filter_by_severity(entries, "debug")) == entries


def test_filter_by_severity_error_only_errors():
    entries = [parse_log_line(line) for line in SAMPLE_LINES]
    result = list(filter_by_severity(entries, "error"))
    assert len(result) == 2
    assert all(isinstance(e, LogEntry) and e.level == "ERROR" for e in result)


def test_filter_by_severity_case_insensitive():
    entries = [parse_log_line(line) for line in SAMPLE_LINES]
    assert list(filter_by_severity(entries, "WARNING")) == list(
        filter_by_severity(entries, "warning")
    )


def test_filter_by_severity_passes_parse_errors():
    tokens = [
        parse_log_line("2024-01-22 08:30:01 DEBUG OK."),
        ParseError(line_no=2, raw="garbage", reason="bad format"),
        parse_log_line("2024-01-22 09:00:45 ERROR Fail."),
    ]
    result = list(filter_by_severity(tokens, "error"))
    assert len(result) == 2
    assert isinstance(result[0], ParseError)
    assert isinstance(result[1], LogEntry)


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
    assert all("\x1b[" in v for v in theme)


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
    t = theme
    entry = parse_log_line("2024-01-22 09:00:45 ERROR Fail.")
    result = _format_token(entry, theme)
    assert result == (
        f"{t.timestamp}{entry.timestamp}{t.reset} {t.error}{'ERROR':<7s}{t.reset} Fail."
    )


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


# -- TokenCounter --------------------------------------------------------------


def test_token_counter_counts_by_level():
    tokens = [parse_log_line(line) for line in SAMPLE_LINES]
    counter = TokenCounter(tokens)
    result = list(counter)
    assert len(result) == 10
    assert counter.counts == {"DEBUG": 3, "INFO": 4, "WARNING": 1, "ERROR": 2}
    assert counter.total == 10


def test_token_counter_counts_broken():
    tokens = [
        parse_log_line("2024-01-22 08:30:01 INFO OK."),
        ParseError(line_no=2, raw="garbage", reason="bad format"),
        parse_log_line("2024-01-22 09:00:45 ERROR Fail."),
    ]
    counter = TokenCounter(tokens)
    list(counter)
    assert counter.counts["BROKEN"] == 1
    assert counter.counts["INFO"] == 1
    assert counter.counts["ERROR"] == 1
    assert counter.total == 3


def test_token_counter_empty():
    counter = TokenCounter([])
    list(counter)
    assert counter.total == 0
    assert all(v == 0 for v in counter.counts.values())


def test_token_counter_yields_tokens_unchanged():
    tokens = [parse_log_line(line) for line in SAMPLE_LINES[:3]]
    counter = TokenCounter(tokens)
    result = list(counter)
    assert result == tokens


# -- _format_stats -------------------------------------------------------------


def test_format_stats_no_color():
    counts = {"DEBUG": 3, "INFO": 4, "WARNING": 1, "ERROR": 2, "BROKEN": 1}
    result = _format_stats(counts, 11, NO_COLOR)
    assert result == (
        "Рівень логування | Кількість\n"
        "-----------------|----------\n"
        "ERROR            | 2\n"
        "WARNING          | 1\n"
        "INFO             | 4\n"
        "DEBUG            | 3\n"
        "BROKEN           | 1\n"
        "TOTAL            | 11"
    )


def test_format_stats_no_broken():
    counts = {"DEBUG": 1, "INFO": 2, "WARNING": 0, "ERROR": 0}
    result = _format_stats(counts, 3, NO_COLOR)
    assert "BROKEN" in result
    assert "BROKEN           | 0" in result
    assert "TOTAL            | 3" in result


def test_format_stats_with_color():
    theme = _theme(colorize=True)
    t = theme
    counts = {"DEBUG": 1, "INFO": 2, "WARNING": 0, "ERROR": 0}
    result = _format_stats(counts, 3, theme)
    assert result == (
        "Рівень логування | Кількість\n"
        "-----------------|----------\n"
        f"{t.error}{'ERROR':<16s}{t.reset} | 0\n"
        f"{t.warning}{'WARNING':<16s}{t.reset} | 0\n"
        f"{t.info}{'INFO':<16s}{t.reset} | 2\n"
        f"{t.debug}{'DEBUG':<16s}{t.reset} | 1\n"
        f"{t.broken}{'BROKEN':<16s}{t.reset} | 0\n"
        f"{'TOTAL':<16s} | 3"
    )


# -- follow_lines --------------------------------------------------------------


def test_follow_lines_yields_appended_data(tmp_path):
    import threading

    log_file = tmp_path / "live.log"
    log_file.write_text("")

    collected: list[tuple[int, str]] = []

    def writer():
        import time

        time.sleep(0.3)
        with log_file.open("a") as f:
            f.write("2024-01-22 08:30:01 INFO First line.\n")
            f.flush()
            time.sleep(0.3)
            f.write("2024-01-22 08:30:02 ERROR Second line.\n")
            f.flush()

    t = threading.Thread(target=writer)
    t.start()

    for line_no, text in follow_lines(log_file, poll=0.1):
        collected.append((line_no, text))
        if len(collected) >= 2:
            break

    t.join(timeout=3)

    assert len(collected) == 2
    assert collected[0] == (1, "2024-01-22 08:30:01 INFO First line.")
    assert collected[1] == (2, "2024-01-22 08:30:02 ERROR Second line.")


def test_follow_lines_skips_blank_lines(tmp_path):
    import threading

    log_file = tmp_path / "live.log"
    log_file.write_text("")

    collected: list[tuple[int, str]] = []

    def writer():
        import time

        time.sleep(0.3)
        with log_file.open("a") as f:
            f.write("\n\n2024-01-22 08:30:01 INFO After blanks.\n")
            f.flush()

    t = threading.Thread(target=writer)
    t.start()

    for line_no, text in follow_lines(log_file, poll=0.1):
        collected.append((line_no, text))
        if len(collected) >= 1:
            break

    t.join(timeout=3)

    assert len(collected) == 1
    assert collected[0] == (3, "2024-01-22 08:30:01 INFO After blanks.")


def test_follow_lines_starts_after_existing_content(tmp_path):
    import threading

    log_file = tmp_path / "live.log"
    log_file.write_text("2024-01-22 08:00:00 INFO Old line.\n")

    collected: list[tuple[int, str]] = []

    def writer():
        import time

        time.sleep(0.3)
        with log_file.open("a") as f:
            f.write("2024-01-22 09:00:00 INFO New line.\n")
            f.flush()

    t = threading.Thread(target=writer)
    t.start()

    for line_no, text in follow_lines(log_file, poll=0.1):
        collected.append((line_no, text))
        if len(collected) >= 1:
            break

    t.join(timeout=3)

    assert len(collected) == 1
    assert collected[0] == (2, "2024-01-22 09:00:00 INFO New line.")


# -- simulate_lines ------------------------------------------------------------


def test_simulate_lines_yields_all_lines(tmp_path, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setattr("random.uniform", lambda a, b: 0.0)
    monkeypatch.setattr("random.randint", lambda a, b: 100)

    log_file = tmp_path / "test.log"
    log_file.write_text("\n".join(SAMPLE_LINES) + "\n")

    result = list(simulate_lines(log_file))
    assert len(result) == 10
    assert result[0] == (1, SAMPLE_LINES[0])
    assert result[-1] == (10, SAMPLE_LINES[-1])


def test_simulate_lines_skips_blank_lines(tmp_path, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setattr("random.uniform", lambda a, b: 0.0)
    monkeypatch.setattr("random.randint", lambda a, b: 100)

    log_file = tmp_path / "test.log"
    log_file.write_text(
        "2024-01-22 08:30:01 INFO First.\n\n  \n2024-01-22 08:30:02 INFO Second.\n"
    )

    result = list(simulate_lines(log_file))
    assert len(result) == 2
    assert result[0] == (1, "2024-01-22 08:30:01 INFO First.")
    assert result[1] == (4, "2024-01-22 08:30:02 INFO Second.")


def test_simulate_lines_preserves_line_numbers(tmp_path, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setattr("random.uniform", lambda a, b: 0.0)
    monkeypatch.setattr("random.randint", lambda a, b: 1)

    log_file = tmp_path / "test.log"
    log_file.write_text("\n".join(SAMPLE_LINES[:3]) + "\n")

    result = list(simulate_lines(log_file))
    assert [line_no for line_no, _ in result] == [1, 2, 3]


# -- _erase_table / _draw_table ------------------------------------------------


def test_stats_height_matches_format_stats():
    counts = {"DEBUG": 0, "INFO": 0, "WARNING": 0, "ERROR": 0, "BROKEN": 0}
    table = _format_stats(counts, 0, NO_COLOR)
    # _STATS_HEIGHT = table lines + 1 leading blank line
    assert _STATS_HEIGHT == table.count("\n") + 2


def test_erase_table_writes_ansi_sequence():
    buf = StringIO()
    _erase_table(buf)
    assert buf.getvalue() == f"\033[{_STATS_HEIGHT}A\033[J"


def test_draw_table_writes_blank_line_plus_stats():
    counts = {"DEBUG": 1, "INFO": 2, "WARNING": 0, "ERROR": 0}
    buf = StringIO()
    _draw_table(counts, 3, NO_COLOR, buf)
    output = buf.getvalue()
    assert output.startswith("\n")
    assert output.endswith("\n")
    # content between leading \n and trailing \n is _format_stats output
    assert output[1:-1] == _format_stats(counts, 3, NO_COLOR)


def test_draw_table_with_color():
    theme = _theme(colorize=True)
    counts = {"DEBUG": 1, "INFO": 2, "WARNING": 0, "ERROR": 0}
    buf = StringIO()
    _draw_table(counts, 3, theme, buf)
    output = buf.getvalue()
    assert output[1:-1] == _format_stats(counts, 3, theme)
