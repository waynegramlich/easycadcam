"""The tree's top level (`T.d~8` #S7, #i02, #i03, #i23): one's shops,
Private Notes, the Guide when switched on, the design; no root.

Run alone with `python3 -m unittest tests.qt.test_top_level`.
"""

import unittest
from pathlib import Path

from PySide6.QtCore import Qt

from scraftcam.program import notes
from scraftcam.program.gui import window, window_exposed
from scraftcam.program.gui.tree import NOTES_PATH, ROOT_PATH, Node
from scraftcam.program.notes import Note
from tests import qt_app


class TopLevelTest(unittest.TestCase):
    """Garage, with settings and a notes tree."""

    def setUp(self) -> None:
        """Garage, its settings, a note on a page and an orphan."""
        self.place: Path
        self.top: window.Window
        self.place, self.top, _, _ = qt_app.pat_garage(self)
        home: Path = self.place.parent / "scraftcam"
        tree: Path = notes.notes_file(home)
        notes.write_notes(
            tree,
            [
                Note(key, "", "", "", "", "Mine.", node=True)
                for key in ("guide/basics.md", "guide/gone.md")
            ],
        )
        self.top.model.reload_tree()
        self.top.redraw()

    def tops(self) -> list[str]:
        """Return the top nodes' labels."""
        root: Node | None = self.top.model.root
        assert root is not None
        return [child.label() for child in root.children]

    def test_order(self) -> None:
        """Every layer a top node, in order, each with its box; no
        "scraftcam" root; [Add Shop] and [Add Source] on the top line
        (`T.d~8` #i49-#i57)."""
        labels: list[str] = self.tops()
        self.assertEqual(
            labels[1:],
            [
                "Private Notes",
                "Important",
                "Other",
                "Internal",
                "Guide",
                "Home shop (library)",
                "scraftcam notes",
            ],
        )
        self.assertTrue(labels[0].endswith("(shop)"), labels)
        self.assertEqual(self.top.tree.topLevelItemCount(), 8)
        self.assertEqual(
            len(window_exposed.top_boxes(self.top.tree)), len(labels)
        )
        self.assertIn("Add Shop", self.top.buttons)
        self.assertIn("Add Source", self.top.buttons)

    def test_private_notes(self) -> None:
        """A child per noted page; an orphan marked."""
        node: Node = self.top.tree.nodes[str(NOTES_PATH)]
        self.assertEqual(
            [child.label() for child in node.children],
            ["guide/basics.md", "guide/gone.md (orphaned)"],
        )

    def test_guide_switched(self) -> None:
        """The Guide switched off is its name alone, its tab kept, and
        comes back; its front page opens at the start only while it is
        on (`T.d~8` #i56)."""
        guide: str = str(ROOT_PATH)
        found: tuple[int, int] | None = self.top.model.tabs.find(guide)
        assert found is not None
        self.top.tab_close(found[1])
        window_exposed.layer_switch("guide", False)
        self.assertEqual(self.guide().children, [])
        self.top.open_start_page()
        self.assertNotIn(guide, self.top.tab_panels)
        self.top.click_node(guide)
        window_exposed.layer_switch("guide", True)
        self.assertNotEqual(self.guide().children, [])
        self.top.open_start_page()
        self.assertIn(str(ROOT_PATH), self.top.tab_panels)

    def guide(self) -> Node:
        """Return the Guide's top node."""
        return self.top.tree.nodes[str(ROOT_PATH)]

    def test_mine_off_hides_private_notes(self) -> None:
        """One's notes switched off: Private Notes stays, its name
        alone, its box unticked (`T.d~8` #i50, #i56)."""
        window_exposed.layer_switch("mine", False)
        self.assertIn("Private Notes", self.tops())
        node: Node = self.top.tree.nodes[str(NOTES_PATH)]
        self.assertEqual(node.children, [])
        item = window_exposed.top_boxes(self.top.tree)["mine"]
        self.assertEqual(item.checkState(0), Qt.CheckState.Unchecked)


if __name__ == "__main__":
    unittest.main()
