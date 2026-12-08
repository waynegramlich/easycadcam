"""Finding words in pages, by glob (`T.d~8` #S3, #d99.1, #e22.1).

A search is a glob, never a regular expression:

* `*` stands for any run of characters within a line, `?` for one;
* `[abc]` for one of those characters, `[!abc]` for one not;
* everything else stands for itself, spaces too; case is ignored.

A glob matches anywhere in a line (a bare word finds itself inside
longer words).  Pages are searched as they are shown, not as their
Markdown is written: no `**`, no link targets, no comments
(`shown_text()`).  There is no index: each search scans the pages
(#e02.1).  Notes' words are found with the same matcher (#S5).
"""

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

from . import packages
from .overrides import override

# `markdown_it` is put on `sys.path` before it is imported.
packages.require("markdown_it")

# pylint: disable=wrong-import-position,wrong-import-order
from markdown_it import MarkdownIt  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The HTML elements that end a line of shown text.
BLOCKS: frozenset[str] = frozenset(
    {
        "p",
        "li",
        "tr",
        "br",
        "hr",
        "pre",
        "blockquote",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "table",
        "ul",
        "ol",
    }
)

# The HTML elements whose cells are set apart by a tab.
CELLS: frozenset[str] = frozenset({"td", "th"})


# Class `Glob`:
@dataclass(frozen=True, slots=True)
class Glob:
    """A search glob, made into the regular expression it means.

    Attributes:
    * `text` (`str`):
      The glob as typed.
    * `pattern` (`re.Pattern[str]`):
      What it means, case ignored.

    Constructor:
    * `Glob(text)`
    """

    # Constructor arguments:
    text: str = field(init=True)

    # Remaining attributes (alphabetized):
    pattern: re.Pattern[str] = field(init=False, default=re.compile(""))

    def __post_init__(self) -> None:
        """Make the regular expression."""
        object.__setattr__(
            self, "pattern", re.compile(translate(self.text), re.IGNORECASE)
        )

    def spans(self, text: str) -> list[tuple[int, int]]:
        """Return where the glob matches in a text, never empty.

        Arguments:
        * `text` (`str`): The text.

        Returns:
        * (`list[tuple[int, int]]`): Each match's start and end, in
          order, none overlapping.
        """
        if not self.text.strip("*"):
            return []  # Only stars: nothing to look for.
        return [
            match.span()
            for match in self.pattern.finditer(text)
            if match.end() > match.start()
        ]


# Function `translate()`:
def translate(glob: str) -> str:
    """Return the regular expression a glob means.

    Arguments:
    * `glob` (`str`): The glob.

    Returns:
    * (`str`): The expression: `*` lazily within a line, `?` one
      character but a newline, `[...]` a class (`[!...]` negated),
      the rest literal.  An unclosed `[` is literal.  Stars at the
      ends are dropped: a glob matches anywhere already.
    """
    glob = glob.strip("*")
    parts: list[str] = []
    index: int = 0
    while index < len(glob):
        char: str = glob[index]
        index += 1
        match char:
            case "*":
                parts.append(r"[^\n]*?")
            case "?":
                parts.append(r"[^\n]")
            case "[":
                close: int = glob.find("]", index + 1)
                if close < 0:
                    parts.append(re.escape(char))
                    continue
                inside: str = glob[index:close]
                index = close + 1
                negated: bool = inside.startswith("!")
                body: str = inside[1:] if negated else inside
                escaped: str = "".join(
                    "\\" + each if each in "\\^]" else each for each in body
                )
                parts.append(f"[^{escaped}\\n]" if negated else f"[{escaped}]")
            case _:
                parts.append(re.escape(char))
    return "".join(parts)


# Class `_TextMaker`:
class _TextMaker(HTMLParser):
    """Gathers the text an HTML page shows, line by line.

    Attributes:
    * `pieces` (`list[str]`):
      The text so far.
    * `in_code` (`int`):
      How many `<pre>` elements the text is in.
    """

    def __init__(self) -> None:
        """Start with no text."""
        super().__init__(convert_charrefs=True)
        self.pieces: list[str] = []
        self.in_code: int = 0

    @override
    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        """Start a cell after a tab; an image shows its words.

        Arguments:
        * `tag` (`str`): The element.
        * `attrs` (`list[tuple[str, str | None]]`): Its attributes.
        """
        if tag in CELLS and self.pieces and self.pieces[-1] != "\n":
            self.pieces.append("\t")
        if tag in BLOCKS:
            self.newline()
        if tag == "pre":
            self.in_code += 1

    @override
    def handle_endtag(self, tag: str) -> None:
        """End a line after a block.

        Arguments:
        * `tag` (`str`): The element.
        """
        if tag in BLOCKS:
            self.newline()
        if tag == "pre":
            self.in_code = max(0, self.in_code - 1)

    @override
    def handle_data(self, data: str) -> None:
        """Keep shown text; the line breaks between elements are not
        shown, but code keeps its lines.

        Arguments:
        * `data` (`str`): The text.
        """
        if self.in_code or not data.isspace() or "\n" not in data:
            self.pieces.append(data)

    def newline(self) -> None:
        """End the line, unless it is ended."""
        if self.pieces and not self.pieces[-1].endswith("\n"):
            self.pieces.append("\n")


# Function `shown_text()`:
def shown_text(markdown: str) -> str:
    """Return the text a page shows: its Markdown rendered, the markup,
    link targets and comments left out.

    Arguments:
    * `markdown` (`str`): The page's Markdown.

    Returns:
    * (`str`): Its text, a line per paragraph, item, heading or table
      row (cells apart by tabs; code keeps its lines).
    """
    html: str = MarkdownIt("commonmark").enable("table").render(markdown)
    maker: _TextMaker = _TextMaker()
    maker.feed(html)
    maker.close()
    lines: list[str] = [
        line.rstrip() for line in "".join(maker.pieces).splitlines()
    ]
    return "\n".join(line for line in lines if line.strip())


# Function `page_hits()`:
def page_hits(glob: Glob, page: Path) -> list[tuple[int, int]]:
    """Return where a glob matches in a page as shown.

    Arguments:
    * `glob` (`Glob`): The search.
    * `page` (`Path`): The page (`.md`).

    Returns:
    * (`list[tuple[int, int]]`): The spans in `shown_text()`; none
      when the page can not be read.
    """
    try:
        markdown: str = page.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return glob.spans(shown_text(markdown))
