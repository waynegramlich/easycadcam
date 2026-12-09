"""The History of the GUI's changes to shops, for [Undo] and [Redo].

One History serves the whole GUI, every window and every shop
(`T.g~6` #a17): the `App`'s.  An entry is one action a person (or a call over
MCP, #a28) takes: a field changed during one visit (#a20), an
outline edited while its panel showed it (#a29), an item copied with
what it needs.  An entry keeps each file's contents before and
after, so undoing writes the before back and redoing the after.

An entry whose files were changed outside the GUI since (a text
editor, `git pull`) can not be undone or redone; its problem says
which file (#a18).  What a machine does is never recorded (#a21).
A new change drops what could be redone (#a26).

This module knows nothing of Qt: the GUI listens with `listen()`.
"""

import hashlib
import json
import tomllib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import TracebackType
from typing import Self, assert_never

from . import identity

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# The most entries kept; the oldest go first (#991).
LIMIT: int = 300

# The most a change's contents may be and still be kept, in bytes
# (#a39): a larger one is recorded, but can not be undone.
MOST_KEPT: int = 5 * 1024 * 1024

# The kept History's own format: another is left out (#991).
HISTORY_FORMAT: int = 1


# Class `Source`:
class Source(StrEnum):
    """Who made a change (#a28).

    Attributes:
    * `GUI`: A person, through the GUI.
    * `MCP`: A call over MCP (Claude or a recording).
    """

    GUI = "GUI"
    MCP = "MCP"


# Class `Focus`:
@dataclass(slots=True, frozen=True)
class Focus:
    """What the tree showed: put back by [Undo] and [Redo] (#a59).

    Attributes:
    * `selected` (`str`): The selected item's path, "" for none.
    * `opened` (`tuple[str, ...]`): The open branches' paths.

    Constructor:
    * `Focus(selected="", opened=())`
    """

    # Constructor arguments:
    selected: str = field(default="")
    opened: tuple[str, ...] = field(default=())


# Function `no_focus()`:
def no_focus() -> Focus:
    """Return no focus: a History's `focus` until the GUI's.

    Returns:
    * (`Focus`): Nothing selected, nothing open.
    """
    return Focus()


# Class `FileChange`:
@dataclass(slots=True, frozen=True)
class FileChange:
    """One file's contents before and after an action.

    Attributes:
    * `path` (`Path`): The file.
    * `before` (`bytes | None`): Its contents before, `None` when it
      was not there.
    * `after` (`bytes | None`): Its contents after, `None` when it was
      removed.

    Constructor:
    * `FileChange(path, before, after)`
    """

    # Constructor arguments:
    path: Path = field()
    before: bytes | None = field()
    after: bytes | None = field()


# Class `Entry`:
# A record: what changed, who did it, and the tree around it.
@dataclass(slots=True)
class Entry:  # pylint: disable=too-many-instance-attributes
    """One action in the History.

    Attributes:
    * `text` (`str`): What was done, in plain words ("copied *End
      mill 1/2in* into *Bench Shop*").
    * `source` (`Source`): Who did it.
    * `key` (`str`): Actions with the same key, one after another,
      merge into one entry until `History.seal()` (a field's visit);
      `""` never merges.
    * `changes` (`list[FileChange]`): Each file changed, in order.
    * `made` (`list[Path]`): The directories the action made,
      outermost first.
    * `before` (`Focus`): The tree's focus before the action (#a59).
    * `after` (`Focus`): The tree's focus after it.
    * `too_big` (`str`): The file too big to keep (over `MOST_KEPT`,
      #a39), "" when all were kept: then it can not be undone.
    * `layout_before` (`object`): The windows' tabs before a tab or
      window change, opaque here (`T.g~6` #b54); `None` for none.
    * `layout_after` (`object`): The same, after it.

    Constructor:
    * `Entry(text, source, key, changes, made)`
    """

    # Constructor arguments:
    text: str = field()
    source: Source = field()
    key: str = field()
    changes: list[FileChange] = field()
    made: list[Path] = field()

    # Remaining attributes (alphabetized):
    after: Focus = field(init=False, default=Focus())
    before: Focus = field(init=False, default=Focus())
    layout_after: object = field(init=False, default=None)
    layout_before: object = field(init=False, default=None)
    too_big: str = field(init=False, default="")

    # Function `Entry.label()`:
    def label(self) -> str:
        """Return the entry's text, marked when made over MCP.

        Returns:
        * (`str`): The text, with " (MCP)" after it when its source
          is `Source.MCP`.
        """
        match self.source:
            case Source.GUI:
                return self.text
            case Source.MCP:
                return f"{self.text} (MCP)"
            case _:
                assert_never(self.source)


