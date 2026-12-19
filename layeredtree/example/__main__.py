"""Run the layered tree GUI on its example tree (`T.g~6` #S7):
```
python3 -m layeredtree.example [--headless] [--mcp PORT [--wait]]
python3 -m layeredtree.example --check
python3 -m layeredtree.example -h
```
`--mcp PORT` serves MCP, the port opened before Qt is imported (as
`easycadcam`'s, `T.g~6` #a48); with `--wait`, start-up waits for
MCP's `start`, which may name the tree to show (`T.t~5` #q09).
Shown on the screen from `layeredtree`'s own clone, it serves MCP on
the clone's port without being asked (`T.mi~2` #S3), so that what the
user sees can be looked into; `--mcp 0` serves none.
`--check` builds the window offscreen and prints, as JSON, its first
view and the tree's labels in it, the labels in Everything, the
window's text (#j90), any module of `easycadcam` loaded (none: the
GUI runs alone) and any program it tried to start (none:
`--check` blocks them, #j94); the tests run it.  `-h` says all
this and the GUI's commands, and an unknown option is refused, the
GUI not opened (`T.ge~4` #s21).
"""

import argparse
import json
import sys
from pathlib import Path

import layeredtree
from layeredtree import clone, commands, early, home, identity, launches
from layeredtree.example import TREE
from layeredtree.workspace import DEFAULT, WORKSPACES, convert

# Only after the example is the application; Qt only once the MCP
# port is open (#a48), so the GUI's modules are imported in the
# functions.
# pylint: disable=import-outside-toplevel


# Function `check()`:
def check() -> int:
    """Build the example's window offscreen and print what it shows.

    Returns:
    * (`int`): 0.
    """
    from layeredtree.gui.app import App
    from layeredtree.gui.window import Window, make_application
    from layeredtree.packages import require

    require("PySide6")
    from PySide6.QtWidgets import QAbstractButton, QLabel

    # No one watches: no editor or browser starts (#j92, #j94).
    launches.block()
    qt_application: object = make_application(headless=True)
    model: App = App(TREE / "tree.toml")
    top: Window = Window(model)
    top.show()

    # A first start's view (`T.ge~4` #m92), then everything.
    view: str = top.view
    first: list[str] = sorted(node.label() for node in top.tree.nodes.values())
    top.choose_view("Everything")
    report: dict[str, object] = {
        "view": view,
        "first": first,
        "labels": sorted(node.label() for node in top.tree.nodes.values()),
        "easycadcam": sorted(
            name for name in sys.modules if name.split(".")[0] == "easycadcam"
        ),
        "message": model.latest().text,
        "launched": [list(launch.what) for launch in launches.LAUNCHES],
        "text": sorted(
            [button.text() for button in top.findChildren(QAbstractButton)]
            + [label.text() for label in top.findChildren(QLabel)]
            + [top.guide_text()]
        ),
    }
    top.close()
    del qt_application
    print(json.dumps(report))
    return 0


# Function `parser()`:
def parser() -> argparse.ArgumentParser:
    """Return the command line's parser: the GUI's options, its
    commands named under them (`T.ge~4` #s21).

    Returns:
    * (`argparse.ArgumentParser`): The parser.
    """
    made: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="python3 -m layeredtree.example",
        description="Show the layered tree GUI on its example tree.",
        epilog=commands.epilog(),
    )
    made.add_argument("--headless", action="store_true", help="draw offscreen")
    made.add_argument(
        "--mcp",
        metavar="PORT",
        type=int,
        help="serve MCP on PORT, opened before Qt starts (0: none; a "
        "clone's own port when shown from `layeredtree`'s clone)",
    )
    made.add_argument(
        "--wait",
        action="store_true",
        help="with --mcp, wait for MCP's `start`, which may name the tree",
    )
    made.add_argument(
        "--check",
        action="store_true",
        help="build the window offscreen and print what it shows (JSON)",
    )
    return made


