#!/usr/bin/env python3

"""Task #4: `assistant_bot` — interactive CLI loop skeleton.

This is intentionally a minimal "REPL-like" loop:
- read a line from stdin (`input()`)
- decide what to do
- repeat

It includes a clean exit path to make the loop usable in practice and testable.
"""

from __future__ import annotations

import argparse
import inspect
import shlex
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import NamedTuple

CommandHandler = Callable[..., None]


class BotError(Exception):
    """Base class for assistant bot errors."""


class BotUsageError(BotError):
    """Raised when the user provided invalid command usage (wrong args, etc.)."""


class BotExecutionError(BotError):
    """Raised when a command is valid but cannot be completed (missing data, etc.)."""


@dataclass(frozen=True, slots=True)
class Contact:
    """A single phonebook entry."""

    name: str  # as entered by user when creating the contact
    phone: str  # canonical phone form


@dataclass(slots=True)
class State:
    """Domain state for the interactive loop."""

    identity: str
    phonebook: dict[str, Contact] = field(
        default_factory=dict
    )  # key is canonicalized name


class _Theme(NamedTuple):
    """Semantic color theme for console output."""

    header: str
    command: str
    error: str
    success: str
    prompt_identity: str
    prompt_symbol: str
    reset: str


_NO_COLOR = _Theme("", "", "", "", "", "", "")


def _theme(colorize: bool) -> _Theme:
    if not colorize:
        return _NO_COLOR

    try:
        from colorama import Fore, Style, just_fix_windows_console
    except ImportError:
        return _NO_COLOR

    just_fix_windows_console()
    return _Theme(
        header=Fore.YELLOW,
        command=Fore.CYAN,
        error=Fore.RED,
        success=Fore.GREEN,
        prompt_identity=Fore.CYAN,
        prompt_symbol=Fore.YELLOW,
        reset=Style.RESET_ALL,
    )


class IO(NamedTuple):
    """I/O dependencies for the interactive loop (injectable for tests)."""

    input_fn: Callable[[str], str]
    output_fn: Callable[[str], None]
    theme: _Theme = _NO_COLOR


def _handle_errors(handler: CommandHandler) -> CommandHandler:
    """Wrap *handler* so errors are caught and printed instead of crashing.

    This is the top-level error boundary for the interactive loop.
    Domain errors get user-friendly prefixes; unexpected exceptions
    are reported but the session continues.
    """

    def wrapper(*args: str, state: State, io: IO) -> None:
        try:
            handler(*args, state=state, io=io)
        except BotUsageError as e:
            io.output_fn(f"{io.theme.error}Invalid usage:{io.theme.reset} {e}")
        except BotExecutionError as e:
            io.output_fn(f"{io.theme.error}Error:{io.theme.reset} {e}")
        except Exception as e:
            io.output_fn(
                f"{io.theme.error}Internal error:{io.theme.reset} {e}. "
                "Please contact the developer."
            )

    return wrapper


def format_prompt(state: State, theme: _Theme) -> str:
    """Format the interactive prompt as: '{c1}{identity} {c2}>{reset} '."""

    return (
        f"{theme.prompt_identity}{state.identity}{theme.reset} "
        f"{theme.prompt_symbol}>{theme.reset} "
    )


def parse_command(line: str) -> list[str]:
    """Parse a raw command line into argv-like tokens.

    Rules (initial version):
    - split like a Unix shell (supports quotes)
    - normalize the first arg to lower-case
    """

    try:
        parts = shlex.split(line)
    except ValueError as e:
        raise BotUsageError("invalid command line (check quotes)") from e

    if parts:
        parts[0] = parts[0].casefold()
    return parts


def canonicalize_name(name: str) -> str:
    """Canonicalize a contact name for matching."""

    return name.strip().casefold()


def find_contact(
    phonebook: dict[str, Contact], name: str
) -> tuple[str, Contact] | None:
    """Find an existing contact by name (case-insensitive).

    Returns:
        (key, contact) if found, otherwise None.
    """

    key = canonicalize_name(name)
    contact = phonebook.get(key)
    if contact is None:
        return None
    return (key, contact)


def canonicalize_phone(phone: str) -> str:
    """Validate and canonicalize a phone number.

    Minimal policy:
    - accept digits, spaces, '-', '(', ')', and an optional leading '+'
    - canonical form: optional leading '+' + digits only
    """

    raw = phone.strip()
    if not raw:
        raise BotUsageError("phone must not be empty")

    allowed = set("0123456789+- ()")
    if any(ch not in allowed for ch in raw):
        raise BotUsageError("phone contains invalid characters")

    if "+" in raw[1:]:
        raise BotUsageError("phone '+' must be leading")

    plus = raw.startswith("+")
    digits = "".join(ch for ch in raw if ch.isdigit())
    if not digits:
        raise BotUsageError("phone must contain digits")

    # Ukrainian local numbers (0XXXXXXXXX) -> +380XXXXXXXXX.
    if not plus and digits.startswith("0"):
        return "+38" + digits

    return ("+" if plus else "") + digits


