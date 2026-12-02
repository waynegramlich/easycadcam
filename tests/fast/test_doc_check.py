"""Tests for `scraftcam.doc_check`: the documents' checker (#944)."""

import tempfile
import unittest
from pathlib import Path

from scraftcam import doc_check


class TestAnchors(unittest.TestCase):
    """Headings' anchors, by GitHub's rule."""

    def test_rule(self) -> None:
        """Lower case, punctuation gone, spaces `-`, repeats numbered."""
        text: str = (
            "# The `Drill` Kind\n"
            "## Speeds & Feeds (HSS)\n"
            "## snake_case-name\n"
            "## Notes\n"
            "## Notes\n"
            "Setext Heading\n"
            "==============\n"
            "```\n"
            "# not a heading\n"
            "```\n"
            "* a list item\n"
            "---\n"
        )
        self.assertEqual(
            doc_check.anchors(text),
            [
                "the-drill-kind",
                "speeds--feeds-hss",
                "snake_case-name",
                "notes",
                "notes-1",
                "setext-heading",
            ],
        )

    def test_shipped_documents_clean(self) -> None:
        """The shipped documents have no problems."""
        problems: list[doc_check.Problem] = doc_check.check(
            [doc_check.TOP / name for name in doc_check.DOCUMENTS]
        )
        self.assertEqual([str(problem) for problem in problems], [])


class TestCheck(unittest.TestCase):
    """Links, images, syntax and books, in a scratch directory."""

    def setUp(self) -> None:
        """Make a scratch directory, removed after each test."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def write(self, name: str, text: str) -> Path:
        """Write a scratch file and return its path."""
        path: Path = self.top / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def messages(self, *paths: Path) -> list[str]:
        """Return the problems' `LINE: MESSAGE` parts."""
        return [
            f"{problem.path.name}:{problem.line}: {problem.message}"
            for problem in doc_check.check(list(paths))
        ]

    def test_links(self) -> None:
        """Missing files and headings are found; URLs are not read."""
        self.write("other.md", "# Other Page\n")
        self.write("drill.svg", "<svg/>\n")
        page: Path = self.write(
            "page.md",
            "# Top\n"
            "[ok](other.md#other-page) [ok](#top) "
            "[web](https://example.com)\n"
            "[bad](missing.md) [bad](other.md#nowhere) [bad](#nowhere)\n"
            "![ok](drill.svg) ![png](drill.png) "
            "![web](https://example.com/a.svg)\n"
            "`[code](missing.md)`\n"
            "```\n"
            "[fenced](missing.md)\n"
            "```\n",
        )
        self.assertEqual(
            self.messages(page),
            [
                "page.md:3: `#nowhere`: no such heading",
                "page.md:3: `missing.md`: no such file",
                "page.md:3: `other.md#nowhere`: no such heading",
                "page.md:4: `drill.png`: no such file",
                "page.md:4: `drill.png`: not an `.svg`",
                "page.md:4: `https://example.com/a.svg`: not a local image",
            ],
        )

    def test_github_only(self) -> None:
        """Footnotes, alerts, math, mermaid and HTML blocks are found."""
        page: Path = self.write(
            "page.md",
            "Text[^1].\n"
            "> [!NOTE]\n"
            "$$x^2$$\n"
            "<div>\n"
            "<!-- do: click -->\n"
            "```mermaid\n"
            "graph\n"
            "```\n"
            "`[^1]` and `<div>` as code are fine.\n",
        )
        self.assertEqual(
            self.messages(page),
            [
                "page.md:1: a footnote: GitHub only",
                "page.md:2: an alert: GitHub only",
                "page.md:3: math: GitHub only",
                "page.md:4: an HTML block",
                "page.md:6: `mermaid` code: GitHub only",
            ],
        )

    def test_book(self) -> None:
        """Each chapter is listed once; an inner book by its contents."""
        self.write("book/one.md", "# One\n")
        self.write("book/two.md", "# Two\n")
        self.write("book/three.md", "# Three\n")
        self.write("book/inner/SUMMARY.md", "* [Four](four.md)\n")
        self.write("book/inner/four.md", "# Four\n")
        contents: Path = self.write(
            "book/SUMMARY.md",
            "* [One](one.md)\n"
            "  * [Two](two.md)\n"
            "* [One again](one.md#one)\n"
            "* [Inner](inner/SUMMARY.md)\n",
        )
        self.assertEqual(
            self.messages(contents),
            [
                "SUMMARY.md:0: `one.md` listed 2 times",
                "SUMMARY.md:0: `three.md` not listed",
            ],
        )

    def test_long_pages(self) -> None:
        """A page over `MOST_LINES` lines is noted, not a problem."""
        most: int = doc_check.MOST_LINES
        short: Path = self.write("short.md", "# Short\n" * most)
        long: Path = self.write("long.md", "# Long\n" * (most + 1))
        notes: list[doc_check.Problem] = doc_check.long_pages([self.top])
        self.assertEqual([note.path for note in notes], [long])
        self.assertEqual(notes[0].message, f"{most + 1} lines, over {most}")
        self.assertNotIn(short, [note.path for note in notes])


class EditorFilesTest(unittest.TestCase):
    """An editor's lock and backup files are not pages (#a70)."""

    def test_editors_own(self) -> None:
        """Hidden files, `NAME~` and `#NAME#` are left out."""
        for name in (".#basics.md", "basics.md~", "#basics.md#"):
            self.assertTrue(doc_check.editors_own(Path(name)), name)
        self.assertFalse(doc_check.editors_own(Path("basics.md")))


if __name__ == "__main__":
    unittest.main()
