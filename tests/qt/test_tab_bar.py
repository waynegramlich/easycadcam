"""Tests for `scraftcam.gui.tab_bar`: tabs dropped by the mouse."""

import unittest
from unittest import mock

from PySide6.QtCore import QByteArray, QEvent, QMimeData, QPoint, QPointF, Qt
from PySide6.QtGui import (
    QDrag,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QMouseEvent,
)
from PySide6.QtWidgets import QApplication, QHBoxLayout, QTreeWidgetItem

from scraftcam.gui import tab_bar as tab_bar_module
from scraftcam.gui import window
from scraftcam.gui.app import App
from scraftcam.gui.machines import Due
from scraftcam.gui.tab_bar import DRAG_INSIDE, TAB_MIME, TabBar, TabFrame
from scraftcam.gui.tree import ROOT_PATH
from scraftcam.gui.views import NODE_MIME
from tests import qt_app
from tests.qt.test_gui_machines import control


# Class `FakeDrag`:
# A callable stand in needs no other public method.
class FakeDrag:  # pylint: disable=too-few-public-methods
    """Stands in for `tab_bar.run_drag()`: records each drag's data and
    ends it as told, inside our windows or outside them.

    Attributes:
    * `inside` (`bool`): Whether the pointer ends over our windows.
    * `done` (`Qt.DropAction`): What the drop did.
    * `data` (`list[QMimeData]`): Each drag's data.
    """

    def __init__(self, *, inside: bool, done: Qt.DropAction) -> None:
        """Make the stand in.

        Arguments:
        * `inside` (`bool`): Whether the pointer ends over our windows.
        * `done` (`Qt.DropAction`): What the drop did.
        """
        self.inside: bool = inside
        self.done: Qt.DropAction = done
        self.data: list[QMimeData] = []

    def __call__(
        self, drag: QDrag, _actions: Qt.DropAction, _default: Qt.DropAction
    ) -> Qt.DropAction:
        """End a drag as told.

        Arguments:
        * `drag` (`QDrag`): The drag.
        * `_actions` (`Qt.DropAction`): Unused.
        * `_default` (`Qt.DropAction`): Unused.

        Returns:
        * (`Qt.DropAction`): `done`.
        """
        data: QMimeData | None = drag.mimeData()
        assert data is not None
        self.data.append(data)
        DRAG_INSIDE[0] = self.inside
        return self.done


# Function `mouse()`:
def mouse(kind: QEvent.Type, x: int) -> QMouseEvent:
    """Return a left button mouse event at an x.

    Arguments:
    * `kind` (`QEvent.Type`): Press, move or release.
    * `x` (`int`): Where.

    Returns:
    * (`QMouseEvent`): The event.
    """
    return QMouseEvent(
        kind,
        QPointF(x, 5.0),
        QPointF(x, 5.0),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )


