"""The user's notes on pages (`T.d~8` #S5, #e08, #e24).

The notes are a tree of their own, `~/easycadcam/notes/`, mirroring
the pages (`T.d~8` #h29, #h45, #h69): a page's notes are in the file
at its path, `guide/...` for the Guide's pages and `LAYER/...` for a
shop's, LAYER the shop's directory's name, relative to its root, so
that two shops' notes stay apart (#j52; the older `shop/...`, shared
by every shop, is still read).  Each file is readable by the
user only (mode 600), never uploaded or copied with a shop or page.
Each note is a section: a heading, the words it is on linking its
page by that key (`page_key()`); those words again, with a few
around them, in an HTML comment; then the note itself:

```markdown
## [the words selected](guide/basics.md)

<!-- note {"heading": "Basics", "before": "a few words", "words":
"the words selected", "after": "and a few after"} -->

What I want to remember about them.
```

A note is held to its page by those words, a few around them and
the heading above them, and found again by the glob matcher
(`find_note()`).  One whose words are not found is "detached": it is
shown as such, never dropped (#d96.1).  A page renamed in the GUI has
its notes' paths rewritten (`rename_page()`); one renamed outside is
found again by its notes' words (`refind_moved()`, #e26).  The file
is read again before each write (#e27), so edits made meanwhile in
the user's editor are kept.
"""

import dataclasses
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import assert_never

from . import application, books, identity
from .history import History
from .overlay.checks import Severity
from .overlay.switches import HIDDEN_LAYERS
from .page_search import Glob, shown_text
from .settings import (
    Settings,
    SettingsError,
    read_settings,
    write_settings,
)

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# The notes tree, in the user's `~/easycadcam/` (`T.d~8` #h52).
NOTES_NAME: str = "notes"

# The Guide's half of the notes tree (`T.d~8` #h69); each shop's
# notes are under its layer's name, its directory's (#j52); `shop/`
# is the older key every shop shared, still read; and where the notes
# on pages in none go.
GUIDE_KEY: str = "guide"
SHOP_KEY: str = "shop"

# The names a shop's directory may not have: its notes' key would be
# the Guide's, or the older key every shop shared (`T.d~8` #j52).
RESERVED_SHOP_NAMES: tuple[str, ...] = (GUIDE_KEY, SHOP_KEY)


# Function `reserved_shop_name()`:
def reserved_shop_name(name: str) -> str:
    """Return why a shop's directory may not have a name, "" when it
    may (`T.d~8` #j52).

    Arguments:
    * `name` (`str`): The directory's name.

    Returns:
    * (`str`): Why not, or "".
    """
    if name.strip().casefold() in RESERVED_SHOP_NAMES:
        return (
            f"`{name.strip()}` is kept for the notes' keys (the Guide's, "
            "or the older one every shop shared): choose another name"
        )
    return ""


ELSEWHERE: str = "_elsewhere.md"

# How many words are kept on each side of a note's words.
AROUND: int = 4

# A note's heading, and its anchor's comment.
NOTE_HEADING: re.Pattern[str] = re.compile(r"^## \[(.*)\]\((.*)\)\s*$")
ANCHOR: re.Pattern[str] = re.compile(r"^<!-- note (\{.*\}) -->$", re.DOTALL)

# The file's first lines.
PREAMBLE: str = f"""\
# Notes

<!-- Written by {APP}: each note is a section, headed by a link
to its page.  The comment under the heading holds the words the note
is on; the text after it is yours to change. -->
"""


# The directory of the user's notes file (`use_notes()`); empty with
# none (headless runs, tests without a home).
NOTES_HOME: list[Path] = []

# The GUI's History, where notes' changes go (`use_notes()`, #S8).
NOTES_HISTORY: list[History] = []

# The user's shops, where `shop/...` keys are looked for (`use_notes()`).
NOTES_SHOPS: list[Path] = []

# The notes tree chosen, when it is not the default (`use_tree()`).
NOTES_TREE: list[Path] = []

# The settings file, where the notes tree chosen is kept (#h52).
NOTES_SETTINGS: list[Path] = []


# Function `use_notes()`:
def use_notes(
    home: Path | None,
    history: History | None = None,
    shops: list[Path] | None = None,
    settings: Path | None = None,
) -> None:
    """Keep notes in a home's notes tree, or none, their changes in
    the GUI's History (`T.d~8` #S8).

    Arguments:
    * `home` (`Path | None`): The user's `~/easycadcam`; `None` for
      no notes.
    * `history` (`History | None`): Where notes' changes go, to be
      undone; `None` for none.
    * `shops` (`list[Path] | None`): The user's shops' directories,
      where a `shop/...` note's page is looked for.
    * `settings` (`Path | None`): The settings file, which keeps the
      notes tree chosen at the first note (`T.d~8` #h52).
    """
    NOTES_HOME.clear()
    NOTES_HISTORY.clear()
    NOTES_SHOPS.clear()
    NOTES_TREE.clear()
    NOTES_SETTINGS.clear()
    HIDDEN_LAYERS.clear()
    if settings is not None:
        NOTES_SETTINGS.append(settings)

        # The notes tree chosen at the first note, if any (#h52), and
        # the followed layers turned off (#h36a).
        try:
            kept: Settings = read_settings(settings)
        except SettingsError:
            use_tree(None)
        else:
            use_tree(kept.notes)
            HIDDEN_LAYERS.update(kept.hidden_layers)
    if home is not None:
        NOTES_HOME.append(home)
    if history is not None:
        NOTES_HISTORY.append(history)
    NOTES_SHOPS.extend(shops or [])


# Class `Note`:
@dataclass(frozen=True, slots=True)
class Note:
    """One note, and what holds it to its page.

    Attributes:
    * `page` (`str`):
      The page, relative to the notes file's directory (or
      absolute, outside it), with `/`.
    * `heading` (`str`):
      The heading above the words, as shown ("" for none).
    * `before` (`str`):
      A few words before them, as shown.
    * `words` (`str`):
      The words selected, as shown.
    * `after` (`str`):
      A few words after them, as shown.
    * `text` (`str`):
      The note itself (Markdown).
    * `node` (`bool`):
      True for a note on the whole node, on no words (`T.d~8` #i18):
      shown at the page's top, never detached.

    Constructor:
    * `Note(page, heading, before, words, after, text, node)`
    """

    # Constructor arguments:
    page: str = field(init=True)
    heading: str = field(init=True)
    before: str = field(init=True)
    words: str = field(init=True)
    after: str = field(init=True)
    text: str = field(init=True)
    node: bool = field(init=True, default=False)


