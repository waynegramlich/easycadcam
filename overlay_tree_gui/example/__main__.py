"""Run the overlay tree GUI on its example tree (`T.g~6` #S7):
```
python3 -m overlay_tree_gui.example [--headless | --check]
```
`--check` builds the window offscreen and prints, as JSON, the tree's
labels and any module of `scraftcam` loaded (none: the GUI runs
alone); the tests run it.
"""

import json
import sys

from overlay_tree_gui.example import TREE

# Only after the example is the application.
# pylint: disable=wrong-import-position
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.gui.window import (
    Window,
    make_application,
    run,
)

# pylint: enable=wrong-import-position


# Function `check()`:
def check() -> int:
    """Build the example's window offscreen and print what it shows.

    Returns:
    * (`int`): 0.
    """
    qt_application: object = make_application(headless=True)
    model: App = App(TREE / "tree.toml", None)
    top: Window = Window(model)
    top.show()
    report: dict[str, object] = {
        "labels": sorted(node.label() for node in top.tree.nodes.values()),
        "scraftcam": sorted(
            name for name in sys.modules if name.split(".")[0] == "scraftcam"
        ),
        "message": model.latest().text,
    }
    top.close()
    del qt_application
    print(json.dumps(report))
    return 0


# Function `main()`:
def main(arguments: list[str]) -> int:
    """Show the example tree until the last window closes, or check it.

    Arguments:
    * `arguments` (`list[str]`): `--headless` to draw offscreen,
      `--check` to check it.

    Returns:
    * (`int`): Qt's exit status.
    """
    if "--check" in arguments:
        return check()
    model: App = App(TREE / "tree.toml", None)
    return run(model, headless="--headless" in arguments, mcp_port=0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
