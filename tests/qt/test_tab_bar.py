"""Tests for `layeredtree.gui.tab_bar`: tabs dropped by the mouse."""

import tempfile
import unittest
from pathlib import Path
from typing import cast
from unittest import mock

from PySide6.QtCore import (
    QByteArray,
    QEvent,
    QMimeData,
    QPoint,
    QPointF,
    QRect,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QDrag,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFocusEvent,
    QFontMetrics,
    QImage,
    QMouseEvent,
    QPixmap,
)
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLayout,
    QSplitter,
    QSplitterHandle,
    QToolButton,
    QTreeWidgetItem,
    QWidget,
)

from layeredtree import history
from layeredtree.gui import measure, window
from layeredtree.gui import tab_bar as tab_bar_module
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.gui.doc_viewer import DocView
from layeredtree.gui.drags import DROP_TAKEN, NODE_MIME
from layeredtree.gui.tab_bar import (
    DRAG_INSIDE,
    TAB_MIME,
    ShortenedName,
    TabBar,
    TabFrame,
    watching,
)
from layeredtree.gui.theme import colors
from layeredtree.gui.tree import ROOT_PATH
from layeredtree.gui.views import GripHandle, Panel
from layeredtree.gui_states import Area
from layeredtree.overrides import override
from layeredtree.tabs import LAST_EYE, TREE
from tests import qt_app

# Class `FakeDrag`:
# A callable stand in needs no other public method.


class FakeDrag:  # pylint: disable=too-few-public-methods
    """Stands in for `tab_bar.run_drag()`: records each drag's data and
    ends it as told, inside our windows or outside them.

    Attributes:
    * `inside` (`bool`): Whether the pointer ends over our windows.
    * `done` (`Qt.DropAction`): What the drop did.
    * `drop_on` (`TabBar | None`): A bar the drag is dropped on, at its
      start, before it ends as told (#b43), or `None`.
    * `data` (`list[QMimeData]`): Each drag's data.
    """

    def __init__(
        self,
        *,
        inside: bool,
        done: Qt.DropAction,
        drop_on: TabBar | None = None,
    ) -> None:
        """Make the stand in.

        Arguments:
        * `inside` (`bool`): Whether the pointer ends over our windows.
        * `done` (`Qt.DropAction`): What the drop did.
        * `drop_on` (`TabBar | None`): A bar to drop on first, or
          `None`.
        """
        self.inside: bool = inside
        self.done: Qt.DropAction = done
        self.drop_on: TabBar | None = drop_on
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
        # As `run_drag()` starts a drag; then the drop, if any; then
        # the end as told.
        DROP_TAKEN[0] = False
        data: QMimeData | None = drag.mimeData()
        assert data is not None
        self.data.append(data)
        if self.drop_on is not None:
            drop(self.drop_on, data, 0.0)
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


# Function `pane_edges()`:
def pane_edges(top: window.Window, widget: QWidget) -> tuple[int, int]:
    """Return a pane's left and right edges in its window's tab bar.

    Arguments:
    * `top` (`window.Window`): The window.
    * `widget` (`QWidget`): The pane.

    Returns:
    * (`tuple[int, int]`): Its left and right edges.
    """
    left: int = (
        widget.mapTo(top, QPoint(0, 0)).x()
        - top.tab_bar.mapTo(top, QPoint(0, 0)).x()
    )
    return left, left + widget.width()


def open_last(top: window.Window, node: str) -> None:
    """Open a node's tab at the right end of a window's bar, focused,
    as a tree click did before new tabs went right of the tree tab
    (`T.g~6` #g88q): the tests below were written that way.

    Arguments:
    * `top` (`window.Window`): The window.
    * `node` (`str`): The node's path.
    """
    top.model.tabs.open_at(top.tab_number(), node, at=len(top.tab_holder.tabs))
    top.show_tabs()


