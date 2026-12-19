"""The user's own editor, for pages and files (`T.d~8` #c63, #c64,
#c92a).

Pages and files ([Edit TOML File]) are edited in the user's own
editor, asked for once and kept
in `preferences.toml` (`Preferences.editor`): a command in which `{file}`
stands for the page.  The choices offered (`choices()`) come from
`$VISUAL` and `$EDITOR` first, then what is installed: Emacs, gvim
(or Vim in a terminal), VS Code.  Saves are noticed by watching the
page's directory (Vim and Emacs save by renaming), in the GUI.

No Qt here.
"""

import os
import shlex
import shutil
import subprocess
import sys
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from . import emacs_link, launches

# Where `{file}` goes in a command.
FILE: str = "{file}"

# The plain built-in [Edit] tab, and its name: only until the user
# chooses an editor of their own, so never kept (`T.ge~4` #m86,
# #m89); one kept by an older release is asked again.
BUILT_IN: str = "built-in"
BUILT_IN_NAME: str = "Raw text here, for now"

# The names of known editors' programs, for the top line (#e57).
EDITOR_NAMES: dict[str, str] = {
    "code": "VS Code",
    "emacs": "Emacs",
    "emacsclient": "Emacs",
    "gvim": "Vim",
    "nano": "nano",
    "nvim": "Neovim",
    "vim": "Vim",
}

# The choice that asks for a command of the user's own (#D11).
OTHER_NAME: str = "Other..."

# The terminals Vim may run in, best first (Linux; Windows has
# `wt`).
TERMINALS: tuple[tuple[str, str], ...] = (
    ("konsole", "konsole -e"),
    ("gnome-terminal", "gnome-terminal --"),
    ("x-terminal-emulator", "x-terminal-emulator -e"),
    ("wt", "wt"),
)


