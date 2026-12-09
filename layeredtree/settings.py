"""The user's settings, and where their shops are (`T.toasl~6.8`
#S1, `T.d~8` #L5).

The user's own shops are each a directory in one real directory,
`~/easycadcam/shops/` (`shops_directory()`, #d24, #d35a), whose
`README.md` is the user's page about them, made from a short
template of ours on the first start (`make_shops_directory()`).
`~/.easycadcam/settings.toml` holds the shop shown last (#704), the
shops shown in the tree, in order (`T.g~6` #G2), and the editor:

```toml
last_shop = "~/easycadcam/shops/garage"
shops = ["~/easycadcam/shops/garage", "~/easycadcam/shops/work"]
editor = "emacs {file}"
```

The library (the example shop) is always shown too and is never
listed.  With no file, it is the only shop (#682).  An older file's
`shop_directories`, or its `pages` (the page copies, gone with the
layers, `T.d~8` #h51), is read past and dropped when it is next
written.
"""

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import application, identity
from . import home as home_module

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# The settings file, under the user's home.
SETTINGS: Path = Path(f".{APP}") / "settings.toml"


# Class `SettingsError`:
class SettingsError(ValueError):
    """The settings file can not be read, or says something wrong."""


# The layers switched off at first start (`T.d~8` #j49): the issues
# and Claude's findings, until asked for.
FIRST_HIDDEN: tuple[str, ...] = ("Important", "Other", "Internal")


# Class `Settings`:
@dataclass(frozen=True, slots=True)
class Settings:
    """What `settings.toml` holds.

    Attributes:
    * `last_shop` (`Path | None`):
      The directory of the shop shown last, or `None` for none yet.
    * `shops` (`tuple[Path, ...]`):
      The directories of the shops shown in the tree, in order
      (`T.g~6` #G2).
    * `editor` (`str`):
      The command that edits a page, `{file}` standing for it, or
      "" until one is chosen (`T.d~8` #c63, `doc_editor`).
    * `notes` (`Path | None`):
      The notes tree, chosen at the first note; `None` until then
      (`T.d~8` #h52).
    * `hidden_layers` (`tuple[str, ...]`):
      The layers switched off, by name (`T.d~8` #h36a, #i16); at
      first, `FIRST_HIDDEN` (#j49).

    Constructor:
    * `Settings(last_shop=None, shops=(), editor="", notes=None,
      hidden_layers=FIRST_HIDDEN)`
    """

    # Constructor arguments:
    last_shop: Path | None = field(init=True, default=None)
    shops: tuple[Path, ...] = field(init=True, default=())
    editor: str = field(init=True, default="")
    notes: Path | None = field(init=True, default=None)
    hidden_layers: tuple[str, ...] = field(init=True, default=FIRST_HIDDEN)


# Function `settings_file()`:
def settings_file(home: Path | None = None) -> Path:
    """Return where the settings file is.

    Arguments:
    * `home` (`Path | None`):
      The home directory; `None` for the user's (tests give their own).

    Returns:
    * (`Path`): `HOME/.easycadcam/settings.toml`.
    """
    if home is None:
        # `home.STATE_DIRECTORY` read now: `start` over MCP may move it;
        # a clone's own (`T.g~6` #m25).
        return home_module.STATE_DIRECTORY / SETTINGS.name
    return home / SETTINGS


# Function `read_settings()`:
def read_settings(path: Path) -> Settings:
    """Read the settings file; a missing one is the empty settings.

    Arguments:
    * `path` (`Path`): The settings file.

    Returns:
    * (`Settings`): What it says, its paths with `~` expanded.

    Raises:
    * `SettingsError`: If it is not TOML, or a value is not what it
      should be (the message names the file).
    """
    # No file yet: no shops but the example shop (#682).
    if not path.is_file():
        return Settings()
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise SettingsError(f"{path}: {error}") from error

    # `last_shop`: a string, if there.
    last: object = data.get("last_shop")
    if last is not None and not isinstance(last, str):
        raise SettingsError(f"{path}: last_shop must be a directory")

    # `shops`: a list of strings (#G2).
    listed: object = data.get("shops", [])
    if not isinstance(listed, list) or not all(
        isinstance(entry, str) for entry in listed
    ):
        raise SettingsError(f"{path}: shops must be a list of directories")

    # `editor`: a command, if there (`T.d~8` #c63).
    editor: object = data.get("editor", "")
    if not isinstance(editor, str):
        raise SettingsError(f"{path}: editor must be a command")

    # `notes`: the notes tree, if chosen (`T.d~8` #h52).
    notes: object = data.get("notes")
    if notes is not None and not isinstance(notes, str):
        raise SettingsError(f"{path}: notes must be a directory")

    # `hidden_layers`: the layers switched off (#h36a, #i16); an
    # older file's `hidden_notes` is read as it; neither, the first
    # start's (#j49).
    hidden: object = data.get(
        "hidden_layers", data.get("hidden_notes", list(FIRST_HIDDEN))
    )
    if not isinstance(hidden, list) or not all(
        isinstance(name, str) for name in hidden
    ):
        raise SettingsError(f"{path}: hidden_layers must be a list of names")

    return Settings(
        None if last is None else Path(last).expanduser(),
        tuple(Path(str(entry)).expanduser() for entry in listed),
        editor,
        None if notes is None else Path(notes).expanduser(),
        tuple(str(name) for name in hidden),
    )


