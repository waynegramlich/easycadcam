"""A node's page state, and the generated parts of pages (`T.d~8`
#c44, #c61, #L6): whether a page is written by hand, its document
icon, and the comments that mark a part generated from the software.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import application, doc_contents
from .doc_check import prose_lines

# The comments around the generated part.
START: str = "<!-- Generated from the software starts here. -->"
END: str = "<!-- Generated from the software ends here. -->"

# HTML comments, left out when looking for hand-written text.
COMMENT: re.Pattern[str] = re.compile(r"<!--.*?-->", re.DOTALL)


def cell(text: str) -> str:
    """Return Markdown made fit for one table cell.

    Arguments:
    * `text` (`str`):
      The Markdown.

    Returns:
    * (`str`): on one line, its `|` escaped.
    """
    return " ".join(text.split()).replace("|", r"\|")


def is_written(text: str) -> bool:
    """Tell whether a page has text written by hand (#c44).

    Arguments:
    * `text` (`str`):
      The page.

    Returns:
    * (`bool`): True when, without its first heading, its generated
      part, its table of contents and comments, anything is left.
    """
    # Cut the generated parts out, then the title and comments.
    lines: list[str] = without_generated(text).splitlines()
    title: int = doc_contents.title_line("\n".join(lines))
    if title >= 0:
        del lines[title]
    rest: str = COMMENT.sub("", "\n".join(lines))
    return any(line.strip() for _, line, _ in prose_lines(rest))


def without_generated(text: str) -> str:
    """Return a page without its generated parts: the part made from
    the software and the table of contents (`T.d~8` #e21.1).

    Arguments:
    * `text` (`str`):
      The page.

    Returns:
    * (`str`): the rest, its lines joined by newlines.
    """
    lines: list[str] = text.splitlines()
    start: str
    end: str
    for start, end in ((START, END), (doc_contents.START, doc_contents.END)):
        if start in lines and end in lines:
            first: int = lines.index(start)
            last: int = lines.index(end)
            if first < last:
                del lines[first : last + 1]
    return "\n".join(lines)


@dataclass(frozen=True, slots=True)
class PageState:
    """What a tree node's document icon shows (#c61).

    Attributes:
    * `page` (`Path`):
      The node's page (`node_page()`), which may not exist.
    * `written` (`bool`):
      Whether it has hand-written text (`is_written()`): three
      lines, else a red "?".
    * `ours` (`bool`):
      Whether it ships with the application (read only, a closed lock),
      else the user's (an open lock).

    Constructor:
    * `PageState(page, written, ours)`
    """

    # Constructor arguments:
    page: Path = field(init=True)
    written: bool = field(init=True)
    ours: bool = field(init=True)


def plain_page_state(page: Path) -> PageState:
    """Return what the icon of a node outside every shop shows: the
    root, Shops, the Guide's pages (`T.d~8` #L6).

    Arguments:
    * `page` (`Path`):
      The node's page.

    Returns:
    * (`PageState`): it, written or not, ours (read only) or the
      user's.
    """
    try:
        written: bool = is_written(page.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        written = False
    return PageState(
        page, written, bool(application.current().read_only(page))
    )


def icon_svg(state: PageState, *, small: bool = False) -> str:
    """Return the document icon for a node, our own SVG (#c61).

    A page, 16 by 16, its top right corner folded over (a grey
    triangle, #c85a): three lines when written, else a red "?"; a
    lock at the bottom left, shut for ours, open for the user's.
    Every mark is a path (Qt draws them all).

    Arguments:
    * `state` (`PageState`):
      What to show.
    * `small` (`bool`):
      True for a tab's icon, drawn about 9 pixels high (`T.d~8`
      #g26): two lines, not three, and the lock at half its size, so
      that neither blurs into a smudge.

    Returns:
    * (`str`): the SVG.
    """
    # The page with its top right corner folded over, then its
    # marks, then the lock at the bottom left (#c85a).
    lines: str = "M6 7.5h6M6 11.5h4" if small else "M6 7.5h6M6 9.5h6M6 11.5h4"
    marks: str = (
        f'<path d="{lines}" stroke="#555" stroke-width="1" fill="none"/>'
        if state.written
        else '<path d="M7.2 7a1.8 1.8 0 1 1 2.6 1.6c-.6.3-.9.7-.9 1.4M8.9 '
        '12.1v.6" stroke="#d00" stroke-width="1.3" fill="none" '
        'stroke-linecap="round"/>'
    )
    shackle: str = (
        "M1.75 12.5v-1.25a1.25 1.25 0 0 1 2.5 0v1.25"
        if state.ours
        else "M1.75 12.5v-1.25a1.25 1.25 0 0 1 2.5 0v-.75"
    )
    # The lock, halved about the bottom left corner when small.
    halved: str = ' transform="translate(0 8) scale(.5)"' if small else ""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        'viewBox="0 0 16 16">'
        '<path d="M3.5 .5h7l4 4v11h-11z" fill="white" stroke="#555"/>'
        '<path d="M10.5 .5v4h4z" fill="#999" stroke="#555" '
        'stroke-linejoin="round"/>'
        f"{marks}"
        f"<g{halved}>"
        f'<path d="{shackle}" fill="none" stroke="#333" '
        'stroke-width="1"/>'
        '<path d="M.5 12.5h5v3h-5z" fill="#333"/>'
        "</g></svg>"
    )