# Function `contents()`:
def contents(path: Path) -> bytes | None:
    """Return a file's contents, or `None` when it is not a file.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`bytes | None`): Its bytes, or `None`.
    """
    return path.read_bytes() if path.is_file() else None


# Function `files_under()`:
def files_under(path: Path) -> list[Path]:
    """Return the files at or under a path, sorted.

    Arguments:
    * `path` (`Path`): A file or directory, which need not exist.

    Returns:
    * (`list[Path]`): `[path]` for a file or a missing path; every
      file under a directory.
    """
    if path.is_dir():
        return sorted(child for child in path.rglob("*") if child.is_file())
    return [path]


# Function `directories_under()`:
def directories_under(path: Path) -> set[Path]:
    """Return the directories at or under a path.

    Arguments:
    * `path` (`Path`): A file or directory, which need not exist.

    Returns:
    * (`set[Path]`): `path` and every directory under it, when it is
      a directory; nothing otherwise.
    """
    if not path.is_dir():
        return set()
    return {path} | {child for child in path.rglob("*") if child.is_dir()}


# Function `put()`:
def put(path: Path, data: bytes | None) -> None:
    """Make a file hold `data`, or remove it when `data` is `None`.

    Arguments:
    * `path` (`Path`): The file.
    * `data` (`bytes | None`): Its new contents, or `None`.
    """
    if data is None:
        path.unlink(missing_ok=True)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


# Class `Action`:
class Action:
    """Records one action's file changes, as a `with` block.

    Each path the action will change is named with `touch()` before
    it is changed; a directory names every file under it, including
    the ones the action adds.  When the block ends, with an
    exception or not, what changed becomes an entry in the History.

    Attributes:
    * `history` (`History`): Where the entry goes.
    * `key` (`str`): The entry's merge key.
    * `text` (`str`): What is being done.
    * `touched` (`dict[Path, dict[Path, bytes | None]]`): Each path
      touched, with its files' contents before.
    * `directories` (`dict[Path, set[Path]]`): Each path touched,
      with the directories at or under it before.
    * `outer` (`dict[Path, Path]`): Each path touched, with its
      nearest ancestor that existed before.
    * `before` (`Focus`): The tree's focus as the action began.
    """

    # Function `Action.__init__()`:
    def __init__(self, history: "History", text: str, key: str) -> None:
        """Start recording an action.

        Arguments:
        * `history` (`History`): Where the entry goes.
        * `text` (`str`): What is being done.
        * `key` (`str`): The merge key, `""` for none.
        """
        self.history: History = history
        self.text: str = text
        self.key: str = key
        self.before: Focus = history.focus()
        self.touched: dict[Path, dict[Path, bytes | None]] = {}
        self.directories: dict[Path, set[Path]] = {}
        self.outer: dict[Path, Path] = {}

    # Function `Action.touch()`:
    def touch(self, *paths: Path) -> None:
        """Note paths about to change, keeping their contents before.

        Arguments:
        * `paths` (`Path`): Files or directories, which need not
          exist yet.
        """
        for path in paths:
            if path in self.touched:
                continue
            self.touched[path] = {
                file: contents(file) for file in files_under(path)
            }
            self.directories[path] = directories_under(path)

            # The nearest ancestor already there, for the directories
            # the action makes.
            ancestor: Path = path.parent
            while not ancestor.is_dir() and ancestor != ancestor.parent:
                ancestor = ancestor.parent
            self.outer[path] = ancestor

    # Function `Action.__enter__()`:
    def __enter__(self) -> Self:
        """Return the action, to touch paths.

        Returns:
        * (`Action`): Itself.
        """
        return self

    # Function `Action.__exit__()`:
    def __exit__(
        self,
        _kind: type[BaseException] | None,
        _error: BaseException | None,
        _trace: TracebackType | None,
    ) -> None:
        """Add the action's changes to the History.

        A block that failed part way is recorded too, so that what it
        did change can be undone.

        Arguments:
        * `_kind` (`type[BaseException] | None`): The exception's
          class, `None` when the block ended normally (unused).
        * `_error` (`BaseException | None`): The exception (unused).
        * `_trace` (`TracebackType | None`): Its traceback (unused).
        """
        # Every file before and after, the unchanged left out.
        changes: list[FileChange] = []
        made: list[Path] = []
        for path, before in self.touched.items():
            files: list[Path] = sorted(set(before) | set(files_under(path)))
            for file in files:
                old: bytes | None = before.get(file)
                new: bytes | None = contents(file)
                if old != new:
                    changes.append(FileChange(file, old, new))

            # The directories made: under the path, and between it and
            # its nearest ancestor that was there.
            between: list[Path] = [
                parent
                for parent in path.parents
                if parent.is_relative_to(self.outer[path])
                and parent != self.outer[path]
            ]
            new_directories: set[Path] = set(between) | (
                directories_under(path) - self.directories[path]
            )
            made.extend(
                directory
                for directory in sorted(new_directories)
                if directory.is_dir() and directory not in made
            )
        if changes:
            # Too big to keep (#a39): said, never undone.
            big: list[FileChange] = [
                change
                for change in changes
                if max(len(change.before or b""), len(change.after or b""))
                > MOST_KEPT
            ]
            entry: Entry = Entry(
                self.text, self.history.source, self.key, changes, made
            )
            entry.before = self.before
            entry.after = self.history.focus()
            if big:
                entry.too_big = big[0].path.name
                entry.changes = []
            self.history.add(entry)


