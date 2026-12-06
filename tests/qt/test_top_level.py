"""The tree's top level (`T.d~8` #S7, #i02, #i03, #i23): one's shops,
Private Notes, the Guide when switched on, the design; no root.

Run alone with `python3 -m unittest tests.qt.test_top_level`.
"""

import unittest
from pathlib import Path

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
        """One's shop, Private Notes, the Guide; no "scraftcam" root;
        [Add Shop] on the top line."""
        labels: list[str] = self.tops()
        self.assertEqual(labels[1:], ["Private Notes", "Guide"])
        self.assertTrue(labels[0].endswith("(shop)"), labels)
        self.assertEqual(self.top.tree.topLevelItemCount(), 3)
        self.assertIn("Add Shop", self.top.buttons)

    def test_private_notes(self) -> None:
        """A child per noted page; an orphan marked."""
        node: Node = self.top.tree.nodes[str(NOTES_PATH)]
        self.assertEqual(
            [child.label() for child in node.children],
            ["guide/basics.md", "guide/gone.md (orphaned)"],
        )

    def test_guide_switched(self) -> None:
        """The Guide goes when switched off, and comes back; its front
        page opens at the start while it is on."""
        window_exposed.layer_switch("guide", False)
        self.assertNotIn("Guide", self.tops())
        self.top.open_start_page()
        self.assertNotIn(str(ROOT_PATH), self.top.tab_panels)
        window_exposed.layer_switch("guide", True)
        self.assertIn("Guide", self.tops())
        self.top.open_start_page()
        self.assertIn(str(ROOT_PATH), self.top.tab_panels)

    def test_mine_off_hides_private_notes(self) -> None:
        """One's notes switched off: no Private Notes."""
        window_exposed.layer_switch("mine", False)
        self.assertNotIn("Private Notes", self.tops())


if __name__ == "__main__":
    unittest.main()
