from goit_pycore_hw_05.assistant_bot import BotUsageError, parse_command


def test_parse_command_splits_by_spaces_drops_empty_and_lowercases_command():
    assert parse_command("  HeLp   add  John   Doe  ") == ["help", "add", "John", "Doe"]


def test_parse_command_empty_input_is_empty_list():
    assert parse_command("") == []
    assert parse_command("   ") == []


def test_parse_command_supports_quoted_args():
    assert parse_command('add "John Doe" 123') == ["add", "John Doe", "123"]


def test_parse_command_rejects_unterminated_quotes():
    try:
        parse_command('add "John Doe 123')
    except BotUsageError as e:
        assert str(e) == "invalid command line (check quotes)"
    else:
        raise AssertionError("Expected BotUsageError")
