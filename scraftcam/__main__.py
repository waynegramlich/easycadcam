#!/usr/bin/env python3
"""Start `scraftcam` (`T.d~8` #h55, #h58).

```
python3 -m scraftcam [--mcp PORT [--wait]] ...
./scraftcam/__main__.py ...
scraftcam ...   (installed: `[project.scripts]`)
```
"""

import sys
from pathlib import Path


# Function `console()`:
def console() -> int:
    """Run the program: the MCP port (if asked for) opens before Qt is
    imported (`T.g~6` #a48), then the GUI.

    Returns:
    * (`int`): The exit status.
    """
    # The port first; only then `run`, which imports Qt.
    # pylint: disable=import-outside-toplevel
    from overlay_tree_gui import early

    arguments: list[str] = sys.argv[1:]
    server: early.EarlyServer | None = early.open_early(arguments)

    # The GUI, told of the port already open.
    from .program import run

    run.early_server = server
    return run.main(arguments)


if __name__ == "__main__":
    # Run as a file, Python knows no package: the checkout's directory
    # (the one holding `scraftcam/`) goes on the path, and the package
    # is run as `python3 -m scraftcam` would (#h58).
    if __package__ in (None, ""):
        import runpy

        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        runpy.run_module("scraftcam", run_name="__main__")
    else:
        sys.exit(console())
