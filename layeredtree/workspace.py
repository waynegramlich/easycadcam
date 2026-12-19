"""The user's workspace and preferences, and where their shops are
(`T.was~7` #w31, #w34, #w56, #w57).

A *workspace* is what the tree shows: its sources, which are
switched off, and the shop shown last.  It is one file,
`~/.NAME/workspaces/default.toml` (a clone's in its `.state/`):

```toml
format = "1.1"
last_shop = "~/NAME/shops/garage"
shops = ["~/NAME/shops/garage", "~/NAME/shops/work"]
own_notes = "~/NAME/notes"
switched_off = ["Important", "Other", "Internal"]

[[notes]]
name = "Pat"
url = "https://github.com/pat/notes"
```

`shops` are one's own trees (read/write), `own_notes` one's own notes,
and each `[[notes]]` table a notes source followed (fetched, read
only).  The package's sources and the issue sources are never listed
(#w54, #w46); the shops a shop follows are in its own `sources.toml`
(#a06, #w66).  The person's *preferences*, whatever workspace is
open (the editor), are in `~/.NAME/preferences.toml`.

The user's own shops are each a directory in `~/NAME/shops/`
(`shops_directory()`), whose `README.md` is the user's page about
them, made on the first start (`make_shops_directory()`).

The old `settings.toml` and the notes tree's `_followed_notes.toml`
are converted once, at the first start that finds them
(`convert()`), and kept renamed `*.converted`.
"""

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import application, formats, identity, sources
from . import home as home_module

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# The files, under the application's directory (`~/.NAME/`).
PREFERENCES: str = "preferences.toml"
WORKSPACES: str = "workspaces"
DEFAULT: str = "default"
OLD_SETTINGS: str = "settings.toml"
OLD_FOLLOWED_NOTES: str = "_followed_notes.toml"
CONVERTED: str = ".converted"

# The sources switched off at first start (`T.d~8` #j49): the issues
# and Claude's findings, until asked for.
FIRST_HIDDEN: tuple[str, ...] = ("Important", "Other", "Internal")

# The `[[notes]]` tables' name, the notes sources followed.
NOTES_KEY: str = "notes"


# Class `WorkspaceError`:
class WorkspaceError(ValueError):
    """The workspace or preferences file can not be read, or says
    something wrong."""


# Class `Workspace`:
@dataclass(frozen=True, slots=True)
class Workspace:
    """What a workspace file holds.

    Attributes:
    * `last_shop` (`Path | None`):
      The directory of the shop shown last, or `None` for none yet.
    * `shops` (`tuple[Path, ...]`):
      The directories of one's own shops shown in the tree, in order
      (`T.g~6` #G2).
    * `notes` (`Path | None`):
      One's own notes tree, chosen at the first note; `None` until
      then (`T.d~8` #h52).
    * `hidden_layers` (`tuple[str, ...]`):
      The sources switched off, by name (#h36a, #i16); at first,
      `FIRST_HIDDEN` (#j49).
    * `followed_notes` (`tuple[sources.Source, ...]`):
      The notes sources followed, in order (#h79, #w57).
    * `follow` (`tuple[str, ...]`):
      The URLs of the shops one's shops list (`sources.toml`) that
      one chose to follow (#w69).
    * `do_not_follow` (`tuple[str, ...]`):
      Those one chose not to follow.

    Constructor:
    * `Workspace(last_shop=None, shops=(), notes=None,
      hidden_layers=FIRST_HIDDEN, followed_notes=(), follow=(),
      do_not_follow=())`
    """

    # Constructor arguments:
    last_shop: Path | None = field(init=True, default=None)
    shops: tuple[Path, ...] = field(init=True, default=())
    notes: Path | None = field(init=True, default=None)
    hidden_layers: tuple[str, ...] = field(init=True, default=FIRST_HIDDEN)
    followed_notes: tuple[sources.Source, ...] = field(init=True, default=())
    follow: tuple[str, ...] = field(init=True, default=())
    do_not_follow: tuple[str, ...] = field(init=True, default=())


# Class `Preferences`:
@dataclass(frozen=True, slots=True)
class Preferences:
    """What the preferences file holds: the person's, whatever
    workspace is open (#w31).

    Attributes:
    * `editor` (`str`):
      The command that edits a page, `{file}` standing for it, or ""
      until one is chosen (`T.d~8` #c63, `doc_editor`).

    Constructor:
    * `Preferences(editor="")`
    """

    # Constructor arguments:
    editor: str = field(init=True, default="")


