"""What the GUI serves to a browser follows the sources switched on,
and Preview follows links between sources (`T.d~3` #S4, #S5)."""

import unittest

import layeredtree
from layeredtree import doc_server, neighbor_links, neighbor_pages
from layeredtree.gui import window
from layeredtree.gui.acting import ActingTest
from layeredtree.overrides import override
from tests import FROZEN_GUIDE, qt_app


class ServedSourcesTest(ActingTest):
    """The example tree's window, its workspace kept in a scratch
    home."""

    @override
    def setUp(self) -> None:
        """The example tree, and what Pat shares, in a window."""
        self.top: window.Window
        _, self.top, _, _ = qt_app.pat_tree(self)

    def test_switched(self) -> None:
        """A source is served while it is switched on; one's notes
        never are."""
        page: str = "/gui_guide/README.html"
        self.assertEqual(self.status(page), 200)
        self.act("source_switch", name="gui_guide", shown=False)
        self.assertEqual(self.status(page), 404)
        self.assertIn(
            "switched on",
            doc_server.page_problem(FROZEN_GUIDE / "README.md"),
        )
        self.act("source_switch", name="gui_guide", shown=True)
        self.assertEqual(self.status(page), 200)
        names: list[str] = [name for name, _top in doc_server.SITE[0].sources]
        self.assertIn("example_tree", names)
        self.assertNotIn("notes", names)

    def status(self, path: str) -> int:
        """Return how a request is answered now."""
        return doc_server.answer(path, doc_server.SITE[0]).status

    def test_preview_link(self) -> None:
        """A long link clicked in the Preview shows the page here, its
        node selected."""
        self.assertEqual(layeredtree.GUIDE, FROZEN_GUIDE)
        url: str = neighbor_links.published(FROZEN_GUIDE).url
        self.assertIn(url, neighbor_pages.sources_here())
        shown: object = self.act(
            "preview_link", href=f"{url}/using/README.md"
        ).result
        self.assertEqual(
            shown,
            {
                "node": str(FROZEN_GUIDE / "using"),
                "page": str(FROZEN_GUIDE / "using" / "README.md"),
            },
        )


if __name__ == "__main__":
    unittest.main()