# The "Internal" notes layer (`T.d~8` #i19, #i26): Claude's findings
# and other notes made for the user, on whole nodes, in
# `~/easycadcam/internal/`; shown after one's own, before those
# followed.
INTERNAL_NAME: str = "Internal"
INTERNAL_DIRECTORY: str = "internal"


# Function `internal_tree()`:
def internal_tree(home: Path) -> Path:
    """Return the "Internal" notes layer's tree.

    Arguments:
    * `home` (`Path`): The user's `~/easycadcam`.

    Returns:
    * (`Path`): `~/easycadcam/internal/`.
    """
    return home / INTERNAL_DIRECTORY


# The issues layers (`T.d~8` #i07, #i13, `issues.py`): the
# checker's findings as notes on whole nodes, in
# `~/easycadcam/issues/important/` and `.../other/`, read before
# "Internal".
ISSUES_DIRECTORY: str = "issues"


# Function `severity_tree()`:
def severity_tree(home: Path, severity: Severity) -> Path:
    """Return the tree a severity's issues are written to: Important's
    and Other's under `issues/`, Internal's the "Internal" layer's
    (`T.d~8` #j51).

    Arguments:
    * `home` (`Path`): The user's `~/easycadcam`.
    * `severity` (`Severity`): The severity.

    Returns:
    * (`Path`): The tree.
    """
    match severity:
        case Severity.IMPORTANT:
            return home / ISSUES_DIRECTORY / "important"
        case Severity.OTHER:
            return home / ISSUES_DIRECTORY / "other"
        case Severity.INTERNAL:
            return internal_tree(home)
        case _:
            assert_never(severity)


# Function `issues_trees()`:
def issues_trees(home: Path) -> list[tuple[str, Path]]:
    """Return the issues layers, as followed notes layers are: each
    one's name and tree, Important first.

    Arguments:
    * `home` (`Path`): The user's `~/easycadcam`.

    Returns:
    * (`list[tuple[str, Path]]`): `("Important", .../important)`,
      `("Other", .../other)`.
    """
    return [
        (str(severity), severity_tree(home, severity))
        for severity in (Severity.IMPORTANT, Severity.OTHER)
    ]


# Function `home_layers()`:
def home_layers(home: Path) -> list[tuple[str, Path]]:
    """Return the notes layers the program keeps in the user's home,
    read before those followed: the issues, then "Internal".

    Arguments:
    * `home` (`Path`): The user's `~/easycadcam`.

    Returns:
    * (`list[tuple[str, Path]]`): Each one's name and tree.
    """
    return [*issues_trees(home), (INTERNAL_NAME, internal_tree(home))]


# The notes layers followed (`T.d~8` #h33c): each one's name, as its
# notes show it (#h75), and its tree; the application's own first
# (none for one that ships none, `T.g~6` #S7), then those added ([Add
# Source], #h79, `use_followed()`).
PACKAGE_NOTES: tuple[tuple[str, Path], ...] = tuple(
    (identity.current().name, tree) for tree in application.shipped_notes()
)
FOLLOWED: list[tuple[str, Path]] = [*PACKAGE_NOTES]

# The list of notes layers followed, at the notes tree's root (#h80).
FOLLOWED_NOTES: str = "_followed_notes.toml"


# Function `use_followed()`:
def use_followed(layers: list[tuple[str, Path]]) -> None:
    """Follow the package's notes and these, in order (#h79).

    Arguments:
    * `layers` (`list[tuple[str, Path]]`): Each fetched notes layer's
      name and tree.
    """
    FOLLOWED[:] = [*PACKAGE_NOTES, *layers]


# Function `shown_followed()`:
def shown_followed(page: Path) -> list[tuple[str, Note]]:
    """Return the notes of the followed layers turned on, on a page,
    when notes are kept (`use_notes()`).

    Arguments:
    * `page` (`Path`): The page.

    Returns:
    * (`list[tuple[str, Note]]`): Each layer's name and note.
    """
    if not NOTES_HOME:
        return []
    return [
        (name, note)
        for name, note in followed_notes(page, NOTES_HOME[0])
        if name not in HIDDEN_LAYERS
    ]


# Function `show_layer()`:
def show_layer(name: str, shown: bool) -> None:
    """Switch a layer on or off, kept in the settings (`T.d~8` #h36a,
    #i16): a notes layer's notes shown or not (one's own too, as
    `switches.MINE`).

    Arguments:
    * `name` (`str`): The layer's name.
    * `shown` (`bool`): True to show its notes.

    Raises:
    * `OSError`: If the settings can not be written.
    """
    if shown:
        HIDDEN_LAYERS.discard(name)
    else:
        HIDDEN_LAYERS.add(name)
    if not NOTES_SETTINGS:
        return
    try:
        kept: Settings = read_settings(NOTES_SETTINGS[0])
    except SettingsError:
        return
    write_settings(
        dataclasses.replace(kept, hidden_layers=tuple(sorted(HIDDEN_LAYERS))),
        NOTES_SETTINGS[0],
    )


# Function `followed_notes()`:
def followed_notes(page: Path, home: Path) -> list[tuple[str, Note]]:
    """Return the notes of the layers followed on a page, read only,
    each with its layer's name, in the layers' order (#h37, #h44).

    Arguments:
    * `page` (`Path`): The page.
    * `home` (`Path`): The user's `~/easycadcam`.

    Returns:
    * (`list[tuple[str, Note]]`): Each layer's name and note; none
      for a page outside the Guide and the shops.
    """
    key: str = page_key(page, home)
    if Path(key).is_absolute():
        return []
    found: list[tuple[str, Note]] = []
    name: str
    tree: Path
    for name, tree in [*home_layers(home), *FOLLOWED]:
        try:
            kept: list[Note] = read_notes(tree / key)
        except (OSError, UnicodeDecodeError):
            continue
        found.extend((name, note) for note in kept if note.page == key)
    return found