# Function `workspace_file()`:
def workspace_file(home: Path | None = None, name: str = DEFAULT) -> Path:
    """Return where a workspace's file is.

    Arguments:
    * `home` (`Path | None`):
      The home directory; `None` for the user's (tests give their own).
    * `name` (`str`): The workspace's name.

    Returns:
    * (`Path`): `HOME/.NAME/workspaces/NAME.toml` (a clone's in its
      `.state/`).
    """
    if home is None:
        # `home.STATE_DIRECTORY` read now: `start` over MCP may move it;
        # a clone's own (`T.g~6` #m25).
        directory: Path = home_module.STATE_DIRECTORY
    else:
        directory = home / f".{APP}"
    return directory / WORKSPACES / f"{name}.toml"


# Function `program_directory()`:
def program_directory(workspace: Path) -> Path:
    """Return the application's directory holding a workspace file.

    Arguments:
    * `workspace` (`Path`): The workspace file.

    Returns:
    * (`Path`): `HOME/.NAME` (or a clone's `.state/`).
    """
    return workspace.parent.parent


# Function `preferences_file()`:
def preferences_file(workspace: Path) -> Path:
    """Return the preferences file beside a workspace's directory.

    Arguments:
    * `workspace` (`Path`): The workspace file.

    Returns:
    * (`Path`): `HOME/.NAME/preferences.toml`.
    """
    return program_directory(workspace) / PREFERENCES


# Function `read_toml()`:
def read_toml(path: Path) -> dict[str, object]:
    """Read a TOML file of ours, its format checked.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`dict[str, object]`): What it says.

    Raises:
    * `WorkspaceError`: If it is not TOML or of a format not read.
    """
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise WorkspaceError(f"{path}: {error}") from error
    unreadable: str = formats.problem(data)
    if unreadable:
        raise WorkspaceError(f"{path}: {unreadable}")
    return data


# Function `optional_path()`:
def optional_path(
    data: dict[str, object], key: str, path: Path
) -> Path | None:
    """Return a key's directory, `~` expanded, if it is there.

    Arguments:
    * `data` (`dict[str, object]`): The file as read.
    * `key` (`str`): The key.
    * `path` (`Path`): The file, for the message.

    Returns:
    * (`Path | None`): The directory; `None` without the key.

    Raises:
    * `WorkspaceError`: If it is not a string.
    """
    value: object = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise WorkspaceError(f"{path}: {key} must be a directory")
    return Path(value).expanduser()


# Function `names()`:
def names(data: dict[str, object], key: str, path: Path) -> list[str]:
    """Return a key's list of strings.

    Arguments:
    * `data` (`dict[str, object]`): The file as read.
    * `key` (`str`): The key (there).
    * `path` (`Path`): The file, for the message.

    Returns:
    * (`list[str]`): The strings.

    Raises:
    * `WorkspaceError`: If it is not a list of strings.
    """
    value: object = data[key]
    if not isinstance(value, list) or not all(
        isinstance(entry, str) for entry in value
    ):
        raise WorkspaceError(f"{path}: {key} must be a list of strings")
    return [str(entry) for entry in value]


# Function `read_workspace()`:
def read_workspace(path: Path) -> Workspace:
    """Read a workspace file; a missing one is the empty workspace.

    Arguments:
    * `path` (`Path`): The workspace file.

    Returns:
    * (`Workspace`): What it says, its paths with `~` expanded.

    Raises:
    * `WorkspaceError`: If it is not TOML, or a value is not what it
      should be (the message names the file).
    """
    # No file yet: no shops but the example (#682).
    if not path.is_file():
        return Workspace()
    data: dict[str, object] = read_toml(path)
    try:
        followed: list[sources.Source] = sources.read_source_list(
            path, NOTES_KEY
        )
    except sources.SourcesError as error:
        raise WorkspaceError(str(error)) from error
    return Workspace(
        optional_path(data, "last_shop", path),
        tuple(
            Path(entry).expanduser()
            for entry in names({"shops": [], **data}, "shops", path)
        ),
        optional_path(data, "own_notes", path),
        tuple(
            names(
                {"switched_off": list(FIRST_HIDDEN), **data},
                "switched_off",
                path,
            )
        ),
        tuple(followed),
        tuple(names({"follow": [], **data}, "follow", path)),
        tuple(names({"do_not_follow": [], **data}, "do_not_follow", path)),
    )