# Function `drop()`:
def drop(tab_bar: TabBar, data: QMimeData, x: float) -> None:
    """Drop data on a tab_bar at an x, as the mouse would.

    Arguments:
    * `tab_bar` (`TabBar`): The tab_bar.
    * `data` (`QMimeData`): What is dropped.
    * `x` (`float`): Where, in the tab_bar.
    """
    event: QDropEvent = QDropEvent(
        QPointF(x, tab_bar.height() / 2.0),
        Qt.DropAction.MoveAction,
        data,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    tab_bar.dropEvent(event)


class TabBarTest(unittest.TestCase):
    """Tabs and tree nodes dropped on a tab_bar (`T.g~6` #G13)."""

    def setUp(self) -> None:
        """One window, its root tab closed, tabs `a` and `b` open."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.model: App = App(None, None)
        self.top: window.Window = window.Window(self.model)
        self.top.show()
        self.top.tab_close(1)
        self.top.click_node("a")
        self.top.click_node("b")
        qt_app.process_events()

    def names(self) -> list[str]:
        """Return the window's tabs, left to right.

        Returns:
        * (`list[str]`): Their nodes.
        """
        return [tab.node for tab in self.top.tab_holder.tabs]

    def test_reorder_by_drop(self) -> None:
        """A tab dropped left of the first lands first."""
        tab_bar: TabBar = self.top.tab_bar
        data: QMimeData = QMimeData()
        data.setData(TAB_MIME, QByteArray(f"{id(tab_bar)} 2".encode()))
        drop(tab_bar, data, 0.0)
        self.assertEqual(self.names(), ["b", "(tree)", "a"])
        self.assertEqual(
            self.top.splitter.indexOf(self.top.tab_panels["b"]), 0
        )

    def test_node_by_drop(self) -> None:
        """Tree nodes dropped on the tab_bar open there (#a98)."""
        tab_bar: TabBar = self.top.tab_bar
        data: QMimeData = QMimeData()
        data.setData(NODE_MIME, QByteArray(b"c\nd"))
        drop(tab_bar, data, 0.0)
        self.assertEqual(self.names(), ["c", "d", "(tree)", "a", "b"])
        self.assertEqual(self.top.tab_holder.focus, 1)

    def test_nodes_off_every_window(self) -> None:
        """Tree nodes dropped outside every window: one new window with
        their tabs, the moved one's panel kept (#a98)."""
        panel: object = self.top.tab_panels["a"]
        self.top.nodes_left("c\na")
        self.assertEqual(len(window.WINDOWS), 2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertEqual(
            [tab.node for tab in second.tab_holder.tabs], ["(tree)", "c", "a"]
        )
        self.assertIs(second.tab_panels["a"], panel)
        self.assertEqual(self.names(), ["(tree)", "b"])

    def drag_frame(self, place: int, fake: FakeDrag) -> None:
        """Press on a tab and move far enough to drag it.

        Arguments:
        * `place` (`int`): The tab's place.
        * `fake` (`FakeDrag`): How the drag ends.
        """
        frame: TabFrame = self.top.tab_bar.frames[place]
        far: int = 5 + 3 * QApplication.startDragDistance()
        with mock.patch.object(tab_bar_module, "run_drag", fake):
            frame.mousePressEvent(mouse(QEvent.Type.MouseButtonPress, 5))
            frame.mouseMoveEvent(mouse(QEvent.Type.MouseMove, far))

    def test_mouse_drag_to_desktop(self) -> None:
        """A tab pressed and moved is dragged; let go outside every
        window, it makes a new window (#b08d)."""
        fake: FakeDrag = FakeDrag(
            inside=False, done=Qt.DropAction.IgnoreAction
        )
        panel: object = self.top.tab_panels["a"]
        self.drag_frame(1, fake)
        self.assertTrue(fake.data[0].hasFormat(TAB_MIME))
        self.assertEqual(len(window.WINDOWS), 2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertIs(second.tab_panels["a"], panel)
        self.assertEqual(self.names(), ["(tree)", "b"])

    def test_mouse_drag_springs_back(self) -> None:
        """Refused or cancelled (Escape) over a window, it springs
        back (#b08g)."""
        fake: FakeDrag = FakeDrag(inside=True, done=Qt.DropAction.IgnoreAction)
        self.drag_frame(1, fake)
        self.assertEqual(len(window.WINDOWS), 1)
        self.assertEqual(self.names(), ["(tree)", "a", "b"])

    def test_press_and_release_clicks(self) -> None:
        """A press and release with no drag clicks the name (#b09)."""
        self.top.tab_eye(1)
        frame: TabFrame = self.top.tab_bar.frames[1]
        frame.mousePressEvent(mouse(QEvent.Type.MouseButtonPress, 5))
        frame.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease, 5))
        self.assertTrue(self.top.tab_holder.tabs[1].eye)
        self.assertEqual(self.top.tab_holder.focus, 1)

    def test_watcher(self) -> None:
        """Drags entering a window are inside; leaving, outside."""
        data: QMimeData = QMimeData()
        data.setData(TAB_MIME, QByteArray(b"0 0"))
        DRAG_INSIDE[0] = False
        entering: QDragEnterEvent = QDragEnterEvent(
            QPoint(5, 5),
            Qt.DropAction.MoveAction,
            data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(self.top, entering)
        self.assertTrue(DRAG_INSIDE[0])
        QApplication.sendEvent(self.top, QDragLeaveEvent())
        self.assertFalse(DRAG_INSIDE[0])

    def test_tree_drag_to_desktop(self) -> None:
        """A tree row dragged out of every window opens it in a new
        window (#a98)."""
        node: str = str(ROOT_PATH)
        item: QTreeWidgetItem | None = self.top.tree.item_at_path(ROOT_PATH)
        assert item is not None
        self.top.tree.setCurrentItem(item)
        fake: FakeDrag = FakeDrag(
            inside=False, done=Qt.DropAction.IgnoreAction
        )
        with mock.patch.object(tab_bar_module, "run_drag", fake):
            self.top.tree.startDrag(Qt.DropAction.CopyAction)
        self.assertTrue(fake.data[0].hasFormat(NODE_MIME))
        self.assertEqual(len(window.WINDOWS), 2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertIn(node, second.tab_panels)

    def test_drop_off_bar(self) -> None:
        """A tab dropped on the window off its bar springs back."""
        data: QMimeData = QMimeData()
        data.setData(
            TAB_MIME, QByteArray(f"{id(self.top.tab_bar)} 1".encode())
        )
        event: QDropEvent = QDropEvent(
            QPointF(5.0, 300.0),
            Qt.DropAction.MoveAction,
            data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        self.top.dropEvent(event)
        self.assertFalse(event.isAccepted())
        self.assertEqual(self.names(), ["(tree)", "a", "b"])

    def width_of(self, node: str) -> int:
        """Return a tab's panel's width in the splitter.

        Arguments:
        * `node` (`str`): The tab's node.

        Returns:
        * (`int`): Its width.
        """
        index: int = self.top.splitter.indexOf(self.top.tab_panels[node])
        return self.top.splitter.sizes()[index]

    def test_widths_shared(self) -> None:
        """Shown panels share the width equally; hidden ones get none
        (#b10)."""
        self.top.resize(1200, 600)
        qt_app.process_events()
        self.top.fit_tree()
        self.assertLessEqual(abs(self.width_of("a") - self.width_of("b")), 2)
        self.top.tab_eye(1)
        self.top.fit_tree()
        self.assertEqual(self.width_of("a"), 0)

    def test_running_machine_x_refused(self) -> None:
        """A running machine's tab is not closed (#b08h)."""
        mill = control("Mill", Due("T05", 0.5, 2.0, False), ["running"])
        self.top.connect_machine(mill)
        self.top.open_machine("Mill")
        node: str = "(machine Mill)"
        place: int = [tab.node for tab in self.top.tab_holder.tabs].index(node)
        self.top.tab_close(place)
        self.assertIn(node, self.top.tab_panels)
        self.assertIn("stop it before closing", self.model.latest().text)

    def test_undo_line_beside(self) -> None:
        """The Undo line sits beside [Undo] [Redo] (#b16)."""
        layout: object = self.top.undo_bar.layout()
        assert isinstance(layout, QHBoxLayout)
        self.assertGreaterEqual(layout.indexOf(self.top.undo_bar.line), 0)
        self.assertGreaterEqual(
            layout.indexOf(self.top.undo_bar.undo_button), 0
        )

    def test_place_at(self) -> None:
        """A drop lands before the first tab whose middle is right."""
        tab_bar: TabBar = self.top.tab_bar
        right: int = tab_bar.frames[-1].geometry().right() + 1
        self.assertEqual(tab_bar.place_at(0.0), 0)
        self.assertEqual(tab_bar.place_at(float(right)), 3)


if __name__ == "__main__":
    unittest.main()
