"""Pages sent to the user's running Emacs, which comes to the front
(`T.d~8` #f40-#f49, #g31-#g33).

An [Edit] whose editor is `emacsclient` always ends with the page in
an Emacs window on the screen:

1. When no Emacs server answers, an ordinary Emacs is started with
   the page, a window on the screen that makes itself the server (as
   the user's own `~/.emacs` may too), never a hidden daemon (#g32);
   every later [Edit] reaches it, and closing it leaves nothing
   behind.
2. Otherwise the page opens in a frame on the screen, never a
   daemon's hidden one (#f41), a frame already showing it first
   (#f45); one is made when there is none.  Made while some other
   Emacs runs, the top line says so (#g33).
3. That frame comes to the front (#f42): on KDE by a short KWin
   script over D-Bus, which KWin always obeys; elsewhere Emacs raises
   itself, as well as the desktop lets it (GNOME and Windows are
   untested, #f47).

No Qt here; the caller runs `send()` in a thread.
"""

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import assert_never

from . import identity, launches

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# How long a started Emacs's server is waited for, and how often it is
# asked (#f49).
START_WAIT: float = 10.0
START_POLL: float = 0.2

# How long one `emacsclient` or `qdbus6` call may take.
CALL_TIMEOUT: float = 10.0

# The Lisp that opens the page in a frame on the screen: one showing
# it, else the selected one when it is shown, else any shown; `nil`
# when there is none (#f41, #f45).  `%s` is the page, as a Lisp
# string.
OPEN_LISP: str = """\
(let* ((page %s)
       (shown (lambda (frame)
                (and (display-graphic-p frame) (frame-visible-p frame))))
       (buffer (find-buffer-visiting page))
       (frames (seq-filter shown (cons (selected-frame) (frame-list))))
       (frame (or (and buffer
                       (seq-find (lambda (frame)
                                   (get-buffer-window buffer frame))
                                 frames))
                  (car frames))))
  (when frame
    (make-frame-visible frame)
    (select-frame-set-input-focus frame)
    (let ((window (and buffer (get-buffer-window buffer frame))))
      (if window
          (select-window window)
        (find-file page)))
    (raise-frame frame)
    (redisplay t)
    t))"""

# The Lisp given to an Emacs we start: it becomes the server, unless
# one already runs (the user's init file may have started it, #g32).
SERVER_LISP: str = (
    "(progn (require 'server) (unless (server-running-p) (server-start)))"
)

# The KWin script that brings Emacs's window forward: the one whose
# title names the page, else any of Emacs's (#f42, #f45).  `%s` is
# the page's name, as a JavaScript string.
KWIN_SCRIPT: str = """\
const name = %s;
let found = null;
for (const window of workspace.windowList()) {
    if (window.resourceClass.toLowerCase().indexOf("emacs") < 0) {
        continue;
    }
    if (found === null || window.caption.indexOf(name) >= 0) {
        found = window;
    }
}
if (found !== null) {
    found.minimized = false;
    workspace.activeWindow = found;
}
"""

# KWin's D-Bus names.
KWIN_SERVICE: str = "org.kde.KWin"
KWIN_PLUGIN: str = f"{APP}_raise_emacs"

# Runs a command and gives its exit status and output (tests give
# their own).
Runner = Callable[[list[str]], tuple[int, str]]


