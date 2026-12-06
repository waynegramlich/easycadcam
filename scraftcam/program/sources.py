"""Shops one follows, fetched from URLs (`T.g~6` #G8).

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
fetched into `~/.scraftcam/sources/HASH16/` (`SOURCES_DIRECTORY`), a
cache: deleting it only means fetching again (#a08).  Its shop is
read only (`shops.is_read_only()`), and nothing from it ever runs a
command (#a09): only tools and tooling are copied out of it.
"""

import hashlib
import json
import re
import shutil
import tarfile
import tempfile
import tomllib
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .shops import SHOP_FILE, SOURCES_DIRECTORY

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

    Constructor:
    * `Source(name, url, hidden=())`
    """

    # Constructor arguments:
    name: str = field(init=True)
    url: str = field(init=True)
    hidden: tuple[str, ...] = field(init=True, default=())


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
    path: Path = shop / SOURCES_FILE
    if not path.is_file():
        return []
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise SourcesError(f"{path}: {error}") from error
    entries: object = data.get("sources", [])
    if not isinstance(entries, list):
        raise SourcesError(f"{path}: sources must be a list of tables")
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
        found.append(Source(name, url, tuple(str(item) for item in hidden)))
    return found


# Function `sources_text()`:
def sources_text(sources: list[Source]) -> str:
    """Return `sources.toml`'s text.

    Arguments:
    * `sources` (`list[Source]`): The sources, in order.

    Returns:
    * (`str`): The TOML.
    """
    lines: list[str] = [
        "# The shops this shop copies from (scraftcam's [Add Source]).",
    ]
    for source in sources:
        lines.extend(
            [
                "",
                "[[sources]]",
                f"name = {json.dumps(source.name)}",
                f"url = {json.dumps(source.url)}",
            ]
        )
        if source.hidden:
            lines.append(
                "hidden = ["
                + ", ".join(json.dumps(item) for item in source.hidden)
                + "]"
            )
    return "\n".join(lines) + "\n"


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
    if (directory / SHOP_FILE).is_file():
        return directory
    if directory.is_dir():
        for child in sorted(directory.iterdir(), key=Path.as_posix):
            if (child / SHOP_FILE).is_file():
                return child
    return None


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


# Function `fetch()`:
def fetch(url: str, directory: Path = SOURCES_DIRECTORY) -> Path:
    """Fetch a source afresh ([Add Source], [Update Source]).

    Arguments:
    * `url` (`str`): An archive (URL or path), a GitHub repository,
      or a local directory holding a shop.
    * `directory` (`Path`): Where sources are kept.

    Returns:
    * (`Path`): The shop's directory in the cache.

    Raises:
    * `SourcesError`: When it can not be fetched, or holds no shop.
    """
    cache: Path = cache_of(url, directory)
    local: Path = Path(url).expanduser()
    if "://" not in url and not local.exists():
        raise SourcesError(
            f"{url}: there is nothing there (give a directory holding a "
            "shop, an archive, or a URL)"
        )
    directory.mkdir(parents=True, exist_ok=True)

    # Made in a scratch directory, then swapped in whole.
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        fresh: Path = Path(scratch) / "fresh"
        try:
            if "://" not in url and local.is_dir():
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
    shop: Path | None = shop_in(cache)
    if shop is None:
        raise SourcesError(f"{url}: no {SHOP_FILE} in it")
    return shop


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
