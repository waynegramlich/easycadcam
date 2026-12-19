"""The application the layered tree GUI is running for (`T.g~6` #j35).

The GUI is generic (`layeredtree`, The Split); the application
built on it (`easycadcam`) gives its name and its own files here, once,
before any GUI module is imported, since several of them derive
directories from it when they are loaded.  `easycadcam` does it in its
package's `__init__.py`, which Python runs before any of its modules.

The GUI's own commands (`check_sources`, `docs_html`, `doc_check`,
`drive`) are run through the application, which names itself first
(`python3 -m easycadcam check_sources`, `commands.py`, #k79).

The name gives the directories (#S4): `~/.NAME/` for what the
program caches, and `~/NAME/` for the user's trees (notes, issues,
filters).  `easycadcam` passes `"easycadcam"`, so nothing moves on disk.
"""

from dataclasses import dataclass, field, replace
from pathlib import Path


# Class `Shipped`:
@dataclass(slots=True, frozen=True)
class Shipped:
    """A source the application ships, read-only (`T.d~8` #g05c); its
    `SOURCE.toml` says its flavor (`T.was~7` #w54).

    Attributes:
    * `name` (`str`): The source's name (`guide`, `example_shop`).
    * `path` (`Path`): Its directory, in the installed package.

    Constructor:
    * `Shipped(name, path)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    path: Path = field(init=True)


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
      The part's top, above the package (only meaningful in a
      checkout): its own repository's top once the parts are split;
      the git checkout's top is `checkout()` (`T.pr~6` #s93).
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
    * `front_page` (`str`):
      The application's front page, relative to `project` ("": none),
      copied by `docs_html` to the top-level `README.md`, GitHub's
      front page, its links rewritten from the top (`T.ge~4` #o08).
    * `old_name` (`str`):
      A name the application had before, whose cache and user
      directories are moved to the new ones once ("": none).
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
    * `pages_port` (`int`):
      The port its pages are served on to the user's browser, its
      own, so that bookmarks go on working (`doc_server`, `T.d~3`
      #S4); 0 for any free one.

    Constructor:
    * `Identity(name, guide, project, pins_file, version, main_module,
      shipped, documents, front_page, old_name, application, library,
      views, filters, marks, pages_port)`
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
    front_page: str = field(init=True, default="")
    old_name: str = field(init=True, default="")
    application: str = field(init=True, default="")
    library: Path = field(init=True, default=Path())
    views: Path = field(init=True, default=Path())
    filters: Path = field(init=True, default=Path())
    marks: Path = field(init=True, default=Path())
    pages_port: int = field(init=True, default=0)

    def __post_init__(self) -> None:
        """Refuse a name that can not name a directory."""
        if not self.name or not self.name.isidentifier():
            raise ValueError(f"Bad application name {self.name!r}.")

    def checkout(self) -> Path:
        """Return the git checkout's top holding `project`.

        Two parts may share one checkout before they split: each
        part's `project` is its own top, the checkout's `.clone.toml`,
        `.state/` and `.git/` are above it (`T.pr~6` #s93).

        Returns:
        * (`Path`): The nearest of `project` and its parents with a
          `.git`; `project` itself when there is none (an installed
          package).
        """
        place: Path
        for place in (self.project, *self.project.parents):
            if (place / ".git").exists():
                return place
        return self.project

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
    * `RuntimeError`: When no application has called `use()` yet.
    """
    if not _IDENTITY:
        raise RuntimeError(
            "No application has called `identity.use()` before the GUI "
            "was imported; run the GUI's commands through the "
            "application (`python3 -m APPLICATION COMMAND`)."
        )
    return _IDENTITY[0]


# Function `move_shipped()`:
def move_shipped(name: str, path: Path) -> None:
    """Give the application's shipped layer `name` another directory:
    the test suites' frozen copy of a guide the user edits, so that
    the user's edits never break a test (`T.ge~4` #s42).

    Arguments:
    * `name` (`str`):
      The layer's name (`gui_guide`).
    * `path` (`Path`):
      Its new directory.

    Raises:
    * `ValueError`: When the application ships no layer `name`.
    """
    now: Identity = current()
    names: list[str] = [each.name for each in now.shipped]
    if name not in names:
        raise ValueError(f"No shipped layer {name!r} in {names}.")
    shipped: tuple[Shipped, ...] = tuple(
        replace(each, path=path) if each.name == name else each
        for each in now.shipped
    )
    _IDENTITY[:] = [replace(now, shipped=shipped)]
