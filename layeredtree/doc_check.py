#!/usr/bin/env python3
"""Check easycadcam's Markdown documents (`T.d~8` #944).

Documents are read in the GUI (Qt's `QTextBrowser`) and on GitHub, so
they keep to what both show.  The checks:

* Links: a relative link names a file that exists, and its
  `#anchor`, if any, is a heading's anchor in that file (or this
  one), made by GitHub's rule (`anchors()`); so does a link to a page
  of another source that is on this machine (`neighbor_pages`).
* Images: our own `.svg` drawings only, local, never `.png` (#935).
* GitHub-only syntax (#937, #943): footnotes, alerts, math, mermaid
  and the like, and HTML blocks (comments are allowed: recordings
  hold their calls in them).
* Books (#954): a directory holding `SUMMARY.md` lists each of its
  chapters (every other `.md` in it) exactly once.
* Names (#a73): under a directory checked, files and directories
  are lower case with `_` (only `README.md` and `SUMMARY.md` have
  capitals), and no two in a directory differ only in case.
* Inline HTML (#c71): only comments, as in blocks.
* Orders (#c69): each directory's `_order.toml` is readable and
  names only what is there (`dir_order`).
* Long pages (#a87): a page of the one-screen set (`docs/`) over
  `MOST_LINES` is noted, a reminder to split it, never a problem.

`python3 -m APPLICATION doc_check [PATH ...]` checks the paths (files,
or directories searched for `*.md`), by default the shipped
documents, and prints one line per problem, then the long pages.
"""

import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from . import identity, names, neighbor_pages
from .dir_order import ORDER_FILE, Order, editors_own, is_code, ordered, pages
from .layers import SOURCE_FILE
from .overrides import override
from .schema import SCHEMA_FILE

# The shipped documents, relative to the repository's top directory.
TOP: Path = identity.current().project
DOCUMENTS: tuple[str, ...] = identity.current().documents

# A book's table of contents.
CONTENTS: str = "SUMMARY.md"

# The pages meant to fit one screen, and their most lines (#a87).
SHORT_PAGES: Path = identity.current().guide
MOST_LINES: int = 30

# Markdown's pieces, found line by line.
FENCE: re.Pattern[str] = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*(\S*)")
HEADING: re.Pattern[str] = re.compile(r"^ {0,3}(#{1,6})(?:\s+(.*?))?\s*$")
SETEXT: re.Pattern[str] = re.compile(r"^ {0,3}(=+|-+)\s*$")
CODE_SPAN: re.Pattern[str] = re.compile(r"(`+)(.+?)\1")
LINK: re.Pattern[str] = re.compile(
    r"(!?)\[([^\]]*)\]\(\s*<?([^)\s>]*)>?(?:\s+\"[^\"]*\")?\s*\)"
)
SCHEME: re.Pattern[str] = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
FOOTNOTE: re.Pattern[str] = re.compile(r"\[\^[^\]]+\]")
ALERT: re.Pattern[str] = re.compile(
    r"^ {0,3}>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", re.IGNORECASE
)
# A diagram's `<picture>` block, as the pass after a save writes it
# (`pictures.picture_block()`, `T.ge~4` #s36, #s37): the one HTML
# allowed besides comments.
PICTURE_BLOCK: re.Pattern[str] = re.compile(
    r"^<picture>\n"
    r"<!-- Written from !\[LABEL\]\((?P<from>[A-Za-z0-9_.-]+)\.svg\):"
    r' edit only alt="\.\.\." -->\n'
    r'<source media="\(prefers-color-scheme: dark\)"'
    r' srcset="(?P<dark>[A-Za-z0-9_.-]+)\.dark\.svg">\n'
    r'<img alt="(?P<label>[^"]*)" src="(?P<name>[A-Za-z0-9_.-]+)\.svg">\n'
    r"</picture>$",
    re.MULTILINE,
)
HTML_BLOCK: re.Pattern[str] = re.compile(r"^ {0,3}<(/?[A-Za-z]|!(?!--))")
HTML_TAG: re.Pattern[str] = re.compile(
    r"</?[A-Za-z][A-Za-z0-9-]*(\s[^>]*)?/?>"
)