# Function `settings_text()`:
def settings_text(settings: Settings) -> str:
    """Return the settings file's text.

    Arguments:
    * `settings` (`Settings`): What to write.

    Returns:
    * (`str`): The TOML (each path a JSON string, which TOML reads).
    """
    lines: list[str] = [f"# The shop shown last (written by {APP})."]
    if settings.last_shop is not None:
        lines.append(f"last_shop = {json.dumps(str(settings.last_shop))}")
    lines.extend(
        [
            "# The shops shown in the tree, in order.",
            "shops = ["
            + ", ".join(json.dumps(str(path)) for path in settings.shops)
            + "]",
        ]
    )
    if settings.editor:
        lines.extend(
            [
                "# The command that edits a page; {file} is the page.",
                f"editor = {json.dumps(settings.editor)}",
            ]
        )
    if settings.notes is not None:
        lines.extend(
            [
                "# Where your notes are.",
                f"notes = {json.dumps(str(settings.notes))}",
            ]
        )
    # Always written, an empty list too: a file without it is a first
    # start's, `FIRST_HIDDEN` (`T.d~8` #j49).
    lines.extend(
        [
            "# The layers you have switched off.",
            "hidden_layers = ["
            + ", ".join(json.dumps(name) for name in settings.hidden_layers)
            + "]",
        ]
    )
    return "\n".join(lines) + "\n"


# Function `write_settings()`:
def write_settings(settings: Settings, path: Path) -> None:
    """Write the settings file, making its directory if needed.

    Arguments:
    * `settings` (`Settings`): What to write.
    * `path` (`Path`): The settings file.

    Raises:
    * `OSError`: If it can not be written.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(settings_text(settings), encoding="utf-8", newline="\n")


# Function `start_shop()`:
def start_shop(settings: Settings) -> Path:
    """Return the `shop.toml` to show at start (#704).

    Arguments:
    * `settings` (`Settings`): The settings.

    Returns:
    * (`Path`): The last shop's, while it is still there; else the
      example shop's.
    """
    root_file: str = application.current().root_file()
    last: Path | None = settings.last_shop
    if last is not None and application.is_root(last):
        return last / root_file
    return application.shipped_roots()[0] / root_file


# Function `shops_directory()`:
def shops_directory(settings: Path) -> Path:
    """Return the directory of the user's own shops (`T.d~8` #L5).

    Arguments:
    * `settings` (`Path`): The settings file, `HOME/.NAME/
      settings.toml` (a test's home is a scratch directory; `NAME`
      the application's, `easycadcam`).

    Returns:
    * (`Path`): `HOME/NAME/shops` (`copies_home()`: the user's own
      for a clone's settings).
    """
    return copies_home(settings) / "shops"


# The first text of the shops' page, the user's to change (#d24).
SHOPS_PAGE: str = f"""\
# My Shops

These are my shops, each a directory here: its machines, tools and
tooling, and its own pages.  This page is mine to write: what each
shop is for, where it is, and who works in it.

*{APP}* made this page on its first start; it never changes it.
"""


# Function `make_shops_directory()`:
def make_shops_directory(settings: Path) -> Path:
    """Make the directory of the user's shops, with its page, unless
    they are there (on each start, `T.d~8` #L5).

    Arguments:
    * `settings` (`Path`): The settings file.

    Returns:
    * (`Path`): The directory.

    Raises:
    * `OSError`: If it can not be made.
    """
    directory: Path = shops_directory(settings)
    directory.mkdir(parents=True, exist_ok=True)
    page: Path = directory / "README.md"
    if not page.exists():
        page.write_text(SHOPS_PAGE, encoding="utf-8", newline="\n")
    return directory


# Function `copies_home()`:
def copies_home(settings: Path) -> Path:
    """Return the user's `~/easycadcam/`, where their shops and notes
    are.

    Arguments:
    * `settings` (`Path`): The settings file, `HOME/.easycadcam/
      settings.toml` (a test's home is a scratch directory).

    Returns:
    * (`Path`): `HOME/easycadcam`; the user's own when the settings
      are a clone's (its `.state/`, `T.g~6` #m25), never the clone.
    """
    if (
        home_module.CLONE is not None
        and settings.parent == home_module.STATE_DIRECTORY
    ):
        return home_module.USER_DIRECTORY
    return settings.parent.parent / identity.current().name
