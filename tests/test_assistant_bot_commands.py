from goit_pycore_hw_05.assistant_bot import (
    IO,
    BotExecutionError,
    BotUsageError,
    Contact,
    State,
    _theme,
    add_phone,
    change_phone,
    handle_hello,
    list_contacts,
    run,
    show_phone,
)


def test_handle_hello_output():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    handle_hello(state=state, io=io)
    assert outputs == ["Hello! I'm your assistant bot. How can I help you?"]


def test_add_phone_updates_context_phonebook():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    add_phone("Alice", "123", state=state, io=io)
    assert outputs == ["Added: Alice -> 123"]
    assert state.phonebook == {"alice": Contact(name="Alice", phone="123")}


def test_add_phone_is_idempotent_if_same_value():
    state = State(
        identity="testbot", phonebook={"alice": Contact(name="Alice", phone="123")}
    )
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    add_phone("alice", "123", state=state, io=io)
    assert outputs == ["Already exists: Alice -> 123"]
    assert state.phonebook == {"alice": Contact(name="Alice", phone="123")}


def test_add_phone_errors_if_different_value_exists():
    state = State(
        identity="testbot", phonebook={"alice": Contact(name="Alice", phone="123")}
    )
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    try:
        add_phone("alice", "999", state=state, io=io)
    except BotExecutionError as e:
        assert "contact already exists with a different phone" in str(e)
        assert "Did you mean: change" in str(e)
    else:
        raise AssertionError("Expected BotExecutionError")


