"""Shops one follows, fetched from URLs (`T.g~6` #G8).

What a source is, its `SOURCE.toml`, is read in `layers.py`.

A shop names the shops it copies from in its `sources.toml` (`T.d~8`
#a06), so that whoever has the shop's repository follows them too:

```toml
[[sources]]
name = "Shars catalog"
url = "https://github.com/someone/shars_shop"
```

A source is an archive (`.zip`, `.tar.gz`, `.tgz`) by URL or local
path, a GitHub repository (fetched as its archive, so `git` is never
needed, `T.d~8` #a52), or a local directory holding a shop (copied).  It is
fetched into `~/.easycadcam/sources/HASH16/` (`SOURCES_DIRECTORY`), a
cache: deleting it only means fetching again (#a08).  Its shop is
read only (`shops.is_read_only()`), and nothing from it ever runs a
command (#a09): only tools and tooling are copied out of it.
"""

import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
import urllib.request
import zipfile
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import assert_never

from . import application, formats, identity
from .application import SOURCES_DIRECTORY
from .layers import (
    SOURCE_FILE,
    SourceFile,
    SourceFileError,
    read_source_file,
)

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# A source's own file, at its top (`T.was~7` #w65): read in `layers.py`.
LAYER_FILE: str = SOURCE_FILE


# Class `FetchKind`:
class FetchKind(StrEnum):
    """How a source is fetched (`T.d~8` #h82, #h86).

    Attributes:
    * `ARCHIVE`: A `.zip`, `.tar.gz` or `.tgz` (a GitHub page as its
      archive), downloaded or copied.
    * `GIT`: `git clone --depth 1`.
    * `HG`: `hg clone`.
    * `DIRECTORY`: A local directory, copied.
    """

    ARCHIVE = "archive"
    GIT = "git"
    HG = "hg"
    DIRECTORY = "directory"


# Function `guess_kind()`:
def guess_kind(url: str) -> FetchKind:
    """Return how a source is most likely fetched, from what was typed.

    Arguments:
    * `url` (`str`): A URL or a path.

    Returns:
    * (`FetchKind`): A local directory, a `.git` URL as git, else an
      archive (GitHub's pages included).
    """
    text: str = url.strip()
    if "://" not in text and Path(text).expanduser().is_dir():
        return FetchKind.DIRECTORY
    if text.endswith(".git"):
        return FetchKind.GIT
    return FetchKind.ARCHIVE


# Function `missing_tool()`:
def missing_tool(kind: FetchKind) -> str:
    """Return the program a fetch kind needs that is not installed.

    Arguments:
    * `kind` (`FetchKind`): The kind.

    Returns:
    * (`str`): `git` or `hg` when it is needed and missing, else "".
    """
    match kind:
        case FetchKind.GIT | FetchKind.HG:
            program: str = kind.value
            return "" if shutil.which(program) else program
        case FetchKind.ARCHIVE | FetchKind.DIRECTORY:
            return ""
        case _:
            assert_never(kind)


# A shop's list of the shops it follows.
SOURCES_FILE: str = "sources.toml"

# A GitHub repository's page, fetched as its archive (#a52).
GITHUB: re.Pattern[str] = re.compile(
    r"https://github\.com/(?P<owner>[^/]+)/(?P<repository>[^/]+?)"
    r"(\.git)?/?"
)


# Class `SourcesError`:
class SourcesError(ValueError):
    """A source can not be read, fetched or unpacked: the message says
    which and why."""


# Class `Source`:
@dataclass(frozen=True, slots=True)
class Source:
    """A shop one follows.

    Attributes:
    * `name` (`str`): What it is called.
    * `url` (`str`): Where it is fetched from.
    * `hidden` (`tuple[str, ...]`): Its items hidden, by path in it
      (#G7, `T.d~8` #a31: shared with the shop that follows it).
    * `kind` (`str`): How it is fetched (`FetchKind`), "" to guess.

    Constructor:
    * `Source(name, url, hidden=(), kind="")`
    """

    # Constructor arguments:
    name: str = field(init=True)
    url: str = field(init=True)
    hidden: tuple[str, ...] = field(init=True, default=())
    kind: str = field(init=True, default="")


