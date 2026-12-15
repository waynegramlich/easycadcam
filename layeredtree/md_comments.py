"""HTML comments taken out of a page before Qt shows it (`T.ge~4`
#s29).

Qt's Markdown reader drops only the first line of a comment written
over several lines, and shows the rest as text.  The comments are
found by `markdown-it`, the parser that makes the `.html`, so the
GUI's pages agree with it and with GitHub.
"""

from . import packages

# `markdown_it` is put on `sys.path` before it is imported.
packages.require("markdown_it")

# pylint: disable=wrong-import-position,wrong-import-order
from markdown_it import MarkdownIt  # noqa: E402
from markdown_it.token import Token  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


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