# Function `notes_file()`:
def notes_file(home: Path) -> Path:
    """Return where the notes are: the notes tree.

    Arguments:
    * `home` (`Path`): The user's `~/easycadcam`.

    Returns:
    * (`Path`): The tree chosen (`use_tree()`), else
      `~/easycadcam/notes/`.
    """
    return NOTES_TREE[0] if NOTES_TREE else home / NOTES_NAME


# Function `use_tree()`:
def use_tree(tree: Path | None) -> None:
    """Keep notes in a chosen tree, or the default (`T.d~8` #h52).

    Arguments:
    * `tree` (`Path | None`): The tree; `None` for the default.
    """
    NOTES_TREE.clear()
    if tree is not None:
        NOTES_TREE.append(tree)


# Function `shop_of()`:
def shop_of(page: Path) -> Path | None:
    """Return the shop a page is in: the nearest directory above it
    holding a `shop.toml`.

    Arguments:
    * `page` (`Path`): The page (resolved).

    Returns:
    * (`Path | None`): The shop's directory, if it is in one.
    """
    return application.root_above(page)


# Function `page_key()`:
def page_key(page: Path, home: Path, package: Path = books.DOCS) -> str:
    """Return how a note names its page: its path in the notes tree,
    `guide/...` for the Guide's pages, `LAYER/...` for a shop's, LAYER
    the shop's directory's name, relative to the shop's root (`T.d~8`
    #h45, #h69, #j52): a note is on one layer's page, not every
    shop's at that path.

    Arguments:
    * `page` (`Path`): The page.
    * `home` (`Path`): The user's `~/easycadcam` (pages under it, not
      in a shop, are named relative to it).
    * `package` (`Path`): The Guide's directory.

    Returns:
    * (`str`): `guide/basics.md`, `garage/tools/drill/README.md`;
      else relative to `home`, or absolute outside it.
    """
    resolved: Path = page.resolve()
    guide: Path = package.resolve()
    if resolved.is_relative_to(guide):
        return f"{GUIDE_KEY}/{resolved.relative_to(guide).as_posix()}"
    shop: Path | None = shop_of(resolved)
    if shop is not None:
        return f"{shop.name}/{resolved.relative_to(shop).as_posix()}"
    base: Path = home.resolve()
    if resolved.is_relative_to(base):
        return resolved.relative_to(base).as_posix()
    return resolved.as_posix()


# Function `page_paths()`:
def page_paths(key: str, home: Path, package: Path = books.DOCS) -> list[Path]:
    """Return the pages a note's key may stand for: the Guide's, the
    page in the shop its layer names (#j52), or, for an older
    `shop/...` key, the page in each of the user's shops, then the
    example shop's.

    Arguments:
    * `key` (`str`): The note's `page`.
    * `home` (`Path`): The user's `~/easycadcam`.
    * `package` (`Path`): The Guide's directory.

    Returns:
    * (`list[Path]`): The candidates (which may not exist).
    """
    path: Path = Path(key)
    if path.is_absolute():
        return [path]
    parts: tuple[str, ...] = path.parts
    if parts and parts[0] == GUIDE_KEY:
        return [package / Path(*parts[1:])]
    shops: list[Path] = [*NOTES_SHOPS, *application.shipped_roots()]
    rest: Path = Path(*parts[1:])
    if parts and parts[0] == SHOP_KEY:
        unique: dict[Path, Path] = {
            shop.resolve(): shop / rest for shop in shops
        }
        return list(unique.values())
    named: list[Path] = [
        shop / rest for shop in shops if parts and shop.name == parts[0]
    ]
    return named[:1] or [home / path]


# Function `page_of()`:
def page_of(note: Note, home: Path, package: Path = books.DOCS) -> Path:
    """Return a note's page: the first of its candidates that is
    there (`page_paths()`).

    Arguments:
    * `note` (`Note`): The note.
    * `home` (`Path`): The user's copies' directory.
    * `package` (`Path`): The package's directory.

    Returns:
    * (`Path`): Its page (the first candidate when none is there).
    """
    found: list[Path] = page_paths(note.page, home, package)
    return next((path for path in found if path.is_file()), found[0])


# Function `parse_notes()`:
def parse_notes(text: str) -> list[Note]:
    """Return the notes in a notes file's text; a section without a
    readable anchor is kept, its words empty (it is then detached).

    Arguments:
    * `text` (`str`): The file's text.

    Returns:
    * (`list[Note]`): The notes, in order.
    """
    notes: list[Note] = []
    sections: list[tuple[str, list[str]]] = []
    line: str
    for line in text.splitlines():
        heading: re.Match[str] | None = NOTE_HEADING.match(line)
        if heading is not None:
            sections.append((heading.group(2), []))
        elif sections:
            sections[-1][1].append(line)
    page: str
    body: list[str]
    for page, body in sections:
        rest: str = "\n".join(body).strip()
        anchor: dict[str, str] = {}
        node: bool = False
        if rest.startswith("<!-- note "):
            end: int = rest.find("-->")
            found: re.Match[str] | None = ANCHOR.match(rest[: end + 3])
            if found is not None:
                try:
                    loaded: object = json.loads(found.group(1))
                except json.JSONDecodeError:
                    loaded = {}
                if isinstance(loaded, dict):
                    node = loaded.get("node") is True
                    anchor = {
                        str(key): str(value) for key, value in loaded.items()
                    }
                rest = rest[end + 3 :].strip()
        notes.append(
            Note(
                page,
                anchor.get("heading", ""),
                anchor.get("before", ""),
                anchor.get("words", ""),
                anchor.get("after", ""),
                rest,
                node,
            )
        )
    return notes


# Function `notes_text()`:
def notes_text(notes: list[Note]) -> str:
    """Return a notes file's text.

    Arguments:
    * `notes` (`list[Note]`): The notes, in order.

    Returns:
    * (`str`): The Markdown.
    """
    parts: list[str] = [PREAMBLE]
    note: Note
    for note in notes:
        kept: dict[str, str | bool] = {
            "heading": note.heading,
            "before": note.before,
            "words": note.words,
            "after": note.after,
        }
        if note.node:
            kept["node"] = True
        anchor: str = json.dumps(kept, ensure_ascii=False)
        # The noted words, linking to the page (#e52).
        shown: str = " ".join(note.words.split()) or note.page
        shown = shown.replace("\\", "\\\\").replace("]", "\\]")
        parts.append(
            f"## [{shown}]({note.page})\n\n<!-- note {anchor} -->\n\n"
            + (f"{note.text.strip()}\n" if note.text.strip() else "")
        )
    return "\n".join(parts)


