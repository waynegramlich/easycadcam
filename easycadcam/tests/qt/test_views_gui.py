"""The Views section of the tree: the active view, its filters, the
marks and the Important switch (`T.g~6` #S5, #k51-#k64).

Run alone with `python3 -m unittest tests.qt.test_views_gui`.
"""

import os
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import GUIDE, filters
from layeredtree.gui import (
    window,
    window_exposed,
)
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.tree import ROOT_PATH, Node
from PySide6.QtWidgets import QTreeWidgetItem

from easycadcam.program import places
from tests import EXAMPLE_EDITABLE, qt_app


class DocumentationTest(ActingTest):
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
        self.assert_shown("window 0 > workspace", view="Documentation")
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
                "guide (source pages)",
                "gui_guide (source pages)",
                (
                    f"Home shop (source shop{EXAMPLE_EDITABLE},"
                    " all hidden by the view)"
                ),
                "easycadcam (source notes, all hidden by the view)",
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
        self.assert_shown("window 0 > workspace", preview=True)
        self.assert_shown("window 0 > preview", node=str(ROOT_PATH))
        self.assertIs(top.preview.currentWidget(), top.preview.page)
        self.assertEqual(
            top.preview_page(top.preview.node),
            (places.GUIDE / "../../README.md").resolve(),
        )
        top.show_root()  # As at every start (`window.run()`).
        self.assertEqual(
            [panel.node.path for panel in top.panels if panel.node], []
        )

        # A link to LayeredTree's guide: that guide's node shown in the
        # Preview and selected (`T.ge~4` #o28).  The tests read a
        # frozen copy of it (#s42), linked here from the front page;
        # its front page, though the Tree section shows it too, is its
        # own node's (`T.ge~4` #s50b).
        front_page: Path | None = top.preview_page(top.preview.node)
        assert front_page is not None
        window_exposed.preview_link(
            os.path.relpath(GUIDE / "README.md", front_page.parent)
        )
        qt_app.process_events()
        self.assert_shown("window 0 > preview", node=str(GUIDE))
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
            "using/views.md"
        )
        self.assertEqual(followed["node"], str(GUIDE / "using" / "views.md"))

        # A page no node shows (`SUMMARY.md` is hidden): shown, said.
        followed = window_exposed.preview_link("../SUMMARY.md")
        self.assertEqual(followed["page"], str(GUIDE / "SUMMARY.md"))
        self.assertIn("in no source", top.model.messages[-1].text)

        # A web page: the browser (blocked in tests), the page kept.
        followed = window_exposed.preview_link("https://example.com/")
        self.assertEqual(followed["page"], str(GUIDE / "SUMMARY.md"))

        # Tidy, chosen: every layer whole again, the choice kept.
        self.act("view_choose", name="Tidy")
        self.assertIn(str(places.GUIDE / "introduction.md"), top.tree.nodes)
        self.assert_shown("window 0 > workspace", view="Tidy")


if __name__ == "__main__":
    unittest.main()
