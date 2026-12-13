"""The Views section of the tree: the active view, its filters, the
marks and the Important switch (`T.g~6` #S5, #k51-#k64).

Run alone with `python3 -m unittest tests.qt.test_views_gui`.
"""

import unittest
from unittest import mock

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QTextBrowser, QTreeWidgetItem

from easycadcam.program import places
from easycadcam.tests import qt_app
from layeredtree import GUIDE, filters
from layeredtree.gui import (
    window,
    window_exposed,
)
from layeredtree.gui.tree import ROOT_PATH, Node


class DocumentationTest(unittest.TestCase):
    """The first start's view: only `layeredtree`'s guide, its front
    page open (`T.ge~4` #m92)."""

    def test_first_start(self) -> None:
        """The program's first view is Documentation (the Qt tests keep
        Tidy, `tests/qt/__init__.py`): both guides shown (each marked
        `documentation`, `T.ge~4` #o23a), every other layer hidden
        whole, saying so; Preview ticked, the front page in it."""
        self.assertEqual(filters.DOCUMENTATION, "Documentation")
        with mock.patch.object(window, "FIRST_VIEW", "Documentation"):
            top: window.Window = qt_app.example_window(self)
        qt_app.process_events()
        self.assertEqual(top.view, "Documentation")
        tree: list[object] = top.tree.labels()
        section: list[object] = next(
            each
            for each in tree
            if isinstance(each, list) and str(each[0]).startswith("Tree")
        )
        layers: list[str] = [
            str(each[0]) for each in section[1:] if isinstance(each, list)
        ]
        self.assertEqual(
            layers,
            [
                "guide (layer pages)",
                "gui_guide (layer pages)",
                "Home shop (layer shop, editable, all hidden by the view)",
                "easycadcam (layer notes, all hidden by the view)",
            ],
        )
        self.assertIn(str(GUIDE / "using"), top.tree.nodes)

        # Its Keep picks both guides, so it is not said to pick
        # nothing (`T.ge~4` #o07).
        section_views: list[object] = next(
            each
            for each in tree
            if isinstance(each, list) and str(each[0]).startswith("Views")
        )
        active: object = section_views[1]
        assert isinstance(active, list)
        self.assertIn(["Keep Documentation"], active)

        # Preview ticked, the Guide's front page (the package's own,
        # `T.ge~4` #o08b) shown in it, no tab of its own.
        self.assertTrue(top.preview_box.isChecked())
        self.assertEqual(top.preview.node, str(ROOT_PATH))
        self.assertIs(top.preview.currentWidget(), top.preview.page)
        self.assertEqual(
            top.preview_page(top.preview.node),
            (places.GUIDE / "../../README.md").resolve(),
        )
        top.show_root()  # As at every start (`window.run()`).
        self.assertEqual(
            [panel.node.path for panel in top.panels if panel.node], []
        )

        # Its link to LayeredTree's introduction, clicked with the
        # mouse: that guide's node shown in the Preview and selected
        # (`T.ge~4` #o28).
        page: QTextBrowser = top.preview.page
        found: QTextCursor = page.document().find("LayeredTree Brief")
        self.assertFalse(found.isNull())
        spot: QPoint = page.cursorRect(found).center()
        QTest.mouseClick(page.viewport(), Qt.MouseButton.LeftButton, pos=spot)
        qt_app.process_events()
        self.assertEqual(top.preview.node, str(GUIDE))
        current: QTreeWidgetItem | None = top.tree.currentItem()
        assert current is not None
        chosen: Node | None = top.tree.node_of(current)
        assert chosen is not None
        self.assertEqual(chosen.path, GUIDE)
        self.assertEqual(
            [panel.node.path for panel in top.panels if panel.node], []
        )

        # A page of a directory the tree shows: its own node.
        followed: dict[str, object] = window_exposed.preview_link(
            "using/trees.md"
        )
        self.assertEqual(followed["node"], str(GUIDE / "using" / "trees.md"))

        # A page no node shows (`SUMMARY.md` is hidden): shown, said.
        followed = window_exposed.preview_link("../SUMMARY.md")
        self.assertEqual(followed["page"], str(GUIDE / "SUMMARY.md"))
        self.assertIn("in no layer", top.model.messages[-1].text)

        # A web page: the browser (blocked in tests), the page kept.
        followed = window_exposed.preview_link("https://example.com/")
        self.assertEqual(followed["page"], str(GUIDE / "SUMMARY.md"))

        # Tidy, chosen: every layer whole again, the choice kept.
        top.choose_view("Tidy")
        self.assertIn(str(places.GUIDE / "introduction.md"), top.tree.nodes)
        self.assertEqual(top.view, "Tidy")


if __name__ == "__main__":
    unittest.main()
