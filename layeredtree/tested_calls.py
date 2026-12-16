"""The exposed calls `layeredtree`'s own tests name, shipped in its
package for an application's MCP audit (`T.pr~6` #u05).

An application checks that every exposed call (`exposed.REGISTRY`)
is named by some test (`T.g~6` #j41).  The base's calls are tested by
the base's own suites, which are not in its wheel; so the base ships
the list of the calls they name, `data/tested_calls.toml`, made by
running this module from the top of `layeredtree`'s checkout:

```
python3 -m layeredtree.tested_calls
```

`tests/qt/test_tested_calls.py` fails when the list is out of date.
"""

import importlib
import pkgutil
import re
import sys
import tomllib
from collections.abc import Iterable
from pathlib import Path

import layeredtree

# The shipped list, beside the package's pins.
TESTED_FILE: Path = (
    Path(__file__).resolve().parent / "data" / "tested_calls.toml"
)

# The file's format (the Documentation Rules' Names and Formats).
FORMAT: str = "1.0"

# The test files searched: the code, recordings and tutorials.
SUFFIXES: tuple[str, ...] = (".py", ".md", ".toml")

# An audit's own route table names calls without calling them
# (`def route(` up to `def missing(`), so it is left out.
ROUTE_TABLE: re.Pattern[str] = re.compile(
    r"^def route\(.*?^def missing\(", re.MULTILINE | re.DOTALL
)


# Function `named()`:
def named(name: str, text: str) -> bool:
    """Tell whether tests' text names a call: called (`X_exposed.NAME(`),
    quoted (`"NAME"`), a recording's step (`do: NAME`) or a client's
    `call NAME`; a name that only appears in passing does not count.

    Arguments:
    * `name` (`str`): The call's short name.
    * `text` (`str`): The tests' text.

    Returns:
    * (`bool`): True when the text names it.
    """
    pattern: str = (
        rf"(_exposed\.{name}\(|[\"']{name}[\"']|do: {name}\b"
        rf"|\bcall {name}\b)"
    )
    return re.search(pattern, text) is not None


# Function `tests_text()`:
def tests_text(directories: Iterable[Path]) -> str:
    """Return the text of every test file under some directories, the
    route tables left out.

    Arguments:
    * `directories` (`Iterable[Path]`): The tests' directories.

    Returns:
    * (`str`): Their files' text, joined.
    """
    paths: list[Path] = sorted(
        path
        for directory in directories
        for path in directory.rglob("*")
        if path.is_file() and path.suffix in SUFFIXES
    )
    text: str = "\n".join(path.read_text(encoding="utf-8") for path in paths)
    return ROUTE_TABLE.sub("", text)


# Function `tested()`:
def tested(calls: Iterable[str], text: str) -> list[str]:
    """Return the calls a text names, each by its short name.

    Arguments:
    * `calls` (`Iterable[str]`): Full names (`module.NAME`).
    * `text` (`str`): The tests' text (`tests_text()`).

    Returns:
    * (`list[str]`): Those named, sorted.
    """
    return sorted(
        full for full in calls if named(full.rsplit(".", 1)[1], text)
    )


# Function `read()`:
def read(path: Path = TESTED_FILE) -> frozenset[str]:
    """Return the calls the base's tests name, as shipped.

    Arguments:
    * `path` (`Path`): The list (the shipped one by default).

    Returns:
    * (`frozenset[str]`): Their full names; none when there is no list.

    Raises:
    * `ValueError`: when its format is newer than this reads.
    """
    if not path.is_file():
        return frozenset()
    with path.open("rb") as file:
        table: dict[str, object] = tomllib.load(file)
    major: str = str(table.get("format", "")).split(".", 1)[0]
    if major != FORMAT.split(".", 1)[0]:
        raise ValueError(f"{path}: format {table.get('format')!r} unknown")
    calls: object = table.get("calls", [])
    return (
        frozenset(call for call in calls if isinstance(call, str))
        if isinstance(calls, list)
        else frozenset()
    )


# Function `toml_text()`:
def toml_text(calls: Iterable[str]) -> str:
    """Return the list's file.

    Arguments:
    * `calls` (`Iterable[str]`): The tested calls' full names.

    Returns:
    * (`str`): The TOML text.
    """
    lines: list[str] = [
        "# The exposed calls `layeredtree`'s own tests name (`T.pr~6` #u05).",
        "# Made by `python3 -m layeredtree.tested_calls`: do not edit.",
        f'format = "{FORMAT}"',
        "calls = [",
        *(f'    "{call}",' for call in sorted(calls)),
        "]",
    ]
    return "\n".join(lines) + "\n"


# Function `registered()`:
def registered() -> list[str]:
    """Import every module of the package, so that each exposed call
    is registered, and return the package's calls.

    Returns:
    * (`list[str]`): Their full names, sorted.
    """
    # pylint: disable-next=import-outside-toplevel
    from .exposed import exposed

    module: pkgutil.ModuleInfo
    for module in pkgutil.walk_packages(
        layeredtree.__path__, prefix="layeredtree."
    ):
        if not module.name.endswith("__main__"):
            importlib.import_module(module.name)
    return sorted(
        name for name in exposed.REGISTRY if name.startswith("layeredtree.")
    )


# Function `current()`:
def current(tests: Path) -> str:
    """Return the list's text as the tests are now.

    Arguments:
    * `tests` (`Path`): `layeredtree`'s `tests/`.

    Returns:
    * (`str`): The TOML text.
    """
    return toml_text(tested(registered(), tests_text([tests])))


# Function `main()`:
def main() -> int:
    """Write the list from the tests beside the package.

    Returns:
    * (`int`): 0.
    """
    tests: Path = Path(layeredtree.__file__).resolve().parents[1] / "tests"
    TESTED_FILE.write_text(current(tests), encoding="utf-8", newline="\n")
    print(f"wrote {TESTED_FILE}")
    return 0


if __name__ == "__main__":
    # The example names the application, before any module is read.
    # pylint: disable-next=unused-import,wrong-import-position
    import layeredtree.example

    sys.exit(main())
