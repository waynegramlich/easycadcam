"""Tests of finding words in pages by glob (`T.d~8` #S3)."""

import unittest
from pathlib import Path

from scraftcam.program import books
from scraftcam.program.page_search import (
    Glob,
    page_hits,
    shown_text,
    translate,
)


class GlobTest(unittest.TestCase):
    """`Glob`: `*`, `?`, `[abc]`, case, spaces, anywhere."""

    def found(self, glob: str, text: str) -> list[str]:
        """Return the matched words.

        Arguments:
        * `glob` (`str`): The glob.
        * `text` (`str`): The text.

        Returns:
        * (`list[str]`): What it matched, in order.
        """
        return [text[start:end] for start, end in Glob(glob).spans(text)]

    def test_bare_word(self) -> None:
        """A bare word matches anywhere, case ignored."""
        self.assertEqual(
            self.found("mill", "End Mill, milling"), ["Mill", "mill"]
        )

    def test_star(self) -> None:
        """`*` stays within a line, and takes the least."""
        self.assertEqual(
            self.found("e*d", "end, ended\nthe\nd"), ["end", "end", "ed"]
        )
        self.assertEqual(self.found("a*", "abc"), ["a"])
        self.assertEqual(self.found("*", "abc"), [])

    def test_question_and_class(self) -> None:
        """`?` is one character but a newline; `[...]` a class."""
        self.assertEqual(self.found("t?p", "tip top t\np"), ["tip", "top"])
        self.assertEqual(self.found("t[io]p", "tip tap top"), ["tip", "top"])
        self.assertEqual(self.found("t[!io]p", "tip tap"), ["tap"])
        self.assertEqual(self.found("a[b", "a[b"), ["a[b"])

    def test_literal(self) -> None:
        """Spaces and regular expression characters are literal."""
        self.assertEqual(
            self.found("end mill", "endmill end mill"), ["end mill"]
        )
        self.assertEqual(self.found("a.b", "axb a.b"), ["a.b"])
        self.assertEqual(self.found("(x)+", "(x)+ xx"), ["(x)+"])
        self.assertEqual(translate("^$"), r"\^\$")


class ShownTextTest(unittest.TestCase):
    """`shown_text()`: what the page shows, not its Markdown."""

    def test_markup_left_out(self) -> None:
        """No markup, link targets or comments; a line per block."""
        text: str = shown_text(
            "# The *Drill*\n\n"
            "<!-- hidden words -->\n\n"
            "A [jobber](tools/drill.md) **drill**.\n\n"
            "* one\n* two\n\n"
            "| D | OAL |\n|---|---|\n| 1 | 2 |\n"
        )
        self.assertEqual(
            text.splitlines(),
            ["The Drill", "A jobber drill.", "one", "two", "D\tOAL", "1\t2"],
        )

    def test_code_keeps_lines(self) -> None:
        """A code block's lines are its own."""
        self.assertEqual(
            shown_text("```\na = 1\n\nb = 2\n```\n").splitlines(),
            ["a = 1", "b = 2"],
        )

    def test_page_hits(self) -> None:
        """A real page is searched as shown; a missing one has none."""
        page: Path = books.DOCS / "guide" / "README.md"
        self.assertTrue(page_hits(Glob("guide"), page))
        self.assertFalse(page_hits(Glob("]("), page))
        self.assertEqual(page_hits(Glob("x"), Path("/no/such.md")), [])


if __name__ == "__main__":
    unittest.main()
