"""The layers' switches, boxes on the tree's top nodes (`T.d~8`
#S4, #i58).

Run alone with `python3 -m unittest tests.qt.test_layer_switches`.
"""

import unittest
from pathlib import Path

from easycadcam.program.make_pat import NAME
from easycadcam.tests import qt_app
from easycadcam.tests.qt.test_mcp_audit import missing
from layeredtree import books, notes
from layeredtree.gui import window, window_exposed
from layeredtree.gui.app import App
from layeredtree.gui.prompt import FloatingBox
from layeredtree.gui.tree import TREE_PATH, Node
from layeredtree.notes import Note
from layeredtree.overlay.switches import FIXED_COLORS, MINE
from layeredtree.overrides import override


class LayerSwitchesTest(unittest.TestCase):
    """Garage, with settings: a box per layer's top node."""

    @override
    def setUp(self) -> None:
        """Garage, its settings and sources scratch, and Pat."""
        self.place: Path
        self.top: window.Window
        self.pat_shop: Path
        self.pat_notes: Path
        self.place, self.top, self.pat_shop, self.pat_notes = (
            qt_app.pat_garage(self)
        )
        self.model: App = self.top.model

    def names(self) -> list[str]:
        """Return the switches' names, in the row's order."""
        return [str(each["name"]) for each in window_exposed.layer_switches()]

    def test_order_and_colours(self) -> None:
        """One's own shop and notes first, then the issues, Internal,
        those followed, the package's; all on but the issues and
        Internal (`T.d~8` #j49); fixed colours kept."""
        self.assertEqual(
            self.names(),
            [
                self.place.name,
                MINE,
                "Important",
                "Other",
                "Internal",
                "easycadcam",
                "guide",
                "gui_guide",
                "example_shop",
            ],
        )
        switches: list[dict[str, object]] = window_exposed.layer_switches()
        self.assertEqual(
            sorted(str(each["name"]) for each in switches if not each["on"]),
            ["Important", "Internal", "Other"],
        )
        colours: dict[str, object] = {
            str(each["name"]): each["color"] for each in switches
        }
        self.assertEqual(colours[MINE], FIXED_COLORS[MINE])
        self.assertEqual(colours["Important"], FIXED_COLORS["Important"])

    def test_own_notes_switched_off(self) -> None:
        """One's own notes go from the page when "mine" is off, and
        come back."""
        page: Path = books.DOCS / "basics.md"
        tree: Path = notes.notes_file(self.place.parent / "easycadcam")
        key: str = notes.page_key(page, self.place.parent / "easycadcam")
        notes.write_notes(
            tree, [Note(key, "", "", "", "", "My own remark.", node=True)]
        )
        window_exposed.select(str(page))
        qt_app.process_events()
        self.assertIn(
            "My own remark.",
            window_exposed.shown_notes(0).browser.toPlainText(),
        )
        shown: dict[str, object] = window_exposed.layer_switch(MINE, False)
        self.assertNotIn("My own remark.", str(shown["text"]))
        shown = window_exposed.layer_switch(MINE, True)
        self.assertIn("My own remark.", str(shown["text"]))

    def test_followed_source_removed(self) -> None:
        """A followed notes layer has a ▾; Remove stops following it."""
        self.model.add_source(None, "", str(self.pat_notes), "directory")
        self.top.redraw()
        followed: list[str] = [
            str(each["name"])
            for each in window_exposed.layer_switches()
            if each["followed"]
        ]
        self.assertEqual(followed, [NAME])
        window_exposed.layer_source(NAME, "Remove")
        self.top.redraw()
        self.assertNotIn(NAME, self.names())

    def test_shop_layer_switched_off(self) -> None:
        """A followed shop is a top node of its own, nothing mixed into
        Garage; its box off leaves its name alone, on brings its items
        back (`T.d~8` #i49, #i56)."""
        self.model.add_source(self.place, "", str(self.pat_shop), "directory")
        self.top.redraw()

        def pats() -> int:
            """Return how many items are under Pat's node in Tree; its
            box is on its row under Layers (`T.g~6` #m06)."""
            tree = self.top.tree.nodes_item(str(TREE_PATH))
            assert tree is not None
            for place in range(tree.childCount()):
                child = tree.child(place)
                if child is None:
                    continue
                node = self.top.tree.node_of(child)
                if node is not None and node.switch == NAME:
                    return child.childCount()
            return 0

        garage: Node = self.top.tree.nodes[
            str(self.place.resolve() / "shop.toml")
        ]
        self.assertFalse(any(each.layer == NAME for each in garage.walk()))
        self.assertGreater(pats(), 0)
        window_exposed.layer_switch(NAME, False)
        self.assertEqual(pats(), 0)
        window_exposed.layer_switch(NAME, True)
        self.assertGreater(pats(), 0)

    def test_add_source_floats(self) -> None:
        """[Add Source] floats its form over the window."""
        window_exposed.layer_add_source()
        qt_app.process_events()
        boxes: list[FloatingBox] = self.top.findChildren(FloatingBox)
        self.assertTrue(any(box.isVisible() for box in boxes))

    def test_every_control_routed(self) -> None:
        """[Add Source] on the top line has its MCP call."""
        self.model.add_source(None, "", str(self.pat_notes), "directory")
        self.top.redraw()
        self.assertEqual(missing(self.top), [])


if __name__ == "__main__":
    unittest.main()
