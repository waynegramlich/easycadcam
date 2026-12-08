"""Tests for `overlay_tree_gui.books`: chapters and their order (#954)."""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui import books, doc_check
from overlay_tree_gui.overrides import override


def write_book(top: Path) -> Path:
    """Write a book: two chapters, one nested, and an inner book."""
    pages: dict[str, str] = {
        "SUMMARY.md": (
            "# The `Book`\n\n"
            "* [One](one.md)\n"
            "  * [One A](one_a.md)\n"
            "* [Inner](inner/SUMMARY.md)\n"
            "* [Web](https://example.com)\n"
            "* [Missing](missing.md)\n"
        ),
        "one.md": "# One\n",
        "one_a.md": "# One A\n",
        "inner/SUMMARY.md": "# Inner\n\n* [Two](two.md)\n",
        "inner/two.md": "# Two\n",
    }
    name: str
    text: str
    for name, text in pages.items():
        path: Path = top / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return top / "SUMMARY.md"


class BooksTest(unittest.TestCase):
    """A book's title, chapters, order and neighbours."""

    @override
    def setUp(self) -> None:
        """Write a book in a scratch directory."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch).resolve()
        self.contents: Path = write_book(self.top)

    def test_chapters(self) -> None:
        """The title, and the chapters nested as listed; links to the
        web and to missing files are left out."""
        self.assertEqual(books.title(self.contents), "The Book")
        found: list[books.Chapter] = books.chapters(self.contents)
        self.assertEqual(
            [chapter.title for chapter in found], ["One", "Inner"]
        )
        self.assertEqual(
            [child.title for child in found[0].children], ["One A"]
        )

    def test_prefix_chapter(self) -> None:
        """mdBook's prefix chapter, a link alone on its line before the
        list, is the first chapter (`T.d~8` #S7)."""
        text: str = self.contents.read_text(encoding="utf-8")
        self.contents.write_text(
            text.replace(
                "* [One](one.md)", "[One](one.md)\n\n* [Two](one_a.md)"
            ),
            encoding="utf-8",
            newline="\n",
        )
        self.assertEqual(
            [chapter.title for chapter in books.chapters(self.contents)],
            ["One", "Two", "Inner"],
        )

    def test_place(self) -> None:
        """Prev, Next and Up in reading order; an inner book's page
        belongs to the inner book; a page in no book has none."""
        one_a: books.Place | None = books.place(self.top / "one_a.md")
        assert one_a is not None
        self.assertEqual(one_a.previous, self.top / "one.md")
        self.assertEqual(one_a.following, self.top / "inner" / "SUMMARY.md")
        self.assertEqual(one_a.up, self.top / "one.md")
        home: books.Place | None = books.place(self.contents)
        assert home is not None
        self.assertEqual(
            (home.previous, home.following, home.up),
            (None, self.top / "one.md", None),
        )
        two: books.Place | None = books.place(self.top / "inner" / "two.md")
        assert two is not None
        self.assertEqual(two.contents, self.top / "inner" / "SUMMARY.md")
        (self.top / "alone.md").write_text(
            "# Alone\n", encoding="utf-8", newline="\n"
        )
        self.assertIsNone(books.place(self.top / "alone.md"))

    def test_guide(self) -> None:
        """The shipped Guide has chapters and passes the checker."""
        self.assertTrue(books.chapters(books.GUIDE))
        self.assertEqual(doc_check.check([books.GUIDE.parent]), [])


if __name__ == "__main__":
    unittest.main()