def run(words: list[str]) -> tuple[int, str]:
    """Run a command, not waiting longer than `CALL_TIMEOUT`.

    Arguments:
    * `words` (`list[str]`):
      The program and its arguments.

    Returns:
    * (`tuple[int, str]`): its exit status (-1 when it could not be
      run or took too long) and what it printed.
    """
    # Not when no one watches (#j92): as though it could not be run.
    if launches.blocked(words):
        return -1, ""
    try:
        done: subprocess.CompletedProcess[str] = subprocess.run(
            words,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
            timeout=CALL_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return -1, ""
    return done.returncode, done.stdout.strip()


def is_emacsclient(words: list[str]) -> bool:
    """Return whether an editor's command is `emacsclient`.

    Arguments:
    * `words` (`list[str]`):
      The command's words.

    Returns:
    * (`bool`): True for `emacsclient` (or `emacsclientw`, Windows).
    """
    return bool(words) and Path(words[0]).stem in (
        "emacsclient",
        "emacsclientw",
    )


def running(client: str, runner: Runner = run) -> bool:
    """Return whether an Emacs server answers.

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `runner` (`Runner`):
      Runs a command.

    Returns:
    * (`bool`): True when `emacsclient --eval t` succeeds.
    """
    return runner([client, "--eval", "t"])[0] == 0


def emacs_command(
    client: str, page: Path, which: Callable[[str], str | None]
) -> list[str]:
    """Return the command that starts an ordinary Emacs on the page,
    which makes itself the server (#g32).

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `page` (`Path`):
      The page.
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program.

    Returns:
    * (`list[str]`): `emacs --eval SERVER_LISP PAGE`, the `emacs`
      beside `client` when there is one (Windows: `runemacs`, which
      shows no console); empty when no Emacs is found.
    """
    # Beside the client first: the same Emacs.
    folder: Path = Path(client).parent
    emacs: str = ""
    name: str
    for name in ("runemacs.exe", "emacs.exe", "emacs"):
        if not emacs and folder != Path() and (folder / name).is_file():
            emacs = str(folder / name)
    for name in ("runemacs", "emacs"):
        emacs = emacs or which(name) or ""
    return [emacs, "--eval", SERVER_LISP, str(page)] if emacs else []


def detached(command: list[str]) -> None:
    """Start a program in its own session, so that it outlives the
    GUI; a thread reaps it when it ends.

    Arguments:
    * `command` (`list[str]`):
      The program and its arguments.
    """
    # Not when no one watches (#j92).
    if launches.blocked(command):
        return
    try:
        # Not a `with`: it runs on; the thread below waits for it.
        process: subprocess.Popen[bytes] = subprocess.Popen(  # pylint: disable=consider-using-with
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=os.name != "nt",
        )
    except OSError:
        return
    threading.Thread(
        target=process.wait, name="emacs-reap", daemon=True
    ).start()


def other_emacs(server: int) -> list[int]:
    """Return the Emacs processes other than the server's (#g33).

    Arguments:
    * `server` (`int`):
      The server's PID.

    Returns:
    * (`list[int]`): their PIDs, from `/proc` (Linux); empty elsewhere.
    """
    found: list[int] = []
    place: Path
    for place in Path("/proc").glob("[0-9]*"):
        try:
            words: list[str] = (
                (place / "cmdline").read_bytes().decode().split("\0")
            )
        except (OSError, UnicodeDecodeError):
            continue
        if Path(words[0]).name == "emacs" and int(place.name) != server:
            found.append(int(place.name))
    return sorted(found)


def server_pid(client: str, runner: Runner) -> int:
    """Return the PID of the Emacs whose server answers.

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `runner` (`Runner`):
      Runs a command.

    Returns:
    * (`int`): its PID; -1 when it does not say.
    """
    status: int
    output: str
    status, output = runner([client, "--eval", "(emacs-pid)"])
    return int(output) if status == 0 and output.isdigit() else -1


# Class `Opened`:
class Opened(StrEnum):
    """Where a page was opened in a running Emacs (#f41, #g33)."""

    SHOWN = "shown"  # In a frame already on the screen.
    NEW_FRAME = "new frame"  # In a frame made for it: none was shown.
    FAILED = "failed"  # Not at all.


# Class `Outside`:
@dataclass(frozen=True, slots=True)
class Outside:
    """What `send()` uses of the world, so that tests give their own.

    Attributes:
    * `runner` (`Runner`):
      Runs a command and gives its status and output.
    * `starter` (`Callable[[list[str]], None]`):
      Starts a program without waiting for it.
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program.
    * `others` (`Callable[[int], list[int]]`):
      Gives the other Emacs processes, by the server's own PID.

    Constructor:
    * `Outside(runner, starter, which, others)`
    """

    # Constructor arguments:
    runner: Runner = field(init=True, default=run)
    starter: Callable[[list[str]], None] = field(init=True, default=detached)
    which: Callable[[str], str | None] = field(init=True, default=shutil.which)
    others: Callable[[int], list[int]] = field(init=True, default=other_emacs)


def start_emacs(client: str, page: Path, outside: Outside) -> bool:
    """Start an ordinary Emacs on the page and wait for its server
    (#g32, #f49).

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `page` (`Path`):
      The page.
    * `outside` (`Outside`):
      What is used of the world.

    Returns:
    * (`bool`): True when its server answers within `START_WAIT`.
    """
    command: list[str] = emacs_command(client, page, outside.which)
    if not command:
        return False
    outside.starter(command)
    deadline: float = time.monotonic() + START_WAIT
    while time.monotonic() < deadline:
        if running(client, outside.runner):
            return True
        time.sleep(START_POLL)
    return False


def lisp_string(text: str) -> str:
    """Return text as a Lisp string.

    Arguments:
    * `text` (`str`):
      The text.

    Returns:
    * (`str`): it in double quotes, `\\` and `"` escaped.
    """
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def open_page(client: str, page: Path, runner: Runner = run) -> Opened:
    """Open the page in a frame on the screen, making one when there
    is none (#f41, #f45).

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `page` (`Path`):
      The page.
    * `runner` (`Runner`):
      Runs a command.

    Returns:
    * (`Opened`): where.
    """
    lisp: str = OPEN_LISP % lisp_string(str(page))
    status: int
    output: str
    status, output = runner([client, "--eval", lisp])
    if status == 0 and output == "t":
        return Opened.SHOWN
    # No frame on the screen: a new one, for this page.
    made: int = runner([client, "--create-frame", "--no-wait", str(page)])[0]
    return Opened.NEW_FRAME if made == 0 else Opened.FAILED


def on_kde(environment: Mapping[str, str]) -> bool:
    """Return whether the desktop is KDE's (#f42).

    Arguments:
    * `environment` (`Mapping[str, str]`):
      The environment (`XDG_CURRENT_DESKTOP`).

    Returns:
    * (`bool`): True on KDE.
    """
    desktops: list[str] = environment.get("XDG_CURRENT_DESKTOP", "").split(":")
    return "KDE" in desktops


def kwin_raise(
    page: Path,
    runner: Runner = run,
    which: Callable[[str], str | None] = shutil.which,
) -> bool:
    """Bring Emacs's window forward with a KWin script over D-Bus,
    loaded, run and unloaded at once (#f42).

    Arguments:
    * `page` (`Path`):
      The page, whose name the window's title holds.
    * `runner` (`Runner`):
      Runs a command.
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program.

    Returns:
    * (`bool`): True when KWin ran the script.
    """
    qdbus: str | None = which("qdbus6") or which("qdbus")
    if qdbus is None:
        return False

    # The script, in a file of its own: KWin loads scripts by path.
    script: str = KWIN_SCRIPT % json.dumps(page.name)
    with tempfile.TemporaryDirectory(prefix=f"{APP}_kwin_") as folder:
        path: Path = Path(folder) / "raise.js"
        path.write_text(script, encoding="utf-8", newline="\n")

        # Any old copy unloaded first: a name is loaded once.
        scripting: list[str] = [qdbus, KWIN_SERVICE, "/Scripting"]
        runner(
            [*scripting, "org.kde.kwin.Scripting.unloadScript", KWIN_PLUGIN]
        )
        status: int
        number: str
        status, number = runner(
            [
                *scripting,
                "org.kde.kwin.Scripting.loadScript",
                str(path),
                KWIN_PLUGIN,
            ]
        )
        if status != 0 or not number.lstrip("-").isdigit() or int(number) < 0:
            return False
        ran: bool = (
            runner(
                [
                    qdbus,
                    KWIN_SERVICE,
                    f"/Scripting/Script{number}",
                    "org.kde.kwin.Script.run",
                ]
            )[0]
            == 0
        )
        runner(
            [*scripting, "org.kde.kwin.Scripting.unloadScript", KWIN_PLUGIN]
        )
    return ran


# Keyword-only seams for tests make the extra arguments.
def send(
    client: str,
    page: Path,
    *,
    environment: Mapping[str, str] = os.environ,
    outside: Outside | None = None,
) -> str:
    """Send a page to the user's Emacs, starting one when none runs a
    server, and bring its window to the front (#f41-#f43, #g32, #g33).

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `page` (`Path`):
      The page.
    * `environment` (`Mapping[str, str]`):
      The environment, for the desktop.
    * `outside` (`Outside | None`):
      What is used of the world; `None` for the real one.

    Returns:
    * (`str`): "" when done; else what the top line should say: what
      went wrong, or that the page went to an Emacs other than one
      already running.
    """
    world: Outside = Outside() if outside is None else outside

    # No server: an ordinary Emacs started on the page (#g32).
    said: str = ""
    if not running(client, world.runner):
        if not start_emacs(client, page, world):
            return "Emacs did not start"
    else:
        # The page, in a frame on the screen (#f41).
        opened: Opened = open_page(client, page, world.runner)
        match opened:
            case Opened.SHOWN:
                pass
            case Opened.NEW_FRAME:
                # A new window, while some other Emacs runs: say which
                # is which (#g33).
                server: int = server_pid(client, world.runner)
                others: list[int] = world.others(server)
                if others:
                    said = (
                        f"Your other Emacs (PID {others[0]}) runs no "
                        f"server: {page.name} opened in a new window of "
                        f"the Emacs that does (PID {server})."
                    )
            case Opened.FAILED:
                return f"Emacs did not open {page.name}"
            case _:
                assert_never(opened)

    # To the front: KWin on KDE; Emacs's own raise was in the Lisp.
    if on_kde(environment):
        kwin_raise(page, world.runner, world.which)
    return said
