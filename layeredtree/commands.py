"""Run one of the GUI's own commands for an application (#k79, #j85).

The GUI's commands need an application (`identity.current()`), so an
application runs them: it imports itself, which names it
(`identity.use()`), and hands its command line here when the first
word is one of `COMMANDS`:
```
python3 -m easycadcam check_layers [DIR...]
python3 -m easycadcam coverage [--groups G,...] [--worklist OTHER.cov]
python3 -m easycadcam diagram NAME.diagram.toml
python3 -m easycadcam docs_html [...]
python3 -m easycadcam doc_check [...]
python3 -m easycadcam drive start --gui --shown [SHOP]
python3 -m easycadcam release VERSION --dry-run
```
"""

import runpy
import sys
from collections.abc import Sequence

# Each command's word, and the module it runs as `__main__`.
COMMANDS: dict[str, str] = {
    "check_layers": "layeredtree.check_layers",
    "coverage": "layeredtree.coverage_run",
    "diagram": "layeredtree.gui.diagram_editor",
    "doc_check": "layeredtree.doc_check",
    "docs_html": "layeredtree.docs_html",
    "drive": "layeredtree.exposed.client",
    "release": "layeredtree.release",
}


# Function `is_command()`:
def is_command(arguments: Sequence[str]) -> bool:
    """Tell whether a command line asks for one of `COMMANDS`.

    Arguments:
    * `arguments` (`Sequence[str]`):
      The command line, without the program's name.

    Returns:
    * (`bool`): Whether its first word is a command's.
    """
    return bool(arguments) and arguments[0] in COMMANDS


# Function `run()`:
def run(arguments: Sequence[str]) -> int:
    """Run the command a command line names, as its own `__main__`.

    The command's module sees the rest of the line as its arguments.
    A command that ends with `SystemExit` ends this one too.

    Arguments:
    * `arguments` (`Sequence[str]`):
      The command line, without the program's name; its first word
      is one of `COMMANDS`.

    Returns:
    * (`int`): 0 when the command returned without exiting.
    """
    # The module runs as it would with `python3 -m`.
    module: str = COMMANDS[arguments[0]]
    sys.argv = [module, *arguments[1:]]
    runpy.run_module(module, run_name="__main__", alter_sys=True)
    return 0
