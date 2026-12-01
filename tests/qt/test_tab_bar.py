"""Tests for `scraftcam.gui.tab_bar`: tabs dropped by the mouse."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QByteArray, QEvent, QMimeData, QPoint, QPointF, Qt
from PySide6.QtGui import (
    QDrag,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QMouseEvent,
    QScreen,
)
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLineEdit,
    QToolButton,
    QTreeWidgetItem,
    QWidget,
)

from scraftcam import books
from scraftcam.gui import tab_bar as tab_bar_module
from scraftcam.gui import window
from scraftcam.gui.app import App
from scraftcam.gui.doc_viewer import DocView
from scraftcam.gui.tab_bar import (
    DRAG_INSIDE,
    TAB_MIME,
    TabBar,
    TabFrame,
    watching,
)
from scraftcam.gui.tree import ROOT_PATH, Node
from scraftcam.gui.views import NODE_MIME, Panel
from scraftcam.shops import EXAMPLE_SHOP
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


class TabsCase(unittest.TestCase):
    """A window with tabs, for the tests below."""

    def setUp(self) -> None:
        """One window, its root tab closed, tabs `a` and `b` open."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.model: App = App(None, None)
        self.top: window.Window = window.Window(self.model)
        self.top.show()
        self.addCleanup(qt_app.close_every_window)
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


