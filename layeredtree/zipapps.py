"""Write the application as one file, a zipapp (`T.pr~6` #s89e, #S6).

```
python3 NAME.py --generate-zipapp=FILE
python3 -m APPLICATION --generate-zipapp=FILE
python3 NAME.pyz [ARGUMENTS...]
```

The design rules' Running section: from an unpacked `.zip` of the
repository, `--generate-zipapp=FILE` writes the zipapp `FILE` (usually
`NAME.pyz`; always named, so that nothing is written where the
program runs unasked, `T.pr~6` #u08, #s85), which runs as `python3
NAME.py` does.  It holds only the application's own
package, pure Python; everything else (PySide6, ..., and for an
application `layeredtree` itself) is fetched at run time, as from
the `.zip`, never bundled.

A package reads its own files as directories (its guide, shipped
trees, `pins.toml`), which a zip file is not.  So the first run of a
`.pyz` copies its package out, once per content, into
`~/.NAME/zipapp/DIGEST/` (the application's home, never where it
runs, `T.pr~6` #s85), and runs it from there:
`python3 NAME.pyz --zipapp-path` prints that directory and stops
(the daily release check runs the suites on it).
"""

import argparse
import hashlib
import importlib
import stat
import sys
import zipfile
from collections.abc import Sequence
from pathlib import Path

from . import identity

# The `.pyz`'s own `__main__.py`: standard library only.
MAIN_TEMPLATE: str = '''\
"""Run `{name}` from this zipapp, written by `layeredtree.zipapps`.

The first run copies the package out of the zipapp into
`~/{home}/zipapp/{short}/`, and every run runs it from there:
`--zipapp-path` prints that directory and stops.
"""

import os
import runpy
import shutil
import sys
import zipfile
from pathlib import Path

# What this zipapp runs, and the digest of what it holds.
MODULE: str = "{module}"
DIGEST: str = "{digest}"
PLACE: Path = Path.home() / "{home}" / "zipapp" / "{short}"

# The marker written once the copy is whole.
DONE: str = ".unpacked"


# Function `unpacked()`:
def unpacked(archive: Path) -> Path:
    """Copy the package out of the zipapp once, and return where.

    Arguments:
    * `archive` (`Path`): The zipapp.

    Returns:
    * (`Path`): The directory holding the package.
    """
    if (PLACE / DONE).is_file():
        return PLACE
    fresh: Path = PLACE.with_name(PLACE.name + ".new")
    shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir(parents=True)
    with zipfile.ZipFile(archive) as unzipped:
        names: list[str] = [
            name for name in unzipped.namelist() if name != "__main__.py"
        ]
        unzipped.extractall(fresh, names)
    (fresh / DONE).write_text(DIGEST, encoding="utf-8")
    shutil.rmtree(PLACE, ignore_errors=True)
    os.replace(fresh, PLACE)
    return PLACE


# The package from its copy, never from the zipapp itself.
PLACE = unpacked(Path(sys.argv[0]).resolve())
if sys.argv[1:] == ["--zipapp-path"]:
    print(PLACE)
    sys.exit(0)
sys.path[0] = str(PLACE)
runpy.run_module(MODULE, run_name="__main__", alter_sys=True)
'''


# Function `package_directory()`:
def package_directory(module: str) -> Path:
    """Return the directory of the package holding a module.

    Arguments:
    * `module` (`str`): The module (`layeredtree.example`).

    Returns:
    * (`Path`): Its top-level package's directory.
    """
    top: str = module.split(".")[0]
    location: str | None = importlib.import_module(top).__file__
    assert location is not None, top
    return Path(location).resolve().parent


# Function `shipped_files()`:
def shipped_files(package: Path) -> list[Path]:
    """Return the files of a package that a zipapp holds.

    Arguments:
    * `package` (`Path`): The package's directory.

    Returns:
    * (`list[Path]`): Its files, in name order, but compiled ones,
      editor files and those whose names start with a dot (as the
      wheel's globs pass over them).
    """
    found: list[Path] = []
    path: Path
    for path in sorted(package.rglob("*")):
        relative: Path = path.relative_to(package)
        skipped: bool = any(
            part.startswith(".") or part == "__pycache__"
            for part in relative.parts
        )
        editor: bool = path.name.endswith("~") or path.name.startswith("#")
        compiled: bool = path.suffix == ".pyc"
        if path.is_file() and not (skipped or editor or compiled):
            found.append(path)
    return found


# Function `generate()`:
def generate(module: str, home: str, out: Path) -> Path:
    """Write a zipapp running a module.

    Arguments:
    * `module` (`str`): The module it runs (`easycadcam`,
      `layeredtree.example`).
    * `home` (`str`): The application's home's name (`.easycadcam`).
    * `out` (`Path`): The file to write.

    Returns:
    * (`Path`): The file written.
    """
    # The package's files, and the digest naming their copy.
    package: Path = package_directory(module)
    files: list[Path] = shipped_files(package)
    digest = hashlib.sha256()
    path: Path
    for path in files:
        name: str = path.relative_to(package.parent).as_posix()
        digest.update(name.encode("utf-8") + b"\0" + path.read_bytes())
    text: str = digest.hexdigest()

    # The zip file, with its `__main__.py` and a shebang line.
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as written:
        written.write(b"#!/usr/bin/env python3\n")
        with zipfile.ZipFile(written, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "__main__.py",
                MAIN_TEMPLATE.format(
                    name=module.split(".")[0],
                    module=module,
                    digest=text,
                    short=text[:16],
                    home=home,
                ),
            )
            for path in files:
                archive.write(path, path.relative_to(package.parent))
    out.chmod(out.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return out


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Run the command.

    Arguments:
    * `arguments` (`Sequence[str]`): Its command line, without the
      program's name: the file to write (the value of
      `--generate-zipapp=FILE`).

    Returns:
    * (`int`): 0.
    """
    application: identity.Identity = identity.current()
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog=f"python3 -m {application.main_module} --generate-zipapp=FILE",
        description="Write the application as one file, a zipapp.",
    )
    parser.add_argument("file", type=Path, help="the zipapp to write")
    options: argparse.Namespace = parser.parse_args(list(arguments))
    out: Path = options.file
    written: Path = generate(
        application.main_module,
        application.cache_directory().name,
        out.resolve(),
    )
    print(f"Wrote {written}: run it with python3 {written.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
