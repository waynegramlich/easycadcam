"""The user's notes on pages (`T.d~8` #S5, #e08, #e24).

All notes are in one Markdown file, `~/scraftcam/notes.md`, readable
by the user only (mode 600), never uploaded or copied with a shop or
page.  Each note is a section: a heading linking its page (relative
to the notes file, so the link works in any Markdown viewer), the
words it was made on in an HTML comment, then the note itself:

```markdown
## [docs/basics.md](docs/basics.md)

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

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .history import History
from .page_search import Glob, shown_text

# The notes file, in the directory of the user's copies.
NOTES_NAME: str = "notes.md"

# How many words are kept on each side of a note's words.
AROUND: int = 4

# A note's heading, and its anchor's comment.
NOTE_HEADING: re.Pattern[str] = re.compile(r"^## \[(.*)\]\((.*)\)\s*$")
ANCHOR: re.Pattern[str] = re.compile(r"^<!-- note (\{.*\}) -->$", re.DOTALL)

# The file's first lines.
PREAMBLE: str = """\
# Notes

<!-- Written by scraftcam: each note is a section, headed by a link
to its page.  The comment under the heading holds the words the note
is on; the text after it is yours to change. -->
"""


# The directory of the user's notes file (`use_notes()`); empty with
# none (headless runs, tests without a home).
NOTES_HOME: list[Path] = []

# The GUI's History, where notes' changes go (`use_notes()`, #S8).
NOTES_HISTORY: list[History] = []


# Function `use_notes()`:
def use_notes(home: Path | None, history: History | None = None) -> None:
    """Keep notes in a home's notes file, or none, their changes in
    the GUI's History (`T.d~8` #S8).

    Arguments:
    * `home` (`Path | None`): The user's copies' directory,
      `~/scraftcam`; `None` for no notes.
    * `history` (`History | None`): Where notes' changes go, to be
      undone; `None` for none.
    """
    NOTES_HOME.clear()
    NOTES_HISTORY.clear()
    if home is not None:
        NOTES_HOME.append(home)
    if history is not None:
        NOTES_HISTORY.append(history)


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

    Constructor:
    * `Note(page, heading, before, words, after, text)`
    """

    # Constructor arguments:
    page: str = field(init=True)
    heading: str = field(init=True)
    before: str = field(init=True)
    words: str = field(init=True)
    after: str = field(init=True)
    text: str = field(init=True)


# Function `notes_file()`:
def notes_file(home: Path) -> Path:
    """Return where the notes are.

    Arguments:
    * `home` (`Path`): The user's copies' directory, `~/scraftcam`.

    Returns:
    * (`Path`): `~/scraftcam/notes.md`.
    """
    return home / NOTES_NAME


# Function `page_key()`:
def page_key(page: Path, home: Path) -> str:
    """Return how a note names its page.

    Arguments:
    * `page` (`Path`): The page.
    * `home` (`Path`): The notes file's directory.

    Returns:
    * (`str`): Relative to `home` when inside it, else absolute.
    """
    resolved: Path = page.resolve()
    base: Path = home.resolve()
    if resolved.is_relative_to(base):
        return resolved.relative_to(base).as_posix()
    return resolved.as_posix()


# Function `page_of()`:
def page_of(note: Note, home: Path) -> Path:
    """Return a note's page.

    Arguments:
    * `note` (`Note`): The note.
    * `home` (`Path`): The notes file's directory.

    Returns:
    * (`Path`): Its page (which may be gone).
    """
    return home / note.page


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
        if rest.startswith("<!-- note "):
            end: int = rest.find("-->")
            found: re.Match[str] | None = ANCHOR.match(rest[: end + 3])
            if found is not None:
                try:
                    loaded: object = json.loads(found.group(1))
                except json.JSONDecodeError:
                    loaded = {}
                if isinstance(loaded, dict):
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
        anchor: str = json.dumps(
            {
                "heading": note.heading,
                "before": note.before,
                "words": note.words,
                "after": note.after,
            },
            ensure_ascii=False,
        )
        parts.append(
            f"## [{note.page}]({note.page})\n\n<!-- note {anchor} -->\n\n"
            + (f"{note.text.strip()}\n" if note.text.strip() else "")
        )
    return "\n".join(parts)


# Function `read_notes()`:
def read_notes(path: Path) -> list[Note]:
    """Read the notes file; a missing one holds no notes.

    Arguments:
    * `path` (`Path`): The notes file.

    Returns:
    * (`list[Note]`): Its notes.

    Raises:
    * `OSError`: If it is there but can not be read.
    """
    if not path.exists():
        return []
    return parse_notes(path.read_text(encoding="utf-8"))


# Function `write_notes()`:
def write_notes(path: Path, notes: list[Note]) -> None:
    """Write the notes file, readable by the user only (mode 600).

    Arguments:
    * `path` (`Path`): The notes file.
    * `notes` (`list[Note]`): Its notes.

    Raises:
    * `OSError`: If it can not be written.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor: int = os.open(
        path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(notes_text(notes))
    path.chmod(0o600)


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
    * `home` (`Path`): The user's copies' directory, `~/scraftcam`.

    Returns:
    * (`int`): How many notes moved (0 with no notes file).

    Raises:
    * `OSError`: If the notes can not be read or written.
    """
    path: Path = notes_file(home)
    if not path.is_file():
        return 0
    pages: list[Path] = [
        page for page in sorted(home.rglob("*.md")) if page != path
    ]
    return refind_moved(path, pages)