def test_run_dispatches_hello_handler():
    inputs = iter(["hello", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    commands = {"hello": handle_hello}
    run(state=state, io=io, commands=commands)

    assert outputs == [
        "Welcome to the assistant bot!",
        "Hello! I'm your assistant bot. How can I help you?",
        "Good bye!",
    ]


def test_run_dispatches_add_phone_handler():
    inputs = iter(["add Alice 123", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    commands = {"add": add_phone}
    run(state=state, io=io, commands=commands)

    assert state.phonebook == {"alice": Contact(name="Alice", phone="123")}
    assert outputs == [
        "Welcome to the assistant bot!",
        "Added: Alice -> 123",
        "Good bye!",
    ]


def test_run_help_prints_sorted_commands_with_docstring_titles():
    inputs = iter(["help", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    commands = {
        "add": add_phone,
        "all": list_contacts,
        "change": change_phone,
        "hello": handle_hello,
        "list": list_contacts,
        "phone": show_phone,
    }
    run(state=state, io=io, commands=commands)

    assert outputs == [
        "Welcome to the assistant bot!",
        "Commands:",
        "  add     Add or update a phone number for a contact.",
        "  all     List all contacts in the phonebook.",
        "  change  Change an existing contact's phone number.",
        "  exit    Exit the program.",
        "  hello   Say hello and ask how to help.",
        "  help    Show help for commands.",
        "  list    List all contacts in the phonebook.",
        "  phone   Show a contact's phone number.",
        "  quit    Exit the program.",
        "Good bye!",
    ]


def test_help_can_be_colorized():
    inputs = iter(["help", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(
        input_fn=lambda prompt: next(inputs),
        output_fn=outputs.append,
        theme=_theme(True),
    )

    commands = {"hello": handle_hello}
    run(state=state, io=io, commands=commands)

    # Colorized output should contain ANSI escape sequences.
    assert any("\x1b[" in line for line in outputs)


def test_run_help_for_one_command_prints_full_docstring():
    inputs = iter(["help add", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    commands = {"add": add_phone}
    run(state=state, io=io, commands=commands)

    assert outputs[0] == "Welcome to the assistant bot!"
    assert outputs[1] == "Help for add:"
    # First line of docstring
    assert outputs[2] == "Add or update a phone number for a contact."
    # Should include command parameter details (not function params)
    assert "Command parameters:" in outputs
    assert any(line.strip() == "name: Contact name." for line in outputs)
    assert any(line.strip() == "phone: Phone number to store." for line in outputs)


def test_list_contacts_empty_phonebook():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    list_contacts(state=state, io=io)
    assert outputs == ["Phonebook is empty."]


def test_list_contacts_outputs_sorted_contacts():
    state = State(
        identity="testbot",
        phonebook={
            "bob": Contact(name="Bob", phone="222"),
            "alice": Contact(name="Alice", phone="111"),
        },
    )
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    list_contacts(state=state, io=io)
    assert outputs == ["Alice: 111", "Bob: 222"]


def test_run_dispatches_list_contacts():
    inputs = iter(["add Bob 222", "add Alice 111", "list", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    commands = {"add": add_phone, "list": list_contacts}
    run(state=state, io=io, commands=commands)

    assert outputs == [
        "Welcome to the assistant bot!",
        "Added: Bob -> 222",
        "Added: Alice -> 111",
        "Alice: 111",
        "Bob: 222",
        "Good bye!",
    ]


def test_change_phone_updates_existing_contact():
    state = State(
        identity="testbot", phonebook={"alice": Contact(name="Alice", phone="111")}
    )
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    change_phone("Alice", "999", state=state, io=io)
    assert state.phonebook == {"alice": Contact(name="Alice", phone="999")}
    assert outputs == ["Changed: Alice -> 999"]


def test_change_phone_requires_existing_contact():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    try:
        change_phone("Alice", "999", state=state, io=io)
    except BotExecutionError as e:
        assert str(e) == "contact not found: Alice"
    else:
        raise AssertionError("Expected ValueError")


def test_run_dispatches_change_phone_handler():
    inputs = iter(["add Alice 111", "change Alice 999", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    commands = {"add": add_phone, "change": change_phone}
    run(state=state, io=io, commands=commands)

    assert state.phonebook == {"alice": Contact(name="Alice", phone="999")}
    assert outputs == [
        "Welcome to the assistant bot!",
        "Added: Alice -> 111",
        "Changed: Alice -> 999",
        "Good bye!",
    ]


def test_show_phone_prints_number():
    state = State(
        identity="testbot", phonebook={"alice": Contact(name="Alice", phone="111")}
    )
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    show_phone("Alice", state=state, io=io)
    assert outputs == ["111"]


def test_show_phone_requires_existing_contact():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    try:
        show_phone("Alice", state=state, io=io)
    except BotExecutionError as e:
        assert str(e) == "contact not found: Alice"
    else:
        raise AssertionError("Expected ValueError")


def test_phone_validation_minimal_canonicalization():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    add_phone("Alice", "+1 (234) 567-890", state=state, io=io)
    assert state.phonebook["alice"].phone == "+1234567890"


def test_phone_ua_local_starts_with_0_gets_380_prefix():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    add_phone("Alice", "067-123-45-67", state=state, io=io)
    assert state.phonebook["alice"].phone == "+380671234567"


def test_empty_name_is_usage_error():
    state = State(identity="testbot", phonebook={})
    outputs: list[str] = []
    io = IO(input_fn=lambda prompt: "", output_fn=outputs.append)

    try:
        add_phone("   ", "123", state=state, io=io)
    except BotUsageError as e:
        assert str(e) == "name must not be empty"
    else:
        raise AssertionError("Expected BotUsageError")


def test_run_dispatches_show_phone_handler():
    inputs = iter(["add Alice 111", "phone Alice", "exit"])
    outputs: list[str] = []
    state = State(identity="testbot", phonebook={})
    io = IO(input_fn=lambda prompt: next(inputs), output_fn=outputs.append)

    commands = {"add": add_phone, "phone": show_phone}
    run(state=state, io=io, commands=commands)

    assert outputs == [
        "Welcome to the assistant bot!",
        "Added: Alice -> 111",
        "111",
        "Good bye!",
    ]
