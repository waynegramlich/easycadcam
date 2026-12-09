"""What has been seen of a followed shop, for New and Changed (#G6),
and what is hidden in it (#G7).

A shop one only copies from (the library today; shops fetched from
URLs later, #G8) flags each item that arrived since one last looked
(New) or changed since (Changed), so that after an update one sees
only what is new (`T.d~8` #994-#999).

What was seen is each file's SHA-256 as last seen, with the date and
time it was seen, kept in `_seen.toml` at the root of the user's
notes tree, a table per layer (`T.d~8` #g06a, #g06b): it follows the
user, and losing it only makes a fresh baseline.  The first sight of
a shop is that baseline, nothing New (#999).  Comparing hashes needs
no copy of the old version, so no release manifest is needed (#a07's
purpose met).

Items hidden in a followed shop are kept in the same file (`T.d~8`
#a31: per computer until `sources.toml`, #G8, can share them).
"""

import datetime
import hashlib
import json
import tomllib
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from . import formats, identity

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# The file, at the root of the notes tree (`T.d~8` #g06b).
SEEN_NAME: str = "_seen.toml"


# Class `Fresh`:
class Fresh(StrEnum):
    """Whether an item is new to the person looking.

    Attributes:
    * `SEEN`: Seen as it is.
    * `NEW`: Arrived since the last look.
    * `CHANGED`: Changed since the last look.
    """

    SEEN = ""
    NEW = "New"
    CHANGED = "Changed"


# Function `seen_path()`:
def seen_path(_shop: Path, directory: Path) -> Path:
    """Return the file that keeps what was seen: one for every shop,
    each a table of its own (`Seen.layer`).

    Arguments:
    * `_shop` (`Path`): The shop's directory (one file holds all).
    * `directory` (`Path`): The notes tree.

    Returns:
    * (`Path`): `NOTES/_seen.toml`.
    """
    return directory / SEEN_NAME


# Function `now()`:
def now() -> datetime.datetime:
    """Return the time now, to the second, with its time zone.

    Returns:
    * (`datetime.datetime`): Now.
    """
    return datetime.datetime.now().astimezone().replace(microsecond=0)


# Function `file_hash()`:
def file_hash(path: Path) -> str:
    """Return a file's SHA-256, "" when it can not be read.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): Its hash, in hex.
    """
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


