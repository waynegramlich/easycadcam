"""A checkout's clone file, `.clone.toml` (`T.g~6` #m23-#m25).

A project developed in two clones of one repository (the Split
Project Rules) gives each clone a file at its top, ignored by git:
```toml
side = "easycadcam"   # the part this clone edits
port = 8767           # its GUI's MCP port
state = ".state"      # its own state, inside the clone
```
The program run from such a clone keeps its own state (settings,
layouts, Undo, `drive/`, recordings, screenshots) in the clone, so
that two GUIs from two clones run at once; what is large and shared
(packages, models) stays in `~/.NAME/`, and the user's trees in
`~/NAME/`.  With no file (an installed program), nothing changes.
"""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

# The file's name, at the top of a clone.
CLONE_FILE: str = ".clone.toml"


# Class `Clone`:
@dataclass(frozen=True, slots=True)
class Clone:
    """What a clone's `.clone.toml` says.

    Attributes:
    * `side` (`str`): The part this clone edits.
    * `port` (`int`): Its GUI's MCP port.
    * `state` (`str`): Its state directory, relative to its top.

    Constructor:
    * `Clone(side, port, state)`
    """

    # Constructor arguments:
    side: str = field(init=True)
    port: int = field(init=True)
    state: str = field(init=True)

    def __post_init__(self) -> None:
        """Refuse what can not name a side, a port or a directory.

        Raises:
        * `ValueError`: When one of them is bad.
        """
        if not self.side.isidentifier():
            raise ValueError(f"{CLONE_FILE}: bad side {self.side!r}.")
        if not 0 < self.port < 65536:
            raise ValueError(f"{CLONE_FILE}: bad port {self.port}.")
        if not self.state or Path(self.state).is_absolute():
            raise ValueError(
                f"{CLONE_FILE}: state {self.state!r} is not a relative path."
            )


# Function `read()`:
def read(top: Path) -> Clone | None:
    """Return what the clone file at `top` says.

    Arguments:
    * `top` (`Path`):
      The checkout's top directory.

    Returns:
    * (`Clone | None`): Its contents; `None` when there is no file.

    Raises:
    * `ValueError`: When the file is unreadable, or a value bad.
    * `TypeError`: When a key is missing or of the wrong type.
    """
    # No file: not a clone of a split project.
    path: Path = top / CLONE_FILE
    if not path.is_file():
        return None
    try:
        table: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(f"{path}: {error}") from error

    # Each key, of its type.
    side: object = table.get("side")
    port: object = table.get("port")
    state: object = table.get("state", ".state")
    if not isinstance(side, str):
        raise TypeError(f"{path}: `side` must be a string.")
    if not isinstance(port, int) or isinstance(port, bool):
        raise TypeError(f"{path}: `port` must be a whole number.")
    if not isinstance(state, str):
        raise TypeError(f"{path}: `state` must be a string.")
    return Clone(side, port, state)


# Function `state_directory()`:
def state_directory(top: Path, cache: Path) -> Path:
    """Return where the program keeps its own state: the clone's state
    directory when `top` is a clone, else `cache` (`~/.NAME/`).

    Arguments:
    * `top` (`Path`):
      The checkout's top directory.
    * `cache` (`Path`):
      The cache directory, `~/.NAME/`.

    Returns:
    * (`Path`): The directory.
    """
    found: Clone | None = read(top)
    return cache if found is None else top / found.state
