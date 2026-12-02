"""The table of contents in each directory's `README.md` (`T.d~8`
#c67, #c68, #c73).

Near the front of each directory's `README.md`, between `START` and
`END`, a generated list of what is in the directory, two levels
deep, in `dir_order`'s order: a page by its title, a directory by its
`README.md`'s title and its size, "Tools (3 sections, 12 pages)",
with what is in it one level further in.

Where the two comments are, the list between them is made again;
where they are not, they are put just after the page's title (only
when there is something to list).  A list edited by hand (a line
that is not one the generator writes) is refused, never overwritten.
"""

import re
from pathlib import Path

from .dir_order import editors_own, ordered
from .doc_check import CONTENTS, HEADING, heading_text, prose_lines

# The comments around the list.
START: str = "<!-- Auto generated table of contents starts here. -->"
END: str = "<!-- Auto generated table of contents ends here. -->"

# A directory's own page.
README: str = "README.md"

# A line the generator writes (or a blank one).
GENERATED_LINE: re.Pattern[str] = re.compile(
    r"^((  )?\* \[.*\]\([^)\s]+\)( \(\d+ sections?, \d+ pages?\)"
    r"| \(\d+ pages?\))?)?$"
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
    * (`bool`): True when some `.md` is in it.
    """
    return any(not editors_own(page) for page in directory.rglob("*.md"))


def size(directory: Path) -> str:
    """Return a directory's size as the list shows it.

    Arguments:
    * `directory` (`Path`):
      The directory.

    Returns:
    * (`str`): "(3 sections, 12 pages)", or "(12 pages)" without
      sections: sections are directories of pages below it; pages
      its `.md` files but `README.md` and `SUMMARY.md`.
    """
    # Count everything below.
    pages: int = sum(1 for path in directory.rglob("*.md") if is_page(path))
    sections: int = sum(
        1
        for path in directory.rglob("*")
        if path.is_dir() and not editors_own(path) and has_pages(path)
    )
    page_words: str = f"{pages} page" + ("" if pages == 1 else "s")
    if not sections:
        return f"({page_words})"
    section_words: str = f"{sections} section" + ("" if sections == 1 else "s")
    return f"({section_words}, {page_words})"


def entry_lines(directory: Path, depth: int) -> list[str]:
    """Return the list's lines for a directory's entries.

    Arguments:
    * `directory` (`Path`):
      The directory whose `README.md` holds the list.
    * `depth` (`int`):
      0 for its own entries; 1 for those of a directory in it
      (indented, and not followed further).

    Returns:
    * (`list[str]`): one line per page or directory of pages.
    """
    # A directory without a `README.md` is left out (`docs_html`
    # refuses it anyway).
    lines: list[str] = []
    indent: str = "  " * depth
    top: Path = directory if depth == 0 else directory.parent
    entry: Path
    for entry in ordered(directory).entries:
        link: str = entry.relative_to(top).as_posix()
        if entry.is_dir():
            readme: Path = entry / README
            if not has_pages(entry) or not readme.is_file():
                continue
            title: str = escaped(first_heading(readme))
            lines.append(f"{indent}* [{title}]({link}/{README}) {size(entry)}")
            if depth == 0:
                lines.extend(entry_lines(entry, 1))
        elif is_page(entry):
            lines.append(
                f"{indent}* [{escaped(first_heading(entry))}]({link})"
            )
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


def with_contents(readme: Path, text: str) -> tuple[str, str]:
    """Return a `README.md`'s text with its list made again.

    Arguments:
    * `readme` (`Path`):
      The `README.md`; its directory is listed.
    * `text` (`str`):
      Its text.

    Returns:
    * (`tuple[str, str]`): the new text (the old when nothing is to
      be done), and a problem (`""`: none), when the list was edited
      by hand or a comment is missing.
    """
    # The list, between the two comments.
    lines: list[str] = text.splitlines()
    items: list[str] = entry_lines(readme.parent, 0)
    block: list[str] = [START, "", *items, "", END] if items else [START, END]
    starts: list[int] = [i for i, line in enumerate(lines) if line == START]
    ends: list[int] = [i for i, line in enumerate(lines) if line == END]

    # No comments: put them after the title, if there is a list.
    if not starts and not ends:
        if not items:
            return text, ""
        title: int = title_line(text)
        rest: list[str] = lines[title + 1 :]
        while rest and not rest[0].strip():
            rest.pop(0)
        new: list[str] = [*lines[: title + 1], "", *block, "", *rest]
        if title < 0:
            new = new[1:]
        return "\n".join(new) + "\n", ""

    # One of each, in order, and nothing written by hand between.
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return text, "its table of contents comments are not one pair"
    start: int = starts[0]
    end: int = ends[0]
    line: str
    for line in lines[start + 1 : end]:
        if not GENERATED_LINE.match(line):
            return text, f"its table of contents was edited by hand: {line!r}"
    new_lines: list[str] = [*lines[:start], *block, *lines[end + 1 :]]
    return "\n".join(new_lines) + "\n", ""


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