# Function `workspace_text()`:
def workspace_text(workspace: Workspace) -> str:
    """Return a workspace file's text.

    Arguments:
    * `workspace` (`Workspace`): What to write.

    Returns:
    * (`str`): The TOML (each path a JSON string, which TOML reads).
    """
    lines: list[str] = [
        f"# A workspace: what {APP}'s tree shows (`layeredtree.workspace`).",
        f'{formats.KEY} = "{formats.CURRENT}"',
        "# The shop shown last.",
    ]
    if workspace.last_shop is not None:
        lines.append(f"last_shop = {json.dumps(str(workspace.last_shop))}")
    lines.extend(
        [
            "# Your own shops shown in the tree, in order.",
            "shops = ["
            + ", ".join(json.dumps(str(path)) for path in workspace.shops)
            + "]",
        ]
    )
    if workspace.notes is not None:
        lines.extend(
            [
                "# Where your notes are.",
                f"own_notes = {json.dumps(str(workspace.notes))}",
            ]
        )
    # Always written, an empty list too: a file without it is a first
    # start's, `FIRST_HIDDEN` (`T.d~8` #j49).
    lines.extend(
        [
            "# The sources you have switched off.",
            "switched_off = ["
            + ", ".join(json.dumps(name) for name in workspace.hidden_layers)
            + "]",
        ]
    )
    lines.extend(
        [
            "# The shops your shops list that you follow, and not.",
            "follow = ["
            + ", ".join(json.dumps(url) for url in workspace.follow)
            + "]",
            "do_not_follow = ["
            + ", ".join(json.dumps(url) for url in workspace.do_not_follow)
            + "]",
        ]
    )
    if workspace.followed_notes:
        lines.extend(["", "# The notes sources you follow."])
        lines.extend(
            sources.source_tables(list(workspace.followed_notes), NOTES_KEY)
        )
    return "\n".join(lines) + "\n"