class TabBarTest(TabsCase):
    """Tabs and tree nodes dragged and dropped (`T.g~6` #G13)."""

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

    def test_place_at(self) -> None:
        """A drop lands before the first tab whose middle is right."""
        tab_bar: TabBar = self.top.tab_bar
        right: int = tab_bar.frames[-1].geometry().right() + 1
        self.assertEqual(tab_bar.place_at(0.0), 0)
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
        self.top.resize(1200, 600)
        qt_app.process_events()
        self.top.fit_tree()
        self.assertLessEqual(abs(self.width_of("a") - self.width_of("b")), 2)
        self.top.tab_eye(1)
        self.top.fit_tree()
        self.assertEqual(self.width_of("a"), 0)

    def test_running_machine_x_refused(self) -> None:
        """A running machine's tab is marked "▶" in red, its X and
        open eye greyed, and is not closed; once it stops, all clear
        (#b07, #b08h)."""
        # No program loaded, so it is active only while busy (#154: a
        # loaded program alone keeps a machine active).
        busy: list[str] = ["running"]
        mill = control("Mill", None, busy)
        self.top.connect_machine(mill)
        self.top.open_machine("Mill")
        node: str = "(machine Mill)"
        place: int = [tab.node for tab in self.top.tab_holder.tabs].index(node)
        self.top.follow_machines()
        self.assertTrue(self.top.tab_bar.names[place].text().startswith("▶"))
        closer: QToolButton | None = self.top.tab_bar.closers[place]
        assert closer is not None
        self.assertFalse(closer.isEnabled())
        self.assertFalse(self.top.tab_bar.eyes[place].isEnabled())
        self.top.tab_close(place)
        self.assertIn(node, self.top.tab_panels)
        self.assertIn("stop it before closing", self.model.latest().text)

        # Stopped: the mark goes, the X and eye work again.
        busy.clear()
        self.top.follow_machines()
        self.assertFalse(self.top.tab_bar.names[place].text().startswith("▶"))
        closer = self.top.tab_bar.closers[place]
        assert closer is not None
        self.assertTrue(closer.isEnabled())
        self.assertTrue(self.top.tab_bar.eyes[place].isEnabled())

    def test_controller_lets_it_hide(self) -> None:
        """A running machine whose controller says
        `keep_shown_while_running = false` may be hidden; its X stays
        greyed (#b07a)."""
        with tempfile.TemporaryDirectory() as temporary:
            shop: Path = Path(temporary).resolve() / "shop.toml"
            shop.write_text('name = "Home"\n')
            (shop.parent / "machines").mkdir()
            printer: Path = shop.parent / "machines" / "printer.toml"
            printer.write_text(
                'name = "Printer"\nkind = "machine"\n'
                "[controller]\n"
                'name = "Klipper"\nkeep_shown_while_running = false\n'
            )
            model: App = App(shop, None)
            top: window.Window = window.Window(model)
            top.connect_machine(control("Printer", None, ["printing"]))
            top.open_machine("Printer")
            place: int = [tab.node for tab in top.tab_holder.tabs].index(
                str(printer)
            )
            top.follow_machines()
            self.assertTrue(top.tab_bar.names[place].text().startswith("▶"))
            self.assertTrue(top.tab_bar.eyes[place].isEnabled())
            closer: QToolButton | None = top.tab_bar.closers[place]
            assert closer is not None
            self.assertFalse(closer.isEnabled())

    def test_chapters_share_their_books_tab(self) -> None:
        """A book's chapters clicked in the tree show in the book's one
        tab, which stays on the book (#b08c)."""
        with tempfile.TemporaryDirectory() as temporary:
            docs: Path = Path(temporary).resolve()
            (docs / "SUMMARY.md").write_text(
                "# Guide\n\n* [One](one.md)\n* [Two](two.md)\n"
            )
            (docs / "one.md").write_text("# One\n")
            (docs / "two.md").write_text("# Two\n")
            with mock.patch.object(books, "GUIDE", docs / "SUMMARY.md"):
                window.WINDOWS.clear()
                top: window.Window = window.Window(App(None, None))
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

    def test_outline_editor_waits(self) -> None:
        """A tool's outline editor is built only when its [Outline] tab
        is opened, in that tab's place, or when it is asked for (#b22).
        """
        window.WINDOWS.clear()
        model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        top: window.Window = window.Window(model)
        drill: str = next(
            path
            for path in top.tree.nodes
            if "/tools/drills/" in path and path.endswith("_drill.toml")
        )
        top.click_node(drill)
        panel: Panel = top.tab_panels[drill]
        waiting: QWidget | None = panel.outline_waiting
        assert waiting is not None
        place: int = panel.tabs.indexOf(waiting)
        self.assertEqual(panel.tabs.tabText(place), "Outline")

        # Opened: built in its place, and shown.
        panel.tabs.setCurrentIndex(place)
        self.assertIsNone(panel.outline_waiting)
        built: object = panel.tabs.widget(place)
        self.assertIs(built, panel.outline)
        self.assertIs(panel.tabs.currentWidget(), built)

        # Another tool: asked for, built at once.
        mill: str = next(
            path
            for path in top.tree.nodes
            if "/tools/end_mills/" in path
            and path.endswith(".toml")
            and "outline" not in path
            and "kind" not in path
        )
        top.click_node(mill)
        other: Panel = top.tab_panels[mill]
        self.assertIsNotNone(other.outline_waiting)
        self.assertIsNotNone(other.outline)
        self.assertIsNone(other.outline_waiting)

    def test_running_machine_moved_keeps_its_window_open(self) -> None:
        """A running machine's tab moved to another window keeps that
        window from closing; the window it left may close, and the
        machine is never let go (#b30, #56, #b08h)."""
        busy: list[str] = ["running"]
        self.top.connect_machine(control("Mill", None, busy))
        self.top.open_machine("Mill")
        place: int = [tab.node for tab in self.top.tab_holder.tabs].index(
            "(machine Mill)"
        )
        second: window.Window = self.top.tab_to_desktop(place)
        second.show()
        self.assertEqual(
            second.tab_panels["(machine Mill)"].machines[0].name, "Mill"
        )

        # Its new window refuses to close while it runs.
        second.close()
        self.assertIn(second, window.WINDOWS)
        self.assertEqual(second.busy(), "running")

        # The old window closes; the new one, now last, still refuses.
        self.top.close()
        self.assertNotIn(self.top, window.WINDOWS)
        second.close()
        self.assertIn(second, window.WINDOWS)

        # Stopped: it closes.
        busy.clear()
        second.close()
        self.assertNotIn(second, window.WINDOWS)

    def test_keys_while_typing(self) -> None:
        """Ctrl+Tab and Ctrl+W work with the cursor in a field, in the
        outline editor's table, or in a document (#b06, #b32)."""
        window.WINDOWS.clear()
        model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        top: window.Window = window.Window(model)
        top.show()
        top.activateWindow()
        QTest.qWaitForWindowActive(top, 1000)
        drill: str = next(
            path
            for path in top.tree.nodes
            if "/tools/drills/" in path and path.endswith("_drill.toml")
        )
        top.click_node(drill)
        panel: Panel = top.tab_panels[drill]
        field: QLineEdit | None = panel.findChild(QLineEdit)
        editor: object = panel.outline
        assert field is not None and editor is not None
        table: QWidget = editor.values.table  # type: ignore[attr-defined]
        targets: list[tuple[str, QWidget]] = [
            ("field", field),
            ("table", table),
            ("text", panel.text),
        ]
        name: str
        target: QWidget
        for name, target in targets:
            before: int = top.tab_holder.focus
            target.setFocus()
            QTest.keyClick(
                target, Qt.Key.Key_Tab, Qt.KeyboardModifier.ControlModifier
            )
            self.assertNotEqual(top.tab_holder.focus, before, name)
            top.tab_name(
                [tab.node for tab in top.tab_holder.tabs].index(drill)
            )

        # Ctrl+W from inside a field closes the tab.
        field.setFocus()
        QTest.keyClick(
            field, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier
        )
        self.assertIsNone(model.tabs.find(drill))

    def test_undo_redo_keep_tabs_tidy(self) -> None:
        """[Undo] and [Redo] put the tree's selection back and close or
        reopen the made item's tab, opening no other tab (#b39)."""
        with tempfile.TemporaryDirectory() as temporary:
            place: Path = Path(temporary).resolve() / "garage"
            place.mkdir()
            (place / "shop.toml").write_text('name = "Garage"\n')
            model: App = App(place / "shop.toml", None)
            drill: Path = next(
                (EXAMPLE_SHOP / "tools" / "drills").glob("*_drill.toml")
            )
            model.copy_item(drill, place)
            window.WINDOWS.clear()
            top: window.Window = window.Window(model)
            outline: Path = place / "tools" / "drills" / "drill.outline.toml"
            item: QTreeWidgetItem | None = top.tree.item_at_path(outline)
            assert item is not None
            top.tree.setCurrentItem(item)
            top.select_item(item)
            top.free_panel().new_button.click()
            made: str = str(place / "tools" / "drills" / "new_drill.toml")
            before: list[str] = [tab.node for tab in top.tab_holder.tabs]
            self.assertIn(made, before)

            # [Undo]: the made drill's tab goes; nothing else opens; the
            # outline's tab has the focus, its item selected.
            top.undo_bar.undo()
            after: list[str] = [tab.node for tab in top.tab_holder.tabs]
            self.assertEqual(after, [node for node in before if node != made])
            focused: str = top.tab_holder.tabs[top.tab_holder.focus].node
            self.assertEqual(focused, str(outline))
            current: QTreeWidgetItem | None = top.tree.currentItem()
            assert current is not None
            chosen: Node | None = top.tree.node_of(current)
            assert chosen is not None
            self.assertEqual(chosen.path, outline)

            # [Redo]: the drill's tab is back in its place, nothing more.
            top.undo_bar.redo()
            self.assertEqual([tab.node for tab in top.tab_holder.tabs], before)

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
        self.top.tab_eye(1)
        with mock.patch.object(window.Window, "to_front") as front:
            second.click_node("a")
        front.assert_called_once_with(second)
        self.assertEqual(self.model.latest().text, "Shown in window 1.")
        self.assertTrue(self.top.tab_holder.tabs[1].eye)
        self.assertEqual(self.top.tab_holder.focus, 1)
        self.assertEqual(
            [tab.node for tab in second.tab_holder.tabs], ["(tree)"]
        )

    def test_widen_for_new_tab(self) -> None:
        """A new tab's panel gets the shown panels' average width, the
        others keep theirs, and the window asks to widen (#b10, #b21).
        """
        self.top.resize(1000, 600)
        qt_app.process_events()
        self.top.fit_tree()
        before: list[int] = self.top.splitter.sizes()
        with mock.patch.object(window.Window, "fit_width") as fit:
            self.top.click_node("c")
        fit.assert_called_once()
        wanted: list[int] = fit.call_args.args[0]
        tree_at: int = self.top.splitter.indexOf(self.top.tree_pane)
        kept: list[int] = [
            size for index, size in enumerate(before) if index != tree_at
        ]
        c_at: int = self.top.splitter.indexOf(self.top.tab_panels["c"])
        self.assertEqual(wanted[c_at], sum(kept) // len(kept))
        self.assertGreater(sum(wanted), sum(before))

        # The window asks for the panels' widths plus the tree's, held
        # to the screen's width (the offscreen screen is narrow).
        self.top.wanted = wanted
        self.top.resize_to_wanted()
        screen: QScreen | None = self.top.screen()
        assert screen is not None
        most: int = screen.availableGeometry().width()
        self.assertEqual(self.top.width(), most)

        # With no screen to hold it, it widens to what the panels want.
        self.top.resize(1000, 600)
        self.top.wanted = wanted
        with mock.patch.object(window.Window, "screen", return_value=None):
            self.top.resize_to_wanted()
        self.assertGreater(self.top.width(), 1000)
        self.assertGreaterEqual(self.top.width(), sum(wanted))

    def test_close_window_drops_its_tabs(self) -> None:
        """Closing a window closes its tabs and panels; its items can
        open again elsewhere (#b08e, #b26)."""
        second: window.Window = self.top.tab_to_desktop(2)
        panel: object = second.tab_panels["b"]
        second.close()
        qt_app.process_events()
        self.assertEqual(len(self.model.tabs.windows), 1)
        self.assertIsNone(self.model.tabs.find("b"))
        self.assertNotIn(second, window.WINDOWS)
        self.top.click_node("b")
        self.assertIsNot(self.top.tab_panels["b"], panel)

    def test_tree_tab_to_desktop(self) -> None:
        """The tree tab dropped on the desktop: a new window with its
        own tree showing; this one keeps its own (#b08d, #b25)."""
        second: window.Window = self.top.tab_to_desktop(0)
        self.addCleanup(second.close)
        self.assertEqual(self.names(), ["(tree)", "a", "b"])
        self.assertEqual(
            [(tab.node, tab.eye) for tab in second.tab_holder.tabs],
            [("(tree)", True)],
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
            self.top.tab_eye(1)
            self.top.tab_name(1)
            self.assertEqual(shown.call_count, 2)

    def test_tab_name_follows_item(self) -> None:
        """A tab's name follows its item when the tree is read again
        (#b27)."""
        with tempfile.TemporaryDirectory() as temporary:
            shop: Path = Path(temporary) / "shop.toml"
            shop.write_text('name = "Home"\n')
            model: App = App(shop, None)
            top: window.Window = window.Window(model)
            top.click_node(str(shop))
            place: int = len(top.tab_holder.tabs) - 1
            self.assertIn("Home", top.tab_bar.names[place].text())
            shop.write_text('name = "Garage"\n')
            model.reload_tree()
            qt_app.process_events()
            self.assertIn("Garage", top.tab_bar.names[place].text())

    def test_tab_follows_item_away_and_back(self) -> None:
        """A tab closes when its item goes, and opens again where it
        was when the item comes back, as [Undo] brings it (#b12,
        #G14); a tab named in parentheses is never closed."""
        with tempfile.TemporaryDirectory() as temporary:
            shop: Path = Path(temporary) / "shop.toml"
            shop.write_text('name = "Home"\n')
            notes: Path = Path(temporary) / "notes.md"
            notes.write_text("# Notes\n")
            model: App = App(shop, None)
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


if __name__ == "__main__":
    unittest.main()
