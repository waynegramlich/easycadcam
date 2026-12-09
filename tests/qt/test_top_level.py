"""The tree's top level (`T.d~8` #S7, #i02, #i03, #i23): one's shops,
Private Notes, the Guide when switched on, the design; no root.

Run alone with `python3 -m unittest tests.qt.test_top_level`.
"""

import unittest
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTreeWidgetItem,
)

from overlay_tree_gui import notes
from overlay_tree_gui.filters import Catalog, View
from overlay_tree_gui.gui import window, window_exposed
from overlay_tree_gui.gui.tree import NOTES_PATH, ROOT_PATH, Node
from overlay_tree_gui.gui.views import ROW_ROOM
from overlay_tree_gui.notes import Note
from overlay_tree_gui.overlay.switches import shown as layer_shown
from overlay_tree_gui.overrides import override
from tests import qt_app


class TopLevelTest(unittest.TestCase):
    """Garage, with settings and a notes tree."""

    @override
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
                "mine (layer notes)",
                # Off at first, saying so (`T.d~8` #j49, #j62).
                "Important (layer notes, off)",
                "Other (layer notes, off)",
                "Internal (layer notes, off)",
                "guide (layer pages)",
                "gui_guide (layer pages)",
                "Home shop (layer shop)",
                "scraftcam (layer notes)",
            ],
        )
        # Each layer `NAME (layer TYPE)` (`T.d~8` #j50).
        self.assertEqual(labels[0], "Garage (layer shop, empty)")
        # The top sections: Views, a line, Layers, a line, Designs
        # (`T.d~8` #j54-#j56, #j64); a line has no text and can not
        # be selected; Views closed at first, naming the active view
        # (`T.g~6` #S5).
        tops: list[str] = [
            item.text(0)
            for index in range(self.top.tree.topLevelItemCount())
            if (item := self.top.tree.topLevelItem(index)) is not None
        ]
        self.assertEqual(
            tops,
            [
                "Views (Tidy)",
                "",
                "Layers (layers)",
                "",
                "Designs (none)",
            ],
        )
        line: QTreeWidgetItem | None = self.top.tree.topLevelItem(1)
        assert line is not None
        self.assertEqual(line.flags(), Qt.ItemFlag.NoItemFlags)
        sections: list[QTreeWidgetItem | None] = [
            self.top.tree.topLevelItem(index) for index in (0, 2)
        ]
        self.assertEqual(
            [each is not None and each.isExpanded() for each in sections],
            [False, True],
        )

        # A view with Hide Designs: the Designs section and its line
        # go (#j57); left out, they come back.
        catalog: Catalog = self.top.catalog
        self.top.use_catalog(
            Catalog(
                (
                    *catalog.views,
                    View("No Designs", "", ("Show all", "Hide Designs")),
                ),
                catalog.filters,
                catalog.marks,
            )
        )
        window_exposed.view_choose("No Designs")
        self.assertEqual(self.top.tree.topLevelItemCount(), 3)
        window_exposed.filter_switch("Hide Designs", False)
        self.assertEqual(self.top.tree.topLevelItemCount(), 5)
        window_exposed.view_choose("Tidy")
        self.top.use_catalog(catalog)
        self.assertEqual(
            len(window_exposed.top_boxes(self.top.tree)), len(labels)
        )
        self.assertIn("Add Shop", self.top.buttons)
        self.assertIn("Add Source", self.top.buttons)

    def test_private_notes(self) -> None:
        """The noted pages as the tree they are in (`T.d~8` #j49); an
        orphan marked."""
        node: Node = self.top.tree.nodes[str(NOTES_PATH)]
        self.assertEqual([child.label() for child in node.children], ["guide"])
        self.assertEqual(
            [child.label() for child in node.children[0].children],
            ["basics.md", "gone.md (orphaned)"],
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

    def test_box_clicked(self) -> None:
        """A mouse click on a layer's box, where it is drawn, ticks it,
        and opens no tab (`T.d~8` #i76, #i77)."""
        tree = self.top.tree
        item = window_exposed.top_boxes(tree)["guide"]
        index = tree.indexFromItem(item)
        option: QStyleOptionViewItem = QStyleOptionViewItem()
        option.rect = tree.visualItemRect(item).adjusted(ROW_ROOM, 0, 0, 0)
        delegate = tree.itemDelegate()
        assert isinstance(delegate, QStyledItemDelegate)
        delegate.initStyleOption(option, index)
        box: QRect = tree.style().subElementRect(
            QStyle.SubElement.SE_ItemViewItemCheckIndicator, option, tree
        )
        self.top.tab_name(0)
        tabs: list[str] = [tab.node for tab in self.top.tab_holder.tabs]
        QTest.mouseClick(
            tree.viewport(), Qt.MouseButton.LeftButton, pos=box.center()
        )
        qt_app.process_events()
        self.assertFalse(layer_shown("guide"))
        self.assertEqual([tab.node for tab in self.top.tab_holder.tabs], tabs)
        self.assertEqual(self.top.tab_holder.focus, 0)
        window_exposed.layer_switch("guide", True)

    def guide(self) -> Node:
        """Return the Guide's top node."""
        return self.top.tree.nodes[str(ROOT_PATH)]

    def test_all_filtered_out(self) -> None:
        """A shop whose every node the view hides says so (`T.d~8`
        #j62); with the filter left out, its nodes come back."""
        (self.place / "README.md").write_text("# G\n", encoding="utf-8")
        self.top.model.reload_tree()
        self.assertEqual(
            self.top_label(), "Garage (layer shop, all hidden by the view)"
        )
        window_exposed.filter_switch("Hide Pages", False)
        self.assertEqual(self.top_label(), "Garage (layer shop)")
        window_exposed.filter_switch("Hide Pages", True)

    def top_label(self) -> str:
        """Return the first layer's label, as the tree shows it.

        Returns:
        * (`str`): The label.
        """
        layers: QTreeWidgetItem | None = self.top.tree.topLevelItem(2)
        assert layers is not None
        first: QTreeWidgetItem | None = layers.child(0)
        assert first is not None
        return first.text(0)

    def test_mine_off_hides_private_notes(self) -> None:
        """One's notes switched off: Private Notes stays, its label
        alone, its box unticked (`T.d~8` #i50, #i56, #j50)."""
        window_exposed.layer_switch("mine", False)
        self.assertIn("mine (layer notes, off)", self.tops())
        node: Node = self.top.tree.nodes[str(NOTES_PATH)]
        self.assertEqual(node.children, [])
        item = window_exposed.top_boxes(self.top.tree)["mine"]
        self.assertEqual(item.checkState(0), Qt.CheckState.Unchecked)


if __name__ == "__main__":
    unittest.main()
