"""Which template is which: identity by hash (`T.d~8` #D18, #d88, #d89).

A template is a directory under `tools/` or `tooling/` (`drill/`),
and its directory's name is its name: a copy may be `drill_2`.  Its
identity is a hash of its defining files (`.kind.toml`, outlines,
assembly) as TOML read, not as text: comments, spacing and key order
do not count, nor its own name (the files' names, and the
declaration's `kind =`).  So a template copied under any name is
still known for ours, and the shop reader finds a tool's kind
through its template (`template_kind()`): a tool's `kind =` names
its template's directory, and is rewritten when the tool is copied
into a template of another name (`with_kind()`).

This module reads no shop and imports nothing of `shops`, which uses
it.
"""

import functools
import hashlib
import json
import re
import tomllib
from pathlib import Path

from . import places
from .item_dirs import INSTANCES

# The suffixes of the files that define a template; `shops` has the
# same as `KIND_SUFFIX`, `OUTLINE_SUFFIX`, `ASSEMBLY_SUFFIX`.
KIND_FILE: str = ".kind.toml"
NEW_OUTLINE: str = ".mechdraw.toml"
OLD_OUTLINE: str = ".outline.toml"
DEFINING: tuple[str, ...] = (
    KIND_FILE,
    NEW_OUTLINE,
    OLD_OUTLINE,
    ".assembly.toml",
)

# Where templates are, in a shop.
TEMPLATE_TOPS: tuple[str, ...] = ("tools", "tooling")

# Our templates: the example shop's, in the package.
OURS: Path = places.EXAMPLE_SHOP

# A file's `kind = "..."` line, at the top level.
KIND_LINE: re.Pattern[str] = re.compile(r'^kind = "[^"]*"$', re.MULTILINE)


# Function `canonical()`:
def canonical(path: Path) -> bytes:
    """Return a defining file as it counts for identity: its TOML as
    read, keys sorted; a declaration's own `kind =` and every file's
    `format =` left out (a newer format of the same template is the
    same template, `T.ge~4` #m78).

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`bytes`): The JSON of its TOML; its bytes (CRLF as LF) when
      it is not TOML.
    """
    raw: bytes = path.read_bytes()
    try:
        data: dict[str, object] = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        return raw.replace(b"\r\n", b"\n")
    if path.name.endswith(KIND_FILE):
        data.pop("kind", None)
    data.pop("format", None)
    return json.dumps(data, sort_keys=True, default=str).encode("utf-8")


# Function `template_hash()`:
def template_hash(directory: Path) -> str:
    """Return a template's identity (#D18): the SHA-256 of its
    defining files (`canonical()`), each by its suffix alone when
    named after the directory; an outline's old suffix counts as its
    new one (`T.ge~4` #m71).

    Arguments:
    * `directory` (`Path`): The template's directory.

    Returns:
    * (`str`): The hash in hex; "" when it has no defining file.
    """
    if not directory.is_dir():
        return ""
    found: list[tuple[str, bytes]] = []
    path: Path
    for path in directory.iterdir():
        if path.is_file() and path.name.endswith(DEFINING):
            stem, dot, rest = path.name.partition(".")
            name: str = dot + rest if stem == directory.name else path.name
            name = name.replace(OLD_OUTLINE, NEW_OUTLINE)
            found.append((name, canonical(path)))
    if not found:
        return ""
    whole = hashlib.sha256()
    text: bytes
    for name, text in sorted(found):
        whole.update(name.encode("utf-8") + b"\0" + text + b"\0")
    return whole.hexdigest()


# Function `our_templates()`:
@functools.cache
def our_templates() -> dict[str, str]:
    """Return our templates' kinds by their identity.

    Returns:
    * (`dict[str, str]`): Each of the example shop's templates' kind
      (its directory's name, `drill`), by its hash.
    """
    found: dict[str, str] = {}
    top: str
    for top in TEMPLATE_TOPS:
        directory: Path
        for directory in sorted((OURS / top).iterdir(), key=Path.as_posix):
            identity: str = template_hash(directory)
            if identity:
                found.setdefault(identity, directory.name)
    return found


# Function `declared()`:
def declared(directory: Path) -> str:
    """Return the kind a template's declaration names.

    Arguments:
    * `directory` (`Path`): The template's directory.

    Returns:
    * (`str`): Its `.kind.toml`'s `kind`, "" when there is none.
    """
    path: Path
    for path in sorted(directory.glob(f"*{KIND_FILE}"), key=Path.as_posix):
        try:
            data: dict[str, object] = tomllib.loads(
                path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            continue
        kind: object = data.get("kind")
        if isinstance(kind, str):
            return kind
    return ""


# Function `template_kind()`:
def template_kind(directory: Path) -> str:
    """Return which of our kinds a template is (#D18): ours matched by
    hash, else the kind its declaration names (a template changed
    since it was copied).

    Arguments:
    * `directory` (`Path`): The template's directory.

    Returns:
    * (`str`): The kind (`drill`); "" when neither says.
    """
    return our_templates().get(template_hash(directory), "") or declared(
        directory
    )


# Function `template_dir()`:
def template_dir(path: Path) -> Path | None:
    """Return the template directory a tool's file is under.

    Arguments:
    * `path` (`Path`): A file.

    Returns:
    * (`Path | None`): The directory holding its `instances/`; `None`
      outside one.
    """
    parts: tuple[str, ...] = path.parts
    if INSTANCES not in parts[:-1]:
        return None
    return Path(*parts[: len(parts) - 1 - parts[::-1].index(INSTANCES)])


# Function `with_kind()`:
def with_kind(text: str, kind: str) -> str:
    """Return a tool file's text, its `kind =` naming a template.

    Arguments:
    * `text` (`str`): The file's text.
    * `kind` (`str`): The template's name.

    Returns:
    * (`str`): The text, its first top-level `kind =` line changed
      (unchanged when it has none).
    """
    return KIND_LINE.sub(f'kind = "{kind}"', text, count=1)


# Function `dimension_options()`:
def dimension_options(directory: Path) -> frozenset[tuple[str, str]]:
    """Return what a template asks of its tools: its outlines' letters
    with the fields they fill, and its declaration's fields (`T.d~8`
    #S10): what a page about the template describes.

    Arguments:
    * `directory` (`Path`): The template's directory.

    Returns:
    * (`frozenset[tuple[str, str]]`): `("letter", "D=diameter")` and
      `("field", "diameter")` pairs; empty when it has none.
    """
    found: set[tuple[str, str]] = set()
    path: Path
    for path in sorted(directory.glob("*.toml"), key=Path.as_posix):
        if not path.name.endswith(DEFINING):
            continue
        try:
            data: dict[str, object] = tomllib.loads(
                path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            continue
        letters: object = data.get("letters", {})
        if isinstance(letters, dict):
            letter: str
            table: object
            for letter, table in letters.items():
                key: object = (
                    table.get("key", "") if isinstance(table, dict) else ""
                )
                found.add(("letter", f"{letter}={key}"))
        fields: object = data.get("fields", [])
        if isinstance(fields, list):
            for table in fields:
                if isinstance(table, dict):
                    found.add(("field", str(table.get("key", ""))))
    return frozenset(found)