# Function `no_layout()`:
def no_layout(_layout: object) -> None:
    """Put no layout back: a History with no GUI (#b54).

    Arguments:
    * `_layout` (`object`): Unused.
    """


# Class `History`:
class History:
    """The GUI's changes, to undo and redo.

    Attributes:
    * `done` (`list[Entry]`): What may be undone, oldest first.
    * `focus` (`Callable[[], Focus]`): Gives the tree's focus now
      (set by the GUI, #a59).
    * `listeners` (`list[Callable[[], None]]`): Called after every
      change to the History.
    * `sealed` (`bool`): Whether the last entry is closed to merging.
    * `source` (`Source`): Who is making changes now.
    * `undone` (`list[Entry]`): What may be redone, the next last.
    * `put_layout` (`Callable[[object], None]`): Puts the windows'
      tabs back as an entry kept them (set by the GUI, #b54).
    """

    # Function `History.__init__()`:
    def __init__(self) -> None:
        """Start an empty History."""
        self.done: list[Entry] = []
        self.listeners: list[Callable[[], None]] = []
        self.sealed: bool = True
        self.focus: Callable[[], Focus] = no_focus
        self.source: Source = Source.GUI
        self.undone: list[Entry] = []
        self.put_layout: Callable[[object], None] = no_layout

    # Function `History.listen()`:
    def listen(self, listener: Callable[[], None]) -> None:
        """Call `listener` after every change to the History.

        Arguments:
        * `listener` (`Callable[[], None]`): The function to call.
        """
        self.listeners.append(listener)

    # Function `History.made_by()`:
    @contextmanager
    def made_by(self, source: Source) -> Iterator[None]:
        """Mark the changes made inside a `with` block as `source`'s.

        Arguments:
        * `source` (`Source`): Who makes them (`Source.MCP` for a
          call over MCP, #a28).

        Yields:
        * (`None`): Nothing; the block runs.
        """
        before: Source = self.source
        self.source = source
        try:
            yield
        finally:
            self.source = before

    # Function `History.tell()`:
    def tell(self) -> None:
        """Call every listener."""
        for listener in self.listeners:
            listener()

    # Function `History.action()`:
    def action(self, text: str, *, key: str = "") -> Action:
        """Return an action to record, as a `with` block.

        Arguments:
        * `text` (`str`): What is being done, in plain words.
        * `key` (`str`): Actions with the same key merge until
          `seal()`; `""` never merges.

        Returns:
        * (`Action`): The action; `touch()` each path before changing
          it.
        """
        return Action(self, text, key)

    # Function `History.seal()`:
    def seal(self) -> None:
        """End merging into the last entry (a field's visit ended)."""
        self.sealed = True

    # Function `History.add()`:
    def add(self, entry: Entry) -> None:
        """Add an entry, merging it with the last when their keys match.

        Arguments:
        * `entry` (`Entry`): The action just done.
        """
        last: Entry | None = self.done[-1] if self.done else None
        if (
            last is not None
            and entry.key
            and entry.key == last.key
            and not self.sealed
        ):
            # Keep the first contents before, the latest after.
            firsts: dict[Path, FileChange] = {
                change.path: change for change in last.changes
            }
            for change in entry.changes:
                first: FileChange | None = firsts.get(change.path)
                before: bytes | None = (
                    change.before if first is None else first.before
                )
                firsts[change.path] = FileChange(
                    change.path, before, change.after
                )
            last.changes = [
                change
                for change in firsts.values()
                if change.before != change.after
            ]
            last.text = entry.text
            last.after = entry.after
            if entry.layout_after is not None:
                if last.layout_before is None:
                    last.layout_before = entry.layout_before
                last.layout_after = entry.layout_after
            last.made.extend(
                directory
                for directory in entry.made
                if directory not in last.made
            )
            if not last.changes and last.layout_before == last.layout_after:
                self.done.pop()
        else:
            self.done.append(entry)
            del self.done[:-LIMIT]
        self.sealed = not entry.key
        self.undone.clear()
        self.tell()

    # Function `History.undo_problem()`:
    def undo_problem(self) -> str:
        """Return why [Undo] can not be pressed now ("" when it can).

        Returns:
        * (`str`): The reason, for its tooltip.
        """
        if not self.done:
            return "Nothing to undo."
        if self.done[-1].too_big:
            return (
                f"{self.done[-1].label()} can not be undone: "
                f"{self.done[-1].too_big} is over 5 MB, too big to keep."
            )
        return changed_outside(self.done[-1], after=True)

    # Function `History.redo_problem()`:
    def redo_problem(self) -> str:
        """Return why [Redo] can not be pressed now ("" when it can).

        Returns:
        * (`str`): The reason, for its tooltip.
        """
        if not self.undone:
            return "Nothing to redo."
        return changed_outside(self.undone[-1], after=False)

    # Function `History.undo()`:
    def undo(self) -> None:
        """Undo the last entry; `undo_problem()` must be ""."""
        assert not self.undo_problem(), self.undo_problem()
        entry: Entry = self.done.pop()
        for change in reversed(entry.changes):
            put(change.path, change.before)
        for directory in reversed(entry.made):
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()
        if entry.layout_before is not None:
            self.put_layout(entry.layout_before)
        self.undone.append(entry)
        self.sealed = True
        self.tell()

    # Function `History.redo()`:
    def redo(self) -> None:
        """Redo the last entry undone; `redo_problem()` must be ""."""
        assert not self.redo_problem(), self.redo_problem()
        entry: Entry = self.undone.pop()
        for directory in entry.made:
            directory.mkdir(exist_ok=True)
        for change in entry.changes:
            put(change.path, change.after)
        if entry.layout_after is not None:
            self.put_layout(entry.layout_after)
        self.done.append(entry)
        self.sealed = True
        self.tell()

    # Function `History.undo_text()`:
    def undo_text(self) -> str:
        """Return the line shown under [Undo] [Redo] (#a16, #a23).

        Returns:
        * (`str`): "Undo: WHAT", or "Nothing to undo.".
        """
        if not self.done:
            return "Nothing to undo."
        return f"Undo: {self.done[-1].label()}"

    # Function `History.redo_text()`:
    def redo_text(self) -> str:
        """Return [Redo]'s tooltip.

        Returns:
        * (`str`): "Redo: WHAT", or "Nothing to redo.".
        """
        if not self.undone:
            return "Nothing to redo."
        return f"Redo: {self.undone[-1].label()}"