def handle_hello(*args: str, state: State, io: IO) -> None:
    """Say hello and ask how to help.

    USAGE: hello

    Command parameters:
        (none)
    """

    try:
        () = args
    except ValueError as e:
        raise BotUsageError("hello expects no arguments") from e

    io.output_fn("Hello! I'm your assistant bot. How can I help you?")


def add_phone(*args: str, state: State, io: IO) -> None:
    """Add or update a phone number for a contact.

    USAGE: add <name> <phone>

    Command parameters:
        name: Contact name.
        phone: Phone number to store.
    """

    try:
        (name, phone) = args
    except ValueError as e:
        raise BotUsageError("add expects exactly 2 arguments: <name> <phone>") from e

    name = name.strip()
    if not name:
        raise BotUsageError("name must not be empty")

    phone = canonicalize_phone(phone)

    found = find_contact(state.phonebook, name)
    if found is None:
        key = canonicalize_name(name)
        state.phonebook[key] = Contact(name=name, phone=phone)
        io.output_fn(f"Added: {name} -> {phone}")
        return

    (_, contact) = found
    if contact.phone == phone:
        io.output_fn(f"Already exists: {contact.name} -> {contact.phone}")
        return

    raise BotExecutionError(
        f"contact already exists with a different phone: "
        f"{contact.name} -> {contact.phone}. "
        f"Did you mean: change {contact.name} {phone} ?"
    )


def change_phone(*args: str, state: State, io: IO) -> None:
    """Change an existing contact's phone number.

    USAGE: change <name> <phone>

    Command parameters:
        name: Contact name (must already exist).
        phone: New phone number to store.
    """

    try:
        (name, phone) = args
    except ValueError as e:
        raise BotUsageError("change expects exactly 2 arguments: <name> <phone>") from e

    name = name.strip()
    if not name:
        raise BotUsageError("name must not be empty")

    phone = canonicalize_phone(phone)

    found = find_contact(state.phonebook, name)
    if found is None:
        raise BotExecutionError(f"contact not found: {name}")

    (key, contact) = found
    if contact.phone == phone:
        io.output_fn(f"No changes: {contact.name} -> {contact.phone}")
        return

    state.phonebook[key] = Contact(name=contact.name, phone=phone)
    io.output_fn(f"Changed: {contact.name} -> {phone}")


def show_phone(*args: str, state: State, io: IO) -> None:
    """Show a contact's phone number.

    USAGE: phone <name>

    Command parameters:
        name: Contact name (must already exist).
    """

    try:
        (name,) = args
    except ValueError as e:
        raise BotUsageError("phone expects exactly 1 argument: <name>") from e

    name = name.strip()
    if not name:
        raise BotUsageError("name must not be empty")

    found = find_contact(state.phonebook, name)
    if found is None:
        raise BotExecutionError(f"contact not found: {name}")

    (_, contact) = found
    phone = contact.phone

    io.output_fn(phone)


def list_contacts(*args: str, state: State, io: IO) -> None:
    """List all contacts in the phonebook.

    USAGE: list

    Command parameters:
        (none)
    """

    try:
        () = args
    except ValueError as e:
        raise BotUsageError("list expects no arguments") from e

    if not state.phonebook:
        io.output_fn("Phonebook is empty.")
        return

    for contact in sorted(
        state.phonebook.values(),
        key=lambda c: (c.name.casefold(), c.name),
    ):
        io.output_fn(f"{contact.name}: {contact.phone}")


def default_commands() -> dict[str, CommandHandler]:
    """Default command registry used by `main()`."""

    return {
        "hello": handle_hello,
        "add": add_phone,
        "change": change_phone,
        "phone": show_phone,
        "list": list_contacts,
        "all": list_contacts,
    }


def _help_placeholder(*args: str, state: State, io: IO) -> None:
    """Show help for commands.

    USAGE: help [command]

    Command parameters:
        command: Optional command name. If provided, prints
            detailed help for that command.
    """

    raise AssertionError("help is a special command and should not be dispatched")


def _exit_placeholder(*args: str, state: State, io: IO) -> None:
    """Exit the program.

    USAGE: exit
    """

    raise AssertionError("exit/quit are special commands and should not be dispatched")


