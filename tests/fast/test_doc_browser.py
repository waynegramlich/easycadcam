"""Tests of `overlay_tree_gui.doc_browser`: a page in the user's browser
(`T.d~8` #D13, #c78)."""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui import doc_browser
from overlay_tree_gui.overrides import override


class BrowserFileTest(unittest.TestCase):
    """Pages opened where they are, or copied out of hiding."""

    @override
    def setUp(self) -> None:
        """A shop under a hidden directory, a docs tree, and a place
        to copy to."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.top: Path = top.resolve()
        self.shop: Path = self.top / ".hidden" / "garage"
        (self.shop / "tools" / "drill").mkdir(parents=True)
        (self.shop / "shop.toml").write_text('name = "Garage"\n')
        self.page: Path = self.shop / "tools" / "drill" / "plain.md"
        self.page.write_text("# Plain\n")
        self.page.with_suffix(".html").write_text("<p>Plain</p>")
        (self.shop / "tools" / "drill" / "plain.svg").write_text("<svg/>")
        (self.shop / "tools" / "drill" / "plain.toml").write_text("")
        (self.shop / ".git").mkdir()
        (self.shop / ".git" / "x.html").write_text("")
        self.docs: Path = self.top / "docs"
        (self.docs / "shop").mkdir(parents=True)
        self.visible: Path = self.top / "visible"

    def test_hidden_tree_copied(self) -> None:
        """A hidden shop's pages and drawings are copied, at their
        places; its own hidden directories and other files are not."""
        opened: Path = doc_browser.browser_file(
            self.page, self.docs, visible=self.visible
        )
        self.assertEqual(
            opened, self.visible / "garage/tools/drill/plain.html"
        )
        self.assertEqual(opened.read_text(), "<p>Plain</p>")
        self.assertEqual(
            sorted(
                path.relative_to(self.visible).as_posix()
                for path in self.visible.rglob("*")
                if path.is_file()
            ),
            [
                "garage/tools/drill/plain.html",
                "garage/tools/drill/plain.svg",
            ],
        )

    def test_visible_page_opened_in_place(self) -> None:
        """A page whose path is not hidden is opened where it is."""
        page: Path = self.docs / "shop" / "README.md"
        page.with_suffix(".html").write_text("<p>Shop</p>")
        self.assertEqual(
            doc_browser.browser_file(page, self.docs, visible=self.visible),
            page.with_suffix(".html"),
        )
        self.assertFalse(self.visible.exists())

    def test_tree_and_problem(self) -> None:
        """A page's tree is `docs/`, its shop, or its directory; a page
        with no `.html` says so."""
        self.assertEqual(
            doc_browser.tree_of(self.docs / "a.md", self.docs), self.docs
        )
        self.assertEqual(doc_browser.tree_of(self.page, self.docs), self.shop)
        self.assertEqual(
            doc_browser.tree_of(self.top / "b.md", self.docs), self.top
        )
        self.assertEqual(doc_browser.browser_problem(self.page), "")
        self.assertIn(
            "not made yet",
            doc_browser.browser_problem(self.docs / "missing.md"),
        )
        self.assertTrue(doc_browser.is_hidden(self.page))
        self.assertFalse(doc_browser.is_hidden(self.docs / "a.md"))


if __name__ == "__main__":
    unittest.main()