# Function `start_tree()`:
def start_tree(server: early.EarlyServer | None) -> Path:
    """Return the tree's root file to show: the one MCP's `start`
    named (`--wait`), else the example's.

    Arguments:
    * `server` (`early.EarlyServer | None`): The early MCP server.

    Returns:
    * (`Path`): The root file.
    """
    if server is None or not server.shop:
        return TREE / "tree.toml"
    place: Path = Path(server.shop).expanduser().resolve()
    return place if place.is_file() else place / "tree.toml"


# Function `clone_port()`:
def clone_port(top: Path) -> int:
    """Return the port of `layeredtree`'s own clone (`T.mi~2` #S3).

    Arguments:
    * `top` (`Path`): The checkout's top.

    Returns:
    * (`int`): Its port; 0 when `top` is no clone, the other side's
      (whose own GUI serves there), or its file is bad.
    """
    try:
        found: clone.Clone | None = clone.read(top)
    except (TypeError, ValueError):
        return 0
    if found is None or found.side != layeredtree.__name__:
        return 0
    return found.port


# Function `open_port()`:
def open_port(
    arguments: list[str], *, headless: bool, top: Path
) -> tuple[early.EarlyServer | None, int]:
    """Open the MCP port: `--mcp`'s; else, shown on the screen, the
    clone's own, going on without one when it is taken.

    Arguments:
    * `arguments` (`list[str]`): The command line, less the program.
    * `headless` (`bool`): Whether it draws offscreen.
    * `top` (`Path`): The checkout's top.

    Returns:
    * (`tuple[early.EarlyServer | None, int]`): The server and its
      port; `None` and 0 for none.

    Raises:
    * `SystemExit`: When `--mcp`'s port can not be opened.
    """
    asked: str = early.option(arguments, "--mcp")
    if asked or headless:
        server: early.EarlyServer | None = early.open_early(arguments)
        return server, 0 if server is None else int(asked)
    port: int = clone_port(top)
    if not port:
        return None, 0
    try:
        return early.open_early([*arguments, "--mcp", str(port)]), port
    except SystemExit as error:
        print(f"{error}; no MCP", file=sys.stderr)
        return None, 0


# Function `main()`:
def main(arguments: list[str]) -> int:
    """Show the example tree until the last window closes, or check it.

    Arguments:
    * `arguments` (`list[str]`): `--headless` to draw offscreen,
      `--mcp PORT` (and `--wait`) to serve MCP, `--check` to check it.

    Returns:
    * (`int`): Qt's exit status.
    """
    # One of the GUI's own commands, run for this application (#k79);
    # else the options, `-h` or a mistake ending here (`T.ge~4` #s21).
    if commands.is_command(arguments):
        return commands.run(arguments)
    options: argparse.Namespace = parser().parse_args(arguments)
    if options.check:
        return check()

    # The port first (with `--wait`, until `start`); then Qt.
    server: early.EarlyServer | None
    port: int
    server, port = open_port(
        arguments,
        headless=bool(options.headless),
        top=identity.current().checkout(),
    )
    from layeredtree.gui.app import App
    from layeredtree.gui.window import run

    model: App = App(start_tree(server))

    # Its own workspace, so that its sources are checked and what is
    # switched off is kept (`T.d~3` #w01): in its home, never a
    # clone's `.state/`, which `easycadcam`'s GUI keeps its own in.
    model.workspace = home.HOME_DIRECTORY / WORKSPACES / f"{DEFAULT}.toml"
    convert(model.workspace)
    model.reload_tree()

    # Its windows, tabs and sub-tabs come back the next time, and a
    # recording says what it started from (`T.mi~2` #S7, #y11).
    model.keep_layout = not options.headless
    return run(
        model,
        headless=bool(options.headless),
        mcp_port=port,
    )


# Function `console()`:
def console() -> int:
    """Run the example as the installed `layeredtree` command
    (`pyproject.toml`, `T.pr~6` #s79).

    Returns:
    * (`int`): The exit status.
    """
    return main(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(console())
