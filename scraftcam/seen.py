"""What has been seen of a followed shop, for New and Changed (#G6),
and what is hidden in it (#G7).

A shop one only copies from (the library today; shops fetched from
URLs later, #G8) flags each item that arrived since one last looked
(New) or changed since (Changed), so that after an update one sees
only what is new (`T.d~8` #994-#999).

What was seen is each file's SHA-256 as last seen, kept per computer
in `~/.scraftcam/seen/HASH16.toml` (`T.d~8` #a06): losing it only
makes a fresh baseline.  The first sight of a shop is that baseline,
nothing New (#999).  Comparing hashes needs no copy of the old
version, so no release manifest is needed (#a07's purpose met).

Items hidden in a followed shop are kept in the same file (`T.d~8`
#a31: per computer until `sources.toml`, #G8, can share them).
"""

import hashlib
import json
import tomllib
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from .home import HOME_DIRECTORY

# Where what was seen is kept.
SEEN_DIRECTORY: Path = HOME_DIRECTORY / "seen"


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
def seen_path(shop: Path, directory: Path) -> Path:
    """Return the file that keeps what was seen of a shop.

    Arguments:
    * `shop` (`Path`): The shop's directory.
    * `directory` (`Path`): Where such files are kept.

    Returns:
    * (`Path`): Its file, named from the shop's absolute path.
    """
    digest: str = hashlib.sha256(str(shop.resolve()).encode()).hexdigest()
    return directory / f"{digest[:16]}.toml"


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

    def __post_init__(self) -> None:
        """Read what was kept, if anything."""
        if self.file is None or not self.file.is_file():
            return
        try:
            data: dict[str, object] = tomllib.loads(
                self.file.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            return
        hidden: object = data.get("hidden", [])
        if isinstance(hidden, list):
            self.hidden = {str(entry) for entry in hidden}
        files: object = data.get("files", {})
        if isinstance(files, dict):
            self.hashes = {
                str(key): str(value) for key, value in files.items()
            }
            self.baseline = False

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
            now: str = file_hash(path)
            if now and self.hashes.get(self.key(path)) != now:
                self.hashes[self.key(path)] = now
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

    def text(self) -> str:
        """Return the file's text.

        Returns:
        * (`str`): The TOML, by path.
        """
        lines: list[str] = [
            "# What was seen of a shop (written by scraftcam; deleting it",
            "# only makes a fresh start).",
            f"shop = {json.dumps(str(self.shop.resolve()))}",
            "hidden = ["
            + ", ".join(json.dumps(key) for key in sorted(self.hidden))
            + "]",
            "",
            "[files]",
        ]
        lines.extend(
            f"{json.dumps(key)} = {json.dumps(value)}"
            for key, value in sorted(self.hashes.items())
        )
        return "\n".join(lines) + "\n"

    def save(self) -> None:
        """Keep what was seen, unless kept in memory only."""
        if self.file is None:
            return
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(self.text(), encoding="utf-8", newline="\n")
