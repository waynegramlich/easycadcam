#!/usr/bin/env python3
"""Make "Pat", someone else's shop and notes, for testing (`T.d~8`
#S10, #h83, #h84).

```
python3 -m easycadcam.program.make_pat DIR
```

writes `DIR/pat_shop/` and `DIR/pat_notes/`, each a layer (its
`SOURCE.toml` says which, named "Pat"), to follow with [Add Source]
as directories.  Pat's shop is the example shop with a line added to
every `.toml` but the tool materials' (so those collapse into one's
own, the rest show as `NAME.1`), and one end mill only Pat has.
Pat's notes are on the Guide's basics page: on words of their own,
on words the package's notes hold (an underline), and two under one
paragraph (their order).
"""

import shutil
import sys
from pathlib import Path

from layeredtree.layers import Mode, SourceFile, source_file_text
from layeredtree.notes import Note, notes_text
from layeredtree.sources import LAYER_FILE

from . import places

# Pat's name, as Pat's notes and items show it.
NAME: str = "Pat"

# The files left as the package has them: they collapse into one's
# own in the Browsing tab (`T.d~8` #h27).
KEPT: str = "tools/materials"

# The end mill only Pat has.
ONLY_PAT: str = "pats_special_end_mill"

# Its unique id, used by no other tool of the example shop.
UNIQUE_ID: int = 999

# Pat's notes on the Guide's basics page: each one's words and text.
PAT_NOTES: tuple[tuple[str, str], ...] = (
    (
        "hierarchical tree where each",
        "Pat: the tree is the first thing to learn; everything hangs off it.",
    ),
    (
        "tree node has a name",
        "Pat: two notes under one paragraph, one's own first.",
    ),
    (
        "typical web browser",
        "Pat: words the package's notes hold too, so these are underlined.",
    ),
)


# Function `layer_text()`:
def layer_text(flavor: str) -> str:
    """Return a source's `SOURCE.toml` (#h61, `T.was~7` #w65).

    Arguments:
    * `flavor` (`str`): `"easycadcam"` (a shop) or `"notes"`.

    Returns:
    * (`str`): Its TOML.
    """
    return source_file_text(
        SourceFile(flavor, mode=Mode.READ_ONLY, name=NAME),
        f"Pat's {flavor} source (easycadcam.program.make_pat).",
    )


# Function `make_shop()`:
def make_shop(target: Path) -> Path:
    """Write Pat's shop: the example shop, changed (#h84).

    Arguments:
    * `target` (`Path`): Where it goes (made afresh).

    Returns:
    * (`Path`): Its directory.
    """
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(places.EXAMPLE_SHOP, target)
    path: Path
    for path in sorted(target.rglob("*.toml")):
        if path.relative_to(target).as_posix().startswith(KEPT):
            continue
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(f"# {NAME}'s copy.\n")

    # One end mill only Pat has, under a name of its own.
    instances: Path = target / "tools" / "end_mill" / "instances"
    first: Path = min(path for path in instances.iterdir() if path.is_dir())
    special: Path = instances / ONLY_PAT
    shutil.copytree(first, special)
    for path in sorted(special.iterdir()):
        if path.suffix in {".toml", ".svg"}:
            path.rename(special / f"{ONLY_PAT}{path.suffix}")
    item: Path = special / f"{ONLY_PAT}.toml"
    lines: list[str] = item.read_text(encoding="utf-8").splitlines()
    lines = [
        f'name = "{NAME}\'s special end mill"'
        if line.startswith("name = ")
        else f"unique_id = {UNIQUE_ID}"
        if line.startswith("unique_id = ")
        else line
        for line in lines
    ]
    item.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (target / LAYER_FILE).write_text(
        layer_text("easycadcam"), encoding="utf-8", newline="\n"
    )
    return target


# Function `make_notes()`:
def make_notes(target: Path) -> Path:
    """Write Pat's notes on the Guide's basics page (#h84).

    Arguments:
    * `target` (`Path`): Where they go (made afresh).

    Returns:
    * (`Path`): The notes tree.
    """
    shutil.rmtree(target, ignore_errors=True)
    page: Path = target / "guide" / "basics.md"
    page.parent.mkdir(parents=True)
    page.write_text(
        notes_text(
            [
                Note(
                    "guide/basics.md", "easycadcam Basics", "", words, "", text
                )
                for words, text in PAT_NOTES
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    (target / LAYER_FILE).write_text(
        layer_text("notes"), encoding="utf-8", newline="\n"
    )
    return target


# Function `make_pat()`:
def make_pat(directory: Path) -> tuple[Path, Path]:
    """Write Pat's shop and notes in a directory.

    Arguments:
    * `directory` (`Path`): Where.

    Returns:
    * (`tuple[Path, Path]`): Pat's shop and Pat's notes.
    """
    directory.mkdir(parents=True, exist_ok=True)
    return (
        make_shop(directory / "pat_shop"),
        make_notes(directory / "pat_notes"),
    )


# Function `main()`:
def main(arguments: list[str]) -> int:
    """Write Pat into the directory given.

    Arguments:
    * `arguments` (`list[str]`): The command line, less the program.

    Returns:
    * (`int`): 0, or 2 without a directory.
    """
    if len(arguments) != 1:
        print("usage: python3 -m easycadcam.program.make_pat DIR")
        return 2
    shop: Path
    notes: Path
    shop, notes = make_pat(Path(arguments[0]).expanduser())
    print(f"Pat's shop: {shop}\nPat's notes: {notes}")
    print("Follow each with [Add Source] in the Browsing tab (a directory).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