# A good name (#a73), and the names allowed capitals: the two pages
# and their HTML, and the framework's own files (`T.g~6` #k21).
GOOD_NAME: re.Pattern[str] = re.compile(r"^[a-z0-9_][a-z0-9_.]*$")
CAPITALIZED: frozenset[str] = frozenset(
    (
        "README.md",
        "SUMMARY.md",
        "README.html",
        "SUMMARY.html",
        SCHEMA_FILE,
        SOURCE_FILE,
    )
)
NOT_BLOCK_START: re.Pattern[str] = re.compile(
    r"^ {0,3}([*+-]\s|\d+[.)]\s|>|\||#)"
)

# The fenced code languages that only GitHub draws.
GITHUB_FENCES: frozenset[str] = frozenset(
    ("math", "mermaid", "geojson", "topojson", "stl")
)


@dataclass(frozen=True, slots=True)
class Problem:
    """One problem found in a document.

    Attributes:
    * `path` (`Path`):
      The document.
    * `line` (`int`):
      Its line, counting from 1 (0: the whole file).
    * `message` (`str`):
      What is wrong.

    Constructor:
    * `Problem(path, line, message)`
    """

    # Constructor arguments:
    path: Path = field(init=True)
    line: int = field(init=True)
    message: str = field(init=True)

    @override
    def __str__(self) -> str:
        """Return the problem as `PATH:LINE: MESSAGE`."""
        return f"{self.path}:{self.line}: {self.message}"


@dataclass(frozen=True, slots=True)
class Link:
    """A link or image found in a document.

    Attributes:
    * `line` (`int`):
      Its line, counting from 1.
    * `is_image` (`bool`):
      Whether it is an image (`![...](...)`).
    * `target` (`str`):
      What it points at, as written.

    Constructor:
    * `Link(line, is_image, target)`
    """

    # Constructor arguments:
    line: int = field(init=True)
    is_image: bool = field(init=True)
    target: str = field(init=True)


def prose_lines(text: str) -> Iterator[tuple[int, str, str]]:
    """Yield a document's lines that are outside fenced code.

    Arguments:
    * `text` (`str`):
      The document.

    Yields:
    * (`tuple[int, str, str]`): the line number (from 1), the line,
      and, for a fence's opening line, its language (else `""`; an
      opening line is yielded, the code and closing line are not).
    """
    # A fence closes on the same character, at least as long.
    fence: str = ""
    number: int
    line: str
    for number, line in enumerate(text.splitlines(), start=1):
        match: re.Match[str] | None = FENCE.match(line)
        if fence:
            if (
                match
                and match[1][0] == fence[0]
                and len(match[1]) >= len(fence)
            ):
                fence = ""
            continue
        if match:
            fence = match[1]
            yield number, line, match[2].lower()
            continue
        yield number, line, ""


def heading_text(markdown: str) -> str:
    """Return a heading as GitHub shows it: no code marks or links.

    Arguments:
    * `markdown` (`str`):
      The heading's Markdown, without its `#` marks.

    Returns:
    * (`str`): the text shown.
    """
    # Links show their text; code spans and emphasis lose their marks.
    shown: str = LINK.sub(r"\2", markdown)
    shown = CODE_SPAN.sub(r"\2", shown)
    return shown.replace("*", "")


def anchor_of(text: str) -> str:
    """Return the anchor GitHub makes from a heading's shown text.

    Arguments:
    * `text` (`str`):
      The heading, as `heading_text()` gives it.

    Returns:
    * (`str`): lower case; letters, digits, `_`, `-` and spaces kept,
      each space a `-` (without the repeat suffix).
    """
    # Keep word characters, `-` and spaces; then spaces become `-`.
    kept: str = "".join(
        character
        for character in text.strip().lower()
        if character.isalnum() or character in "_- "
    )
    return kept.replace(" ", "-")


def anchors(text: str) -> list[str]:
    """Return every heading's anchor in a document, in order.

    Arguments:
    * `text` (`str`):
      The document.

    Returns:
    * (`list[str]`): the anchors, repeats suffixed `-1`, `-2`, ...
      as GitHub does (#942); headings in code fences are skipped.
    """
    # ATX headings (`# ...`) and setext ones (a line under `===`/`---`).
    found: list[str] = []
    seen: dict[str, int] = {}
    previous: str = ""
    number: int
    line: str
    language: str
    for number, line, language in prose_lines(text):
        del number
        heading: str | None = None
        atx: re.Match[str] | None = HEADING.match(line)
        if language:
            heading = None
        elif atx:
            heading = re.sub(r"\s+#+$", "", atx[2] or "")
        elif (
            SETEXT.match(line)
            and previous.strip()
            and not NOT_BLOCK_START.match(previous)
            and not SETEXT.match(previous)
        ):
            heading = previous.strip()
        previous = "" if language else line
        if heading is None:
            continue

        # Repeats get the next free suffix.
        anchor: str = anchor_of(heading_text(heading))
        count: int = seen.get(anchor, 0)
        seen[anchor] = count + 1
        found.append(anchor if count == 0 else f"{anchor}-{count}")
    return found


