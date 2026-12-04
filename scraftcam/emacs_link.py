"""Pages sent to the user's running Emacs, which comes to the front
(`T.d~8` #f40-#f49).

An [Edit] whose editor is `emacsclient` always succeeds:

1. A server is made sure of (#f43): when none answers, `emacs
   --daemon` is started and waited for, so that every later [Edit]
   reaches the same Emacs (`-a emacs` would start a new one each
   time).
2. The page opens in a frame on the screen, never the daemon's hidden
   one (#f41), a frame already showing it first (#f45); one is made
   when there is none.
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
import time
from collections.abc import Callable, Mapping
from pathlib import Path

# How long the new daemon is waited for, and how often it is asked
# (#f49).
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
KWIN_PLUGIN: str = "scraftcam_raise_emacs"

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


def daemon_command(
    client: str, which: Callable[[str], str | None] = shutil.which
) -> list[str]:
    """Return the command that starts an Emacs server (#f43).

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program.

    Returns:
    * (`list[str]`): `emacs --daemon`, the `emacs` beside `client`
      when there is one (Windows: `runemacs`, which shows no console);
      empty when no Emacs is found.
    """
    # Beside the client first: the same Emacs.
    folder: Path = Path(client).parent
    name: str
    for name in ("runemacs.exe", "emacs.exe", "emacs"):
        if folder != Path() and (folder / name).is_file():
            return [str(folder / name), "--daemon"]
    for name in ("runemacs", "emacs"):
        found: str | None = which(name)
        if found:
            return [found, "--daemon"]
    return []


def start_daemon(
    client: str,
    runner: Runner = run,
    starter: Callable[[list[str]], None] | None = None,
    which: Callable[[str], str | None] = shutil.which,
) -> bool:
    """Start an Emacs server and wait for it to answer (#f43, #f49).

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `runner` (`Runner`):
      Runs a command.
    * `starter` (`Callable[[list[str]], None] | None`):
      Starts a program without waiting (tests give their own); `None`
      for `detached()`.
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program (tests give their own).

    Returns:
    * (`bool`): True when a server answers within `START_WAIT`.
    """
    command: list[str] = daemon_command(client, which)
    if not command:
        return False
    (starter or detached)(command)
    deadline: float = time.monotonic() + START_WAIT
    while time.monotonic() < deadline:
        if running(client, runner):
            return True
        time.sleep(START_POLL)
    return False


def detached(command: list[str]) -> None:
    """Start a program in its own session, so that it outlives the
    GUI, and reap it in the background.

    Arguments:
    * `command` (`list[str]`):
      The program and its arguments.
    """
    try:
        # Not a `with`: `emacs --daemon` forks and its parent exits;
        # `wait()` below reaps it.
        process: subprocess.Popen[bytes] = subprocess.Popen(  # pylint: disable=consider-using-with
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=os.name != "nt",
        )
    except OSError:
        return
    process.wait()


def lisp_string(text: str) -> str:
    """Return text as a Lisp string.

    Arguments:
    * `text` (`str`):
      The text.

    Returns:
    * (`str`): it in double quotes, `\\` and `"` escaped.
    """
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def open_page(client: str, page: Path, runner: Runner = run) -> bool:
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
    * (`bool`): True when Emacs took it.
    """
    lisp: str = OPEN_LISP % lisp_string(str(page))
    status: int
    output: str
    status, output = runner([client, "--eval", lisp])
    if status == 0 and output == "t":
        return True
    # No frame on the screen: a new one, for this page.
    return runner([client, "--create-frame", "--no-wait", str(page)])[0] == 0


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
    with tempfile.TemporaryDirectory(prefix="scraftcam_kwin_") as folder:
        path: Path = Path(folder) / "raise.js"
        path.write_text(script, encoding="utf-8")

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
def send(  # pylint: disable=too-many-arguments
    client: str,
    page: Path,
    *,
    runner: Runner = run,
    environment: Mapping[str, str] = os.environ,
    starter: Callable[[list[str]], None] | None = None,
    which: Callable[[str], str | None] = shutil.which,
) -> str:
    """Send a page to the user's Emacs, starting it when needed, and
    bring its window to the front (#f41-#f43).

    Arguments:
    * `client` (`str`):
      The `emacsclient` program.
    * `page` (`Path`):
      The page.
    * `runner` (`Runner`):
      Runs a command.
    * `environment` (`Mapping[str, str]`):
      The environment, for the desktop.
    * `starter` (`Callable[[list[str]], None] | None`):
      Starts the daemon without waiting (tests give their own); `None`
      for `detached()`.
    * `which` (`Callable[[str], str | None]`):
      Finds an installed program (tests give their own).

    Returns:
    * (`str`): "" when done, else what went wrong.
    """
    # A server, the same one every time (#f43).
    if not running(client, runner) and not start_daemon(
        client, runner, starter, which
    ):
        return "Emacs did not start"

    # The page, in a frame on the screen (#f41).
    if not open_page(client, page, runner):
        return f"Emacs did not open {page.name}"

    # To the front: KWin on KDE; Emacs's own raise was in the Lisp.
    if on_kde(environment):
        kwin_raise(page, runner, which)
    return ""