# Function `read_sources()`:
def read_sources(shop: Path) -> list[Source]:
    """Return the sources a shop follows.

    Arguments:
    * `shop` (`Path`): The shop's directory.

    Returns:
    * (`list[Source]`): In the file's order; none without the file.

    Raises:
    * `SourcesError`: When the file can not be read or is wrong.
    """
    return read_source_list(shop / SOURCES_FILE, "sources")


# Function `read_source_list()`:
def read_source_list(path: Path, key: str) -> list[Source]:
    """Return a list of sources: a shop's `sources.toml` (`sources`),
    or the notes sources followed, a workspace's `[[notes]]`.

    Arguments:
    * `path` (`Path`): The file.
    * `key` (`str`): Its tables' name.

    Returns:
    * (`list[Source]`): In the file's order; none without the file.

    Raises:
    * `SourcesError`: When the file can not be read or is wrong.
    """
    if not path.is_file():
        return []
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise SourcesError(f"{path}: {error}") from error
    unreadable: str = formats.problem(data)
    if unreadable:
        raise SourcesError(f"{path}: {unreadable}")
    entries: object = data.get(key, [])
    if not isinstance(entries, list):
        raise SourcesError(f"{path}: {key} must be a list of tables")
    found: list[Source] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise SourcesError(f"{path}: each source must be a table")
        name: object = entry.get("name")
        url: object = entry.get("url")
        if not isinstance(name, str) or not isinstance(url, str):
            raise SourcesError(f"{path}: each source needs a name and url")
        hidden: object = entry.get("hidden", [])
        if not isinstance(hidden, list):
            raise SourcesError(f"{path}: hidden must be a list of paths")
        kind: object = entry.get("kind", "")
        if kind not in ("", *FetchKind):
            raise SourcesError(
                f"{path}: kind must be one of {', '.join(FetchKind)}"
            )
        found.append(
            Source(name, url, tuple(str(item) for item in hidden), str(kind))
        )
    return found


# Function `sources_text()`:
def sources_text(
    sources: list[Source],
    key: str = "sources",
    about: str = "The shops this shop copies from",
) -> str:
    """Return a list of sources' text: `sources.toml`, or
    a workspace's notes sources (`key` "notes").

    Arguments:
    * `sources` (`list[Source]`): The sources, in order.
    * `key` (`str`): Its tables' name.
    * `about` (`str`): What the list is, for its first line.

    Returns:
    * (`str`): The TOML.
    """
    lines: list[str] = [
        f"# {about} ({APP}'s [Add Source]).",
        f'{formats.KEY} = "{formats.CURRENT}"',
        *source_tables(sources, key),
    ]
    return "\n".join(lines) + "\n"


# Function `source_tables()`:
def source_tables(sources: list[Source], key: str) -> list[str]:
    """Return a list of sources as TOML tables, each after a blank
    line (in `sources.toml`, or a workspace's `[[notes]]`).

    Arguments:
    * `sources` (`list[Source]`): The sources, in order.
    * `key` (`str`): Their tables' name.

    Returns:
    * (`list[str]`): The lines.
    """
    lines: list[str] = []
    for source in sources:
        lines.extend(
            [
                "",
                f"[[{key}]]",
                f"name = {json.dumps(source.name)}",
                f"url = {json.dumps(source.url)}",
            ]
        )
        if source.kind:
            lines.append(f"kind = {json.dumps(source.kind)}")
        if source.hidden:
            lines.append(
                "hidden = ["
                + ", ".join(json.dumps(item) for item in source.hidden)
                + "]"
            )
    return lines


# Function `cache_of()`:
def cache_of(url: str, directory: Path = SOURCES_DIRECTORY) -> Path:
    """Return where a source is fetched to.

    Arguments:
    * `url` (`str`): Its URL.
    * `directory` (`Path`): Where sources are kept (tests give their
      own).

    Returns:
    * (`Path`): Its directory, named from the URL.
    """
    digest: str = hashlib.sha256(url.encode()).hexdigest()
    return directory / digest[:16]