def links(text: str) -> list[Link]:
    """Return a document's links and images, outside code.

    Arguments:
    * `text` (`str`):
      The document.

    Returns:
    * (`list[Link]`): in order.
    """
    # Code spans are blanked first, so that links shown as code are
    # not taken.
    found: list[Link] = []
    number: int
    line: str
    language: str
    for number, line, language in prose_lines(text):
        if language:
            continue
        prose: str = CODE_SPAN.sub(blank, line)
        match: re.Match[str]
        for match in LINK.finditer(prose):
            found.append(Link(number, match[1] == "!", match[3]))
    return found


def blank(match: re.Match[str]) -> str:
    """Return spaces as long as a match (for `re.sub()`).

    Arguments:
    * `match` (`re.Match[str]`):
      What to blank.

    Returns:
    * (`str`): the spaces.
    """
    return " " * len(match[0])


def syntax_problems(path: Path, text: str) -> list[Problem]:
    """Return the GitHub-only syntax and HTML blocks in a document.

    Arguments:
    * `path` (`Path`):
      The document, for the problems.
    * `text` (`str`):
      Its text.

    Returns:
    * (`list[Problem]`): one per line found.
    """
    # A `<picture>` block's lines are allowed (#s37).
    allowed: set[int] = {
        text.count("\n", 0, found.start()) + 1 + offset
        for found in PICTURE_BLOCK.finditer(text)
        for offset in range(5)
    }

    # Fences name their language; other syntax is found in the prose.
    problems: list[Problem] = []
    number: int
    line: str
    language: str
    for number, line, language in prose_lines(text):
        if language in GITHUB_FENCES:
            problems.append(
                Problem(path, number, f"`{language}` code: GitHub only")
            )
            continue
        if language or number in allowed:
            continue
        prose: str = CODE_SPAN.sub(blank, line)
        if FOOTNOTE.search(prose):
            problems.append(Problem(path, number, "a footnote: GitHub only"))
        if ALERT.match(prose):
            problems.append(Problem(path, number, "an alert: GitHub only"))
        if "$$" in prose or "$`" in prose:
            problems.append(Problem(path, number, "math: GitHub only"))
        if HTML_BLOCK.match(prose):
            problems.append(Problem(path, number, "an HTML block"))
        elif HTML_TAG.search(prose):
            problems.append(Problem(path, number, "inline HTML"))
    return problems


def name_problems(top: Path) -> list[Problem]:
    """Return the badly named files and directories under one (#a73).

    Arguments:
    * `top` (`Path`):
      The directory; its own name is not checked.

    Returns:
    * (`list[Problem]`): a name with capitals or other characters
      than lower case letters, digits, `_` and `.` (but
      `CAPITALIZED`), and names that differ only in case.
    """
    # Each directory's entries, editors' own files left out.
    problems: list[Problem] = []
    folded: dict[str, Path] = {}
    entry: Path
    for entry in sorted(top.iterdir(), key=Path.as_posix):
        if editors_own(entry) or (
            is_code(entry) if entry.is_dir() else entry.suffix == ".py"
        ):
            continue  # Code, not documents (`T.d~8` #L4).
        name: str = entry.name
        # A directory may be named as a user names one: capitals kept,
        # compared ignoring case (`T.d~8` #D16, #d70).
        if (
            name not in CAPITALIZED
            and not GOOD_NAME.match(name)
            and not (entry.is_dir() and names.GOOD.fullmatch(name))
        ):
            problems.append(
                Problem(entry, 0, "not lower case with `_` (#a73)")
            )
        twin: Path | None = folded.get(name.lower())
        if twin is not None:
            problems.append(
                Problem(entry, 0, f"differs from `{twin.name}` only in case")
            )
        folded[name.lower()] = entry
        if entry.is_dir():
            problems.extend(name_problems(entry))
    return problems