# Function `write_workspace()`:
def write_workspace(workspace: Workspace, path: Path) -> None:
    """Write a workspace file, making its directory if needed.

    Arguments:
    * `workspace` (`Workspace`): What to write.
    * `path` (`Path`): The workspace file.

    Raises:
    * `OSError`: If it can not be written.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(workspace_text(workspace), encoding="utf-8", newline="\n")


# Function `read_preferences()`:
def read_preferences(path: Path) -> Preferences:
    """Read the preferences file; a missing one is the defaults.

    Arguments:
    * `path` (`Path`): The preferences file.

    Returns:
    * (`Preferences`): What it says.

    Raises:
    * `WorkspaceError`: If it is not TOML, or a value is wrong.
    """
    if not path.is_file():
        return Preferences()
    data: dict[str, object] = read_toml(path)
    editor: object = data.get("editor", "")
    if not isinstance(editor, str):
        raise WorkspaceError(f"{path}: editor must be a command")
    return Preferences(editor)


# Function `write_preferences()`:
def write_preferences(preferences: Preferences, path: Path) -> None:
    """Write the preferences file, making its directory if needed.

    Arguments:
    * `preferences` (`Preferences`): What to write.
    * `path` (`Path`): The preferences file.

    Raises:
    * `OSError`: If it can not be written.
    """
    lines: list[str] = [
        f"# Your preferences, in every {APP} workspace.",
        f'{formats.KEY} = "{formats.CURRENT}"',
    ]
    if preferences.editor:
        lines.extend(
            [
                "# The command that edits a page; {file} is the page.",
                f"editor = {json.dumps(preferences.editor)}",
            ]
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


# Function `convert()`:
def convert(workspace: Path) -> bool:
    """Convert the old `settings.toml` beside a workspace's directory,
    once: its editor into the preferences, the rest, with the notes
    tree's `_followed_notes.toml`, into the workspace (#w57).  The old
    files are kept, renamed `*.converted`; nothing is done when the
    workspace is there already.

    Arguments:
    * `workspace` (`Path`): The workspace file.

    Returns:
    * (`bool`): Whether anything was converted.

    Raises:
    * `WorkspaceError`: If the old file can not be read.
    * `OSError`: If a file can not be written or renamed.
    """
    old: Path = program_directory(workspace) / OLD_SETTINGS
    if workspace.exists() or not old.is_file():
        return False
    data: dict[str, object] = read_toml(old)

    # The person's: the editor.
    editor: object = data.get("editor", "")
    if not isinstance(editor, str):
        raise WorkspaceError(f"{old}: editor must be a command")
    preferences: Path = preferences_file(workspace)
    if editor and not preferences.exists():
        write_preferences(Preferences(editor), preferences)

    # The workspace's: the shops, the notes, what is switched off
    # (an older file's `hidden_notes` read as it), the notes followed.
    notes: Path | None = optional_path(data, "notes", old)
    hidden_key: str = next(
        (key for key in ("hidden_layers", "hidden_notes") if key in data),
        "",
    )
    followed: list[sources.Source] = []
    listed: Path = own_notes_place(workspace, notes) / OLD_FOLLOWED_NOTES
    if listed.is_file():
        try:
            followed = sources.read_source_list(listed, NOTES_KEY)
        except sources.SourcesError as error:
            raise WorkspaceError(str(error)) from error
    # What the shops list was followed till now: so it stays (#w69).
    shops: tuple[Path, ...] = tuple(
        Path(entry).expanduser()
        for entry in names({"shops": [], **data}, "shops", old)
    )
    follow: list[str] = []
    shop: Path
    for shop in shops:
        try:
            named: list[sources.Source] = sources.read_sources(shop)
        except sources.SourcesError:
            continue  # Said when the GUI reads it.
        follow += [each.url for each in named if each.url not in follow]
    write_workspace(
        Workspace(
            optional_path(data, "last_shop", old),
            shops,
            notes,
            tuple(names(data, hidden_key, old))
            if hidden_key
            else FIRST_HIDDEN,
            tuple(followed),
            tuple(follow),
        ),
        workspace,
    )
    old.rename(old.with_name(old.name + CONVERTED))
    if listed.is_file():
        listed.rename(listed.with_name(listed.name + CONVERTED))
    return True


# Function `own_notes_place()`:
def own_notes_place(workspace: Path, notes: Path | None) -> Path:
    """Return one's own notes tree: the one chosen, else the default
    `~/NAME/notes` (`notes.notes_file()`'s).

    Arguments:
    * `workspace` (`Path`): The workspace file.
    * `notes` (`Path | None`): The notes tree chosen, if any.

    Returns:
    * (`Path`): The notes tree.
    """
    return notes if notes is not None else copies_home(workspace) / "notes"


# Function `start_shop()`:
def start_shop(workspace: Workspace) -> Path:
    """Return the root file to show at start (#704).

    Arguments:
    * `workspace` (`Workspace`): The workspace.

    Returns:
    * (`Path`): The last shop's, while it is still there; else the
      example's.
    """
    root_file: str = application.current().root_file()
    last: Path | None = workspace.last_shop
    if last is not None and application.is_root(last):
        return last / root_file
    return application.shipped_roots()[0] / root_file


# Function `shops_directory()`:
def shops_directory(workspace: Path) -> Path:
    """Return the directory of the user's own shops (`T.d~8` #L5).

    Arguments:
    * `workspace` (`Path`): The workspace file (a test's home is a
      scratch directory).

    Returns:
    * (`Path`): `HOME/NAME/shops` (`copies_home()`: the user's own
      for a clone's workspace).
    """
    return copies_home(workspace) / "shops"


# The first text of the shops' page, the user's to change (#d24).
SHOPS_PAGE: str = f"""\
# My Shops

These are my shops, each a directory here: its machines, tools and
tooling, and its own pages.  This page is mine to write: what each
shop is for, where it is, and who works in it.

*{APP}* made this page on its first start; it never changes it.
"""


# Function `make_shops_directory()`:
def make_shops_directory(workspace: Path) -> Path:
    """Make the directory of the user's shops, with its page, unless
    they are there (on each start, `T.d~8` #L5).

    Arguments:
    * `workspace` (`Path`): The workspace file.

    Returns:
    * (`Path`): The directory.

    Raises:
    * `OSError`: If it can not be made.
    """
    directory: Path = shops_directory(workspace)
    directory.mkdir(parents=True, exist_ok=True)
    page: Path = directory / "README.md"
    if not page.exists():
        page.write_text(SHOPS_PAGE, encoding="utf-8", newline="\n")
    return directory


# Function `copies_home()`:
def copies_home(workspace: Path) -> Path:
    """Return the user's `~/NAME/`, where their shops and notes are.

    Arguments:
    * `workspace` (`Path`): The workspace file, `HOME/.NAME/
      workspaces/default.toml` (a test's home is a scratch directory).

    Returns:
    * (`Path`): `HOME/NAME`; the user's own when the workspace is a
      clone's (its `.state/`, `T.g~6` #m25), never the clone.
    """
    directory: Path = program_directory(workspace)
    if (
        home_module.CLONE is not None
        and directory == home_module.STATE_DIRECTORY
    ):
        return home_module.USER_DIRECTORY
    return directory.parent / identity.current().name