class TabsCase(ActingTest):
    """A window with tabs, for the tests below."""

    # The two tabs opened, made up: no node of the tree.
    NODES: tuple[str, str] = ("a", "b")

    @override
    def setUp(self) -> None:
        """One window, its root tab closed, the two tabs open."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.model: App = App(None)
        self.top: window.Window = window.Window(self.model)
        self.top.show()
        self.addCleanup(qt_app.close_every_window)
        self.act("tab_close", node=str(ROOT_PATH))
        node: str
        for node in self.NODES:
            open_last(self.top, node)
        qt_app.process_events()

    def names(self) -> list[str]:
        """Return the window's tabs, left to right.

        Returns:
        * (`list[str]`): Their nodes.
        """
        return cast(list[str], self.shown("window 0")["tabs"])

    def toggle(self, node: str) -> None:
        """Show or hide a tab's view by clicks on the tab, which first
        focus it (`T.g~6` #g47).

        Arguments:
        * `node` (`str`): The tab's node.
        """
        fields: Area = self.shown("window 0")
        if node in cast(list[str], fields["open"]) and fields["focus"] != node:
            self.act("tab_name", node=node)
        self.act("tab_name", node=node)

    def to_desktop(self, node: str) -> window.Window:
        """Drop a tab on the desktop.

        Arguments:
        * `node` (`str`): The tab's node.

        Returns:
        * (`window.Window`): The new window.
        """
        self.act("tab_to_desktop", nodes=[node])
        return window.WINDOWS[-1]


class TabBarTest(TabsCase):
    """Tabs and tree nodes dragged and dropped (`T.g~6` #G13)."""

    def test_reorder_by_drop(self) -> None:
        """A tab dropped left of the first lands just right of the
        tree tab, glued at the far left (#g88t)."""
        tab_bar: TabBar = self.top.tab_bar
        data: QMimeData = QMimeData()
        data.setData(TAB_MIME, QByteArray(f"{tab_bar.number} 2".encode()))
        drop(tab_bar, data, 0.0)
        self.assertEqual(self.names(), ["(workspace)", "b", "a"])
        self.assertEqual(
            self.top.splitter.indexOf(self.top.tab_panels["b"]), 1
        )

    def test_node_by_drop(self) -> None:
        """Tree nodes dropped on the tab_bar open there (#a98)."""
        tab_bar: TabBar = self.top.tab_bar
        data: QMimeData = QMimeData()
        data.setData(NODE_MIME, QByteArray(b"c\nd"))
        drop(tab_bar, data, 0.0)
        self.assertEqual(self.names(), ["(workspace)", "c", "d", "a", "b"])
        self.assert_shown("window 0", focus="d")

    def test_nodes_off_every_window(self) -> None:
        """Tree nodes dropped outside every window: one new window with
        their tabs, the moved one's panel kept (#a98)."""
        panel: object = self.top.tab_panels["a"]
        self.top.nodes_left("c\na")
        self.assert_shown("gui", windows=2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertEqual(
            [tab.node for tab in second.tab_holder.tabs],
            ["(workspace)", "c", "a"],
        )
        self.assertIs(second.tab_panels["a"], panel)
        self.assertEqual(self.names(), ["(workspace)", "b"])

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
        self.assert_shown("gui", windows=2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertIs(second.tab_panels["a"], panel)
        self.assertEqual(self.names(), ["(workspace)", "b"])

    def test_drop_on_own_bar_reported_untaken(self) -> None:
        """A tab dropped on its own bar is reordered, and no window is
        made, though Qt reports the drag as not taken and the pointer
        as gone (as on Wayland, #b43)."""
        fake: FakeDrag = FakeDrag(
            inside=False,
            done=Qt.DropAction.IgnoreAction,
            drop_on=self.top.tab_bar,
        )
        self.drag_frame(2, fake)
        self.assert_shown("gui", windows=1)
        self.assertEqual(self.names(), ["(workspace)", "b", "a"])

    def test_new_window_cursor(self) -> None:
        """Where nothing takes a drag, its cursor is a green "+": let go
        for a new window (#b53)."""
        drag: QDrag = QDrag(self.top.tab_bar)
        drag.setMimeData(QMimeData())
        ignored: Qt.DropAction = Qt.DropAction.IgnoreAction
        with mock.patch.object(QDrag, "exec", return_value=ignored):
            tab_bar_module.run_drag(
                drag, Qt.DropAction.MoveAction, Qt.DropAction.MoveAction
            )
        cursor: QPixmap = drag.dragCursor(ignored)
        self.assertFalse(cursor.isNull())
        image: QImage = cursor.toImage()
        centre: QColor = image.pixelColor(
            image.width() // 2, image.height() // 2
        )
        self.assertEqual(centre.name(), "#ffffff")

    def test_insertion_marker(self) -> None:
        """A tab dragged over a bar shows a marker where it would land;
        leaving or dropping takes it away (#b56)."""
        self.act("window_resize", width=1200, height=600)
        tab_bar: TabBar = self.top.tab_bar
        data: QMimeData = QMimeData()
        data.setData(TAB_MIME, QByteArray(f"{tab_bar.number} 2".encode()))

        # Over the left part of tab `a`: just left of it.
        at: QPoint = QPoint(tab_bar.frames[1].geometry().left() + 3, 5)
        moving: QDragMoveEvent = QDragMoveEvent(
            at,
            Qt.DropAction.MoveAction,
            data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        tab_bar.dragMoveEvent(moving)
        self.assertTrue(tab_bar.mark.isVisibleTo(tab_bar))
        # Centred over the gap between the two tabs, whatever its width.
        middle: int = tab_bar.mark.geometry().center().x()
        gap: int = (
            tab_bar.frames[0].geometry().right()
            + 1
            + tab_bar.frames[1].geometry().left()
        ) // 2
        self.assertLessEqual(abs(middle - gap), 1)

        # Leaving takes it away; so does a drop.
        tab_bar.dragLeaveEvent(QDragLeaveEvent())
        self.assertFalse(tab_bar.mark.isVisibleTo(tab_bar))
        tab_bar.dragMoveEvent(moving)
        drop(tab_bar, data, float(at.x()))
        self.assertFalse(tab_bar.mark.isVisibleTo(tab_bar))

    def test_new_window_strips(self) -> None:
        """While a drag is outside our windows, each window shows "Let
        go: new window" strips; coming back takes them away, and a
        quick move between two widgets never shows them (#b56)."""
        watcher: tab_bar_module.DragWatcher = tab_bar_module.DragWatcher()
        leave: QEvent = QEvent(QEvent.Type.DragLeave)
        enter: QEvent = QEvent(QEvent.Type.DragEnter)

        # Out, and staying out: the timer runs out, the strips show
        # (its slot called here: a timer's firing is not dependable
        # within a long suite).
        watcher.eventFilter(self.top, leave)
        self.assertTrue(watcher.outside.isActive())
        watcher.outside.stop()
        watcher.check_outside()
        strips: list[QWidget] = tab_bar_module.STRIPS[id(self.top)]
        words: list[str] = [
            strip.text() for strip in strips if isinstance(strip, QLabel)
        ]
        self.assertIn(tab_bar_module.LET_GO, words)
        self.assertTrue(all(strip.isVisibleTo(self.top) for strip in strips))

        # Back in: gone.
        watcher.eventFilter(self.top, enter)
        self.assertEqual(tab_bar_module.STRIPS, {})

        # Out and straight back in: the timer stops; were it to fire
        # late, nothing shows.
        watcher.eventFilter(self.top, leave)
        watcher.eventFilter(self.top, enter)
        self.assertFalse(watcher.outside.isActive())
        watcher.check_outside()
        self.assertEqual(tab_bar_module.STRIPS, {})

        # The drag's end takes them away too.
        with watching():
            tab_bar_module.show_strips(True)
        self.assertEqual(tab_bar_module.STRIPS, {})

    def test_mouse_drag_springs_back(self) -> None:
        """Refused or cancelled (Escape) over a window, it springs
        back (#b08g)."""
        fake: FakeDrag = FakeDrag(inside=True, done=Qt.DropAction.IgnoreAction)
        self.drag_frame(1, fake)
        self.assert_shown("gui", windows=1)
        self.assertEqual(self.names(), ["(workspace)", "a", "b"])

    def test_press_and_release_clicks(self) -> None:
        """A press and release with no drag clicks the name (#b09)."""
        self.toggle("a")
        frame: TabFrame = self.top.tab_bar.frames[1]
        frame.mousePressEvent(mouse(QEvent.Type.MouseButtonPress, 5))
        frame.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease, 5))
        self.assertTrue(self.top.tab_holder.tabs[1].eye)
        self.assert_shown("window 0", focus="a")

    def test_watcher(self) -> None:
        """During a drag, entering a window is inside; leaving,
        outside."""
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
        with watching():
            QApplication.sendEvent(self.top, entering)
            self.assertTrue(DRAG_INSIDE[0])
            QApplication.sendEvent(self.top, QDragLeaveEvent())
            self.assertFalse(DRAG_INSIDE[0])

        # Outside a drag nothing watches.
        QApplication.sendEvent(self.top, entering)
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
        self.assert_shown("gui", windows=2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertIn(node, second.tab_panels)

    def test_drop_off_bar(self) -> None:
        """A tab dropped anywhere on the window lands on its bar, at the
        place nearest the pointer (#c29)."""
        data: QMimeData = QMimeData()
        data.setData(
            TAB_MIME, QByteArray(f"{self.top.tab_bar.number} 1".encode())
        )
        event: QDropEvent = QDropEvent(
            QPointF(5.0, 300.0),
            Qt.DropAction.MoveAction,
            data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        self.top.dropEvent(event)
        self.assertTrue(event.isAccepted())
        self.assertEqual(self.names(), ["(workspace)", "a", "b"])

    def test_place_at(self) -> None:
        """A drop lands before the first tab whose middle is right,
        never left of the tree tab (#g88t)."""
        tab_bar: TabBar = self.top.tab_bar
        right: int = tab_bar.frames[-1].geometry().right() + 1
        self.assertEqual(tab_bar.place_at(0.0), 1)
        self.assertEqual(tab_bar.place_at(float(right)), 3)


class TabWindowTest(TabsCase):
    """Windows, widths and panels with tabs (`T.g~6` #G12)."""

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
        self.act("window_resize", width=1200, height=600)
        self.top.fit_tree()
        self.assertLessEqual(abs(self.width_of("a") - self.width_of("b")), 2)
        self.toggle("a")
        self.top.fit_tree()
        self.assertEqual(self.width_of("a"), 0)

    def test_chapters_share_their_books_tab(self) -> None:
        """A book's chapters clicked in the tree show in the book's one
        tab, which stays on the book (#b08c)."""
        with tempfile.TemporaryDirectory() as temporary:
            # A book in a shop (the Guide is pages now, `T.d~8` #L6).
            shop: Path = Path(temporary).resolve()
            (shop / "shop.toml").write_text('name = "Home"\n')
            docs: Path = shop / "notes"
            docs.mkdir()
            (docs / "SUMMARY.md").write_text(
                "# Notes\n\n* [One](one.md)\n* [Two](two.md)\n"
            )
            (docs / "one.md").write_text("# One\n")
            (docs / "two.md").write_text("# Two\n")
            window.WINDOWS.clear()
            top: window.Window = window.Window(App(shop / "shop.toml"))
            book: str = str(docs / "SUMMARY.md")
            name: str
            for name in ("one.md", "two.md"):
                item: QTreeWidgetItem | None = top.tree.item_at_path(
                    docs / name
                )
                assert item is not None
                top.select_item(item)
                view: object = top.tab_panels[book].summary
                assert isinstance(view, DocView)
                page: str = view.browser.page.toLocalFile()
                self.assertEqual(page, str(docs / name))
            nodes: list[str] = [tab.node for tab in top.tab_holder.tabs]
            self.assertIn(book, nodes)
            self.assertNotIn(str(docs / "one.md"), nodes)
            self.assertNotIn(str(docs / "two.md"), nodes)

    def test_undo_line_beside(self) -> None:
        """The Undo line sits beside [Undo] [Redo] (#b16)."""
        layout: object = self.top.undo_bar.layout()
        assert isinstance(layout, QHBoxLayout)
        self.assertGreaterEqual(layout.indexOf(self.top.undo_bar.line), 0)
        self.assertGreaterEqual(
            layout.indexOf(self.top.undo_bar.undo_button), 0
        )

    def test_shown_in_other_window(self) -> None:
        """A tree click on a node shown in another window focuses its
        tab there, brings that window forward, and says so (#b08a,
        #b18)."""
        second: window.Window = window.Window(self.model)
        self.addCleanup(second.close)
        self.toggle("a")
        with mock.patch.object(window.Window, "to_front") as front:
            second.click_node("a")
        front.assert_called_once_with(second)
        self.assert_shown("gui", message="Shown in window 1.")
        self.assertTrue(self.top.tab_holder.tabs[1].eye)
        self.assert_shown("window 0", focus="a")
        self.assertEqual(
            [tab.node for tab in second.tab_holder.tabs], ["(workspace)"]
        )

    def test_window_least_width(self) -> None:
        """With room, a new tab leaves the window's width alone and
        takes half of its one neighbour's, the others keeping theirs
        (`T.g~6` #g41); the window refuses to shrink below the sum of
        its tabs' least widths, and widens exactly to it when a new tab
        or a tab dropped in needs more (#b74-#b79)."""
        self.act("window_resize", width=1000, height=600)
        width: int = self.top.width()
        kept: int = self.width_of("a")
        pool: int = self.width_of("b") - self.top.splitter.handleWidth()
        open_last(self.top, "c")
        qt_app.process_events()
        self.assertEqual(self.top.width(), width)
        self.assertEqual(self.width_of("a"), kept)
        self.assertEqual(
            (self.width_of("b"), self.width_of("c")),
            (pool - pool // 2, pool // 2),
        )

        # Shrinking stops at the sum of the least widths.
        tab_bar: TabBar = self.top.tab_bar
        least: int = sum(
            tab_bar.least_width(place) for place in range(len(tab_bar.frames))
        )
        self.assertGreaterEqual(self.top.minimumWidth(), least)
        self.act("window_resize", width=100, height=600)
        self.assertEqual(self.top.width(), self.top.minimumWidth())

        # New tabs at the least width: once the tabs need more than the
        # top line, wider, exactly to the new sum (small tabs fit in
        # the top line's width at first, `T.d~8` #g26).
        before: int = self.top.width()
        node: str
        for node in ("d", "e", "f", "g", "h", "i"):
            self.top.click_node(node)
            qt_app.process_events()
            if self.top.width() > before:
                break
        self.assertGreater(self.top.width(), before)
        self.assertEqual(self.top.width(), self.top.minimumWidth())

        # A tab dropped into a window at its least width widens it.
        second: window.Window = self.to_desktop("d")
        self.addCleanup(second.close)
        second.show()
        second.resize(100, 600)
        qt_app.process_events()
        narrow: int = second.width()
        least_before: int = second.splitter.minimumWidth()
        second.tab_dropped(self.top.tab_bar, 3, 1)
        qt_app.process_events()
        self.assertGreater(second.splitter.minimumWidth(), least_before)
        self.assertEqual(second.width(), max(narrow, second.minimumWidth()))

    def test_close_window_drops_its_tabs(self) -> None:
        """Closing a window closes its tabs and panels; its items can
        open again elsewhere (#b08e, #b26)."""
        second: window.Window = self.to_desktop("b")
        panel: object = second.tab_panels["b"]
        second.close()
        qt_app.process_events()
        self.assertFalse(second.machine_timer.isActive())
        self.assertEqual(len(self.model.tabs.windows), 1)
        self.assertIsNone(self.model.tabs.find("b"))
        self.assertNotIn(second, window.WINDOWS)
        self.top.click_node("b")
        self.assertIsNot(self.top.tab_panels["b"], panel)

    def test_tree_only_window_redraws(self) -> None:
        """A window holding only its tree tab redraws on every message
        without failing, so a drag over the tree is not broken (#b53).
        """
        second: window.Window = self.to_desktop(TREE)
        self.addCleanup(second.close)
        self.assertEqual(second.panels, [])
        self.model.say("Can not drop here: it is already in this shop.")
        second.show_new_buttons()
        self.assertIs(second.here(), second)

    def test_tabs_span_their_panes(self) -> None:
        """Each shown tab spans the top of its own pane, edges lined
        up, also after the splitter moves; a hidden tab sits at its
        own width at the tab_bar's right end (#b58)."""
        self.act("window_resize", width=1200, height=600)
        tab_bar: TabBar = self.top.tab_bar
        panes: list[QWidget] = [
            self.top.tree_pane,
            self.top.tab_panels["a"],
            self.top.tab_panels["b"],
        ]
        place: int
        for place, pane in enumerate(panes):
            geometry: QRect = tab_bar.frames[place].geometry()
            self.assertEqual(
                (geometry.left(), geometry.right() + 1),
                pane_edges(self.top, pane),
            )

        # The splitter moved: the tabs follow.
        sizes: list[int] = self.top.splitter.sizes()
        self.top.splitter.setSizes([sizes[0] + 100, sizes[1] - 100, sizes[2]])
        qt_app.process_events()
        self.assertEqual(
            tab_bar.frames[1].geometry().left(),
            pane_edges(self.top, panes[1])[0],
        )

        # Tab `a` closed between open views: nothing of its own below
        # the bar; its tab hangs over the border of its neighbours'
        # views (`T.g~6` #g42).
        self.toggle("a")
        closed: QRect = tab_bar.frames[1].geometry()
        border: int = pane_edges(self.top, self.top.tree_pane)[1]
        self.assertLess(closed.left(), border)
        self.assertGreater(closed.right(), border)
        self.assertEqual(measure.problems(self.top), [])
        self.assertLess(closed.right(), tab_bar.frames[2].geometry().left())

    def test_press_in_pane_focuses_tab(self) -> None:
        """A press anywhere in a panel or the tree, even on a child
        widget that takes the press, focuses and highlights its tab
        (#b57)."""
        tab_bar: TabBar = self.top.tab_bar
        self.assert_shown("window 0", focus="b")

        # A press on a widget inside panel `a`.
        inner: QWidget | None = self.top.tab_panels["a"].tabs.row
        assert inner is not None
        QTest.mousePress(inner, Qt.MouseButton.LeftButton)
        self.assert_shown("window 0", focus="a")
        self.assertEqual(
            tab_bar.frames[1].property("fill"), colors().focus_tab
        )
        self.assertEqual(tab_bar.frames[2].property("fill"), colors().open_tab)

        # A press on the tree's rows focuses the tree tab.
        QTest.mousePress(self.top.tree.viewport(), Qt.MouseButton.LeftButton)
        self.assert_shown("window 0", focus=TREE)
        self.assertEqual(
            tab_bar.frames[0].property("fill"), colors().focus_tab
        )

        # The window made active again focuses nothing new; the Tab
        # key moving into a pane does (#b57).
        self.act("tab_name", node="b")
        viewport: QWidget = self.top.tree.viewport()
        QApplication.sendEvent(
            viewport,
            QFocusEvent(
                QEvent.Type.FocusIn, Qt.FocusReason.ActiveWindowFocusReason
            ),
        )
        self.assert_shown("window 0", focus="b")
        QApplication.sendEvent(
            viewport,
            QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.TabFocusReason),
        )
        self.assert_shown("window 0", focus=TREE)

        # A press on the top line changes nothing.
        QTest.mousePress(self.top.message_label, Qt.MouseButton.LeftButton)
        self.assert_shown("window 0", focus=TREE)

    def test_tree_drag_tidy(self) -> None:
        """A tree drag's refusal is worked out once per place, and its
        message goes when the drag ends (#b52, #b53)."""
        item: QTreeWidgetItem | None = self.top.tree.item_at_path(ROOT_PATH)
        assert item is not None
        self.top.tree.setCurrentItem(item)
        self.model.say("Can not drop here: it is already here.", problem=True)
        self.top.tree.drop_said = "it is already here."
        fake: FakeDrag = FakeDrag(inside=True, done=Qt.DropAction.IgnoreAction)
        with mock.patch.object(tab_bar_module, "run_drag", fake):
            self.top.tree.startDrag(Qt.DropAction.CopyAction)
        self.assert_shown("gui", message="")
        self.assertEqual(self.top.tree.drop_said, "")

    def test_tree_tab_to_desktop(self) -> None:
        """The tree tab dropped on the desktop: a new window with its
        own tree showing; this one keeps its own (#b08d, #b25)."""
        second: window.Window = self.to_desktop(TREE)
        self.addCleanup(second.close)
        self.assertEqual(self.names(), ["(workspace)", "a", "b"])
        self.assertEqual(
            [(tab.node, tab.eye) for tab in second.tab_holder.tabs],
            [("(workspace)", True)],
        )
        self.assertFalse(second.tree_pane.isHidden())

    def test_no_needless_rebuilding(self) -> None:
        """Opening a tab fills only its own panel; clicking a node
        with a tab refreshes only that one (#b22, #b24)."""
        with mock.patch.object(Panel, "show_node", autospec=True) as shown:
            self.top.click_node(str(ROOT_PATH))
            self.assertEqual(shown.call_count, 1)
            item: QTreeWidgetItem | None = self.top.tree.item_at_path(
                ROOT_PATH
            )
            assert item is not None
            self.top.select_item(item)
            self.assertEqual(shown.call_count, 2)
            self.assertIs(
                shown.call_args.args[0], self.top.tab_panels[str(ROOT_PATH)]
            )
            self.toggle("a")
            self.act("tab_name", node="a")
            self.assertEqual(shown.call_count, 2)

    def test_tab_follows_item_away_and_back(self) -> None:
        """A tab closes when its item goes, and opens again where it
        was when the item comes back, as [Undo] brings it (#b12,
        #G14); a tab named in parentheses is never closed."""
        with tempfile.TemporaryDirectory() as temporary:
            shop: Path = Path(temporary) / "shop.toml"
            shop.write_text('name = "Home"\n')
            notes: Path = Path(temporary) / "notes.md"
            notes.write_text("# Notes\n")
            model: App = App(shop)
            top: window.Window = window.Window(model)
            top.click_node(str(notes))
            top.click_node(str(shop))
            top.click_node("(machine Mill)")
            before: list[str] = [tab.node for tab in top.tab_holder.tabs]

            # Gone: its tab and panel close.
            notes.unlink()
            model.reload_tree()
            self.assertIsNone(model.tabs.find(str(notes)))
            self.assertNotIn(str(notes), top.tab_panels)
            self.assertIsNotNone(model.tabs.find("(machine Mill)"))

            # Back: in its old place.
            notes.write_text("# Notes\n")
            model.reload_tree()
            self.assertEqual([tab.node for tab in top.tab_holder.tabs], before)
            self.assertIn(str(notes), top.tab_panels)

    def test_restyled_only_on_change(self) -> None:
        """A panel is restyled only when it becomes current or stops
        being so: restyling an outline editor is slow (#b22)."""
        panel: Panel = self.top.tab_panels["a"]
        panel.set_current(True)
        with mock.patch.object(
            Panel, "setStyleSheet", autospec=True
        ) as restyled:
            panel.set_current(True)
            self.assertEqual(restyled.call_count, 0)
            panel.set_current(False)
            self.assertEqual(restyled.call_count, 1)


class PanelTest(TabsCase):
    """Panels shown in tabs: fields, roles, keys, the outline editor,
    the message (#b42, #b44-#b46, #b22)."""

    def test_long_message_shortened(self) -> None:
        """A long message is shortened in the middle, its start and end
        shown, the whole in its tooltip (#b42)."""
        # Wide enough for the top line's buttons, [Add Source] among
        # them (`T.d~8` #i57).
        self.act("window_resize", width=800, height=400)
        long: str = "The start. " + "x" * 300 + " The end."
        self.model.say(long)
        qt_app.process_events()
        shown: str = self.top.message_label.displayed()
        self.assertEqual(self.top.message_label.toolTip(), long)
        self.assertIn("…", shown)
        self.assertTrue(shown.startswith("The start"))
        self.assertTrue(shown.endswith("The end."))

    def test_wide_panel_scrolls_inside(self) -> None:
        """A panel narrower than its content scrolls inside itself, so
        the panels still share the window's width (#b55)."""
        self.act("window_resize", width=1000, height=600)
        panel: Panel = self.top.tab_panels["a"]
        wide: QWidget = QWidget()
        wide.setMinimumWidth(2000)
        layout: QLayout | None = panel.inner.layout()
        assert layout is not None
        layout.addWidget(wide)
        self.top.fit_tree()
        qt_app.process_events()
        self.assertLess(panel.width(), 1000)
        self.assertGreater(panel.scroller.horizontalScrollBar().maximum(), 0)
        # Its tab's least width: no closed tab hangs over it (#g42).
        self.assertEqual(panel.minimumWidth(), self.top.tab_bar.least_width(1))


class LeastWidthTest(TabsCase):
    """A tab's least width and its shortened name (#G19b)."""

    def test_least_width(self) -> None:
        """A tab's least width keeps its circle, eye, three letters and
        "...", and X: less than its whole name needs."""
        self.top.click_node("abcdefghijklmnop")
        qt_app.process_events()
        tab_bar: TabBar = self.top.tab_bar
        place: int = 1
        name: ShortenedName = tab_bar.names[place]
        metrics: QFontMetrics = name.fontMetrics()
        self.assertEqual(
            name.minimumSizeHint().width(),
            metrics.horizontalAdvance("abc\u2026"),
        )
        least: int = tab_bar.least_width(place)
        self.assertLess(least, tab_bar.frames[place].sizeHint().width())
        closer: QToolButton | None = tab_bar.closers[place]
        assert closer is not None
        self.assertGreater(
            least,
            name.minimumSizeHint().width() + closer.sizeHint().width(),
        )

    def test_shortened(self) -> None:
        """Narrow, the name shows its start and "...", never fewer than
        its kept letters; wide, all of it; `text()` is always whole."""
        name: ShortenedName = ShortenedName("abcdefghijklmnop", 3)
        name.resize(name.minimumSizeHint().width(), 20)
        self.assertEqual(name.shown(), "abc\u2026")
        name.resize(2, 20)
        self.assertEqual(name.shown(), "abc\u2026")
        name.resize(1000, 20)
        self.assertEqual(name.shown(), "abcdefghijklmnop")
        self.assertEqual(name.text(), "abcdefghijklmnop")

    def test_running_mark_kept(self) -> None:
        """A running tab keeps its mark as well as three letters."""
        name: ShortenedName = ShortenedName("\u25b6 abcdefgh", 5)
        name.resize(2, 20)
        self.assertEqual(name.shown(), "\u25b6 abc\u2026")

    def test_short_name_whole(self) -> None:
        """A name no longer than the kept letters shows whole."""
        name: ShortenedName = ShortenedName("ab", 3)
        self.assertEqual(
            name.minimumSizeHint().width(),
            name.fontMetrics().horizontalAdvance("ab"),
        )


class RegionsTest(TabsCase):
    """Closed tabs own nothing below the bar; the open views share it
    (`T.g~6` #G19d, #g42)."""

    def test_closed_owns_nothing(self) -> None:
        """A closed tab's view hides and nothing takes its place; its
        neighbours share the room; opened, its view is back in place."""
        self.toggle("a")
        self.assertTrue(self.top.tab_panels["a"].isHidden())
        self.assertEqual(
            self.top.splitter.indexOf(self.top.tab_panels["a"]), 1
        )
        tree: tuple[int, int] = pane_edges(self.top, self.top.tree_pane)
        other: tuple[int, int] = pane_edges(self.top, self.top.tab_panels["b"])
        self.assertEqual(other[0] - tree[1], self.top.splitter.handleWidth())
        self.assertEqual(measure.problems(self.top), [])
        self.toggle("a")
        self.assertFalse(self.top.tab_panels["a"].isHidden())
        self.assertEqual(measure.problems(self.top), [])

    def test_only_movable_handles(self) -> None:
        """A handle moves only with an open view on each side (#b86)."""
        splitter: QSplitter = self.top.splitter

        def movable(index: int) -> bool:
            """Return whether a region's left handle can move."""
            qt_app.process_events()
            handle: QSplitterHandle | None = splitter.handle(index)
            assert isinstance(handle, GripHandle)
            return handle.movable

        # The tree alone open: no handle moves.
        self.toggle("a")
        self.toggle("b")
        self.assertEqual([movable(1), movable(2)], [False, False])

        # `b` open again, `a` closed between: the handle before `b`
        # moves, and dragged, the two open views change width.
        self.toggle("b")
        self.assertTrue(movable(2))
        before: list[int] = splitter.sizes()
        told: object = self.act("handle_drag", handle=2, by=-20).result
        assert isinstance(told, list)
        after: list[int] = splitter.sizes()
        self.assertEqual(
            (after[0], after[2]), (before[0] - 20, before[2] + 20)
        )
        self.assertEqual(told[0]["problems"], [])

    def test_closed_tree_at_the_left(self) -> None:
        """The tree and `a` closed at the left: their tabs at the bar's
        left end, over `b`'s view, which reaches the window's left
        side (#g42)."""
        self.toggle(TREE)
        self.toggle("a")
        self.assertEqual(measure.problems(self.top), [])
        self.assertTrue(self.top.tree_pane.isHidden())
        tab_bar: TabBar = self.top.tab_bar
        self.assertEqual(tab_bar.frames[0].geometry().left(), 0)
        self.assertEqual(pane_edges(self.top, self.top.tab_panels["b"])[0], 0)
        self.toggle("a")
        self.assertEqual(measure.problems(self.top), [])

    def test_runs_of_closed_tabs(self) -> None:
        """Two or three closed tabs between open views: side by side,
        hanging over the border between them (#g42)."""
        open_last(self.top, "c")
        open_last(self.top, "d")
        self.act("window_resize", width=1400, height=400)
        self.toggle("a")
        self.toggle("b")
        self.assertEqual(measure.problems(self.top), [])
        frames: list[TabFrame] = self.top.tab_bar.frames
        self.assertEqual(
            frames[1].geometry().right() + 1, frames[2].geometry().left()
        )
        self.toggle("c")
        self.assertEqual(measure.problems(self.top), [])

    def test_leaving_tab_widens_its_neighbours(self) -> None:
        """A tab that leaves gives its width to the open views beside
        it, half each; views further away keep theirs (#c32)."""
        open_last(self.top, "c")
        open_last(self.top, "d")
        self.act("window_resize", width=1400, height=400)
        panes: list[QWidget] = [
            self.top.tree_pane,
            *(self.top.tab_panels[node] for node in ("a", "b", "c", "d")),
        ]
        before: list[int] = [pane.width() for pane in panes]
        self.act("tab_close", node="b")
        after: list[int] = [pane.width() for pane in panes]
        self.assertEqual(after[0], before[0])
        self.assertEqual(after[4], before[4])
        gained: int = before[2] + self.top.splitter.handleWidth()
        self.assertEqual(after[1], before[1] + gained - gained // 2)
        self.assertEqual(after[3], before[3] + gained // 2)
        self.assertEqual(measure.problems(self.top), [])

    def five(self) -> list[QWidget]:
        """Open `c` and `d` too in a wide window; return the five panes,
        the tree's first."""
        open_last(self.top, "c")
        open_last(self.top, "d")
        self.act("window_resize", width=1400, height=400)
        return [
            self.top.tree_pane,
            *(self.top.tab_panels[node] for node in ("a", "b", "c", "d")),
        ]

    def test_eye_closed_gives_to_neighbours(self) -> None:
        """An eye closed gives its view's width, and its handle's, to
        the open views beside it, half each; others keep theirs
        (`T.g~6` #g39)."""
        panes: list[QWidget] = self.five()
        before: list[int] = [pane.width() for pane in panes]
        self.toggle("b")
        after: list[int] = [pane.width() for pane in panes]
        gained: int = before[2] + self.top.splitter.handleWidth()
        self.assertEqual((after[0], after[4]), (before[0], before[4]))
        self.assertEqual(after[1], before[1] + gained - gained // 2)
        self.assertEqual(after[3], before[3] + gained // 2)
        self.assertEqual(measure.problems(self.top), [])

    def test_opened_takes_a_third(self) -> None:
        """An eye opened between two open views takes a third of their
        widths, each keeping a third; others keep theirs (#g41)."""
        panes: list[QWidget] = self.five()
        self.toggle("b")
        before: list[int] = [pane.width() for pane in panes]
        self.toggle("b")
        after: list[int] = [pane.width() for pane in panes]
        pool: int = before[1] + before[3] - self.top.splitter.handleWidth()
        self.assertEqual(after[2], pool // 3)
        self.assertEqual(after[1] + after[3], pool - pool // 3)
        self.assertLessEqual(abs(after[1] - after[3]), 1)
        self.assertEqual((after[0], after[4]), (before[0], before[4]))
        self.assertEqual(measure.problems(self.top), [])

    def test_dragged_widths_kept(self) -> None:
        """A border the user dragged stays put while a tab elsewhere
        closes and opens again (#g34b, #g39)."""
        panes: list[QWidget] = self.five()
        self.act("handle_drag", handle=1, by=60)
        tree: int = panes[0].width()
        self.toggle("c")
        self.toggle("c")
        self.assertEqual(panes[0].width(), tree)
        self.assertEqual(measure.problems(self.top), [])

    def test_branch_keeps_widths(self) -> None:
        """A tree branch opened or closed moves no border (#g44a)."""
        panes: list[QWidget] = self.five()
        before: list[int] = [pane.width() for pane in panes]
        self.top.tree_opened(QTreeWidgetItem())
        qt_app.process_events()
        self.assertEqual([pane.width() for pane in panes], before)

    def test_resize_keeps_proportions(self) -> None:
        """A wider window widens every view in proportion (#g40a)."""
        panes: list[QWidget] = self.five()
        self.act("handle_drag", handle=1, by=60)
        before: list[int] = [pane.width() for pane in panes]
        self.act("window_resize", width=2800, height=400)
        after: list[int] = [pane.width() for pane in panes]
        ratio: float = sum(after) / sum(before)
        place: int
        for place, width in enumerate(before):
            self.assertLessEqual(abs(after[place] - width * ratio), 3)

    def test_open_tree_never_narrow(self) -> None:
        """The open tree, squeezed by its handle, stops at its tab's
        width plus half the closed tab hanging over it, like any open
        view; its contents always show (#c36, #g42)."""
        self.act("window_resize", width=900, height=400)
        self.toggle("a")
        splitter: QSplitter = self.top.splitter
        sizes: list[int] = splitter.sizes()
        splitter.setSizes([0, sizes[1], sizes[0] + sizes[2]])
        qt_app.process_events()
        qt_app.process_events()
        over: int = self.top.tab_bar.least_width(1)
        self.assertEqual(
            self.top.tree_pane.width(),
            self.top.tab_bar.least_width(0) + over - over // 2,
        )
        self.assertFalse(self.top.tree.isHidden())
        self.assertEqual(measure.problems(self.top), [])

        # `a` open again: the tree stops at its own tab's width.
        self.toggle("a")
        sizes = splitter.sizes()
        splitter.setSizes([0, sizes[0] + sizes[1], sizes[2]])
        qt_app.process_events()
        qt_app.process_events()
        self.assertEqual(
            self.top.tree_pane.width(), self.top.tab_bar.least_width(0)
        )
        self.assertFalse(self.top.tree.isHidden())
        self.assertEqual(measure.problems(self.top), [])

    def test_tree_closed(self) -> None:
        """The tree closed has nothing below the bar, no green band; its
        tab at the left end, then moved between `a` and `b`, hanging
        over their border (#b92, #g42)."""
        self.act("window_resize", width=900, height=400)
        self.toggle(TREE)
        self.assertTrue(self.top.tree_pane.isHidden())
        tab_bar: TabBar = self.top.tab_bar
        self.assertEqual(tab_bar.frames[0].geometry().left(), 0)
        self.assertEqual(pane_edges(self.top, self.top.tab_panels["a"])[0], 0)
        self.assertEqual(measure.problems(self.top), [])

        # It can not be moved: glued at the far left (#g88t).
        self.top.tab_dropped(tab_bar, 0, 2)
        qt_app.process_events()
        self.assertEqual(
            [tab.node for tab in self.top.tab_holder.tabs], [TREE, "a", "b"]
        )
        self.assertEqual(measure.problems(self.top), [])

    def test_drop_beside_the_bar(self) -> None:
        """A tab dropped level with the bar, left or right of it, lands
        at that end, as in a browser; lower down too (#c29)."""
        tab_bar: TabBar = self.top.tab_bar
        level: int = tab_bar.mapTo(self.top, QPoint(0, 2)).y()
        data: QMimeData = QMimeData()
        data.setData(TAB_MIME, QByteArray(f"{tab_bar.number} 2".encode()))

        def drop_at(x: float, y: float) -> bool:
            """Drop the tab on the window; tell whether it was taken."""
            event: QDropEvent = QDropEvent(
                QPointF(x, y),
                Qt.DropAction.MoveAction,
                data,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            self.top.dropEvent(event)
            return event.isAccepted()

        self.assertTrue(drop_at(1.0, float(level)))
        self.assertEqual(self.names(), ["(workspace)", "b", "a"])
        data.setData(TAB_MIME, QByteArray(f"{tab_bar.number} 1".encode()))
        self.assertTrue(drop_at(float(self.top.width() - 1), float(level)))
        self.assertEqual(self.names(), ["(workspace)", "a", "b"])
        self.assertTrue(drop_at(5.0, 300.0))

    def test_drop_on_a_lone_tab(self) -> None:
        """A tab dropped on a window holding only its tree tab goes
        after it, the tree being glued at the far left (#g88t), over
        the bar or the view below it, and takes half the width
        (`T.g~6` #g38, #g41)."""
        second: window.Window = self.to_desktop("a")
        self.addCleanup(second.close)
        second.show()
        self.act("tab_close", node="b")
        self.act("window_resize", width=1000, height=600)
        self.assertEqual(self.names(), [TREE])
        whole: int = self.top.tree_pane.width()

        def drop_at(fraction: float) -> None:
            """Drop `second`'s `a` over this window's view, that far
            across it."""
            place: int = [tab.node for tab in second.tab_holder.tabs].index(
                "a"
            )
            data: QMimeData = QMimeData()
            data.setData(
                TAB_MIME,
                QByteArray(f"{second.tab_bar.number} {place}".encode()),
            )
            event: QDropEvent = QDropEvent(
                QPointF(self.top.width() * fraction, 300.0),
                Qt.DropAction.MoveAction,
                data,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            self.top.dropEvent(event)
            qt_app.process_events()

        # Left of the middle: still after the tree, glued at the far
        # left (#g88t); half its width each.
        drop_at(0.25)
        self.assertEqual(self.names(), [TREE, "a"])
        pool: int = whole - self.top.splitter.handleWidth()
        self.assertLessEqual(
            abs(self.top.tab_panels["a"].width() - pool // 2), 1
        )
        self.assertEqual(measure.problems(self.top), [])

        # Back to `second`, then right of the middle: after the tree.
        second.tab_dropped(self.top.tab_bar, 1, 1)
        qt_app.process_events()
        self.assertEqual(self.names(), [TREE])
        drop_at(0.75)
        self.assertEqual(self.names(), [TREE, "a"])
        self.assertEqual(measure.problems(self.top), [])

    def shade(self, place: int) -> str:
        """Return a tab's fill colour, as drawn (`paint_tab()`)."""
        return str(self.top.tab_bar.frames[place].property("fill"))

    def test_tabs_coloured_by_state(self) -> None:
        """Closed light red, open light yellow, open and focused
        moderate green; the tree tab too (`T.g~6` #g47, #g54a)."""
        focus: int = self.top.tab_holder.focus
        other: int = 1 if focus == 2 else 2
        self.assertEqual(self.shade(other), colors().open_tab)
        self.assertEqual(self.shade(focus), colors().focus_tab)
        self.assertEqual(self.shade(0), colors().open_tab)
        self.toggle(self.names()[other])
        self.toggle(TREE)
        self.assertEqual(self.shade(other), colors().closed_tab)
        self.assertEqual(self.shade(0), colors().closed_tab)

    def test_click_moves_along(self) -> None:
        """A click on a tab: closed, it opens and is focused; open, it
        is focused; focused, it closes (#g47)."""
        tab_bar: TabBar = self.top.tab_bar

        def click(place: int) -> tuple[bool, bool]:
            """Click a tab; return whether it is open and focused."""
            QTest.mouseClick(tab_bar.names[place], Qt.MouseButton.LeftButton)
            qt_app.process_events()
            return (
                self.top.tab_holder.tabs[place].eye,
                self.top.tab_holder.focus == place,
            )

        unfocused: int = 1 if self.top.tab_holder.focus == 2 else 2
        self.assertEqual(click(unfocused), (True, True))
        self.assertEqual(click(unfocused), (False, True))
        self.assertTrue(
            self.top.tab_panels[self.names()[unfocused]].isHidden()
        )
        self.assertEqual(click(unfocused), (True, True))

    def test_refused_click_said(self) -> None:
        """The tree alone open, focused, clicked: it stays open, the
        reason on the top line and as its tooltip, the pointer "not
        allowed" (#g48)."""
        self.toggle("a")
        self.toggle("b")
        self.act("tab_name", node=TREE)
        name: ShortenedName = self.top.tab_bar.names[0]
        self.assertEqual(name.toolTip(), LAST_EYE)
        self.assertEqual(name.cursor().shape(), Qt.CursorShape.ForbiddenCursor)
        QTest.mouseClick(name, Qt.MouseButton.LeftButton)
        qt_app.process_events()
        self.assertFalse(self.top.tree_pane.isHidden())
        self.assert_shown("gui", message=LAST_EYE)

    def test_tree_tab_special(self) -> None:
        """The tree tab says "WORKSPACE" in bold, outlined in dark blue; the
        tree's background is light blue; it has no X (#g52, #g54a);
        "WORKSPACE (NAME)", the active view's name (`T.g~6` #S5)."""
        tab_bar: TabBar = self.top.tab_bar
        self.assertEqual(tab_bar.names[0].text(), "WORKSPACE (Tidy)")
        self.act("view_choose", name="Everything")
        self.assertEqual(tab_bar.names[0].text(), "WORKSPACE (Everything)")
        self.assertTrue(tab_bar.names[0].font().bold())
        self.assertIn(colors().tree_edge, tab_bar.frames[0].styleSheet())
        self.assertNotIn(colors().tree_edge, tab_bar.frames[1].styleSheet())
        self.assertIn(colors().tree_pane, self.top.tree.styleSheet())
        self.assertIsNone(tab_bar.closers[0])


class UndoTabsTest(TabsCase):
    """[Undo] and [Redo] of tab and window changes (#b54).  The button
    reads the tree again, which closes a made up node's tab, but never
    one named in parentheses (#G14)."""

    NODES = ("(a)", "(b)")

    def nodes(self, top: window.Window | None = None) -> list[str]:
        """Return a window's tabs, eyes shown as " (hidden)".

        Arguments:
        * `top` (`window.Window | None`): The window; the first if
          `None`.

        Returns:
        * (`list[str]`): Its tabs.
        """
        shown: window.Window = self.top if top is None else top
        return [
            tab.node if tab.eye else f"{tab.node} (hidden)"
            for tab in shown.tab_holder.tabs
        ]

    def test_move_undone(self) -> None:
        """A tab moved, undone and redone; the Undo line says what."""
        self.act("tab_drag", node="(b)", to_window=0, at=0)
        self.assertEqual(self.nodes(), ["(workspace)", "(b)", "(a)"])
        self.assert_shown("gui", undo="Undo: moved the (b) tab (MCP)")
        self.act("history_button", label="Undo")
        self.assertEqual(self.nodes(), ["(workspace)", "(a)", "(b)"])
        self.act("history_button", label="Redo")
        self.assertEqual(self.nodes(), ["(workspace)", "(b)", "(a)"])

    def test_runs_merge_edits_apart(self) -> None:
        """A tab hidden again and again is one entry, showing it being
        browsing (#b54a2); a file change between is its own (#b54b).
        """
        depth: int = len(self.model.history.done)
        self.toggle("(a)")
        self.toggle("(a)")
        self.toggle("(a)")
        self.assertEqual(len(self.model.history.done), depth + 1)
        with tempfile.TemporaryDirectory() as temporary:
            notes: Path = Path(temporary) / "notes.txt"
            with self.model.history.action("wrote notes") as action:
                action.touch(notes)
                notes.write_text("x")
            self.toggle("(a)")
            self.toggle("(a)")
            self.assertEqual(len(self.model.history.done), depth + 3)
            self.act("history_button", label="Undo")
            self.assertEqual(self.nodes(), ["(workspace)", "(a)", "(b)"])
            self.act("history_button", label="Undo")
            self.assertFalse(notes.exists())
            self.act("history_button", label="Undo")
            self.assertEqual(self.nodes(), ["(workspace)", "(a)", "(b)"])

    def test_desktop_undone(self) -> None:
        """A tab dropped on the desktop: undone, its window goes and
        the same panel comes back; redone, a window again."""
        panel: Panel = self.top.tab_panels["(b)"]
        self.to_desktop("(b)")
        self.assert_shown("gui", windows=2)
        self.act("history_button", label="Undo")
        self.assert_shown("gui", windows=1)
        self.assertEqual(self.nodes(), ["(workspace)", "(a)", "(b)"])
        self.assertIs(self.top.tab_panels["(b)"], panel)
        self.act("history_button", label="Redo")
        self.assert_shown("gui", windows=2)
        self.assertIs(window.WINDOWS[1].tab_panels["(b)"], panel)

    def test_closed_window_undone(self) -> None:
        """A window closed by its X comes back with its tabs."""
        self.to_desktop("(b)")
        self.act("window_close", window_number=1)
        self.assert_shown("gui", windows=1)
        self.assert_shown("gui", undo="Undo: closed a window (MCP)")
        self.act("history_button", label="Undo")
        self.assert_shown("gui", windows=2)
        self.assertIn("(b)", self.nodes(window.WINDOWS[1]))

    def test_browsing_not_recorded(self) -> None:
        """A tree click that opens or focuses a tab is browsing: not
        in the History (#b54a2)."""
        depth: int = len(self.model.history.done)
        self.top.click_node("c")
        self.top.click_node("(a)")
        self.act("tab_name", node="(b)")
        self.assertEqual(len(self.model.history.done), depth)

    def test_not_kept_across_restarts(self) -> None:
        """Tab entries are not saved with the History (#b54c)."""
        self.act("tab_drag", node="(b)", to_window=0, at=0)
        with tempfile.TemporaryDirectory() as temporary:
            history.save_history(self.model.history, Path(temporary))
            kept: history.History = history.History()
            history.load_history(kept, Path(temporary))
        self.assertFalse(
            any(entry.layout_before is not None for entry in kept.done)
        )


if __name__ == "__main__":
    unittest.main()
