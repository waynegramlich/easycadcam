"""Make "Pat", someone else's tree and notes, for the tests to follow
(`T.t~5` #S7, as `easycadcam`'s `make_pat` for its shops).

Pat's tree is the example tree with a line added to every page, and
one food only Pat has; Pat's notes are on the example guide's
`using_the_tree.md`.  Each is a source (its `SOURCE.toml` says which,
named "Pat").
"""

import shutil
from pathlib import Path

from layeredtree.application import tree_flavor
from layeredtree.example import TREE
from layeredtree.layers import Flavor, Mode, SourceFile, source_file_text
from layeredtree.notes import Note, notes_text
from layeredtree.sources import LAYER_FILE

# Pat's name, as Pat's notes and items show it.
NAME: str = "Pat"

# The food only Pat has.
ONLY_PAT: str = "pats_special_fruit"

# The page Pat's notes are on, under the guide's layer name.
NOTED_PAGE: str = "guide/using_the_tree.md"

# Pat's notes: each one's words and text.
PAT_NOTES: tuple[tuple[str, str], ...] = (
    ("Click any node to open its tab", "Pat: the tree comes first."),
    (
        "Rest the pointer on something",
        "Pat: a second note, one's own first.",
    ),
)


# Function `layer_text()`:
def layer_text(kind: str) -> str:
    """Return a source's `SOURCE.toml` (`T.was~7` #w65).

    Arguments:
    * `kind` (`str`): `"shop"` (the application's tree) or `"notes"`.

    Returns:
    * (`str`): Its TOML.
    """
    flavor: str = tree_flavor() if kind == "shop" else Flavor.NOTES.value
    return source_file_text(
        SourceFile(flavor, mode=Mode.READ_ONLY, name=NAME),
        f"Pat's {kind} (tests.pat).",
    )


# Function `make_tree()`:
def make_tree(target: Path) -> Path:
    """Write Pat's tree: the example tree, changed.

    Arguments:
    * `target` (`Path`): Where it goes (made afresh).

    Returns:
    * (`Path`): Its directory.
    """
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(TREE, target)
    path: Path
    for path in sorted(target.rglob("*.md")):
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(f"\n{NAME}'s copy.\n")
    (target / "fruit" / f"{ONLY_PAT}.md").write_text(
        f"# {NAME}'s special fruit\n", encoding="utf-8", newline="\n"
    )
    (target / LAYER_FILE).write_text(
        layer_text("shop"), encoding="utf-8", newline="\n"
    )
    return target


# Function `make_notes()`:
def make_notes(target: Path) -> Path:
    """Write Pat's notes on the example guide's page.

    Arguments:
    * `target` (`Path`): Where they go (made afresh).

    Returns:
    * (`Path`): The notes tree.
    """
    shutil.rmtree(target, ignore_errors=True)
    page: Path = target / NOTED_PAGE
    page.parent.mkdir(parents=True)
    page.write_text(
        notes_text(
            [
                Note(NOTED_PAGE, "Using the Tree", "", words, "", text)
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
    """Write Pat's tree and notes in a directory.

    Arguments:
    * `directory` (`Path`): Where.

    Returns:
    * (`tuple[Path, Path]`): Pat's tree and Pat's notes.
    """
    directory.mkdir(parents=True, exist_ok=True)
    return (
        make_tree(directory / "pat_tree"),
        make_notes(directory / "pat_notes"),
    )
