"""Copying between trees in the base (`T.t~5` #S12, #q08): a page of
Pat's dropped on one's own tree is copied there; [Undo] takes it
away; one of Pat's changed pages is refused."""

import unittest
from pathlib import Path

from PySide6.QtCore import QMimeData, QPointF, Qt
from PySide6.QtGui import QDragLeaveEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QTreeWidgetItem

from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.gui.views import TreeView
from layeredtree.gui.window import Window
from layeredtree.overrides import override
from tests import qt_app
from tests.pat import ONLY_PAT
from tests.qt_app import TREE_FILE, pat_tree


class TreeDropTest(ActingTest):
    """The example's tree, Pat's beside it."""

    @override
    def setUp(self) -> None:
        """One's own tree and Pat's, shown."""
        self.place: Path
        self.top: Window
        self.pat: Path
        pat: Path
        self.place, self.top, pat, _ = pat_tree(self)
        self.model: App = self.top.model
        self.model.add_source(self.place, "", str(pat), "directory")
        self.act("view_choose", name="Everything")
        # Pat's tree as followed: its copy in the sources' cache.
        special: Path = next(
            self.model.sources_directory.rglob(f"{ONLY_PAT}.md")
        ).resolve()
        self.pat = special.parent.parent
        self.top.redraw()
        qt_app.process_events()

    def item(self, path: Path) -> QTreeWidgetItem:
        """Return a path's item in the window's tree.

        Arguments:
        * `path` (`Path`): Its file or directory.

        Returns:
        * (`QTreeWidgetItem`): The item.
        """
        found: QTreeWidgetItem | None = self.top.item_at(path)
        assert found is not None, path
        return found

    def drop_data(self, path: Path) -> QMimeData:
        """Return the drag data for a path, as the tree makes it.

        Arguments:
        * `path` (`Path`): The node dragged.

        Returns:
        * (`QMimeData`): Its data.
        """
        dragged: QTreeWidgetItem = self.item(path)
        tree: object = dragged.treeWidget()
        assert isinstance(tree, TreeView)
        return tree.mimeData([dragged])

    def test_drop_copies(self) -> None:
        """Pat's own page, dropped on one's root, lands at its path;
        [Undo] takes it away."""
        page: Path = self.pat / "fruit" / f"{ONLY_PAT}.md"
        target: Path = self.place / "fruit" / page.name
        self.assertEqual(self.model.drop_problem(page, self.place), "")
        self.assertIn(
            (self.place, ""),
            [
                (place.resolve(), problem)
                for place, problem in self.model.copy_targets(page)
            ],
        )
        # Kept while the event lives: Qt does not own it.
        data: QMimeData = self.drop_data(page)
        root: QTreeWidgetItem = self.item(self.place / TREE_FILE)
        drop: QDropEvent = QDropEvent(
            QPointF(self.top.tree.visualItemRect(root).center()),
            Qt.DropAction.CopyAction,
            data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        self.top.tree.dropEvent(drop)
        self.assertEqual(target.read_bytes(), page.read_bytes())
        self.assertIn("Copied", self.message_shown())
        self.act("history_button", label="Undo")
        self.assertFalse(target.exists())

    def test_changed_refused(self) -> None:
        """Pat's changed copy of a page one has: refused, said on the
        top line while dragged over."""
        page: Path = self.pat / "fruit" / "apple.md"
        self.assertIn(
            "already here and different",
            self.model.drop_problem(page, self.place),
        )
        # Kept while the event lives: Qt does not own it.
        data: QMimeData = self.drop_data(page)
        root: QTreeWidgetItem = self.item(self.place / TREE_FILE)
        moving: QDragMoveEvent = QDragMoveEvent(
            self.top.tree.visualItemRect(root).center(),
            Qt.DropAction.CopyAction,
            data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        self.top.tree.dragMoveEvent(moving)
        self.assertTrue(self.top.message_label.refused)
        self.assertIn("Can not drop here", self.top.message_label.full)
        self.top.redraw()
        self.assertTrue(self.top.message_label.refused)

        # The drag gone, why stays as the last problem.
        self.top.tree.dragLeaveEvent(QDragLeaveEvent())
        self.assertFalse(self.top.message_label.refused)
        self.assertIn("Can not drop here", self.top.message_label.full)

        # Where it may be copied, what a drop would do, not red.
        good: QMimeData = self.drop_data(self.pat / "fruit" / f"{ONLY_PAT}.md")
        self.top.tree.drop_checked = {}
        self.top.tree.dragMoveEvent(
            QDragMoveEvent(
                moving.position().toPoint(),
                Qt.DropAction.CopyAction,
                good,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
        )
        self.assertFalse(self.top.message_label.refused)
        self.assertIn("Copy into", self.top.message_label.full)
        self.assertIn("Can not drop here", self.message_shown())
        with self.assertRaises(ValueError):
            self.model.copy_item(page, self.place)

    def test_several(self) -> None:
        """Several dropped at once, one already the same: one change,
        one [Undo]."""
        same: Path = self.place / "vegetables"
        pat_page: Path = self.pat / "fruit" / f"{ONLY_PAT}.md"
        self.model.copy_items([pat_page, pat_page], self.place)
        self.assertTrue((self.place / "fruit" / pat_page.name).is_file())
        self.act("history_button", label="Undo")
        self.assertFalse((self.place / "fruit" / pat_page.name).exists())
        self.assertTrue(same.is_dir())


if __name__ == "__main__":
    unittest.main()
