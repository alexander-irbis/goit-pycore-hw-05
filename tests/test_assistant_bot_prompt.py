from goit_pycore_hw_05.assistant_bot import State, _theme, format_prompt


def test_prompt_without_color():
    state = State(identity="mybot", phonebook={})
    theme = _theme(False)
    assert format_prompt(state, theme) == "mybot > "
