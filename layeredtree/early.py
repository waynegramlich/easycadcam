"""MCP before anything else (`T.g~6` #a48): testing drives start-up.

The application's main module (`Identity.main_module`) calls
`open_early()` in its first lines, before Qt and the GUI are
imported (they take most of a start).  With `--mcp PORT` the port
is open at once, answering:

* `startup()`: where start-up is ("waiting for start", "importing
  the GUI", "ready", or what failed);
* `start(home, shop)`: with `--wait`, lets start-up go on, with
  where everything easycadcam writes for itself goes (`home`, in
  place of `~/.easycadcam/`) and the shop to show.

Any other call waits for the GUI to be up, or, while waiting for
`start`, is refused: "not started yet".
Once it is, `ready()` hands calls to Qt's main thread.  Only the
standard library and `layeredtree.exposed` are imported here.
"""

import threading
from collections.abc import Callable
from pathlib import Path

from . import home as home_module
from .exposed import exposed, server
from .overrides import override

# How long a GUI call waits for start-up to finish, in seconds.
WAIT: float = 120.0

# The calls answered before the GUI is up.
EARLY_CALLS: frozenset[str] = frozenset({"startup", "start"})


# Class `EarlyServer`:
class EarlyServer(server.Server):
    """An MCP server that refuses GUI calls until the GUI is up.

    Attributes:
    * `phase` (`str`): Where start-up is, for `startup()`.
    * `up` (`bool`): True once the GUI answers calls.
    * `wanted` (`threading.Event`): Set by `start()`, or at once
      without `--wait`.
    * `gui_up` (`threading.Event`): Set when the GUI answers calls.
    * `home` (`str`): The home `start()` gave, "" for the usual.
    * `shop` (`str`): The shop `start()` gave, "" for the usual.
    """

    def __init__(self) -> None:
        """Make the server, calls run where they arrive until `ready()`."""
        super().__init__()
        self.phase: str = "starting"
        self.up: bool = False
        self.wanted: threading.Event = threading.Event()
        self.gui_up: threading.Event = threading.Event()
        self.home: str = ""
        self.shop: str = ""

    @override
    def tool(self, name: str, arguments: dict[str, object]) -> str:
        """Run a tool, refusing GUI calls until the GUI is up.

        Arguments:
        * `name` (`str`): `find`, `describe` or `call`.
        * `arguments` (`dict[str, object]`): The tool's arguments.

        Returns:
        * (`str`): The tool's answer.

        Raises:
        * `exposed.ExposedError`: For a GUI call before the GUI is up.
        """
        # A GUI call while start-up runs waits for it (a client that
        # only waited for the port); while waiting for `start`, it
        # is refused.
        function: object = arguments.get("name", "")
        early: bool = str(function).rsplit(".", 1)[-1] in EARLY_CALLS
        waits: bool = not self.up and name == "call" and not early
        if waits and (not self.wanted.is_set() or not self.gui_up.wait(WAIT)):
            raise exposed.ExposedError(
                f"not started yet ({self.phase}): call `startup` to see "
                "where start-up is"
            )
        return super().tool(name, arguments)

    def ready(self, runner: server.Runner) -> None:
        """Hand every call to the GUI from now on.

        Arguments:
        * `runner` (`server.Runner`): Runs a call on Qt's main thread.
        """
        self.runner = runner
        self.phase = "ready"
        self.up = True
        self.gui_up.set()


# The server, while there is one.
EARLY: EarlyServer | None = None


# Function `startup()`:
@exposed.reads
def startup() -> str:
    """Say where start-up is ("ready" once the GUI answers calls).

    Returns:
    * (`str`): The phase.
    """
    return "no MCP" if EARLY is None else EARLY.phase


# Function `start()`:
@exposed.changes
def start(home: str = "", shop: str = "") -> str:
    """Let a `--wait` start go on, with its home and shop.

    Arguments:
    * `home` (`str`): Where everything easycadcam writes for itself
      goes, in place of `~/.easycadcam/` ("" for that).
    * `shop` (`str`): The shop's directory or `shop.toml` to show
      ("" for the one shown last).

    Returns:
    * (`str`): What start-up does now.
    """
    if EARLY is None or EARLY.wanted.is_set():
        return "already started"
    EARLY.home = home
    EARLY.shop = shop
    EARLY.wanted.set()
    return "starting"


# Function `option()`:
def option(arguments: list[str], name: str) -> str:
    """Return a command line option's value, without `argparse`.

    Arguments:
    * `arguments` (`list[str]`): The command line, less the program.
    * `name` (`str`): E.g. `--mcp`.

    Returns:
    * (`str`): Its value (`--mcp 8765` or `--mcp=8765`), "" if absent.
    """
    for index, argument in enumerate(arguments):
        if argument == name and index + 1 < len(arguments):
            return arguments[index + 1]
        if argument.startswith(f"{name}="):
            return argument.partition("=")[2]
    return ""


# Function `open_early()`:
def open_early(
    arguments: list[str], say: Callable[[str], None] | None = None
) -> EarlyServer | None:
    """Open the MCP port first, if `--mcp` asks; with `--wait`, wait
    for `start` and take its home before anything else is read.

    Arguments:
    * `arguments` (`list[str]`): The command line, less the program.
    * `say` (`Callable[[str], None] | None`): Says where MCP is;
      `None` prints it at once (a client waits for the line).

    Returns:
    * (`EarlyServer | None`): The server, `None` without `--mcp`.

    Raises:
    * `SystemExit`: When the port can not be opened.
    """
    global EARLY  # pylint: disable=global-statement
    port: str = option(arguments, "--mcp")
    if not port.isdigit() or int(port) == 0:
        return None
    EARLY = EarlyServer()
    try:
        server.serve(int(port), EARLY)
    except OSError as error:
        raise SystemExit(f"Can not open port {port}: {error}") from error
    line: str = f"MCP on http://127.0.0.1:{port}{server.PATH}"
    if say is None:
        print(line, flush=True)
    else:
        say(line)
    if "--wait" not in arguments:
        EARLY.wanted.set()
    else:
        EARLY.phase = "waiting for start"
        EARLY.wanted.wait()
        if EARLY.home:
            home_module.HOME_DIRECTORY = (
                Path(EARLY.home).expanduser().resolve()
            )
            home_module.STATE_DIRECTORY = home_module.HOME_DIRECTORY
    EARLY.phase = "importing the GUI"
    return EARLY