def _all_commands(commands: dict[str, CommandHandler]) -> dict[str, CommandHandler]:
    all_commands: dict[str, CommandHandler] = dict(commands)
    all_commands.setdefault("help", _help_placeholder)
    all_commands.setdefault("exit", _exit_placeholder)
    all_commands.setdefault("quit", _exit_placeholder)
    return all_commands


def iter_help_lines(
    commands: dict[str, CommandHandler], *, io: IO = IO(lambda _: "", lambda _: None)
) -> list[str]:
    """Build formatted help lines for commands.

    - Sort by command name
    - Align the `key` column by the longest command
    - Use the first line of each handler's docstring as the description title
    """

    theme = io.theme
    colorize = theme != _NO_COLOR

    all_commands = _all_commands(commands)

    width = max((len(name) for name in all_commands), default=0)

    header = f"{theme.header}Commands:{theme.reset}" if colorize else "Commands:"
    lines: list[str] = [header]
    for name in sorted(all_commands):
        handler = all_commands[name]
        doc = inspect.getdoc(handler) or ""
        title = doc.splitlines()[0] if doc else ""
        padded = f"{name:<{width}}"
        if colorize:
            padded = f"{theme.command}{padded}{theme.reset}"
        lines.append(f"  {padded}  {title}")
    return lines


def handle_help(
    *args: str,
    state: State,
    io: IO,
    commands: dict[str, CommandHandler],
) -> None:
    """Internal implementation for the special `help [command]` command."""

    theme = io.theme
    colorize = theme != _NO_COLOR

    if not args:
        for line in iter_help_lines(commands, io=io):
            io.output_fn(line)
        return

    try:
        (topic,) = args
    except ValueError as e:
        raise BotUsageError("help expects 0 or 1 arguments: [command]") from e

    topic = topic.casefold()
    handler = _all_commands(commands).get(topic)
    if handler is None:
        io.output_fn(f"{theme.error}Unknown command:{theme.reset} {topic}")
        return

    header = f"Help for {topic}:"
    if colorize:
        io.output_fn(f"{theme.header}{header}{theme.reset}")
    else:
        io.output_fn(header)

    doc = inspect.getdoc(handler) or ""
    if not doc:
        io.output_fn("(no documentation)")
        return
    for line in doc.splitlines():
        io.output_fn(line)


def run(
    *,
    state: State,
    io: IO,
    commands: dict[str, CommandHandler],
) -> None:
    """Run the assistant bot interactive loop.

    Args:
        state: Domain state (identity + phonebook).
        io: I/O functions (input/output + theme), injectable for tests.
    """

    theme = io.theme
    colorize = theme != _NO_COLOR
    safe_commands = {
        name: _handle_errors(handler) for name, handler in commands.items()
    }

    prompt = format_prompt(state, theme)

    welcome = "Welcome to the assistant bot!"
    if colorize:
        io.output_fn(f"{theme.success}{welcome}{theme.reset}")
    else:
        io.output_fn(welcome)

    goodbye = "Good bye!"

    def _print_goodbye() -> None:
        if colorize:
            io.output_fn(f"{theme.success}{goodbye}{theme.reset}")
        else:
            io.output_fn(goodbye)

    while True:
        try:
            raw = io.input_fn(prompt)
        except EOFError, KeyboardInterrupt:
            # Graceful stop on Ctrl-D / Ctrl-C.
            io.output_fn("")
            _print_goodbye()
            return

        try:
            argv = parse_command(raw.strip())
        except BotUsageError as e:
            io.output_fn(f"{theme.error}Invalid usage:{theme.reset} {e}")
            continue
        if not argv:
            continue

        cmd = argv[0]
        if cmd in {"exit", "quit"}:
            _print_goodbye()
            return

        if cmd == "help":
            try:
                handle_help(
                    *argv[1:],
                    state=state,
                    io=io,
                    commands=commands,
                )
            except BotUsageError as e:
                io.output_fn(f"{theme.error}Invalid usage:{theme.reset} {e}")
            continue

        handler = safe_commands.get(cmd)
        if handler is None:
            io.output_fn(f"{theme.error}Unknown command:{theme.reset} {' '.join(argv)}")
            continue

        handler(*argv[1:], state=state, io=io)


def main() -> None:
    """CLI entry point for `python -m goit_pycore_hw_05.assistant_bot`."""

    parser = argparse.ArgumentParser(
        prog="assistant_bot",
        description="Interactive assistant bot.",
    )
    parser.add_argument(
        "--no-color", action="store_true", help="Disable ANSI colors in output."
    )
    args = parser.parse_args()

    run(
        state=State(identity="SapiBot", phonebook={}),
        io=IO(input_fn=input, output_fn=print, theme=_theme(not args.no_color)),
        commands=default_commands(),
    )


if __name__ == "__main__":
    main()
