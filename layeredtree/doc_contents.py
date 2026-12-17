"""The table of contents in each directory's `README.md` (`T.d~8`
#c67, #c68, #c73; `T.d~3` #u82, #u93-#u99).

In a directory's `README.md`, between `START` and `END`, a generated
list of what is in the directory, one level deep, in `dir_order`'s
order: a page by its title, a directory by its `README.md`'s title
and its size, "Tools (3 sections, 12 pages)".  With `missing_only`
(the collection's `[contents]`, `schema.Contents`) an entry the
page's own text links to is left out, so that what is listed is what
the writer has not linked yet.

Where the two comments are, the list between them is made again;
move the pair anywhere in the page.  Where they are not, they are put
just after the page's title, only in a collection whose `[contents]`
is enabled, and only when there is something to list.  Just inside
`END` the list's fingerprint, a short hash of its lines (#c80a): a
list that no longer matches it was edited by hand, and is refused,
never overwritten.  A list without one (written before #c80a) is
accepted once if every line is one the generator writes.
"""

import hashlib
import os
import re
from pathlib import Path
from urllib.parse import unquote

from .dir_order import editors_own, is_code, ordered, pages
from .doc_check import (
    CODE_SPAN,
    CONTENTS,
    HEADING,
    LINK,
    SCHEME,
    heading_text,
    prose_lines,
)
from .schema import NO_CONTENTS, Contents

# The comments around the list.
START: str = "<!-- Auto generated table of contents starts here. -->"
END: str = "<!-- Auto generated table of contents ends here. -->"

# The fingerprint's line (#c80a).
FINGERPRINT: re.Pattern[str] = re.compile(
    r"^<!-- Fingerprint: ([0-9a-f]{8}) -->$"
)

# HTML comments, whose links no reader sees.
COMMENT: re.Pattern[str] = re.compile(r"<!--.*?-->", re.DOTALL)

# A link's definition, `[name]: page.md`.
DEFINITION: re.Pattern[str] = re.compile(
    r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)>?", re.MULTILINE
)

# A directory's own page.
README: str = "README.md"

# A line the generator writes (or a blank one).
GENERATED_LINE: re.Pattern[str] = re.compile(
    r"^((  )?\* \[.*\]\([^)\s]+\)"
    r"( \((\d+ sections?, \d+ pages?|\d+ sections?|\d+ pages?|tutorial)\))?)?$"
)


def first_heading(path: Path) -> str:
    """Return a page's title: its first heading as shown.

    Arguments:
    * `path` (`Path`):
      The page.

    Returns:
    * (`str`): the heading, or the file's name without `.md` when it
      has none.
    """
    # The first ATX heading outside code.
    line: str
    language: str
    for _, line, language in prose_lines(path.read_text(encoding="utf-8")):
        match: re.Match[str] | None = HEADING.match(line)
        if match and not language and match[2]:
            text: str = re.sub(r"\s+#+$", "", match[2])
            return heading_text(text).strip()
    return path.stem


def is_page(path: Path) -> bool:
    """Tell whether a file is a page of a directory's contents: a
    `.md` other than `README.md` and `SUMMARY.md`.

    Arguments:
    * `path` (`Path`):
      The file.

    Returns:
    * (`bool`): True for a page.
    """
    return (
        path.suffix == ".md"
        and path.name not in (README, CONTENTS)
        and not editors_own(path)
    )


def has_pages(directory: Path) -> bool:
    """Tell whether a directory holds a `.md`, here or below.

    Arguments:
    * `directory` (`Path`):
      The directory.

    Returns:
    * (`bool`): True when some `.md` is in it, and it is not code.
    """
    return not is_code(directory) and bool(pages(directory))


def size(directory: Path) -> str:
    """Return a directory's size as the list shows it.

    Arguments:
    * `directory` (`Path`):
      The directory.

    Returns:
    * (`str`): "(3 sections, 12 pages)", a count of 0 left out,
      and "" for both: sections are directories of pages below it;
      pages its `.md` files but `README.md` and `SUMMARY.md`.
    """
    # Count everything below.
    count_pages: int = sum(1 for path in pages(directory) if is_page(path))
    sections: int = len(
        {
            parent
            for path in pages(directory)
            for parent in path.parents
            if directory in parent.parents and has_pages(parent)
        }
    )
    parts: list[str] = [
        f"{count} {word}" + ("" if count == 1 else "s")
        for count, word in ((sections, "section"), (count_pages, "page"))
        if count
    ]
    return f"({', '.join(parts)})" if parts else ""


