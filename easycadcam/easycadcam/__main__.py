#!/usr/bin/env python3
"""Start `easycadcam` (`T.d~8` #h55, #h58).

```
python3 -m easycadcam [--mcp PORT [--wait]] ...
python3 -m easycadcam COMMAND ...   (the GUI's own commands: `check_sources`,
                                    `docs_html`, `doc_check`, `drive`)
./easycadcam/__main__.py ...
easycadcam ...   (installed: `[project.scripts]`)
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
    from layeredtree import commands, early

    # One of the GUI's own commands, run for this application (#k79).
    arguments: list[str] = sys.argv[1:]
    if commands.is_command(arguments):
        return commands.run(arguments)

    # Else the GUI.
    server: early.EarlyServer | None = early.open_early(arguments)

    # The GUI, told of the port already open.
    from .program import run

    run.early_server = server
    return run.main(arguments)


if __name__ == "__main__":
    # Run as a file, Python knows no package: the part's top (the
    # directory holding the package `easycadcam/`) goes on the path,
    # and the package is run as `python3 -m easycadcam` would (#h58).
    if __package__ in (None, ""):
        import runpy

        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        runpy.run_module("easycadcam", run_name="__main__")
    else:
        sys.exit(console())
