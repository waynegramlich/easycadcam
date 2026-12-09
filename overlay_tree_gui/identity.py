"""The application the overlay tree GUI is running for (`T.g~6` #j35).

The GUI is generic (`overlay_tree_gui`, The Split); the application
built on it (`scraftcam`) gives its name and its own files here, once,
before any GUI module is imported, since several of them derive
directories from it when they are loaded.  `scraftcam` does it in its
package's `__init__.py`, which Python runs before any of its modules.

A module of this package run as a command (`python3 -m
overlay_tree_gui.exposed.client`) has no application yet: `current()`
then imports the module named by `OVERLAY_TREE_GUI_APP` (e.g.
`OVERLAY_TREE_GUI_APP=scraftcam`), which names itself on import.

The name gives the directories (#S4): `~/.NAME/` for what the
program caches, and `~/NAME/` for the user's trees (notes, issues,
filters).  `scraftcam` passes `"scraftcam"`, so nothing moves on disk.
"""

import importlib
import os
from dataclasses import dataclass, field
from pathlib import Path

# The environment variable naming the application's module, for a
# module of this package run as a command.
APP_VARIABLE: str = "OVERLAY_TREE_GUI_APP"


# Class `Shipped`:
@dataclass(slots=True, frozen=True)
class Shipped:
    """A layer the application ships, read only (`T.d~8` #g05c).

    Attributes:
    * `name` (`str`): The layer's name (`guide`, `example_shop`).
    * `path` (`Path`): Its directory, in the installed package.
    * `notes` (`bool`): Whether it is a notes layer (else a tree).

    Constructor:
    * `Shipped(name, path, notes)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    path: Path = field(init=True)
    notes: bool = field(init=True, default=False)


# Class `Identity`:
# The application's facts, read in one place: each a field (R0902).
@dataclass(slots=True, frozen=True)
class Identity:  # pylint: disable=too-many-instance-attributes
    """What the GUI needs to know of the application.

    Attributes:
    * `name` (`str`):
      The application's name, which names its directories.
    * `guide` (`Path`):
      The directory of the Guide's pages (a `SUMMARY.md` at its top).
    * `project` (`Path`):
      The checkout above the package (only meaningful in a checkout).
    * `pins_file` (`Path`):
      The pinned packages the program fetches (`packages.py`).
    * `version` (`str`):
      The application's release, given by MCP and in recordings.
    * `main_module` (`str`):
      What `python3 -m` runs to start the application's GUI.
    * `shipped` (`tuple[Shipped, ...]`):
      The layers the application ships, in order.
    * `documents` (`tuple[str, ...]`):
      The shipped documents `doc_check` checks by default, files or
      directories, relative to `project`.
    * `old_name` (`str`):
      A name the application had before, whose cache directory is
      moved to the new one once ("": none).
    * `application` (`str`):
      The application's hooks, `MODULE:CLASS`, a subclass of
      `application.Application` loaded on first use ("": the
      generic hooks, `T.g~6` #j78).
    * `library` (`Path`):
      The root file of the shipped tree new layers are copied from
      (the example shop's `shop.toml`); `Path()` for none.
    * `views` (`Path`):
      The directory of the views the application ships (`T.d~8`
      #j60, `T.g~6` #k40, #k57); `Path()` for none.
    * `filters` (`Path`):
      The directory of the filters the application ships (`T.g~6`
      #k55); `Path()` for none.
    * `marks` (`Path`):
      The directory of the marks the application ships (`T.g~6`
      #k59); `Path()` for none.

    Constructor:
    * `Identity(name, guide, project, pins_file, version, main_module,
      shipped, documents, old_name, application, library, views,
      filters, marks)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    guide: Path = field(init=True)
    project: Path = field(init=True)
    pins_file: Path = field(init=True)
    version: str = field(init=True, default="0.0.0")
    main_module: str = field(init=True, default="")
    shipped: tuple[Shipped, ...] = field(init=True, default=())
    documents: tuple[str, ...] = field(init=True, default=())
    old_name: str = field(init=True, default="")
    application: str = field(init=True, default="")
    library: Path = field(init=True, default=Path())
    views: Path = field(init=True, default=Path())
    filters: Path = field(init=True, default=Path())
    marks: Path = field(init=True, default=Path())

    def __post_init__(self) -> None:
        """Refuse a name that can not name a directory."""
        if not self.name or not self.name.isidentifier():
            raise ValueError(f"Bad application name {self.name!r}.")

    def cache_directory(self) -> Path:
        """Return `~/.NAME/`, where the program caches what it makes."""
        return Path.home() / f".{self.name}"

    def user_directory(self) -> Path:
        """Return `~/NAME/`, which holds the user's trees."""
        return Path.home() / self.name


# The one application (a list, so that it is set without `global`).
_IDENTITY: list[Identity] = []


# Function `use()`:
def use(identity: Identity) -> None:
    """Make `identity` the application's, once.

    Arguments:
    * `identity` (`Identity`):
      The application's name and files.

    Raises:
    * `RuntimeError`: When another application was set before.
    """
    if _IDENTITY and _IDENTITY[0] != identity:
        raise RuntimeError(
            f"The application is already {_IDENTITY[0].name!r}."
        )
    _IDENTITY[:] = [identity]


# Function `current()`:
def current() -> Identity:
    """Return the application's identity.

    Returns:
    * (`Identity`): what `use()` was given.

    Raises:
    * `RuntimeError`: When no application has called `use()` yet,
      and `OVERLAY_TREE_GUI_APP` names none that does.
    """
    # A command run alone: import the application it names.
    module: str = os.environ.get(APP_VARIABLE, "")
    if not _IDENTITY and module:
        importlib.import_module(module)
    if not _IDENTITY:
        raise RuntimeError(
            "No application has called `identity.use()` before the GUI "
            f"was imported; set {APP_VARIABLE} to its module (e.g. "
            f"{APP_VARIABLE}=scraftcam) to run a command alone."
        )
    return _IDENTITY[0]