# Function `changed_outside()`:
def changed_outside(entry: Entry, *, after: bool) -> str:
    """Return which of an entry's files changed outside the GUI.

    Arguments:
    * `entry` (`Entry`): The entry to undo or redo.
    * `after` (`bool`): Whether its files should hold their contents
      after the action (to undo) rather than before (to redo).

    Returns:
    * (`str`): "" when every file is as the entry left it; else the
      reason, naming the first file that is not.
    """
    for change in entry.changes:
        expected: bytes | None = change.after if after else change.before
        if contents(change.path) != expected:
            return (
                f"{change.path.name} was changed outside the GUI "
                f"since; {entry.label()} can not be "
                f"{'undone' if after else 'redone'}."
            )
    return ""


# Function `save_history()`:
def save_history(history: History, directory: Path) -> None:
    """Keep the History in a directory, so that it lasts through a
    restart (#991): `history.toml` lists the entries, each file's
    contents kept once in `blobs/`, named by its SHA-256.

    Arguments:
    * `history` (`History`): The History.
    * `directory` (`Path`): Where it is kept
      (`~/.easycadcam/history/`; deleting it loses only Undo).
    """
    blobs: Path = directory / "blobs"
    blobs.mkdir(parents=True, exist_ok=True)
    used: set[str] = set()

    # Function `blob()`:
    def blob(data: bytes | None) -> str:
        """Keep some contents once; return their name ("" for none)."""
        if data is None:
            return ""
        name: str = hashlib.sha256(data).hexdigest()
        if not (blobs / name).is_file():
            (blobs / name).write_bytes(data)
        used.add(name)
        return name

    lines: list[str] = [
        "# The GUI's History, for [Undo] and [Redo] after a restart",
        f"# (written by {APP}; deleting it loses only Undo).",
        f"format = {HISTORY_FORMAT}",
    ]
    for side, entries in (("done", history.done), ("undone", history.undone)):
        # Tab and window changes are not kept across restarts (#b54c).
        for entry in [each for each in entries if each.layout_before is None]:
            lines.extend(
                [
                    "",
                    f"[[{side}]]",
                    f"text = {json.dumps(entry.text)}",
                    f"source = {json.dumps(entry.source.value)}",
                    f"key = {json.dumps(entry.key)}",
                    f"too_big = {json.dumps(entry.too_big)}",
                    f"before = {json.dumps(focus_list(entry.before))}",
                    f"after = {json.dumps(focus_list(entry.after))}",
                    "made = ["
                    + ", ".join(json.dumps(str(path)) for path in entry.made)
                    + "]",
                    "changes = ["
                    + ", ".join(
                        json.dumps(
                            [
                                str(change.path),
                                blob(change.before),
                                blob(change.after),
                            ]
                        )
                        for change in entry.changes
                    )
                    + "]",
                ]
            )
    (directory / "history.toml").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # Contents no entry needs any more.
    for kept in blobs.iterdir():
        if kept.name not in used:
            kept.unlink()