def order_problems(top: Path) -> list[Problem]:
    """Return the problems of the `_order.toml` files in a directory
    and below it (#c69).

    Arguments:
    * `top` (`Path`):
      The directory.

    Returns:
    * (`list[Problem]`): one per problem, given on `_order.toml`.
    """
    # Every directory, in its own order.
    order: Order = ordered(top)
    problems: list[Problem] = [
        Problem(top / ORDER_FILE, 0, problem) for problem in order.problems
    ]
    entry: Path
    for entry in order.entries:
        if entry.is_dir():
            problems.extend(order_problems(entry))
    return problems


def link_problems(
    path: Path, text: str, anchor_cache: dict[Path, list[str]]
) -> list[Problem]:
    """Return a document's broken links and unwanted images.

    Arguments:
    * `path` (`Path`):
      The document.
    * `text` (`str`):
      Its text.
    * `anchor_cache` (`dict[Path, list[str]]`):
      Anchors of the documents read so far, by resolved path; filled
      in as other documents are read.

    Returns:
    * (`list[Problem]`): one per bad link or image.
    """
    # Each link names a URL, a file (perhaps with an anchor), or an
    # anchor in this file.
    problems: list[Problem] = []
    link: Link
    for link in links(text):
        target: str = link.target
        external: bool = bool(SCHEME.match(target))
        if link.is_image:
            if external:
                problems.append(
                    Problem(path, link.line, f"`{target}`: not a local image")
                )
                continue
            if not target.lower().endswith(".svg"):
                problems.append(
                    Problem(path, link.line, f"`{target}`: not an `.svg`")
                )
        why: str = broken(path, target, anchor_cache)
        if why:
            problems.append(Problem(path, link.line, f"`{target}`: {why}"))
    return problems


