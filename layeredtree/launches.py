"""The programs the GUI starts outside itself, blocked when no one
watches (`T.g~6` #j92): the page editor (`doc_editor.launch()`),
Emacs and `emacsclient` (`emacs_link`), and a browser or viewer
(`QDesktopServices.openUrl`).

Tests (each part's `tests/__init__.py`) and `--headless` runs call `block()`:
each such start is then recorded, with the test that asked for it,
instead of putting a window on the user's screen, and the code after
it goes on as though it had started.  `report()` lists them, and is
printed when a blocked process ends, so that a test that starts one
by mistake is found.
"""

import atexit
import inspect
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field


# Class `Launch`:
@dataclass(frozen=True, slots=True)
class Launch:
    """A start that was blocked.

    Attributes:
    * `what` (`tuple[str, ...]`): The program and its arguments, or
      `("open", URL)`.
    * `test` (`str`): The test that asked for it
      (`module.Class.test_name`), or "" outside a test.

    Constructor:
    * `Launch(what, test)`
    """

    # Constructor arguments:
    what: tuple[str, ...] = field(init=True)
    test: str = field(init=True)


# Whether starts are blocked (a list, so that it is set without
# `global`), and those blocked so far.
BLOCKED: list[bool] = [False]
LAUNCHES: list[Launch] = []


# Function `block()`:
def block() -> None:
    """Block every start from now on, listing them at exit."""
    if not BLOCKED[0]:
        BLOCKED[0] = True
        atexit.register(print_report)


# Function `caller_test()`:
def caller_test() -> str:
    """Return the test running now, from the stack.

    Returns:
    * (`str`): `module.Class.test_name`, or "" outside a test.
    """
    frame: inspect.FrameInfo
    for frame in inspect.stack():
        if frame.function.startswith("test"):
            module: str = str(frame.frame.f_globals.get("__name__", ""))
            owner: object = frame.frame.f_locals.get("self")
            name: str = type(owner).__name__ if owner is not None else ""
            return ".".join(
                part for part in (module, name, frame.function) if part
            )
    return ""


# Function `blocked()`:
def blocked(what: Sequence[str]) -> bool:
    """Tell whether a start is blocked, recording it if it is.

    Arguments:
    * `what` (`Sequence[str]`): The program and its arguments, or
      `("open", URL)`.

    Returns:
    * (`bool`): True when it must not be started.
    """
    if not BLOCKED[0]:
        return False
    LAUNCHES.append(Launch(tuple(what), caller_test()))
    return True


# Function `report()`:
def report() -> list[str]:
    """List the starts blocked, one line each.

    Returns:
    * (`list[str]`): `TEST: PROGRAM ARGUMENTS`.
    """
    return [
        f"{launch.test or '(no test)'}: {' '.join(launch.what)}"
        for launch in LAUNCHES
    ]


# Function `print_report()`:
def print_report() -> None:
    """Print the starts blocked, if any, on standard error."""
    lines: list[str] = report()
    if lines:
        print(
            f"{len(lines)} outside programs not started (#j92):",
            *(f"  {line}" for line in lines),
            sep="\n",
            file=sys.stderr,
        )
