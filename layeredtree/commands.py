"""Run one of the GUI's own commands for an application (#k79, #j85).

The GUI's commands need an application (`identity.current()`), so an
application runs them: it imports itself, which names it
(`identity.use()`), and hands its command line here when the first
word is one of `COMMANDS`:
```
python3 -m easycadcam check_sources [DIR...]
python3 -m easycadcam coverage [--groups G,...] [--worklist OTHER.cov]
python3 -m easycadcam diagram NAME.diagram.toml
python3 -m easycadcam docs_html [...]
python3 -m easycadcam doc_check [...]
python3 -m easycadcam drive start --gui --shown [SHOP]
python3 -m easycadcam release VERSION --dry-run
python3 -m easycadcam release_check [--worktree] [--groups G,...]
python3 -m easycadcam --generate-zipapp=FILE
```
"""

import runpy
import sys
from collections.abc import Sequence

# Each command's word, and the module it runs as `__main__`.
COMMANDS: dict[str, str] = {
    "--generate-zipapp": "layeredtree.zipapps",
    "affected": "layeredtree.affected_tests",
    # The module keeps "layer" until the package is renamed (#w64b).
    "check_sources": "layeredtree.check_layers",
    "coverage": "layeredtree.coverage_run",
    "diagram": "layeredtree.gui.diagram_editor",
    "doc_check": "layeredtree.doc_check",
    "docs_html": "layeredtree.docs_html",
    "drive": "layeredtree.exposed.client",
    "recording": "layeredtree.gui.gui_recorder",
    "release": "layeredtree.release",
    "release_check": "layeredtree.release_check",
}


# Function `epilog()`:
def epilog() -> str:
    """Return what an application's `-h` says of these commands
    (`T.ge~4` #s21).

    Returns:
    * (`str`): One line naming them.
    """
    words: list[str] = [
        f"{word}=FILE" if word.startswith("--") else word
        for word in sorted(COMMANDS)
    ]
    return "Commands, given first: " + ", ".join(words) + "."


# Function `is_command()`:
def is_command(arguments: Sequence[str]) -> bool:
    """Tell whether a command line asks for one of `COMMANDS`.

    Arguments:
    * `arguments` (`Sequence[str]`):
      The command line, without the program's name.

    Returns:
    * (`bool`): Whether its first word is a command's.
    """
    return bool(arguments) and word(arguments[0]) in COMMANDS


# Function `word()`:
def word(argument: str) -> str:
    """Return a command line's first word without its value: an
    option's command takes it as `--NAME=VALUE`
    (`--generate-zipapp=FILE`, `T.pr~6` #u08).

    Arguments:
    * `argument` (`str`): The first word.

    Returns:
    * (`str`): The word, up to its `=` (no command's word has one).
    """
    return argument.partition("=")[0]


# Function `run()`:
def run(arguments: Sequence[str]) -> int:
    """Run the command a command line names, as its own `__main__`.

    The command's module sees the rest of the line as its arguments,
    an option's value (`--NAME=VALUE`) first.
    A command that ends with `SystemExit` ends this one too.

    Arguments:
    * `arguments` (`Sequence[str]`):
      The command line, without the program's name; its first word
      is one of `COMMANDS`.

    Returns:
    * (`int`): 0 when the command returned without exiting.
    """
    # The module runs as it would with `python3 -m`.
    first: str = word(arguments[0])
    value: list[str] = (
        [arguments[0].partition("=")[2]] if first != arguments[0] else []
    )
    module: str = COMMANDS[first]
    sys.argv = [module, *value, *arguments[1:]]
    runpy.run_module(module, run_name="__main__", alter_sys=True)
    return 0
