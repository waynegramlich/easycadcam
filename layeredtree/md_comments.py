"""HTML comments taken out of a page before Qt shows it (`T.ge~4`
#s29).

Qt's Markdown reader drops only the first line of a comment written
over several lines, and shows the rest as text.  The comments are
found by `markdown-it`, the parser that makes the `.html`, so the
GUI's pages agree with it and with GitHub.
"""

import re
from pathlib import Path

from . import packages

# `markdown_it` is put on `sys.path` before it is imported.
packages.require("markdown_it")

# pylint: disable=wrong-import-position,wrong-import-order
from markdown_it import MarkdownIt  # noqa: E402
from markdown_it.token import Token  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# A page a test reads names the test (`T.ge~4` #s49):
# `<!-- Used by the test_views_gui test suite. -->`.
USED_BY: re.Pattern[str] = re.compile(
    r"<!--\s*Used by the (\w+) test suite\.\s*-->"
)


# Function `no_comments()`:
def no_comments(text: str) -> str:
    """Return a page with its comment blocks' lines left blank, so
    that every other line keeps its number.  Comments in code, or
    inside a paragraph, stay as written.

    Arguments:
    * `text` (`str`):
      The page.

    Returns:
    * (`str`): The page, without its comment blocks.
    """
    # The lines of each block that is a comment.
    tokens: list[Token] = MarkdownIt("commonmark").parse(text)
    gone: set[int] = set()
    token: Token
    for token in tokens:
        if (
            token.type == "html_block"
            and token.map is not None
            and token.content.lstrip().startswith("<!--")
        ):
            gone.update(range(token.map[0], token.map[1]))
    if not gone:
        return text

    # Each such line blank, its line end kept.
    lines: list[str] = text.splitlines(keepends=True)
    return "".join(
        ("\n" if line.endswith("\n") else "") if number in gone else line
        for number, line in enumerate(lines)
    )


# Function `used_by()`:
def used_by(top: Path) -> list[tuple[Path, str]]:
    """Return the tests that the pages under `top` say read them
    (`T.ge~4` #s49), so that a test renamed or gone is found.

    Arguments:
    * `top` (`Path`):
      The directory whose `.md` pages are read, every level.

    Returns:
    * (`list[tuple[Path, str]]`): Each page and the test module it
      names, in path order.
    """
    found: list[tuple[Path, str]] = []
    page: Path
    for page in sorted(top.rglob("*.md")):
        try:
            text: str = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        found.extend((page, name) for name in USED_BY.findall(text))
    return found