def children(directory: Path) -> list[Path]:
    """Return the pages a directory's `README.md` should lead to.

    Arguments:
    * `directory` (`Path`):
      The directory.

    Returns:
    * (`list[Path]`): In `dir_order`'s order, each page in it, and
      the `README.md` of each directory of pages (one without is left
      out: `docs_html` refuses it anyway).
    """
    found: list[Path] = []
    entry: Path
    for entry in ordered(directory).entries:
        if entry.is_dir():
            if has_pages(entry) and (entry / README).is_file():
                found.append(entry / README)
        elif is_page(entry):
            found.append(entry)
    return found


def linked(page: Path, text: str) -> set[Path]:
    """Return the files a page's own text links to: not those in its
    table of contents, in comments or in code.

    Arguments:
    * `page` (`Path`):
      The page.
    * `text` (`str`):
      Its text.

    Returns:
    * (`set[Path]`): The files, resolved; a directory as its
      `README.md`.
    """
    # The list itself, the code and the comments are cut out.  A
    # link's text may go over a line's end, so lines are joined.
    lines: list[str] = text.splitlines()
    if START in lines and END in lines:
        del lines[lines.index(START) : lines.index(END) + 1]
    uncommented: str = COMMENT.sub("", "\n".join(lines))
    prose: str = "\n".join(
        line for _, line, language in prose_lines(uncommented) if not language
    )
    prose = CODE_SPAN.sub("`", prose)
    targets: list[str] = [
        match[3] for match in LINK.finditer(prose) if not match[1]
    ]
    targets += [match[1] for match in DEFINITION.finditer(prose)]

    # Each one's file, without its `#anchor`.
    found: set[Path] = set()
    target: str
    for target in targets:
        name: str = unquote(re.split(r"[#?]", target)[0])
        if not name or SCHEME.match(target):
            continue
        path: Path = (page.parent / name).resolve()
        found.add(path / README if path.is_dir() else path)
    return found


def unlinked(page: Path, text: str, directory: Path) -> list[Path]:
    """Return a directory's children that a page never links to.

    Arguments:
    * `page` (`Path`):
      The page.
    * `text` (`str`):
      Its text.
    * `directory` (`Path`):
      The directory (the page's own, or a guide's for a front page).

    Returns:
    * (`list[Path]`): Those of `children()` not `linked()`.
    """
    known: set[Path] = linked(page, text)
    return [
        child for child in children(directory) if child.resolve() not in known
    ]


def entry_lines(listed: list[Path], start: Path) -> list[str]:
    """Return the list's lines for some children.

    Arguments:
    * `listed` (`list[Path]`):
      The children, as `children()` gives them.
    * `start` (`Path`):
      The directory of the page holding the list.

    Returns:
    * (`list[str]`): one line per page or directory of pages.
    """
    lines: list[str] = []
    child: Path
    for child in listed:
        link: str = Path(os.path.relpath(child, start)).as_posix()
        shown: str = f"* [{escaped(first_heading(child))}]({link})"
        if child.name == README:
            shown = f"{shown} {size(child.parent)}".rstrip()
        elif child.name.endswith(".steps.md"):
            shown += " (tutorial)"
        lines.append(shown)
    return lines


def escaped(title: str) -> str:
    """Return a title with its brackets escaped, for a link's text.

    Arguments:
    * `title` (`str`):
      The title.

    Returns:
    * (`str`): `[` and `]` escaped.
    """
    return title.replace("[", r"\[").replace("]", r"\]")


