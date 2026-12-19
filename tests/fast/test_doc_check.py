"""Tests for `layeredtree.doc_check`: the documents' checker (#944)."""

import unittest
from pathlib import Path

from layeredtree import doc_check
from tests.scratch_dir import ScratchDirTest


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


class TestCheck(ScratchDirTest):
    """Links, images, syntax and books, in a scratch directory."""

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
            "`[^1]` and `<div>` as code are fine.\n"
            "Inline <b>bold</b>, an <!-- inline comment --> and "
            "<https://example.com>.\n",
        )
        self.assertEqual(
            self.messages(page),
            [
                "page.md:1: a footnote: GitHub only",
                "page.md:2: an alert: GitHub only",
                "page.md:3: math: GitHub only",
                "page.md:4: an HTML block",
                "page.md:6: `mermaid` code: GitHub only",
                "page.md:10: inline HTML",
            ],
        )

    def test_orders(self) -> None:
        """A stale `_order.toml` is found, below the top too."""
        self.write("README.md", "# Top\n")
        self.write("guide/_order.toml", 'first = ["gone.md"]\n')
        self.assertEqual(
            [
                f"{problem.path.relative_to(self.top).as_posix()}: "
                f"{problem.message}"
                for problem in doc_check.check([self.top])
            ],
            ["guide/_order.toml: `gone.md` is not there (stale)"],
        )

    def test_names(self) -> None:
        """Capitals, `-` and case-only twins are refused (#a73); a
        directory may have capitals, as a user names one (#D16)."""
        self.write("README.md", "# Top\n")
        self.write("SUMMARY.md", "* [Top](README.md)\n")
        self.write("good_name.md", "# Good\n")
        self.write("Bad.md", "# Bad\n")
        self.write("bad-name.md", "# Bad\n")
        self.write("Sub/page.md", "# Page\n")
        self.write("Bad-Dir/page.md", "# Page\n")
        self.write("_Under/page.md", "# Page\n")
        self.write("other/inner/Old_Page.md", "# Old\n")
        self.write("good.svg", "<svg/>\n")
        self.write(".#good_name.md", "lock\n")
        self.write("SOURCE.toml", 'format = "1.0"\nflavor = "guide"\n')
        problems: list[str] = [
            f"{problem.path.relative_to(self.top).as_posix()}: "
            f"{problem.message}"
            for problem in doc_check.name_problems(self.top)
        ]
        self.assertEqual(
            problems,
            [
                "Bad-Dir: not lower case with `_` (#a73)",
                "Bad.md: not lower case with `_` (#a73)",
                "_Under: not lower case with `_` (#a73)",
                "bad-name.md: not lower case with `_` (#a73)",
                "other/inner/Old_Page.md: not lower case with `_` (#a73)",
            ],
        )

    def test_case_twins(self) -> None:
        """Two names differing only in case are refused (#a73)."""
        self.write("page.md", "# Page\n")
        if (self.top / "PAGE.md").exists():
            self.skipTest("this file system ignores case")
        self.write("Page.md", "# Page\n")
        self.assertIn(
            "page.md: differs from `Page.md` only in case",
            [
                f"{problem.path.name}: {problem.message}"
                for problem in doc_check.name_problems(self.top)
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


if __name__ == "__main__":
    unittest.main()
