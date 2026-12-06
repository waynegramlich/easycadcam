"""Tests that pages reflow as their view is resized (`T.d~8` #e48).

Run alone with `python3 -m unittest tests.qt.test_reflow`: the page
viewer's row of buttons wraps onto more lines when narrow, so that
the page itself always fits its view, with no sideways scrolling.
"""

import unittest
from pathlib import Path

from scraftcam.program import books
from scraftcam.program.gui.doc_viewer import DocView
from tests import qt_app

# The widths tried, widest first, and how narrow a view may go.
WIDTHS: tuple[int, ...] = (900, 500, 350)
NARROWEST: int = 300

# A page with long paragraphs and nested lists, as written by hand.
PAGE: Path = books.DOCS / "guide" / "basics.md"


class ReflowTest(unittest.TestCase):
    """A page in its viewer, at several widths."""

    def test_page_fits_its_view(self) -> None:
        """At each width the text fills the view and never scrolls
        sideways; the buttons take more lines instead."""
        view: DocView = DocView(PAGE)
        self.addCleanup(view.deleteLater)
        self.assertLess(view.minimumSizeHint().width(), NARROWEST)
        tops: list[int] = []
        width: int
        for width in WIDTHS:
            view.resize(width, 600)
            view.show()
            qt_app.process_events()
            viewport: int = view.browser.viewport().width()
            self.assertGreater(viewport, width - 40, width)
            self.assertLessEqual(viewport, width, width)
            self.assertLessEqual(
                view.browser.document().size().width(), viewport + 1, width
            )
            self.assertEqual(
                view.browser.horizontalScrollBar().maximum(), 0, width
            )
            tops.append(view.browser.y())
        self.assertLess(tops[0], tops[-1])  # The buttons wrapped.


if __name__ == "__main__":
    unittest.main()