# Function `read_notes()`:
def read_notes(path: Path) -> list[Note]:
    """Read the notes tree (or one notes file); a missing one holds no
    notes.

    Arguments:
    * `path` (`Path`): The notes tree, or a file.

    Returns:
    * (`list[Note]`): Its notes, file by file in path order.

    Raises:
    * `OSError`: If it is there but can not be read.
    """
    if path.is_dir():
        return [
            note
            for file in sorted(path.rglob("*.md"), key=Path.as_posix)
            for note in parse_notes(file.read_text(encoding="utf-8"))
        ]
    if not path.exists():
        return []
    return parse_notes(path.read_text(encoding="utf-8"))


# Function `write_notes()`:
def write_notes(path: Path, notes: list[Note]) -> None:
    """Write the notes tree: each page's notes in the file at its key
    (`ELSEWHERE` for an absolute one), readable by the user only
    (mode 600); files left with no notes go.

    Arguments:
    * `path` (`Path`): The notes tree.
    * `notes` (`list[Note]`): Every note.

    Raises:
    * `OSError`: If it can not be written.
    """
    # The notes of each file, in their order.
    by_file: dict[Path, list[Note]] = {}
    note: Note
    for note in notes:
        relative: str = (
            ELSEWHERE if Path(note.page).is_absolute() else (note.page)
        )
        by_file.setdefault(path / relative, []).append(note)

    # Each written, only by the user; the rest removed.  The tree's
    # directory is the user's alone (700), so a file put back by
    # [Undo] or [Redo] is private too.
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.chmod(0o700)
    file: Path
    kept: list[Note]
    for file, kept in by_file.items():
        file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor: int = os.open(
            file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as opened:
            opened.write(notes_text(kept))
        file.chmod(0o600)
    for file in sorted(path.rglob("*.md"), reverse=True):
        if file not in by_file:
            file.unlink()
    directory: Path
    for directory in sorted(path.rglob("*"), reverse=True):
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()


# Function `add_note()`:
def add_note(path: Path, note: Note) -> list[Note]:
    """Add a note, the file read again first (#e27).

    Arguments:
    * `path` (`Path`): The notes file.
    * `note` (`Note`): The new note.

    Returns:
    * (`list[Note]`): Every note, the new one last.

    Raises:
    * `OSError`: If the file can not be read or written.
    """
    notes: list[Note] = [*read_notes(path), note]
    write_notes(path, notes)
    return notes


# Function `headings_shown()`:
def headings_shown(markdown: str) -> list[str]:
    """Return a page's headings, as shown, in order.

    Arguments:
    * `markdown` (`str`): The page.

    Returns:
    * (`list[str]`): Each ATX heading's shown text.
    """
    found: list[str] = []
    in_code: bool = False
    line: str
    for line in markdown.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
        elif not in_code and re.match(r"^ {0,3}#{1,6}\s", line):
            text: str = shown_text(line).strip()
            if text:
                found.append(text)
    return found


# Function `heading_before()`:
def heading_before(markdown: str, shown: str, start: int) -> str:
    """Return the heading above a place in a page's shown text.

    Arguments:
    * `markdown` (`str`): The page.
    * `shown` (`str`): Its shown text (`shown_text()`).
    * `start` (`int`): The place.

    Returns:
    * (`str`): The last heading shown before it ("" for none).
    """
    last: str = ""
    at: int = 0
    heading: str
    for heading in headings_shown(markdown):
        where: int = shown.find(heading, at)
        if where < 0 or where > start:
            break
        last = heading
        at = where + len(heading)
    return last


# Function `make_note()`:
def make_note(
    page: str, markdown: str, span: tuple[int, int], text: str
) -> Note:
    """Make a note on words selected in a page.

    Arguments:
    * `page` (`str`): The page, as a note names it (`page_key()`).
    * `markdown` (`str`): The page's Markdown.
    * `span` (`tuple[int, int]`): The words' start and end in its
      shown text (`shown_text()`).
    * `text` (`str`): The note.

    Returns:
    * (`Note`): The note, with the words, `AROUND` words on each
      side (within their lines) and the heading above.
    """
    shown: str = shown_text(markdown)
    start: int
    end: int
    start, end = span
    before_line: str = shown[:start].rsplit("\n", 1)[-1]
    after_line: str = shown[end:].split("\n", 1)[0]
    return Note(
        page,
        heading_before(markdown, shown, start),
        " ".join(before_line.split()[-AROUND:]),
        shown[start:end],
        " ".join(after_line.split()[:AROUND]),
        text,
    )


# Function `literal_glob()`:
def literal_glob(text: str) -> str:
    """Return a glob that matches a text exactly (case aside).

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`str`): It, with `*`, `?` and `[` each in a class of its own.
    """
    return "".join(f"[{char}]" if char in "*?[" else char for char in text)


# Function `find_note()`:
def find_note(note: Note, shown: str) -> tuple[int, int] | None:
    """Find a note's words in a page's shown text, the place whose
    surrounding words and heading agree best.

    Arguments:
    * `note` (`Note`): The note.
    * `shown` (`str`): The page's shown text.

    Returns:
    * (`tuple[int, int] | None`): Where its words are; `None` when
      they are not there (the note is detached).
    """
    if not note.words.strip():
        return None
    spans: list[tuple[int, int]] = Glob(literal_glob(note.words)).spans(shown)
    if not spans:
        return None

    # Each place scored by the words around it and the heading.
    def score(span: tuple[int, int]) -> int:
        """Return how well a place agrees with the note.

        Arguments:
        * `span` (`tuple[int, int]`): The place.

        Returns:
        * (`int`): Higher for better.
        """
        before: str = " ".join(shown[: span[0]].split()[-AROUND:])
        after: str = " ".join(shown[span[1] :].split()[:AROUND])
        heading: int = shown.rfind(note.heading, 0, span[0])
        return (
            2 * (bool(note.before) and before.endswith(note.before))
            + 2 * (bool(note.after) and after.startswith(note.after))
            + (bool(note.heading) and heading >= 0)
        )

    return max(spans, key=score)


# Function `is_detached()`:
def is_detached(note: Note, home: Path) -> bool:
    """Return whether a note's words are no longer on its page.

    Arguments:
    * `note` (`Note`): The note.
    * `home` (`Path`): The notes file's directory.

    Returns:
    * (`bool`): True when its page is gone or does not hold them.
    """
    try:
        markdown: str = page_of(note, home).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return True
    if note.node:
        return False  # On the whole node: there while its page is.
    return find_note(note, shown_text(markdown)) is None


# Function `rename_page()`:
def rename_page(path: Path, old: Path, new: Path) -> int:
    """Rewrite the notes of a page or directory renamed in the GUI
    (#e26), the file read again first (#e27).

    Arguments:
    * `path` (`Path`): The notes file.
    * `old` (`Path`): The page or directory, before.
    * `new` (`Path`): After.

    Returns:
    * (`int`): How many notes were rewritten.

    Raises:
    * `OSError`: If the file can not be read or written.
    """
    home: Path = path.parent
    before: str = page_key(old, home)
    after: str = page_key(new, home)
    notes: list[Note] = read_notes(path)
    changed: int = 0
    index: int
    note: Note
    for index, note in enumerate(notes):
        moved: str = ""
        if note.page == before:
            moved = after
        elif note.page.startswith(before + "/"):
            moved = after + note.page[len(before) :]
        if moved:
            notes[index] = Note(
                moved,
                note.heading,
                note.before,
                note.words,
                note.after,
                note.text,
            )
            changed += 1
    if changed:
        write_notes(path, notes)
    return changed


# Function `refind_moved()`:
def refind_moved(path: Path, pages: list[Path]) -> int:
    """Find again the notes whose pages are gone (renamed outside the
    GUI, #e26): each moves to the one page holding its words, with
    the words around them; a note found nowhere, or in several pages
    alike, stays where it was, detached.

    Arguments:
    * `path` (`Path`): The notes file.
    * `pages` (`list[Path]`): The pages to look in.

    Returns:
    * (`int`): How many notes moved.

    Raises:
    * `OSError`: If the file can not be read or written.
    """
    home: Path = path.parent
    notes: list[Note] = read_notes(path)
    lost: list[int] = [
        index
        for index, note in enumerate(notes)
        if note.words and not page_of(note, home).is_file()
    ]
    if not lost:
        return 0

    # The pages' shown text, read once.
    texts: dict[Path, str] = {}
    page: Path
    for page in pages:
        try:
            texts[page] = shown_text(page.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
    moved: int = 0
    index: int
    for index in lost:
        note: Note = notes[index]
        found: list[Path] = [
            each
            for each, shown in texts.items()
            if find_note(note, shown) is not None
        ]
        if len(found) > 1:  # Several: those with the words around too.
            found = [
                each
                for each in found
                if note.before in texts[each] and note.after in texts[each]
            ]
        if len(found) == 1:
            notes[index] = Note(
                page_key(found[0], home),
                note.heading,
                note.before,
                note.words,
                note.after,
                note.text,
            )
            moved += 1
    if moved:
        write_notes(path, notes)
    return moved


# Function `note_hits()`:
def note_hits(glob: Glob, notes: list[Note]) -> dict[str, int]:
    """Return how many times a search is found in the notes' text, by
    page (#e14.1); their words are the page's, counted there.

    Arguments:
    * `glob` (`Glob`): The search.
    * `notes` (`list[Note]`): The notes.

    Returns:
    * (`dict[str, int]`): The hits, by each note's `page`.
    """
    hits: dict[str, int] = {}
    note: Note
    for note in notes:
        count: int = len(glob.spans(note.text))
        if count:
            hits[note.page] = hits.get(note.page, 0) + count
    return hits


# Function `refind_notes()`:
def refind_notes(home: Path) -> int:
    """Find again, at start, the notes whose pages were renamed
    outside the GUI (#e26), among every page under the home.

    Arguments:
    * `home` (`Path`): The user's copies' directory, `~/easycadcam`.

    Returns:
    * (`int`): How many notes moved (0 with no notes file).

    Raises:
    * `OSError`: If the notes can not be read or written.
    """
    path: Path = notes_file(home)
    if not path.exists():
        return 0

    # Older notes: pages named by the tree's root, headings by their
    # words (#e52, #e53).
    kept: list[Note] = read_notes(path)
    named: list[Note] = [
        dataclasses.replace(note, page=page_key(Path(note.page), home))
        if Path(note.page).is_absolute()
        else note
        for note in kept
    ]
    if named != kept:
        write_notes(path, named)
    pages: list[Path] = [
        page
        for page in sorted(home.rglob("*.md"), key=Path.as_posix)
        if not page.is_relative_to(path)
    ]
    return refind_moved(path, pages)


# A list item's start: its indent and marker (`- `, `* `, `1. `).
ITEM_START: re.Pattern[str] = re.compile(r"^(\s*)([-*+]|\d+[.)])(\s+)")

# The heading of the notes whose words are gone from their page.
DETACHED: str = "Detached notes"

# What an empty note shows, until its text is typed.
EMPTY_NOTE: str = "(no text yet)"


# Function `placeholder()`:
def placeholder(words: str) -> str:
    """Return what an empty note shows until it is typed (`T.d~8`
    #f31).

    Arguments:
    * `words` (`str`): The note's words.

    Returns:
    * (`str`): The text.
    """
    return f'Replace this text with your note on "{words}".'


# Function `note_item()`:
def note_item(text: str, indent: int, bullet: str = "-") -> str:
    """Return a note as a one-item list at an indent: the bullet
    before its first line, the rest under it.

    Arguments:
    * `text` (`str`): The note's text.
    * `indent` (`int`): The list's indent, in spaces.
    * `bullet` (`str`): The bullet: the page's own when the note
      sits before a list of its, so that it is one list (#e85).

    Returns:
    * (`str`): The item's lines, without a final newline.
    """
    lines: list[str] = text.strip().splitlines() or [EMPTY_NOTE]
    pad: str = " " * indent
    return "\n".join(
        f"{pad}{bullet} {line}" if index == 0 else f"{pad}  {line}"
        for index, line in enumerate(lines)
    )


# Function `inside_fence()`:
def inside_fence(markdown: str, at: int) -> bool:
    """Return whether a place in a page is inside a fenced code block.

    Arguments:
    * `markdown` (`str`): The page.
    * `at` (`int`): The place.

    Returns:
    * (`bool`): True inside a fence.
    """
    fences: int = sum(
        1
        for line in markdown[:at].splitlines()
        if line.lstrip().startswith(("```", "~~~"))
    )
    return fences % 2 == 1


# Function `source_match()`:
def source_match(note: Note, markdown: str) -> re.Match[str] | None:
    """Find a note's words in a page's Markdown, the place whose words
    around agree best; spacing and line breaks between words do not
    count.

    Arguments:
    * `note` (`Note`): The note.
    * `markdown` (`str`): The page.

    Returns:
    * (`re.Match[str] | None`): The words; `None` when not there.
    """
    words: list[str] = note.words.split()
    if not words:
        return None
    pattern: re.Pattern[str] = re.compile(
        r"\s+".join(re.escape(word) for word in words)
    )
    found: list[re.Match[str]] = [
        match
        for match in pattern.finditer(markdown)
        if not inside_fence(markdown, match.start())
    ]
    if not found:
        return None

    # The best: the words before and after agree.
    def score(match: re.Match[str]) -> int:
        """Return how well a place agrees with the note.

        Arguments:
        * `match` (`re.Match[str]`): The place.

        Returns:
        * (`int`): Higher for better.
        """
        before: str = " ".join(markdown[: match.start()].split()[-12:])
        after: str = " ".join(markdown[match.end() :].split()[:12])
        return sum(word in before for word in note.before.split()) + sum(
            word in after for word in note.after.split()
        )

    return max(found, key=score)


# A note placed in a page: its words, the note, its label, its rank
# (0 one's own, then each followed layer's) and whether its words are
# marked (not when another note holds them, #h43).
Placed = tuple[re.Match[str], Note, str, int, bool]


# Function `placed_notes()`:
def placed_notes(
    markdown: str, notes: list[Note], followed: list[tuple[str, Note]]
) -> tuple[list[Placed], list[Note]]:
    """Return where each note goes in a page, one's own first, and
    one's own whose words are gone (`T.d~8` #h43, #h44).

    Arguments:
    * `markdown` (`str`): The page.
    * `notes` (`list[Note]`): One's own notes.
    * `followed` (`list[tuple[str, Note]]`): The followed layers'
      notes, each with its layer's name.

    Returns:
    * (`tuple[list[Placed], list[Note]]`): The notes placed, and one's
      own detached; a followed note whose words are gone is dropped.
    """
    placed: list[Placed] = []
    gone: list[Note] = []
    layers: list[str] = []
    name: str
    for name, _ in followed:
        if name not in layers:
            layers.append(name)
    labelled: list[tuple[str, int, Note]] = [
        ("", 0, note) for note in notes
    ] + [
        (f"Note ({name}):", 1 + layers.index(name), note)
        for name, note in followed
    ]
    label: str
    rank: int
    note: Note
    for label, rank, note in labelled:
        match: re.Match[str] | None = source_match(note, markdown)
        taken: bool = match is not None and any(
            match.start() < other.end() and other.start() < match.end()
            for other, _, _, _, bold in placed
            if bold
        )
        if match is None or (taken and not label):
            if not label:
                gone.append(note)
        else:
            placed.append((match, note, label, rank, not taken))
    return placed, gone


# Function `stacked()`:
def stacked(blocks: list[tuple[int, int, str, int]]) -> str:
    """Return the notes after one paragraph, in their order, one
    horizontal line between each two (#e87a, #h44).

    Arguments:
    * `blocks` (`list[tuple[int, int, str, int]]`): Each note's rank,
      words' start, block (`note_block()`) and indent.

    Returns:
    * (`str`): The blocks joined.
    """
    ordered: list[tuple[int, int, str, int]] = sorted(blocks)
    joined: str = ""
    index: int
    entry: tuple[int, int, str, int]
    for index, entry in enumerate(ordered):
        tail: str = f"{' ' * entry[3]}***\n\n"
        piece: str = entry[2] if index == 0 else entry[2].lstrip("\n")
        joined += piece[: -len(tail)] if index < len(ordered) - 1 else piece
    return joined


# Function `gathered()`:
def gathered(
    markdown: str, placed: list[Placed]
) -> tuple[dict[int, list[tuple[int, int, str, int]]], list[tuple[int, int]]]:
    """Return the notes to put after each paragraph, and the words to
    mark (`put_in()`).

    Arguments:
    * `markdown` (`str`): The page.
    * `placed` (`list[Placed]`): The notes placed.

    Returns:
    * (`tuple[dict[int, list[tuple[int, int, str, int]]],
      list[tuple[int, int]]]`): By paragraph end, each note's rank,
      words' start, block and indent; and the spans to mark.
    """
    blocks: dict[int, list[tuple[int, int, str, int]]] = {}
    bolds: list[tuple[int, int]] = []
    match: re.Match[str]
    note: Note
    label: str
    rank: int
    bold: bool
    for match, note, label, rank, bold in placed:
        end, indent = note_place(markdown, match)
        text: str = note.text or placeholder(note.words)
        blocks.setdefault(end, []).append(
            (rank, match.start(), note_block(text, indent, label), indent)
        )
        if bold:
            bolds.append((match.start(), match.end()))
    return blocks, bolds


# Function `put_in()`:
def put_in(markdown: str, placed: list[Placed]) -> str:
    """Return a page with notes put in: words marked in bold italics,
    the notes after their paragraph (`note_place()`).

    Arguments:
    * `markdown` (`str`): The page.
    * `placed` (`list[Placed]`): The notes placed (`placed_notes()`).

    Returns:
    * (`str`): The page with them.
    """
    blocks: dict[int, list[tuple[int, int, str, int]]]
    bolds: list[tuple[int, int]]
    blocks, bolds = gathered(markdown, placed)

    # From the back, so earlier places hold: at one place the notes
    # before the words' marks.
    events: list[tuple[int, int, int]] = [(end, 1, 0) for end in blocks] + [
        (first, 0, last) for first, last in bolds
    ]
    shown: str = markdown
    place: int
    kind: int
    last: int
    for place, kind, last in sorted(events, reverse=True):
        if kind == 0:
            shown = shown[:place] + f"***{shown[place:last]}***" + shown[last:]
        else:
            shown = (
                shown[:place]
                + stacked(blocks[place])
                + shown[place:].lstrip("\n")
            )
    return shown


# Function `with_notes()`:
def with_notes(
    markdown: str,
    notes: list[Note],
    followed: list[tuple[str, Note]] | None = None,
) -> str:
    """Return a page as shown with its notes, never written back
    (`T.d~8` #e55): each note's words in bold italics, the note
    after their paragraph, heading or table, between horizontal
    lines (#e86, #e87a; `note_place()`):

    ```markdown
    Mary had a ***little lamb*** whose fleece was white as snow.

    ***

    Note: Lambs are cute!

    ***
    ```

    Notes whose words are gone are listed at the end, under
    "Detached notes", never dropped.

    Arguments:
    * `markdown` (`str`): The page.
    * `notes` (`list[Note]`): Its notes.
    * `followed` (`list[tuple[str, Note]] | None`): The followed
      layers' notes, each with its layer's name, labelled "Note
      (NAME):" (#h37); words another note holds already are left to
      it (#h43), and a followed note whose words are gone is not
      shown.

    Returns:
    * (`str`): The Markdown to show.
    """
    # Notes on the whole node at the top (#i22); the rest placed.
    placed: list[Placed]
    gone: list[Note]
    placed, gone = placed_notes(
        markdown,
        [note for note in notes if not note.node],
        [(name, note) for name, note in followed or [] if not note.node],
    )
    shown: str = under_title(
        put_in(markdown, placed), node_notes_text(notes, followed or [])
    )

    # The notes whose words are gone.
    if gone:
        shown = (
            shown.rstrip("\n")
            + f"\n\n## {DETACHED}\n\n"
            + "\n".join(
                note_item(f"***{note.words or note.page}***: {note.text}", 0)
                for note in gone
            )
        )
    return shown.rstrip("\n") + "\n"


# Function `under_title()`:
def under_title(markdown: str, top: str) -> str:
    """Return a page with something put at its top: after its title
    when it starts with one (`# Title`), else first.

    Arguments:
    * `markdown` (`str`): The page.
    * `top` (`str`): What to put there ("" for nothing).

    Returns:
    * (`str`): The page.
    """
    if not top:
        return markdown
    stripped: str = markdown.lstrip("\n")
    if stripped.startswith("# "):
        title: str
        rest: str
        title, _, rest = stripped.partition("\n")
        return f"{title}\n\n{top}{rest.lstrip(chr(10))}"
    return top + markdown


# Function `node_notes()`:
def node_notes(
    notes: list[Note], followed: list[tuple[str, Note]]
) -> list[tuple[str, Note]]:
    """Return the notes on a whole node, listed by layer (one's own
    first, then the others in their order), then alphabetically
    (`T.d~8` #i22).

    Arguments:
    * `notes` (`list[Note]`): One's own notes on the page.
    * `followed` (`list[tuple[str, Note]]`): The other layers' notes,
      each with its layer's name, in the layers' order.

    Returns:
    * (`list[tuple[str, Note]]`): Each node note with its layer's
      name ("" for one's own), in the order they are numbered.
    """
    layers: list[str] = [""]
    name: str
    for name, _ in followed:
        if name not in layers:
            layers.append(name)
    found: list[tuple[str, Note]] = [
        ("", note) for note in notes if note.node
    ] + [(name, note) for name, note in followed if note.node]

    def order(item: tuple[str, Note]) -> tuple[int, str, str]:
        """Return a node note's place: its layer, then its text."""
        return (
            layers.index(item[0]),
            item[1].text.strip().casefold(),
            item[1].text,
        )

    return sorted(found, key=order)


# Function `node_notes_text()`:
def node_notes_text(
    notes: list[Note], followed: list[tuple[str, Note]]
) -> str:
    """Return the notes on a whole node as shown at the page's top: a
    numbered list between horizontal lines, each "Note:" or "Note
    (NAME):" (`T.d~8` #i22); "" when there are none.

    Arguments:
    * `notes` (`list[Note]`): One's own notes on the page.
    * `followed` (`list[tuple[str, Note]]`): The other layers' notes,
      each with its layer's name.

    Returns:
    * (`str`): The Markdown, ending in a blank line.
    """
    listed: list[tuple[str, Note]] = node_notes(notes, followed)
    if not listed:
        return ""
    items: list[str] = []
    number: int
    name: str
    note: Note
    for number, (name, note) in enumerate(listed, start=1):
        label: str = f"Note ({name}):" if name else NOTE_LABEL
        lines: list[str] = sealed(note.text).strip().splitlines() or [
            EMPTY_NOTE
        ]
        head: str = f"{number}. "
        pad: str = " " * len(head)
        items.append(
            f"{head}{label} {lines[0].strip()}"
            + "".join(
                f"\n{pad}{line}" if line.strip() else "\n"
                for line in lines[1:]
            )
        )
    return "***\n\n" + "\n".join(items) + "\n\n***\n\n"


# The marks around each note's text in `editor_text()`: characters
# of Unicode's private use area, never in a page.
OPEN_MARK: str = "\ue000"
CLOSE_MARK: str = "\ue001"

# A line starting with Markdown's structure: a heading, a fence, a
# list item, a quote or a table row (#f06).
STRUCTURE: re.Pattern[str] = re.compile(r"(#|```|~~~|[-*+>|]\s|\d+[.)]\s)")


# Function `note_block()`:
def note_block(text: str, indent: int, label: str = "") -> str:
    """Return a note as shown after its paragraph (`T.d~8` #e86,
    #e87a): "Note:" and its text between two horizontal lines, each
    line at an indent (`***`, never `---`, which would make the line
    above a heading).

    Arguments:
    * `text` (`str`): The note's text.
    * `indent` (`int`): The indent, in spaces: the list item's text's.
    * `label` (`str`): Its label, "" for `NOTE_LABEL` (a followed
      layer's note names its layer, "Note (easycadcam):", #h37).

    Returns:
    * (`str`): Its lines, with a blank line before and after.
    """
    label = label or NOTE_LABEL
    pad: str = " " * indent
    lines: list[str] = sealed(text).strip().splitlines() or [EMPTY_NOTE]

    # "Note:" on a line of its own before Markdown's structure (#f06).
    first: str = lines[0].strip().lstrip(OPEN_MARK)
    if STRUCTURE.match(first) is not None:
        lines = [label, *lines]
    else:
        lines[0] = f"{label} {lines[0].strip()}"
    body: str = "\n".join(pad + line for line in lines)
    return f"\n\n{pad}***\n\n{body}\n\n{pad}***\n\n"


# Function `sealed()`:
def sealed(text: str) -> str:
    """Return a note's Markdown sealed, so that it never swallows the
    page after it (`T.d~8` #f14): an open code fence (```, ~~~) or
    HTML comment is closed at its end.

    Arguments:
    * `text` (`str`): The note's Markdown.

    Returns:
    * (`str`): The same, closed where it was left open.
    """
    fence: str = ""
    line: str
    for line in text.splitlines():
        mark: str = line.strip().strip(OPEN_MARK + CLOSE_MARK)[:3]
        if mark in ("```", "~~~") and (not fence or mark == fence):
            fence = "" if fence else mark
    if text.rfind("<!--") > text.rfind("-->"):
        text = text.rstrip("\n") + " -->"
    if fence:
        text = text.rstrip("\n") + "\n" + fence
    return text


# Function `unmarked()`:
def unmarked(shown: str) -> tuple[str, list[tuple[int, int]]]:
    """Return a text without `OPEN_MARK` and `CLOSE_MARK`, and where
    each marked part is in it.

    Arguments:
    * `shown` (`str`): The marked text.

    Returns:
    * (`tuple[str, list[tuple[int, int]]]`): The text, and each
      part's start and end in it.
    """
    spans: list[tuple[int, int]] = []
    out: list[str] = []
    start: int = -1
    char: str
    for char in shown:
        if char == OPEN_MARK:
            start = len(out)
        elif char == CLOSE_MARK:
            spans.append((start, len(out)))
        else:
            out.append(char)
    return "".join(out), spans


# Function `editor_text()`:
def editor_text(
    markdown: str, notes: list[Note]
) -> tuple[str, list[tuple[Note, int, int]]]:
    """Return a page's Markdown with its notes in place, as the note
    editor shows it (`T.d~8` #f10, #f20), and where each note's text
    is in it.

    Arguments:
    * `markdown` (`str`): The page.
    * `notes` (`list[Note]`): Its notes.

    Returns:
    * (`tuple[str, list[tuple[Note, int, int]]]`): The Markdown, and
      each note with its text's start and end in it, in the page's
      order, the detached last (under "Detached notes").
    """
    marked: list[Note] = [
        dataclasses.replace(
            note, text=f"{OPEN_MARK}{note.text.strip()}{CLOSE_MARK}"
        )
        for note in notes
    ]
    text: str
    spans: list[tuple[int, int]]
    text, spans = unmarked(with_notes(markdown, marked))

    # Which note each span is: the one whose text it holds, in turn.
    placed: list[tuple[Note, int, int]] = []
    left: list[Note] = list(notes)
    span_start: int
    span_end: int
    for span_start, span_end in spans:
        body: str = " ".join(text[span_start:span_end].split())
        match: Note | None = next(
            (note for note in left if " ".join(note.text.split()) == body),
            None,
        )
        if match is not None:
            left.remove(match)
            placed.append((match, span_start, span_end))
    return text, placed


# What starts a note's shown paragraph, found again by `NoteBar`.
NOTE_LABEL: str = "Note:"


# Function `block_end()`:
def block_end(markdown: str, line_end: int) -> int:
    """Return where the paragraph (or table) holding a line ends:
    before a blank line, a list item, a heading, a fence or a
    horizontal line.

    Arguments:
    * `markdown` (`str`): The page.
    * `line_end` (`int`): The end of the line holding the words.

    Returns:
    * (`int`): The end of the paragraph's last line.
    """
    end: int = line_end
    while end < len(markdown):
        next_end: int = markdown.find("\n", end + 1)
        next_end = len(markdown) if next_end < 0 else next_end
        line: str = markdown[end + 1 : next_end].strip()
        if (
            not line
            or ITEM_START.match(line) is not None
            or line.startswith(("#", "```", "~~~", "***", "---", "___"))
        ):
            return end
        end = next_end
    return end


# Function `note_place()`:
def note_place(markdown: str, match: re.Match[str]) -> tuple[int, int]:
    """Return where a note goes, after its words' paragraph, heading
    or table, and its indent (`T.d~8` #e86, #e87a).

    Arguments:
    * `markdown` (`str`): The page.
    * `match` (`re.Match[str]`): The note's words in it.

    Returns:
    * (`tuple[int, int]`): The place, and the indent in spaces (the
      list item's text's, inside an item).
    """
    line_end: int = markdown.find("\n", match.end())
    line_end = len(markdown) if line_end < 0 else line_end
    first_line: str = markdown[
        markdown.rfind("\n", 0, match.start()) + 1 : line_end
    ]
    item: re.Match[str] | None = ITEM_START.match(first_line)
    indent: int = (
        len(item.group(0))
        if item is not None
        else len(first_line) - len(first_line.lstrip())
    )
    end: int = (
        line_end
        if first_line.lstrip().startswith("#")
        else block_end(markdown, line_end)
    )
    return end, indent


# Function `notes_on()`:
def notes_on(page: Path) -> list[Note]:
    """Return a page's notes, when notes are kept (`use_notes()`).

    Arguments:
    * `page` (`Path`): The page.

    Returns:
    * (`list[Note]`): Its notes, in the notes file's order; none when
      no notes are kept or they can not be read.
    """
    if not NOTES_HOME:
        return []
    home: Path = NOTES_HOME[0]
    key: str = page_key(page, home)
    try:
        kept: list[Note] = read_notes(notes_file(home))
    except (OSError, UnicodeDecodeError):
        return []
    return [note for note in kept if note.page == key]