# Function `load_history()`:
def load_history(history: History, directory: Path) -> None:
    """Read back a History kept by `save_history()`; one that can not
    be read, or of another format, is left out quietly.

    Arguments:
    * `history` (`History`): The History, filled in.
    * `directory` (`Path`): Where it is kept.
    """
    try:
        data: dict[str, object] = tomllib.loads(
            (directory / "history.toml").read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return
    if data.get("format") != HISTORY_FORMAT:
        return

    # Function `kept()`:
    def kept(name: str) -> bytes | None:
        """Return kept contents by name (`None` for "")."""
        return (directory / "blobs" / name).read_bytes() if name else None

    try:
        for side, entries in (
            ("done", history.done),
            ("undone", history.undone),
        ):
            raw: object = data.get(side, [])
            for table in raw if isinstance(raw, list) else []:
                entry: Entry = Entry(
                    str(table["text"]),
                    Source(table["source"]),
                    str(table["key"]),
                    [
                        FileChange(Path(path), kept(old), kept(new))
                        for path, old, new in table["changes"]
                    ],
                    [Path(made) for made in table["made"]],
                )
                entry.too_big = str(table.get("too_big", ""))
                entry.before = focus_of(table.get("before", []))
                entry.after = focus_of(table.get("after", []))
                entries.append(entry)
    except (OSError, KeyError, TypeError, ValueError):
        history.done.clear()
        history.undone.clear()


# Function `focus_list()`:
def focus_list(focus: Focus) -> list[str]:
    """Return a focus as a list for the kept History: the selected
    item, then the open branches.

    Arguments:
    * `focus` (`Focus`): The focus.

    Returns:
    * (`list[str]`): Its paths.
    """
    return [focus.selected, *focus.opened]


# Function `focus_of()`:
def focus_of(kept: object) -> Focus:
    """Return a focus kept by `focus_list()`.

    Arguments:
    * `kept` (`object`): The list read back.

    Returns:
    * (`Focus`): The focus; none when it does not read.
    """
    if not isinstance(kept, list) or not kept:
        return Focus()
    paths: list[str] = [str(path) for path in kept]
    return Focus(paths[0], tuple(paths[1:]))
