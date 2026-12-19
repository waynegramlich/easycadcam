"""The tree's top level (`T.d~8` #S7, #i02, #i03, #i23): one's shops,
Private Notes, the Guide when switched on, the design; no root.

Run alone with `python3 -m unittest
tests.qt.test_top_level`.
"""

import re
import shutil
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

from layeredtree import identity, notes
from layeredtree.filters import Catalog, Filter, Section, Verb, View
from layeredtree.gui import window, window_exposed
from layeredtree.gui.tree import (
    LAYERS_PATH,
    NOTES_PATH,
    ROOT_PATH,
    TREE_PATH,
    Node,
)
from layeredtree.gui.views import ROW_ROOM, SWITCH_ROLE
from layeredtree.notes import Note
from layeredtree.overlay.switches import shown as layer_shown
from layeredtree.overrides import override
from tests import qt_app


class TopLevelTest(unittest.TestCase):
    """The example tree, with settings and a notes tree."""

    @override
    def setUp(self) -> None:
        """The example tree, its settings, a note on a page and an orphan."""
        self.place: Path
        self.top: window.Window
        self.place, self.top, _, _ = qt_app.pat_tree(self)
        home: Path = self.place.parent / identity.current().name
        tree: Path = notes.notes_file(home)
        notes.write_notes(
            tree,
            [
                Note(key, "", "", "", "", "Mine.", node=True)
                for key in ("guide/using_the_tree.md", "guide/gone.md")
            ],
        )
        self.top.model.reload_tree()
        self.top.redraw()

    def tree_item(self) -> QTreeWidgetItem:
        """Return the Tree section's item (`T.g~6` #m06)."""
        item: QTreeWidgetItem | None = self.top.tree.nodes_item(str(TREE_PATH))
        assert item is not None
        return item

    def test_switches_and_counts(self) -> None:
        """Sources holds a box per source and no content; switching one
        off takes its content out of Tree; Tree's visible count follows
        what is opened and closed (`T.g~6` #m06-#m11)."""
        layers: QTreeWidgetItem | None = self.top.tree.nodes_item(
            str(LAYERS_PATH)
        )
        assert layers is not None
        rows: list[QTreeWidgetItem] = [
            row
            for place in range(layers.childCount())
            if (row := layers.child(place)) is not None
        ]
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(row.childCount() == 0 for row in rows))
        self.assertTrue(
            all(row.data(0, SWITCH_ROLE) for row in rows), "a box each"
        )

        # Tree: the enabled layers only, each its own child.
        tree: QTreeWidgetItem = self.tree_item()
        children: list[str] = [
            child.text(0)
            for place in range(tree.childCount())
            if (child := tree.child(place)) is not None
        ]
        self.assertIn("Example tree (source tree)", children)
        self.assertNotIn("Important (source notes, off)", children)

        # The visible count: opened and closed.
        def visible() -> int:
            found = re.search(r"; (\d+) visible;", self.tree_item().text(0))
            assert found is not None
            return int(found.group(1))

        shop: QTreeWidgetItem = next(
            child
            for place in range(tree.childCount())
            if (child := tree.child(place)) is not None
            and child.text(0) == "Example tree (source tree)"
        )
        shop.setExpanded(True)
        opened: int = visible()
        shop.setExpanded(False)
        self.assertLess(visible(), opened)
        shop.setExpanded(True)
        self.assertEqual(visible(), opened)
        self.tree_item().setExpanded(False)
        self.assertEqual(visible(), 0)
        self.tree_item().setExpanded(True)

        # The example shop switched off: out of Tree, one fewer on.
        self.assertTrue(layer_shown("example_shop"))
        enabled: str = layers.text(0)
        window_exposed.source_switch("example_shop", False)
        self.addCleanup(window_exposed.source_switch, "example_shop", True)
        tree = self.tree_item()
        self.assertNotIn(
            "Example tree (source tree)",
            [
                child.text(0)
                for place in range(tree.childCount())
                if (child := tree.child(place)) is not None
            ],
        )
        layers = self.top.tree.nodes_item(str(LAYERS_PATH))
        assert layers is not None
        self.assertNotEqual(layers.text(0), enabled)

    def tops(self) -> list[str]:
        """Return the top nodes' labels."""
        root: Node | None = self.top.model.root
        assert root is not None
        return [child.label() for child in root.children]

    def test_order(self) -> None:
        """Every layer a top node, in order, each with its box; no
        "easycadcam" root; [Add Shop] and [Add Source] on the top line
        (`T.d~8` #i49-#i57)."""
        labels: list[str] = self.tops()
        self.assertEqual(
            labels[1:],
            [
                "mine (source notes)",
                # Off at first, saying so (`T.d~8` #j49, #j62).
                "Important (source notes, off)",
                "Other (source notes, off)",
                "Internal (source notes, off)",
                "guide (source pages)",
                "gui_guide (source pages)",
                "Example tree (source tree)",
            ],
        )
        # Each layer `NAME (source TYPE)` (`T.d~8` #j50).
        self.assertEqual(labels[0], "Example tree (source tree, editable)")
        # The top sections: Views, a line, Sources, a line, Designs
        # (`T.d~8` #j54-#j56, #j64); a line has no text and can not
        # be selected; Views closed at first, naming the active view
        # (`T.g~6` #S5).
        tops: list[str] = [
            item.text(0)
            for index in range(self.top.tree.topLevelItemCount())
            if (item := self.top.tree.topLevelItem(index)) is not None
        ]
        # Views, Sources (a switch each, `T.g~6` #m06, #m10), Tree (the
        # enabled layers' content, #m07, #m08), Designs; lines between.
        self.assertEqual(
            [tops[0], tops[1], tops[3], tops[5], tops[6]],
            ["Views (Tidy)", "", "", "", "Designs (none)"],
        )
        self.assertRegex(tops[2], r"^Sources \(\d+ of 8 enabled\)$")
        self.assertRegex(
            tops[4],
            r"^Tree \(root\) \(\d+ modified; \d+ visible; \d+ total\)$",
        )
        line: QTreeWidgetItem | None = self.top.tree.topLevelItem(1)
        assert line is not None
        self.assertEqual(line.flags(), Qt.ItemFlag.NoItemFlags)
        sections: list[QTreeWidgetItem | None] = [
            self.top.tree.topLevelItem(index) for index in (0, 2, 4)
        ]
        self.assertEqual(
            [each is not None and each.isExpanded() for each in sections],
            [False, False, True],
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
                # An application's filter (`easycadcam` ships one).
                (
                    *catalog.filters,
                    Filter(
                        "Hide Designs",
                        "",
                        Verb.HIDE,
                        section=(Section.DESIGNS,),
                    ),
                ),
                catalog.marks,
            )
        )
        window_exposed.view_choose("No Designs")
        self.assertEqual(self.top.tree.topLevelItemCount(), 5)
        window_exposed.filter_switch("Hide Designs", False)
        self.assertEqual(self.top.tree.topLevelItemCount(), 7)
        window_exposed.view_choose("Tidy")
        self.top.use_catalog(catalog)
        self.assertEqual(
            len(window_exposed.top_boxes(self.top.tree)), len(labels)
        )
        self.assertIn("Add Tree", self.top.buttons)
        self.assertIn("Add Source", self.top.buttons)

    def test_private_notes(self) -> None:
        """The noted pages as the tree they are in (`T.d~8` #j49); an
        orphan marked."""
        node: Node = self.top.tree.nodes[str(NOTES_PATH)]
        self.assertEqual([child.label() for child in node.children], ["guide"])
        self.assertEqual(
            [child.label() for child in node.children[0].children],
            ["gone.md (orphaned)", "using_the_tree.md"],
        )

    def test_guide_switched(self) -> None:
        """The Guide switched off is its name alone, its tab kept, and
        comes back; its front page opens at the start only while it is
        on (`T.d~8` #i56)."""
        guide: str = str(ROOT_PATH)
        found: tuple[int, int] | None = self.top.model.tabs.find(guide)
        assert found is not None
        self.top.tab_close(found[1])
        window_exposed.source_switch("guide", False)
        # Out of Tree; its row under Sources stays (`T.g~6` #m06).
        self.assertNotIn(guide, self.top.tree.nodes)
        self.top.open_start_page()
        self.assertNotIn(guide, self.top.tab_panels)
        window_exposed.source_switch("guide", True)
        self.assertNotEqual(self.guide().children, [])
        self.top.open_start_page()
        self.assertIn(str(ROOT_PATH), self.top.tab_panels)

    def test_box_clicked(self) -> None:
        """A mouse click on a layer's box, where it is drawn, ticks it,
        and opens no tab (`T.d~8` #i76, #i77)."""
        tree = self.top.tree
        # Sources is closed at first (`T.g~6` #m06): opened to click.
        layers: QTreeWidgetItem | None = tree.nodes_item(str(LAYERS_PATH))
        assert layers is not None
        layers.setExpanded(True)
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
        window_exposed.source_switch("guide", True)

    def guide(self) -> Node:
        """Return the Guide's top node."""
        return self.top.tree.nodes[str(ROOT_PATH)]

    def test_all_filtered_out(self) -> None:
        """A shop whose every node the view hides says so (`T.d~8`
        #j62); with the filter left out, its nodes come back."""
        # Only an editor's backup left: Hide Bookkeeping hides it.
        for group in ("fruit", "vegetables"):
            shutil.rmtree(self.place / group)
        # The pages and what the program made of them.
        for page in ("README.md", "README.html", "SUMMARY.md", "SUMMARY.html"):
            (self.place / page).unlink(missing_ok=True)
        (self.place / "notes.md~").write_text("x", encoding="utf-8")
        self.top.model.reload_tree()
        self.assertEqual(
            self.top_label(),
            "Example tree (source tree, editable, all hidden by the view)",
        )
        window_exposed.filter_switch("Hide Bookkeeping", False)
        self.assertEqual(
            self.top_label(), "Example tree (source tree, editable)"
        )
        window_exposed.filter_switch("Hide Bookkeeping", True)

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
        """One's notes switched off: out of Tree, its row under Sources
        saying so, its box unticked (`T.d~8` #i50, #j50; `T.g~6`
        #m06)."""
        window_exposed.source_switch("mine", False)
        self.assertIn("mine (source notes, off)", self.tops())
        self.assertNotIn(str(NOTES_PATH), self.top.tree.nodes)
        item = window_exposed.top_boxes(self.top.tree)["mine"]
        self.assertEqual(item.checkState(0), Qt.CheckState.Unchecked)


if __name__ == "__main__":
    unittest.main()