# Function `shop_in()`:
def shop_in(directory: Path) -> Path | None:
    """Return the shop in a fetched source: at its top, or one
    directory down (an archive's own top directory).

    Arguments:
    * `directory` (`Path`): The fetched source.

    Returns:
    * (`Path | None`): The shop's directory, `None` when there is none.
    """
    if application.is_root(directory):
        return directory
    if directory.is_dir():
        for child in sorted(directory.iterdir(), key=Path.as_posix):
            if application.is_root(child):
                return child
    return None


# Function `layer_in()`:
def layer_in(directory: Path) -> tuple[Path, str, str] | None:
    """Return the source in a fetched directory: its top, flavor and
    suggested name, from its `SOURCE.toml` (or old `_layer.toml`) at
    its top or one directory down; a shop without one is of the
    application's own flavor, named by its directory (`T.d~8` #h79,
    `T.was~7` #w65).

    Arguments:
    * `directory` (`Path`): The fetched source.

    Returns:
    * (`tuple[Path, str, str] | None`): The top, the flavor, and the
      name ("" for none given); `None` for none, or a file that can
      not be read.
    """
    places: list[Path] = [directory]
    if directory.is_dir():
        places += sorted(
            (child for child in directory.iterdir() if child.is_dir()),
            key=Path.as_posix,
        )
    place: Path
    for place in places:
        try:
            about: SourceFile | None = read_source_file(place)
        except SourceFileError:
            return None
        if about is not None:
            return place, about.flavor, about.name
    shop: Path | None = shop_in(directory)
    return None if shop is None else (shop, application.tree_flavor(), "")


# Function `archive_url()`:
def archive_url(url: str) -> str:
    """Return where a source's archive is downloaded from: a GitHub
    repository's own archive of its default branch, else the URL.

    Arguments:
    * `url` (`str`): The URL as given.

    Returns:
    * (`str`): The archive's URL.
    """
    found: re.Match[str] | None = GITHUB.fullmatch(url.strip())
    if found is None:
        return url
    return (
        f"https://github.com/{found['owner']}/{found['repository']}"
        "/archive/HEAD.tar.gz"
    )


# Function `unpack()`:
def unpack(archive: Path, target: Path, *, zipped: bool) -> None:
    """Unpack an archive into an empty directory, refusing any member
    that would land outside it.

    Arguments:
    * `archive` (`Path`): The `.zip` or `.tar.gz`.
    * `target` (`Path`): The directory.
    * `zipped` (`bool`): True for a `.zip`, else a tar archive.

    Raises:
    * `SourcesError`: When it can not be unpacked, or a member would
      land outside `target`.
    """
    try:
        if zipped:
            with zipfile.ZipFile(archive) as packed:
                for name in packed.namelist():
                    where: Path = (target / name).resolve()
                    if not where.is_relative_to(target.resolve()):
                        raise SourcesError(f"{archive}: {name} leaves it")
                packed.extractall(target)
        else:
            with tarfile.open(archive) as packed:
                packed.extractall(target, filter="data")
    except (OSError, zipfile.BadZipFile, tarfile.TarError) as error:
        raise SourcesError(f"{archive}: {error}") from error