@dataclass(frozen=True, slots=True)
class Choice:
    """An editor that may be chosen.

    Attributes:
    * `name` (`str`):
      What the user is shown ("Emacs", "VS Code", ...).
    * `command` (`str`):
      Its command, `{file}` standing for the page.

    Constructor:
    * `Choice(name, command)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    command: str = field(init=True)


def choices(
    environment: Mapping[str, str],
    which: Callable[[str], str | None] = shutil.which,
) -> list[Choice]:
    """Return the editors to offer, the likeliest first.

    Arguments:
    * `environment` (`Mapping[str, str]`):
      The environment (`$VISUAL`, `$EDITOR`).
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program (tests give their own).

    Returns:
    * (`list[Choice]`): your running Emacs when `emacsclient` is
      installed (#e42), `$VISUAL`, `$EDITOR` (a terminal editor in a
      terminal), then Emacs, gvim or Vim, VS Code, as installed;
      each command once.
    """
    # The user's running Emacs first, in a frame it has, not waited
    # for (#d60, #e42): `$VISUAL` and `$EDITOR` are for programs that
    # wait, such as `git commit`; a new Emacs when none runs a server.
    found: list[Choice] = []
    if which("emacsclient"):
        emacs: str = f"emacsclient --reuse-frame --no-wait -a emacs {FILE}"
        found.append(
            Choice("Emacs (your running Emacs, a frame it has)", emacs)
        )

    # The user's own, then the other known ones.
    variable: str
    for variable in ("VISUAL", "EDITOR"):
        named: str = environment.get(variable, "").strip()
        if named:
            found.append(Choice(f"${variable} ({named})", own(named, which)))
    if not which("emacsclient") and which("emacs"):
        found.append(Choice("Emacs", f"emacs {FILE}"))
    if which("gvim"):
        found.append(Choice("Vim", f"gvim {FILE}"))
    elif which("vim"):
        found.append(Choice("Vim", in_terminal(f"vim {FILE}", which)))
    if which("code"):
        found.append(Choice("VS Code", f"code {FILE}"))

    # Each command once.
    unique: list[Choice] = []
    choice: Choice
    for choice in found:
        if choice.command not in [kept.command for kept in unique]:
            unique.append(choice)
    return unique


def own(named: str, which: Callable[[str], str | None]) -> str:
    """Return the command for an editor named by `$VISUAL`/`$EDITOR`.

    Arguments:
    * `named` (`str`):
      The variable's value (a program, perhaps with arguments).
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program.

    Returns:
    * (`str`): the command; a terminal editor (Vim, nano, ...) run
      in a terminal.
    """
    program: str = Path(shlex.split(named)[0]).name
    command: str = f"{named} {FILE}"
    terminal_only: bool = program in ("vi", "vim", "nvim", "nano", "micro")
    return in_terminal(command, which) if terminal_only else command


def in_terminal(command: str, which: Callable[[str], str | None]) -> str:
    """Return a command run in the first terminal installed.

    Arguments:
    * `command` (`str`):
      The command.
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program.

    Returns:
    * (`str`): the command inside a terminal; unchanged when none is
      found.
    """
    program: str
    prefix: str
    for program, prefix in TERMINALS:
        if which(program):
            return f"{prefix} {command}"
    return command


def arguments(command: str, page: Path) -> list[str]:
    """Return the program and arguments that edit a page.

    Arguments:
    * `command` (`str`):
      The editor's command, with `{file}`.
    * `page` (`Path`):
      The page.

    Returns:
    * (`list[str]`): the words, `{file}` replaced by the page (the
      page added at the end when the command has no `{file}`).

    Raises:
    * `ValueError`: If the command is empty or can not be split.
    """
    words: list[str] = shlex.split(command)
    if not words:
        raise ValueError("no editor command")
    if FILE not in command:
        return [*words, str(page)]
    return [word.replace(FILE, str(page)) for word in words]


def editor_name(command: str) -> str:
    """Return the editor's name, for the top line (#e57).

    Arguments:
    * `command` (`str`):
      The editor's command, with `{file}`.

    Returns:
    * (`str`): "Emacs", "Vim", "VS Code", ... (a terminal's editor
      named, not the terminal); else the program's own name; "your
      editor" when the command can not be split.
    """
    try:
        words: list[str] = shlex.split(command)
    except ValueError:
        return "your editor"
    word: str
    for word in words:
        name: str = EDITOR_NAMES.get(Path(word).name, "")
        if name:
            return name
    return Path(words[0]).name if words else "your editor"


def launch(command: str, page: Path) -> subprocess.Popen[bytes]:
    """Start an editor other than Emacs on a page, not waiting for it;
    a thread waits, so that it leaves no zombie (#e58).

    Arguments:
    * `command` (`str`):
      The editor's command, with `{file}`.
    * `page` (`Path`):
      The page.

    Returns:
    * (`subprocess.Popen[bytes]`): the editor, running.

    Raises:
    * `ValueError`: If the command is empty or can not be split.
    * `OSError`: If it can not be started.
    """
    # Its own session, so that closing the GUI leaves it open; not a
    # `with`: it outlives this call, waited for by the thread below.
    # A stand-in that ends at once, when no one watches (#j92).
    words: list[str] = arguments(command, page)
    if launches.blocked(words):
        words = [sys.executable, "-c", "pass"]
    process: subprocess.Popen[bytes] = subprocess.Popen(  # pylint: disable=consider-using-with
        words,
        stdin=subprocess.DEVNULL,
        start_new_session=os.name != "nt",
    )

    # Waited for in a daemon thread: the GUI never blocks on it.
    waiter: threading.Thread = threading.Thread(
        target=process.wait, name="editor-wait", daemon=True
    )
    waiter.start()
    return process


def edit(
    command: str,
    page: Path,
    said: Callable[[str], None] | None = None,
) -> str:
    """Open a page in the user's editor, not waiting for it.

    `emacsclient` goes through `emacs_link`, in a thread: the user's
    Emacs (started when none runs) opens it in a frame on the screen
    and comes to the front (#f41-#f43); other editors are started as
    they are (`launch()`).

    Arguments:
    * `command` (`str`):
      The editor's command, with `{file}`.
    * `page` (`Path`):
      The page.
    * `said` (`Callable[[str], None] | None`):
      Told what went wrong when Emacs could not take the page (from
      the thread), else `None`.

    Returns:
    * (`str`): what the top line says: the page opened, or Emacs
      being started first (#f49).

    Raises:
    * `ValueError`: If the command is empty or can not be split.
    * `OSError`: If it can not be started.
    """
    # Not Emacs: started as it is.
    words: list[str] = arguments(command, page)
    name: str = editor_name(command)
    if not emacs_link.is_emacsclient(words):
        launch(command, page)
        return (
            f"Opened {page.name} in {name}; if its window is behind this"
            " one, switch to it."
        )

    # Emacs: sent from a thread, so that the GUI never waits on it.
    client: str = words[0]
    starting: bool = not emacs_link.running(client)

    def send() -> None:
        """Send the page, saying what went wrong, if anything."""
        problem: str = emacs_link.send(client, page)
        if problem and said is not None:
            said(f"{problem}: {page.name} is not open in it.")

    sender: threading.Thread = threading.Thread(
        target=send, name="emacs-send", daemon=True
    )
    sender.start()
    if starting:
        return f"Starting Emacs for {page.name}..."
    return f"Opened {page.name} in Emacs."