def with_contents(
    readme: Path,
    text: str,
    contents: Contents = NO_CONTENTS,
    directory: Path | None = None,
) -> tuple[str, str]:
    """Return a page's text with its list made again.

    Arguments:
    * `readme` (`Path`):
      The page, most often a `README.md`.
    * `text` (`str`):
      Its text.
    * `contents` (`Contents`):
      The collection's settings (`schema.contents_of()`).
    * `directory` (`Path | None`):
      The directory listed; `None` for the page's own.

    Returns:
    * (`tuple[str, str]`): the new text (the old when nothing is to
      be done), and a problem (`""`: none), when the list was edited
      by hand or a comment is missing.
    """
    # The list, between the two comments.
    lines: list[str] = text.splitlines()
    where: Path = readme.parent if directory is None else directory
    items: list[str] = entry_lines(
        unlinked(readme, text, where)
        if contents.missing_only
        else children(where),
        readme.parent,
    )
    mark: str = f"<!-- Fingerprint: {fingerprint(items)} -->"
    block: list[str] = (
        [START, "", *items, "", mark, END] if items else [START, mark, END]
    )
    starts: list[int] = [i for i, line in enumerate(lines) if line == START]
    ends: list[int] = [i for i, line in enumerate(lines) if line == END]

    # No comments: put them after the title, if there is a list and
    # the collection wants one.
    if not starts and not ends:
        if not items or not contents.enable:
            return text, ""
        return after_title(text, block), ""

    # One of each, in order, and nothing written by hand between.
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return text, "its table of contents comments are not one pair"
    start: int = starts[0]
    end: int = ends[0]
    why: str = hand_edit(lines[start + 1 : end])
    if why:
        return text, f"its table of contents was edited by hand: {why}"
    new_lines: list[str] = [*lines[:start], *block, *lines[end + 1 :]]
    return "\n".join(new_lines) + "\n", ""


def fingerprint(items: list[str]) -> str:
    """Return a list's fingerprint (#c80a).

    Arguments:
    * `items` (`list[str]`):
      The list's lines, blank ones left out.

    Returns:
    * (`str`): the first 8 hex digits of their SHA-256.
    """
    joined: bytes = "\n".join(items).encode("utf-8")
    return hashlib.sha256(joined).hexdigest()[:8]


def hand_edit(old: list[str]) -> str:
    """Tell how an old list was edited by hand (`""`: it was not).

    Arguments:
    * `old` (`list[str]`):
      The lines between `START` and `END`.

    Returns:
    * (`str`): what shows the edit, or `""`.
    """
    # With a fingerprint as its last line, it must match.
    lines: list[str] = [line for line in old if line.strip()]
    mark: re.Match[str] | None = (
        FINGERPRINT.match(lines[-1]) if lines else None
    )
    if mark:
        if fingerprint(lines[:-1]) != mark[1]:
            return "it no longer matches its fingerprint"
        return ""

    # Without (written before #c80a): only lines the generator writes.
    line: str
    for line in lines:
        if not GENERATED_LINE.match(line):
            return repr(line)
    return ""


def after_title(text: str, block: list[str]) -> str:
    """Return a page with lines put just after its title.

    Arguments:
    * `text` (`str`):
      The page.
    * `block` (`list[str]`):
      The lines.

    Returns:
    * (`str`): the page, a blank line each side of them (at the top
      when it has no title).
    """
    lines: list[str] = text.splitlines()
    title: int = title_line(text)
    rest: list[str] = lines[title + 1 :]
    while rest and not rest[0].strip():
        rest.pop(0)
    new: list[str] = [*lines[: title + 1], "", *block, "", *rest]
    return "\n".join(new[1:] if title < 0 else new) + "\n"


def replaced(text: str, block: list[str]) -> str | None:
    """Return a page with the lines between two comments replaced.

    Arguments:
    * `text` (`str`):
      The page.
    * `block` (`list[str]`):
      The new lines, its first and last the two comments.

    Returns:
    * (`str | None`): the page; `None` when the comments are not
      both there, in order.
    """
    lines: list[str] = text.splitlines()
    if block[0] not in lines or block[-1] not in lines:
        return None
    start: int = lines.index(block[0])
    end: int = lines.index(block[-1])
    if end < start:
        return None
    lines[start : end + 1] = block
    return "\n".join(lines) + "\n"


def title_line(text: str) -> int:
    """Return the index of a page's first heading's line.

    Arguments:
    * `text` (`str`):
      The page.

    Returns:
    * (`int`): the index, from 0 (-1: no heading).
    """
    number: int
    line: str
    language: str
    for number, line, language in prose_lines(text):
        if not language and HEADING.match(line):
            return number - 1
    return -1
