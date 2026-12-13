"""Tests for `layeredtree.gui.tab_bar`: tabs dropped by the mouse."""


# Its helpers are also in `layeredtree`'s `test_tab_bar`, which these
# tests can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import (
    QEvent,
    QMimeData,
    QPoint,
    QPointF,
    Qt,
)
from PySide6.QtGui import (
    QDrag,
    QDropEvent,
    QMouseEvent,
)
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QLineEdit,
    QToolButton,
    QTreeWidgetItem,
    QWidget,
)

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.item_dirs import tool_at
from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests import qt_app
from easycadcam.tests.qt.test_gui_machines import control
from layeredtree.gui import tab_bar as tab_bar_module
from layeredtree.gui import window, window_exposed
from layeredtree.gui.app import App
from layeredtree.gui.drags import DROP_TAKEN
from layeredtree.gui.tab_bar import (
    DRAG_INSIDE,
    TabBar,
    TabFrame,
)
from layeredtree.gui.tree import ROOT_PATH, Node
from layeredtree.gui.views import Panel
from layeredtree.overrides import override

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


# The MCP calls are registered when their module is imported.
EXPOSED: object = window_exposed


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


class TabsCase(unittest.TestCase):
    """A window with tabs, for the tests below."""

    @override
    def setUp(self) -> None:
        """One window, its root tab closed, tabs `a` and `b` open."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.model: App = ShopApp(None, None)
        self.top: window.Window = window.Window(self.model)
        self.top.show()
        self.addCleanup(qt_app.close_every_window)
        self.top.tab_close(1)
        open_last(self.top, "a")
        open_last(self.top, "b")
        qt_app.process_events()

    def names(self) -> list[str]:
        """Return the window's tabs, left to right.

        Returns:
        * (`list[str]`): Their nodes.
        """
        return [tab.node for tab in self.top.tab_holder.tabs]


class TabBarTest(TabsCase):
    """Tabs and tree nodes dragged and dropped (`T.g~6` #G13)."""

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
        self.assertTrue(self.top.tab_problems[place])

        # Focused and clicked: it stays open, the reason said (#g48).
        self.top.tab_name(place)
        self.top.named_tab(place)
        self.assertTrue(self.top.tab_holder.tabs[place].eye)
        self.assertEqual(
            self.model.latest().text, self.top.tab_problems[place]
        )
        self.top.tab_close(place)
        self.assertIn(node, self.top.tab_panels)
        self.assertIn("stop it before closing", self.model.latest().text)

        # Stopped: the mark goes, the X and a closing click work again.
        busy.clear()
        self.top.follow_machines()
        self.assertFalse(self.top.tab_bar.names[place].text().startswith("▶"))
        closer = self.top.tab_bar.closers[place]
        assert closer is not None
        self.assertTrue(closer.isEnabled())
        self.assertEqual(self.top.tab_problems[place], "")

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
            model: App = ShopApp(shop, None)
            top: window.Window = window.Window(model)
            top.connect_machine(control("Printer", None, ["printing"]))
            top.open_machine("Printer")
            place: int = [tab.node for tab in top.tab_holder.tabs].index(
                str(printer)
            )
            top.follow_machines()
            self.assertTrue(top.tab_bar.names[place].text().startswith("▶"))
            self.assertEqual(top.tab_problems[place], "")
            closer: QToolButton | None = top.tab_bar.closers[place]
            assert closer is not None
            self.assertFalse(closer.isEnabled())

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

    def test_undo_redo_keep_tabs_tidy(self) -> None:
        """[Undo] and [Redo] put the tree's selection back and close or
        reopen the made item's tab, opening no other tab (#b39)."""
        with tempfile.TemporaryDirectory() as temporary:
            place: Path
            model: App
            place, model = qt_app.garage_with_drill(temporary)
            window.WINDOWS.clear()
            top: window.Window = window.Window(model)
            outline: Path = place / "tools" / "drill" / "drill.mechdraw.toml"
            item: QTreeWidgetItem | None = top.tree.item_at_path(outline)
            assert item is not None
            top.tree.setCurrentItem(item)
            top.select_item(item)
            top.free_panel().new_button.click()
            made: str = str(place / tool_at("tools", "drill", "new_drill"))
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

    def test_tab_name_follows_item(self) -> None:
        """A tab's name follows its item when the tree is read again
        (#b27)."""
        with tempfile.TemporaryDirectory() as temporary:
            shop: Path = Path(temporary) / "shop.toml"
            shop.write_text('name = "Home"\n')
            model: App = ShopApp(shop, None)
            top: window.Window = window.Window(model)
            top.click_node(str(shop))
            place: int = 1
            self.assertIn("Home", top.tab_bar.names[place].text())
            shop.write_text('name = "Garage"\n')
            model.reload_tree()
            qt_app.process_events()
            self.assertIn("Garage", top.tab_bar.names[place].text())


class PanelTest(TabsCase):
    """Panels shown in tabs: fields, roles, keys, the outline editor,
    the message (#b42, #b44-#b46, #b22)."""

    def test_arrows_between_fields(self) -> None:
        """Up and Down move between one-line fields, the cursor at the
        same place (#b44)."""
        window.WINDOWS.clear()
        top: window.Window = window.Window(
            ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        )
        top.show()
        top.activateWindow()
        QTest.qWaitForWindowActive(top, 1000)
        drill: str = next(
            path for path in top.tree.nodes if path.endswith("_drill.toml")
        )
        top.click_node(drill)
        panel: Panel = top.tab_panels[drill]
        lines: list[QLineEdit] = [
            entry
            for entry in panel.entries.values()
            if isinstance(entry, QLineEdit)
        ]
        first: QLineEdit = lines[0]
        first.setFocus()
        first.setCursorPosition(2)
        QTest.keyClick(first, Qt.Key.Key_Down)
        self.assertTrue(lines[1].hasFocus())
        self.assertEqual(
            lines[1].cursorPosition(), min(2, len(lines[1].text()))
        )
        QTest.keyClick(lines[1], Qt.Key.Key_Up)
        self.assertTrue(first.hasFocus())
        QTest.keyClick(first, Qt.Key.Key_Up)
        self.assertTrue(first.hasFocus())

    def test_tool_or_template(self) -> None:
        """A tool's panel says "Tool" and what it is made from; its
        kind's outline says "Template", its tab name too (#b45)."""
        window.WINDOWS.clear()
        top: window.Window = window.Window(
            ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        )
        drill: str = next(
            path for path in top.tree.nodes if path.endswith("_drill.toml")
        )
        outline: str = next(
            path
            for path in top.tree.nodes
            if path.endswith("drill/drill.mechdraw.toml")
        )
        top.click_node(drill)
        tool_line: str = top.tab_panels[drill].role_line.text()
        self.assertIn("Tool", tool_line)
        self.assertIn("made from the Drill outline", tool_line)
        top.click_node(outline)
        template_line: str = top.tab_panels[outline].role_line.text()
        self.assertIn("Template", template_line)
        self.assertIn("every drill is made from it", template_line)
        place: int = [tab.node for tab in top.tab_holder.tabs].index(outline)
        self.assertTrue(top.tab_bar.names[place].text().endswith("(template)"))
        self.assertFalse(
            top.tab_panels[str(ROOT_PATH)].role_line.isVisibleTo(
                top.tab_panels[str(ROOT_PATH)]
            )
        )

    def test_keys_while_typing(self) -> None:
        """Ctrl+Tab and Ctrl+W work with the cursor in a field, in the
        outline editor's table, or in a document (#b06, #b32)."""
        window.WINDOWS.clear()
        model: App = ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        top: window.Window = window.Window(model)
        top.show()
        top.activateWindow()
        QTest.qWaitForWindowActive(top, 1000)
        drill: str = next(
            path
            for path in top.tree.nodes
            if "/tools/drill/" in path and path.endswith("_drill.toml")
        )
        top.click_node(drill)
        panel: Panel = top.tab_panels[drill]
        field: QLineEdit | None = panel.findChild(QLineEdit)
        editor: object = qt_app.shop_panel_of(panel).outline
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

    def test_outline_editor_waits(self) -> None:
        """A tool's outline editor is built only when its [Outline] tab
        is opened, in that tab's place, or when it is asked for (#b22).
        """
        window.WINDOWS.clear()
        model: App = ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        top: window.Window = window.Window(model)
        drill: str = next(
            path
            for path in top.tree.nodes
            if "/tools/drill/" in path and path.endswith("_drill.toml")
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
        self.assertIs(built, qt_app.shop_panel_of(panel).outline)
        self.assertIs(panel.tabs.currentWidget(), built)

        # Another tool: asked for, built at once.
        mill: str = next(
            path
            for path in top.tree.nodes
            if "/tools/end_mill/" in path
            and path.endswith(".toml")
            and "outline" not in path
            and "kind" not in path
        )
        top.click_node(mill)
        other: Panel = top.tab_panels[mill]
        self.assertIsNotNone(other.outline_waiting)
        self.assertIsNotNone(qt_app.shop_panel_of(other).outline)
        self.assertIsNone(other.outline_waiting)


class LeastWidthTest(TabsCase):
    """A tab's least width and its shortened name (#G19b)."""


class RegionsTest(TabsCase):
    """Closed tabs own nothing below the bar; the open views share it
    (`T.g~6` #G19d, #g42)."""

    def five(self) -> list[QWidget]:
        """Open `c` and `d` too in a wide window; return the five panes,
        the tree's first."""
        open_last(self.top, "c")
        open_last(self.top, "d")
        self.top.resize(1400, 400)
        qt_app.process_events()
        return [
            self.top.tree_pane,
            *(self.top.tab_panels[node] for node in ("a", "b", "c", "d")),
        ]

    def shade(self, place: int) -> str:
        """Return a tab's fill colour, as drawn (`paint_tab()`)."""
        return str(self.top.tab_bar.frames[place].property("fill"))


class UndoTabsTest(TabsCase):
    """[Undo] and [Redo] of tab and window changes (#b54)."""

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


if __name__ == "__main__":
    unittest.main()
