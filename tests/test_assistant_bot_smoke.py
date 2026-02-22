from goit_pycore_hw_05.assistant_bot import IO, State, run


def test_assistant_bot_exits_on_exit_command():
    inputs = iter(["exit"])
    outputs: list[str] = []
    commands = {}
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    run(state=state, io=io, commands=commands)
    assert outputs == ["Welcome to the assistant bot!", "Good bye!"]


def test_assistant_bot_exits_on_eof():
    outputs: list[str] = []
    commands = {}
    state = State(identity="testbot", phonebook={})
    io = IO(
        input_fn=lambda prompt: (_ for _ in ()).throw(EOFError),
        output_fn=outputs.append,
    )

    run(state=state, io=io, commands=commands)
    assert outputs == ["Welcome to the assistant bot!", "", "Good bye!"]