# Class `Seen`:
@dataclass(slots=True)
class Seen:
    """What was seen of one shop.

    Attributes:
    * `shop` (`Path`): The shop's directory.
    * `file` (`Path | None`): Where it is kept, `None` to keep it in
      memory only (tests, `--headless`).
    * `hashes` (`dict[str, str]`): Each file's hash as last seen, by
      its path relative to the shop.
    * `baseline` (`bool`): True when nothing was kept yet: the first
      sight, after which nothing is New.
    * `hidden` (`set[str]`): The items hidden, by path (#G7).
    * `layer` (`str`): Its table's name: the shop's directory's name.
    * `times` (`dict[str, datetime.datetime]`): When each file was
      seen, by path (#g06a).

    Constructor:
    * `Seen(shop, file)`
    """

    # Constructor arguments:
    shop: Path = field(init=True)
    file: Path | None = field(init=True)

    # Remaining attributes (alphabetized):
    baseline: bool = field(init=False, default=True)
    hashes: dict[str, str] = field(init=False, default_factory=dict)
    hidden: set[str] = field(init=False, default_factory=set)
    layer: str = field(init=False, default="")
    times: dict[str, datetime.datetime] = field(
        init=False, default_factory=dict
    )

    def __post_init__(self) -> None:
        """Read what was kept of this shop's layer, if anything."""
        self.layer = self.shop.resolve().name
        table: object = self.layers().get(self.layer)
        if not isinstance(table, dict):
            return
        hidden: object = table.get("hidden", [])
        if isinstance(hidden, list):
            self.hidden = {str(entry) for entry in hidden}
        files: object = table.get("files", {})
        if not isinstance(files, dict):
            return
        key: object
        entry: object
        for key, entry in files.items():
            if isinstance(entry, dict):
                self.hashes[str(key)] = str(entry.get("hash", ""))
                when: object = entry.get("seen")
                if isinstance(when, datetime.datetime):
                    self.times[str(key)] = when
        self.baseline = False

    def layers(self) -> dict[str, object]:
        """Return every layer's table in the file, none when it is not
        there or not readable (by its format, `T.d~8` #f77).

        Returns:
        * (`dict[str, object]`): The tables, by layer.
        """
        if self.file is None or not self.file.is_file():
            return {}
        try:
            data: dict[str, object] = tomllib.loads(
                self.file.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            return {}
        tables: object = data.get("layers", {})
        if formats.problem(data) or not isinstance(tables, dict):
            return {}
        return {str(name): table for name, table in tables.items()}

    def key(self, path: Path) -> str:
        """Return a file's key: its path relative to the shop.

        Arguments:
        * `path` (`Path`): The file.

        Returns:
        * (`str`): The key.
        """
        return path.resolve().relative_to(self.shop.resolve()).as_posix()

    def fresh(self, path: Path) -> Fresh:
        """Return whether a file is new to the person looking.

        Arguments:
        * `path` (`Path`): The file, in the shop.

        Returns:
        * (`Fresh`): New, Changed, or seen.
        """
        last: str | None = self.hashes.get(self.key(path))
        if last is None:
            return Fresh.NEW
        return Fresh.SEEN if last == file_hash(path) else Fresh.CHANGED

    def look(self, paths: list[Path]) -> bool:
        """Mark files as seen as they are now.

        Arguments:
        * `paths` (`list[Path]`): The files.

        Returns:
        * (`bool`): True when anything changed (then it is saved).
        """
        changed: bool = False
        for path in paths:
            hashed: str = file_hash(path)
            if hashed and self.hashes.get(self.key(path)) != hashed:
                self.hashes[self.key(path)] = hashed
                self.times[self.key(path)] = now()
                changed = True
        if changed or self.baseline:
            self.baseline = False
            self.save()
        return changed

    def is_hidden(self, path: Path) -> bool:
        """Return whether an item is hidden (#G7).

        Arguments:
        * `path` (`Path`): The item's file, in the shop.

        Returns:
        * (`bool`): True when hidden; never for a file outside the
          shop (the Guide's pages under its root).
        """
        if not path.resolve().is_relative_to(self.shop.resolve()):
            return False
        return self.key(path) in self.hidden

    def set_hidden(self, path: Path, hidden: bool) -> None:
        """Hide an item, or show it again; kept at once.

        Arguments:
        * `path` (`Path`): The item's file, in the shop.
        * `hidden` (`bool`): True to hide it.
        """
        if hidden:
            self.hidden.add(self.key(path))
        else:
            self.hidden.discard(self.key(path))
        self.save()

    def table_text(self) -> list[str]:
        """Return this layer's table's lines.

        Returns:
        * (`list[str]`): The TOML lines, by path.
        """
        name: str = json.dumps(self.layer)
        lines: list[str] = [
            f"[layers.{name}]",
            "hidden = ["
            + ", ".join(json.dumps(key) for key in sorted(self.hidden))
            + "]",
            "",
            f"[layers.{name}.files]",
        ]
        key: str
        hashed: str
        for key, hashed in sorted(self.hashes.items()):
            when: datetime.datetime | None = self.times.get(key)
            seen: str = "" if when is None else f", seen = {when.isoformat()}"
            lines.append(
                f"{json.dumps(key)} = {{ hash = {json.dumps(hashed)}{seen} }}"
            )
        return lines

    def text(self) -> str:
        """Return the file's text: the other layers' tables as kept,
        this one's as it is now.

        Returns:
        * (`str`): The TOML.
        """
        lines: list[str] = [
            f"# What was seen of each shop (written by {APP}; deleting",
            "# it only makes a fresh start).",
            f'{formats.KEY} = "{formats.CURRENT}"',
        ]
        tables: dict[str, Seen] = {}
        name: str
        for name in self.layers():
            if name != self.layer:
                tables[name] = Seen(self.shop.parent / name, self.file)
        tables[self.layer] = self
        for name in sorted(tables):
            lines.append("")
            lines.extend(tables[name].table_text())
        return "\n".join(lines) + "\n"

    def save(self) -> None:
        """Keep what was seen, unless kept in memory only."""
        if self.file is None:
            return
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(self.text(), encoding="utf-8", newline="\n")