def broken(
    path: Path, target: str, anchor_cache: dict[Path, list[str]]
) -> str:
    """Tell why a local link is broken (the viewer asks too, #957).

    Arguments:
    * `path` (`Path`):
      The document holding the link.
    * `target` (`str`):
      What the link points at: a file, perhaps with an `#anchor`,
      or an anchor in this document.
    * `anchor_cache` (`dict[Path, list[str]]`):
      Anchors of the documents read so far, by resolved path; filled
      in as other documents are read.

    Returns:
    * (`str`): `"no such file"`, `"no such heading"`, or `""` when it
      is not broken, a web address, or in a source not on this
      machine; or that the source names no such neighbor.
    """
    # Another source's page, or one of this source.
    name: str
    anchor: str
    name, _, anchor = target.partition("#")
    file: Path = (path.parent / name).resolve() if name else path.resolve()
    place: neighbor_pages.Place | None = neighbor_pages.find(target, path)
    if place is not None:
        if place.problem or place.file is None:
            return place.problem
        file, anchor = place.file, place.anchor
    elif SCHEME.match(target):
        return ""

    # The file must exist.
    if not file.exists():
        return "no such file"

    # The anchor must be one of its headings'.
    if anchor and file.suffix == ".md":
        if file not in anchor_cache:
            try:
                anchor_cache[file] = anchors(file.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                anchor_cache[file] = []
        if anchor not in anchor_cache[file]:
            return "no such heading"
    return ""


def book_problems(contents: Path) -> list[Problem]:
    """Return the problems in a book's chapter list.

    A book is the directory holding `contents`; its chapters are the
    other `.md` files in it and below it, except those of a book
    inside it, which is listed by its own `SUMMARY.md`.

    Arguments:
    * `contents` (`Path`):
      The book's `SUMMARY.md`.

    Returns:
    * (`list[Problem]`): chapters listed twice or not at all.
    """
    # Count the chapters `SUMMARY.md` links to.
    book: Path = contents.parent
    listed: dict[Path, int] = {}
    link: Link
    for link in links(contents.read_text(encoding="utf-8")):
        name: str = link.target.partition("#")[0]
        if link.is_image or not name or SCHEME.match(name):
            continue
        chapter: Path = (book / name).resolve()
        listed[chapter] = listed.get(chapter, 0) + 1

    # Every chapter is listed exactly once.
    problems: list[Problem] = [
        Problem(
            contents,
            0,
            f"`{chapter.relative_to(book.resolve()).as_posix()}` "
            f"listed {count} times",
        )
        for chapter, count in sorted(listed.items())
        if count > 1
    ]
    chapter_path: Path
    for chapter_path in chapters(book):
        if chapter_path.resolve() not in listed:
            problems.append(
                Problem(
                    contents,
                    0,
                    f"`{chapter_path.relative_to(book).as_posix()}` "
                    "not listed",
                )
            )
    return problems


def chapters(book: Path) -> list[Path]:
    """Return a book's chapters (see `book_problems()`).

    Arguments:
    * `book` (`Path`):
      The book's directory.

    Returns:
    * (`list[Path]`): sorted; an inner book is its `SUMMARY.md`.
    """
    # An inner book stands for all of its files.
    found: list[Path] = []
    entry: Path
    for entry in sorted(book.iterdir(), key=Path.as_posix):
        if editors_own(entry) or (entry.is_dir() and is_code(entry)):
            continue  # A code directory holds no pages (`T.d~8` #L4).
        if entry.is_dir():
            inner: Path = entry / CONTENTS
            found.extend([inner] if inner.exists() else chapters(entry))
        elif entry.suffix == ".md" and entry.name != CONTENTS:
            found.append(entry)
    return found


def documents(paths: Sequence[Path]) -> list[Path]:
    """Return the documents named, directories searched for `*.md`.

    Arguments:
    * `paths` (`Sequence[Path]`):
      Files and directories.

    Returns:
    * (`list[Path]`): the `.md` files, sorted within each directory.
    """
    # Files are taken as named.
    found: list[Path] = []
    path: Path
    for path in paths:
        found.extend(pages(path) if path.is_dir() else [path])
    return found


def check(paths: Sequence[Path]) -> list[Problem]:
    """Return every problem in some documents.

    Arguments:
    * `paths` (`Sequence[Path]`):
      Files, or directories searched for `*.md`.

    Returns:
    * (`list[Problem]`): in document and line order.
    """
    # The directories' names; then each document alone, and a
    # `SUMMARY.md` also as a book.
    problems: list[Problem] = []
    named: Path
    for named in paths:
        if named.is_dir():
            problems.extend(name_problems(named))
            problems.extend(order_problems(named))
    anchor_cache: dict[Path, list[str]] = {}
    path: Path
    for path in documents(paths):
        if not path.exists():
            problems.append(Problem(path, 0, "no such document"))
            continue
        text: str = path.read_text(encoding="utf-8")
        anchor_cache[path.resolve()] = anchors(text)
        problems.extend(syntax_problems(path, text))
        problems.extend(link_problems(path, text, anchor_cache))
        if path.name == CONTENTS:
            problems.extend(book_problems(path))
    return sorted(problems, key=sort_key)


def long_pages(paths: Sequence[Path]) -> list[Problem]:
    """Return a note for each page longer than `MOST_LINES`.

    Arguments:
    * `paths` (`Sequence[Path]`):
      Files, or directories searched for `*.md`.

    Returns:
    * (`list[Problem]`): one per long page, in document order.
    """
    # Every line counts, blank ones too: they take room on screen.
    notes: list[Problem] = []
    path: Path
    for path in documents(paths):
        if path.is_file():
            count: int = len(path.read_text(encoding="utf-8").splitlines())
            if count > MOST_LINES:
                notes.append(
                    Problem(path, 0, f"{count} lines, over {MOST_LINES}")
                )
    return notes


def sort_key(problem: Problem) -> tuple[str, int, str]:
    """Return a problem's place in a report: document, line, message.

    Arguments:
    * `problem` (`Problem`):
      The problem.

    Returns:
    * (`tuple[str, int, str]`): the key.
    """
    return str(problem.path), problem.line, problem.message


def main(arguments: Sequence[str]) -> int:
    """Check the documents named (default: the shipped ones).

    Arguments:
    * `arguments` (`Sequence[str]`):
      The command line's paths.

    Returns:
    * (`int`): 0 if no problem was found, else 1.
    """
    # Print each problem, then a count.
    paths: list[Path] = (
        [Path(argument) for argument in arguments]
        if arguments
        else [TOP / name for name in DOCUMENTS]
    )
    problems: list[Problem] = check(paths)
    problem: Problem
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)", file=sys.stderr)

    # Then the long pages, which are only reminders.
    notes: list[Problem] = long_pages(paths if arguments else [SHORT_PAGES])
    note: Problem
    for note in notes:
        print(f"note: {note}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
