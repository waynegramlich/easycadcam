"""The checks special to shops and notes (`T.d~8` #i13, #i14, #S1),
hooked into the generic checker (`overlay/checks.py`, #i25).

Important: a file the reader refuses or can not read, a tool with no
template, an origin gone, notes in a shop, a note whose page is gone
(orphaned).  Other: a detached note, `tools/` or `tooling/` with no
`SCHEMA.toml`, a stale `.html`; Internal: a node with no
`README.md`.  (Spelling waits for a dictionary, #i29.)
"""

import re
import tomllib
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from layeredtree import books, copies, docs_html, formats, notes
from layeredtree.drawing.diagram_file import DIAGRAMS
from layeredtree.layers import Layer, LayerKind
from layeredtree.overlay.checks import Check, Issue, Report, walk
from layeredtree.page_search import shown_text
from layeredtree.schema import SCHEMA_FILE, contents_of

from . import item_dirs, places
from .gui.assembly_file import ASSEMBLY_FORMAT
from .gui.outline_file import FORMAT as OUTLINE_FORMAT
from .shops import KINDS, SHOP_FILE, ShopError, read

# A reader's problem: `FILE:LINE: message`.
PROBLEM: re.Pattern[str] = re.compile(r"^(.*?):(\d+):\s*(.*)$", re.DOTALL)

# Directories that are not tree nodes, so need no page: extra pages
# (`docs/`) and the tree's hidden `instances/` (#d30a, #e05.1).
NOT_NODES: frozenset[str] = frozenset(["docs", item_dirs.INSTANCES])

# What starts each note's anchor comment (`notes.ANCHOR`): a quick
# test before parsing a page as notes.
NOTE_MARK: str = "<!-- note {"


# Function `own_format()`:
def own_format(relative: PurePosixPath) -> formats.Format:
    """Return the format this program writes for a kind of file:
    outlines and assemblies have their own.

    Arguments:
    * `relative` (`PurePosixPath`): The file.

    Returns:
    * (`formats.Format`): Its current format.
    """
    if relative.name.endswith((item_dirs.OUTLINE, item_dirs.OLD_OUTLINE)):
        return OUTLINE_FORMAT
    if relative.name.endswith(item_dirs.ASSEMBLY):
        return ASSEMBLY_FORMAT
    return formats.CURRENT


# Function `is_shop()`:
def is_shop(layer: Layer) -> bool:
    """Return whether a layer is a shop with its `shop.toml`.

    Arguments:
    * `layer` (`Layer`): The layer.

    Returns:
    * (`bool`): True for a shop (not the Guide, not notes).
    """
    return layer.kind == LayerKind.SHOP and (layer.root / SHOP_FILE).is_file()


# Function `node_of()`:
def node_of(layer: Layer, shown: str) -> PurePosixPath:
    """Return the node a reader's file name is on: relative to the
    layer's root, or the root when it is elsewhere.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `shown` (`str`): The file, as the reader names it.

    Returns:
    * (`PurePosixPath`): The node.
    """
    path: Path = Path(shown)
    if not path.is_absolute():
        path = layer.root / path
    try:
        return PurePosixPath(
            path.resolve().relative_to(layer.root.resolve()).as_posix()
        )
    except ValueError:
        return PurePosixPath(".")


