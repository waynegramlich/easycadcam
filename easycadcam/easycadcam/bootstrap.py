"""Find `layeredtree` before anything imports it (`T.pr~6` #s89b).

`easycadcam` is built on `layeredtree`, a package of its own.  This
module (standard library only) makes it importable, the first of:

* already importable (installed by `pip`, or on `sys.path`);
* the checkout's sibling: `layeredtree/` beside this part's
  directory, while both parts share one checkout;
* a wheel, unpacked into `~/.easycadcam/packages/TAG/layeredtree/`:
  from the directory `$LAYEREDTREE_WHEELS` names (the daily release
  check's wheel just built, `T.pr~6` #s98), else the release pinned
  in `data/pins.toml` (`[layeredtree]`), fetched from PyPI and
  checked against its SHA-256 digest.

Without one, the program says what it could not find and why, and
stops.
"""

import hashlib
import importlib.util
import json
import os
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

# This package, the part's directory above it, and the checkout's top.
PACKAGE: Path = Path(__file__).resolve().parent
PART: Path = PACKAGE.parent
CHECKOUT: Path = PART.parent

# Where a wheel of `layeredtree` is unpacked, by Python (some packages
# are compiled for one; `layeredtree` is not, but one cache layout).
UNPACKED: Path = (
    Path.home()
    / ".easycadcam"
    / "packages"
    / sys.implementation.cache_tag
    / "layeredtree"
)

# The file naming the wheel unpacked there, and its SHA-256 digest.
STAMP: str = "wheel.txt"

# The environment variable naming a directory of wheels to use.
WHEELS: str = "LAYEREDTREE_WHEELS"

# PyPI's description of one release.
RELEASE_JSON_URL: str = "https://pypi.org/pypi/layeredtree/{version}/json"


# Function `pinned()`:
def pinned() -> tuple[str, list[str]]:
    """Return the pinned release of `layeredtree` and its digests.

    Returns:
    * (`tuple[str, list[str]]`): The version and the SHA-256 digests
      its wheel may have; `("", [])` when none is pinned.
    """
    pins: Path = PACKAGE / "data" / "pins.toml"
    with pins.open("rb") as file:
        table: dict[str, list[str]] = tomllib.load(file).get("layeredtree", {})
    requirement: str
    digests: list[str]
    for requirement, digests in table.items():
        name, _, version = requirement.partition("==")
        if name.strip() == "layeredtree" and version:
            return version.strip(), list(digests)
    return "", []


# Function `unpack()`:
def unpack(wheel: Path) -> None:
    """Unpack a wheel into `UNPACKED`, unless it is there already.

    Arguments:
    * `wheel` (`Path`): The wheel.
    """
    # The wheel's name and digest: each day's check builds a wheel of
    # the same name, with other contents (`T.pr~6` #S6).
    stamp: Path = UNPACKED / STAMP
    named: str = (
        f"{wheel.name} {hashlib.sha256(wheel.read_bytes()).hexdigest()}"
    )
    if stamp.is_file() and stamp.read_text(encoding="utf-8") == named:
        return
    fresh: Path = UNPACKED.with_name("layeredtree.new")
    if fresh.exists():
        remove(fresh)
    fresh.mkdir(parents=True)
    with zipfile.ZipFile(wheel) as unzipped:
        unzipped.extractall(fresh)
    (fresh / STAMP).write_text(named, encoding="utf-8")
    if UNPACKED.exists():
        remove(UNPACKED)
    fresh.rename(UNPACKED)


# Function `remove()`:
def remove(directory: Path) -> None:
    """Remove a directory and everything in it.

    Arguments:
    * `directory` (`Path`): The directory.
    """
    path: Path
    for path in sorted(directory.rglob("*"), reverse=True):
        if path.is_dir() and not path.is_symlink():
            path.rmdir()
        else:
            path.unlink()
    directory.rmdir()


# Function `fetched()`:
def fetched(version: str, digests: list[str]) -> Path:
    """Fetch the pinned wheel from PyPI, checked by its digest.

    Arguments:
    * `version` (`str`): The release.
    * `digests` (`list[str]`): The SHA-256 digests it may have.

    Returns:
    * (`Path`): The wheel, in the cache.

    Raises:
    * `OSError`: When it can not be fetched, or its digest is wrong.
    """
    url: str = RELEASE_JSON_URL.format(version=version)
    with urllib.request.urlopen(url, timeout=60) as answer:
        release: dict[str, object] = json.load(answer)
    files: object = release.get("urls", [])
    entry: object
    for entry in files if isinstance(files, list) else []:
        if not isinstance(entry, dict):
            continue
        name: object = entry.get("filename")
        if not (isinstance(name, str) and name.endswith(".whl")):
            continue
        wheel: Path = UNPACKED.parent / name
        if not wheel.is_file():
            with urllib.request.urlopen(entry["url"], timeout=60) as body:
                data: bytes = body.read()
            if hashlib.sha256(data).hexdigest() not in digests:
                raise OSError(f"{name}: its SHA-256 digest is not pinned")
            wheel.parent.mkdir(parents=True, exist_ok=True)
            wheel.write_bytes(data)
        return wheel
    raise OSError(f"PyPI has no wheel of layeredtree {version}")


# Function `chosen_wheel()`:
def chosen_wheel() -> Path:
    """Return the wheel of `layeredtree` to use.

    Returns:
    * (`Path`): The newest wheel in `$LAYEREDTREE_WHEELS`, else the
      pinned release's, fetched.

    Raises:
    * `OSError`: Saying why there is none.
    """
    # A directory of wheels, the daily check's (`T.pr~6` #s98).
    named: str = os.environ.get(WHEELS, "")
    if named:
        found: list[Path] = sorted(Path(named).glob("layeredtree-*.whl"))
        if not found:
            raise OSError(f"${WHEELS} ({named}) holds no layeredtree wheel")
        return found[-1]

    # The pinned release, from PyPI.
    version: str
    digests: list[str]
    version, digests = pinned()
    if not version:
        raise OSError(
            f"no release is pinned ({PACKAGE / 'data' / 'pins.toml'},"
            " [layeredtree])"
        )
    return fetched(version, digests)


# Function `find()`:
def find() -> None:
    """Make `layeredtree` importable, or stop saying why it is not."""
    # Already importable, or beside this part in the checkout.
    if importlib.util.find_spec("layeredtree") is not None:
        return
    if (CHECKOUT / "layeredtree" / "__init__.py").is_file():
        sys.path.append(str(CHECKOUT))
        return

    # A wheel, unpacked.
    try:
        unpack(chosen_wheel())
    except (OSError, zipfile.BadZipFile) as error:
        sys.exit(
            "easycadcam needs the package layeredtree: it is not"
            f" installed, not beside {PART}, and could not be fetched:"
            f" {error}."
        )
    sys.path.append(str(UNPACKED))
