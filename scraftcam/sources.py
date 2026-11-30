"""Shops one follows, fetched from URLs (`T.g~6` #G8).

A shop names the shops it copies from in its `sources.toml` (`T.d~8`
#a06), so that whoever has the shop's repository follows them too:

```toml
[[sources]]
name = "Shars catalog"
url = "https://github.com/someone/shars_shop.git"
```

A source is a `git` repository (cloned, then pulled) or an archive
(`.zip`, `.tar.gz`, `.tgz`), by URL or by a local path.  It is
fetched into `~/.scraftcam/sources/HASH16/` (`SOURCES_DIRECTORY`), a
cache: deleting it only means fetching again (#a08).  Its shop is
read only (`shops.is_read_only()`), and nothing from it ever runs a
command (#a09): only tools and tooling are copied out of it.
"""

import hashlib
import json
import shutil
import subprocess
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

# The endings of archives, as opposed to `git` repositories.
ARCHIVES: tuple[str, ...] = (".zip", ".tar.gz", ".tgz")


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

    Constructor:
    * `Source(name, url)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    url: str = field(init=True)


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
        found.append(Source(name, url))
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


# Function `is_archive()`:
def is_archive(url: str) -> bool:
    """Return whether a URL names an archive rather than a repository.

    Arguments:
    * `url` (`str`): The URL or path.

    Returns:
    * (`bool`): True for `.zip`, `.tar.gz` and `.tgz`.
    """
    return url.lower().endswith(ARCHIVES)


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
        for child in sorted(directory.iterdir()):
            if (child / SHOP_FILE).is_file():
                return child
    return None


# Function `run_git()`:
def run_git(arguments: list[str]) -> None:
    """Run `git`, raising its complaint as a `SourcesError`.

    Arguments:
    * `arguments` (`list[str]`): Its arguments, after `git`.

    Raises:
    * `SourcesError`: When `git` fails or is not installed.
    """
    try:
        done: subprocess.CompletedProcess[str] = subprocess.run(
            ["git", *arguments],
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SourcesError(f"git: {error}") from error
    if done.returncode != 0:
        raise SourcesError(f"git {arguments[0]}: {done.stderr.strip()}")


# Function `unpack()`:
def unpack(archive: Path, target: Path) -> None:
    """Unpack an archive into an empty directory, refusing any member
    that would land outside it.

    Arguments:
    * `archive` (`Path`): The `.zip` or `.tar.gz`.
    * `target` (`Path`): The directory.

    Raises:
    * `SourcesError`: When it can not be unpacked, or a member would
      land outside `target`.
    """
    try:
        if archive.name.lower().endswith(".zip"):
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
    """Fetch a source, or bring it up to date ([Update]).

    Arguments:
    * `url` (`str`): A `git` repository or an archive, by URL or path.
    * `directory` (`Path`): Where sources are kept.

    Returns:
    * (`Path`): The shop's directory in the cache.

    Raises:
    * `SourcesError`: When it can not be fetched, or holds no shop.
    """
    cache: Path = cache_of(url, directory)
    if is_archive(url):
        # Downloaded (or copied) and unpacked afresh, then swapped in.
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory) as scratch:
            archive: Path = Path(scratch) / Path(url).name
            try:
                if "://" in url:
                    with (
                        urllib.request.urlopen(url, timeout=60) as response,
                        archive.open("wb") as file,
                    ):
                        shutil.copyfileobj(response, file)
                else:
                    shutil.copyfile(Path(url).expanduser(), archive)
            except OSError as error:
                raise SourcesError(f"{url}: {error}") from error
            unpacked: Path = Path(scratch) / "unpacked"
            unpacked.mkdir()
            unpack(archive, unpacked)
            shutil.rmtree(cache, ignore_errors=True)
            unpacked.rename(cache)
    elif (cache / ".git").is_dir():
        run_git(["-C", str(cache), "pull", "--ff-only", "--quiet"])
    else:
        directory.mkdir(parents=True, exist_ok=True)
        run_git(["clone", "--depth", "1", "--quiet", url, str(cache)])
    shop: Path | None = shop_in(cache)
    if shop is None:
        raise SourcesError(f"{url}: no {SHOP_FILE} in it")
    return shop