# Function `refused()`:
def refused(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that a shop reads: every problem the shop reader finds,
    and every `.toml` that is not TOML or of a format refused.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    if layer.kind != LayerKind.SHOP:
        return report.issues

    # Each `.toml` on its own: readable, of a format we read.
    relative: PurePosixPath
    for relative in walk(layer):
        if relative.suffix != ".toml":
            continue
        why: str = ""
        try:
            data: dict[str, object] = tomllib.loads(
                (layer.root / relative).read_text(encoding="utf-8")
            )
            why = (
                formats.problem(data, own_format(relative))
                if formats.KEY in data
                else ""
            )
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
            why = str(error)
        if why:
            report.important(
                relative,
                f"Unreadable: {why}",
            )

    # The shop as its reader takes it.
    if is_shop(layer):
        try:
            read(layer.root)
        except ShopError as error:
            problem: str
            for problem in error.problems:
                found: re.Match[str] | None = PROBLEM.match(problem)
                node: PurePosixPath = PurePosixPath(".")
                text: str = problem
                if found is not None:
                    node = node_of(layer, found.group(1))
                    text = f"line {found.group(2)}: {found.group(3)}"
                report.important(
                    node,
                    f"Refused: {text}",
                )
        except (OSError, ValueError) as error:
            report.important(
                PurePosixPath(SHOP_FILE),
                f"Unreadable: {error}",
            )
    return report.issues


# Function `no_template()`:
def no_template(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that every tool or tooling item has its template: its
    kind is built in, or its template directory has its `.kind.toml`.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    if not is_shop(layer):
        return report.issues
    relative: PurePosixPath
    for relative in walk(layer):
        path: Path = layer.root / relative
        if (
            item_dirs.INSTANCES not in relative.parts
            or not item_dirs.is_item_file(path)
        ):
            continue
        kind: str = item_dirs.read_kind(path)
        template: Path = item_dirs.template_of(path)
        declared: Path = template / f"{template.name}{item_dirs.KIND}"
        if kind not in KINDS and not declared.is_file():
            report.important(
                relative,
                f"No template: `{template.name}{item_dirs.KIND}` is missing.",
            )
    return report.issues


# Function `origins_gone()`:
def origins_gone(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that every copy's origin (`_copies.toml`) is still there.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    if not is_shop(layer):
        return report.issues
    origin: copies.Origin
    for origin in copies.origins(layer.root).values():
        there: Path = Path(origin.from_place) / origin.from_path
        if not there.is_file():
            report.important(
                PurePosixPath(origin.path),
                f"Origin gone: `{there.as_posix()}` (from "
                f"{origin.from_shop}) is no longer there.",
            )
    return report.issues


# Function `notes_in_shop()`:
def notes_in_shop(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that no notes file is in a shop: notes are their own
    layer, never copied with a shop (#h33, #h34).

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    if layer.kind != LayerKind.SHOP:
        return report.issues
    relative: PurePosixPath
    for relative in walk(layer):
        if relative.suffix != ".md":
            continue
        try:
            text: str = (layer.root / relative).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue  # Not ours to judge: no notes in it.
        if NOTE_MARK in text and notes.parse_notes(text):
            report.important(
                relative,
                "Notes in a shop: notes belong in a notes tree.",
            )
    return report.issues


# Function `pages_for()`:
def pages_for(key: str, layers: Sequence[Layer]) -> list[Path] | None:
    """Return the pages a note's key may stand for, among the layers
    checked: `guide/...` the Guide's, `LAYER/...` that shop's,
    `shop/...` (older) each shop's.

    Arguments:
    * `key` (`str`): The note's `page`.
    * `layers` (`Sequence[Layer]`): Every layer.

    Returns:
    * (`list[Path] | None`): The candidates (which may not exist);
      `None` when the key names no layer checked.
    """
    parts: tuple[str, ...] = PurePosixPath(key).parts
    if len(parts) < 2:
        return None
    rest: Path = Path(*parts[1:])
    if parts[0] == notes.GUIDE_KEY:
        guide: Path = books.DOCS.resolve()
        return [
            layer.root / rest
            for layer in layers
            if layer.root.resolve() == guide
        ] or None
    if parts[0] == notes.SHOP_KEY:
        return [
            layer.root / rest for layer in layers if is_shop(layer)
        ] or None
    # A shop's own, by its layer's name (`T.d~8` #j52).
    return [
        layer.root / rest
        for layer in layers
        if is_shop(layer) and layer.root.name == parts[0]
    ][:1] or None


# Function `note_pages()`:
def note_pages(layer: Layer, layers: Sequence[Layer]) -> list[Issue]:
    """Check every note's page: gone is an orphaned note (Important);
    there, but without the note's words, a detached one (Other).

    Arguments:
    * `layer` (`Layer`): The layer.
    * `layers` (`Sequence[Layer]`): Every layer.

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    if layer.kind != LayerKind.NOTES:
        return report.issues
    relative: PurePosixPath
    for relative in walk(layer):
        if relative.suffix != ".md":
            continue
        try:
            found: list[notes.Note] = notes.parse_notes(
                (layer.root / relative).read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError) as error:
            report.important(
                relative,
                f"Unreadable: {error}",
            )
            continue
        note: notes.Note
        for note in found:
            candidates: list[Path] | None = pages_for(note.page, layers)
            if candidates is None:
                continue  # Its page is in no layer checked.
            pages: list[Path] = [page for page in candidates if page.is_file()]
            if not pages:
                report.important(
                    relative,
                    f"Orphaned note on “{note.words}”: its page "
                    f"`{note.page}` is gone.",
                )
                continue
            if note.node:
                continue  # On the whole node: never detached.
            if not any(
                notes.find_note(
                    note, shown_text(page.read_text(encoding="utf-8"))
                )
                is not None
                for page in pages
            ):
                report.other(
                    relative,
                    f"Detached note on “{note.words}”: the words are "
                    f"no longer on `{note.page}`.",
                )
    return report.issues


# Function `missing_readme()`:
def missing_readme(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that every node directory has its page, `README.md`
    (#d19, #h88).

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    # One whose `[contents]` nags of it says so itself (`T.d~3` #u97).
    if (
        layer.kind != LayerKind.SHOP
        or contents_of(layer.root).nag_missing_readme
    ):
        return report.issues
    directories: list[PurePosixPath] = [PurePosixPath(".")]
    relative: PurePosixPath
    directories += [
        relative
        for relative in walk(layer)
        if (layer.root / relative).is_dir()
    ]
    for relative in directories:
        # A `docs/` or `_diagrams/` belongs to its node (`T.ge~4` #m60).
        if relative.name in NOT_NODES or any(
            part in ("docs", DIAGRAMS) for part in relative.parts
        ):
            continue
        if not (layer.root / relative / item_dirs.README).is_file():
            # Not a mark of trouble while pages are unwritten (#j51).
            report.internal(
                relative,
                "No page: `README.md` is missing.",
            )
    return report.issues


# Function `reserved_name()`:
def reserved_name(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that a shop's directory has no name the notes' keys keep
    (`notes.reserved_shop_name()`, `T.d~8` #j52): its notes would mix
    with the Guide's.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    why: str = notes.reserved_shop_name(layer.root.name)
    if is_shop(layer) and why:
        report.important(PurePosixPath("."), f"Reserved name: {why}.")
    return report.issues


# The shop directories the shipped schemas describe (`T.g~6` #S2).
SCHEMA_DIRECTORIES: tuple[str, ...] = ("tools", "tooling")


# Function `no_schema()`:
def no_schema(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that a shop's `tools/` and `tooling/` have their
    `SCHEMA.toml` (`T.g~6` #S2): without one, nothing in them has a
    type or attributes, so the views' filters pick none of it (nothing
    is guessed in code, #k62).  The issue offers the shipped one.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    if not is_shop(layer):
        return report.issues
    name: str
    for name in SCHEMA_DIRECTORIES:
        directory: Path = layer.root / name
        if directory.is_dir() and not (directory / SCHEMA_FILE).is_file():
            report.other(
                PurePosixPath(name),
                f"No `{SCHEMA_FILE}`: the views' filters see nothing in "
                f"`{name}/`.  Drag the example shop's `{name}/"
                f"{SCHEMA_FILE}` onto it to copy the shipped one.",
            )
    return report.issues


# Function `stale_html()`:
def stale_html(layer: Layer, _layers: Sequence[Layer]) -> list[Issue]:
    """Check that every generated `.html` (and the package's tables of
    contents) is up to date with its `.md`.

    Arguments:
    * `layer` (`Layer`): The layer.
    * `_layers` (`Sequence[Layer]`): Every layer (unused).

    Returns:
    * (`list[Issue]`): What was found.
    """
    report: Report = Report(layer)
    if layer.kind != LayerKind.SHOP:
        return report.issues
    root: Path = layer.root.resolve()
    generated: docs_html.Generated
    if root in {top.resolve() for top in docs_html.TOPS}:
        generated = docs_html.generate(layer.root)
    elif is_shop(layer):
        generated = docs_html.Generated(docs_html.shop_html(layer.root), ())
    else:
        return report.issues
    path: Path
    for path in docs_html.stale(generated):
        report.other(
            node_of(layer, path.as_posix()),
            "Stale: regenerate with `python3 -m "
            f"{places.PROGRAM_NAME}.docs_html`.",
        )
    return report.issues


# The hooks, in the order they run.
CHECKS: tuple[Check, ...] = (
    reserved_name,
    refused,
    no_template,
    origins_gone,
    notes_in_shop,
    note_pages,
    missing_readme,
    no_schema,
    stale_html,
)