# Function `clone()`:
def clone(how: FetchKind, url: str, fresh: Path) -> None:
    """Clone a git or hg repository (`T.d~8` #h82, #h86).

    Arguments:
    * `how` (`FetchKind`): `GIT` (`--depth 1`) or `HG`.
    * `url` (`str`): The repository.
    * `fresh` (`Path`): Where it goes (not there yet).

    Raises:
    * `SourcesError`: When the clone fails, with what it said.
    """
    command: list[str] = (
        ["git", "clone", "--depth", "1", "--quiet", url, str(fresh)]
        if how == FetchKind.GIT
        else ["hg", "clone", "--quiet", url, str(fresh)]
    )
    done: subprocess.CompletedProcess[str] = subprocess.run(
        command, capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise SourcesError(
            f"{url}: {how.value} clone failed: {done.stderr.strip()}"
        )


# Function `fetch()`:
def fetch(
    url: str, directory: Path = SOURCES_DIRECTORY, kind: str = ""
) -> Path:
    """Fetch a source afresh ([Add Source], [Update Source]).

    Arguments:
    * `url` (`str`): An archive (URL or path), a GitHub repository,
      a git or hg repository, or a local directory holding a layer.
    * `directory` (`Path`): Where sources are kept.
    * `kind` (`str`): How (`FetchKind`), "" to guess (#h86).

    Returns:
    * (`Path`): The layer's root in the cache (`layer_in()`).

    Raises:
    * `SourcesError`: When it can not be fetched, or holds no layer.
    """
    how: FetchKind = FetchKind(kind) if kind else guess_kind(url)
    tool: str = missing_tool(how)
    if tool:
        raise SourcesError(f"{url}: `{tool}` is not installed")
    cache: Path = cache_of(url, directory)
    local: Path = Path(url).expanduser()
    if how == FetchKind.ARCHIVE and "://" not in url and not local.exists():
        raise SourcesError(
            f"{url}: there is nothing there (give a directory holding a "
            "shop, an archive, or a URL)"
        )
    directory.mkdir(parents=True, exist_ok=True)

    # Made in a scratch directory, then swapped in whole.
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        fresh: Path = Path(scratch) / "fresh"
        try:
            if how in (FetchKind.GIT, FetchKind.HG):
                clone(how, url, fresh)
            elif "://" not in url and local.is_dir():
                shutil.copytree(local, fresh)
            else:
                where: str = archive_url(url)
                archive: Path = Path(scratch) / "archive"
                if "://" in where:
                    with (
                        urllib.request.urlopen(where, timeout=60) as response,
                        archive.open("wb") as file,
                    ):
                        shutil.copyfileobj(response, file)
                else:
                    shutil.copyfile(local, archive)
                fresh.mkdir()
                unpack(archive, fresh, zipped=where.lower().endswith(".zip"))
        except OSError as error:
            raise SourcesError(f"{url}: {error}") from error
        shutil.rmtree(cache, ignore_errors=True)
        fresh.rename(cache)
    found: tuple[Path, str, str] | None = layer_in(cache)
    if found is None:
        raise SourcesError(no_source(url, cache))
    return found[0]


# Function `no_source()`:
def no_source(url: str, cache: Path) -> str:
    """Say that what was fetched is no source, naming the sources found
    below it (`T.was~7` #w74).

    Arguments:
    * `url` (`str`): Where it was fetched from.
    * `cache` (`Path`): Its copy.

    Returns:
    * (`str`): The message.
    """
    below: list[Path] = sources_below(cache)
    hint: str = (
        "; sources below it: "
        + ", ".join(str(Path(url) / each) for each in below)
        if below
        else ""
    )
    return (
        f"{url}: no {application.current().root_file()} or "
        f"{LAYER_FILE} at its top{hint}"
    )


# Function `sources_below()`:
def sources_below(top: Path, depth: int = 3) -> list[Path]:
    """Return the sources under a directory that is none, breadth
    first, at most `depth` levels down (`T.was~7` #w74), to suggest.

    Arguments:
    * `top` (`Path`): The directory.
    * `depth` (`int`): How many levels down to look.

    Returns:
    * (`list[Path]`): Each source's directory, relative to `top`.
    """
    found: list[Path] = []
    level: list[Path] = [top]
    for _ in range(depth):
        below: list[Path] = []
        directory: Path
        for directory in level:
            try:
                below += sorted(
                    each
                    for each in directory.iterdir()
                    if each.is_dir() and not each.name.startswith(".")
                )
            except OSError:
                continue  # Unreadable: nothing to suggest there.
        found += [
            each.relative_to(top)
            for each in below
            if (each / LAYER_FILE).is_file()
            or (each / application.current().root_file()).is_file()
        ]
        level = below
    return found


# Function `missing()`:
def missing(
    followed: list[Source], directory: Path = SOURCES_DIRECTORY
) -> list[Source]:
    """Return the followed shops not in the cache.

    Arguments:
    * `followed` (`list[Source]`): The sources followed.
    * `directory` (`Path`): Where sources are kept.

    Returns:
    * (`list[Source]`): Those to fetch, in order.
    """
    return [
        source
        for source in followed
        if shop_in(cache_of(source.url, directory)) is None
    ]
