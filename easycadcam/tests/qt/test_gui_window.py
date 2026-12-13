"""Tests of `layeredtree.gui.window` (offscreen) and `run`."""

import functools
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QCoreApplication, QEvent, QMimeData, QPointF, Qt
from PySide6.QtGui import QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QPushButton, QToolButton

from easycadcam.program import run
from easycadcam.program.gui.machines import MachineTab
from easycadcam.program.gui.outline_panel import (
    READ_ONLY_OUTLINE,
    OutlinePanel,
)
from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.item_dirs import item_home, tool_at
from easycadcam.program.shops import EXAMPLE_SHOP, EXAMPLE_SHOP_FILE
from easycadcam.tests import qt_app
from layeredtree import launches
from layeredtree.doc_editor import BUILT_IN, OTHER_NAME
from layeredtree.gui import prompt
from layeredtree.gui.app import App
from layeredtree.gui.controls import Due, MachineControl
from layeredtree.gui.theme import colors
from layeredtree.gui.views import Panel, ShopAction, TreeView, TreeWatcher
from layeredtree.gui.window import (
    EXIT,
    AddShopDialog,
    CopyShopDialog,
    RemoveShopDialog,
    Window,
    redraw_windows,
)
from layeredtree.overrides import override
from layeredtree.seen import Seen
from layeredtree.settings import Settings, settings_file, write_settings


# Function `settle()`:
def settle(window: Window, expected: list[object]) -> bool:
    """Run Qt's events until the first tree root shows `expected`.

    Arguments:
    * `window` (`Window`): The window.
    * `expected` (`list[object]`): The root's labels, nested.

    Returns:
    * (`bool`): True when it did, within about 3 seconds.
    """
    _try: int
    for _try in range(300):
        qt_app.process_events()
        if qt_app.unwrapped(window.tree.labels())[:1] == [expected]:
            return True
        time.sleep(0.01)
    return False


class WindowTest(unittest.TestCase):
    """Tests of `Window`."""

    @override
    def setUp(self) -> None:
        """Leave the Guide and the library out of the trees compared."""
        qt_app.shop_alone(self)

    def test_top_line(self) -> None:
        """The names, the message, and [Stop All] active while any runs."""
        model: App = ShopApp(None, Path("plate.py"))
        first: Window = Window(model)
        second: Window = Window(model)
        self.assertEqual(first.windowTitle(), "easycadcam: (none) (plate)")
        self.assertIn(colors().problem, first.message_label.styleSheet())

        # Both windows follow the model.
        model.say("hello")
        self.assertEqual(second.message_label.text(), "hello")
        self.assertEqual(first.message_label.styleSheet(), "")
        self.assertFalse(first.buttons["Stop All"].isHidden())
        self.assertFalse(first.buttons["Stop All"].isEnabled())
        model.start_machine("shop mill")
        self.assertTrue(second.buttons["Stop All"].isEnabled())
        self.assertIn("bold", second.buttons["Stop All"].styleSheet())
        second.buttons["Stop All"].click()
        self.assertFalse(first.buttons["Stop All"].isEnabled())

    def test_redraw_skips_closed_windows(self) -> None:
        """A light/dark switch redraws only open windows (#b59)."""
        model: App = ShopApp(None, None)
        first: Window = Window(model)
        second: Window = Window(model)
        first.show()
        second.show()
        self.assertTrue(second.close())

        # The closed window is still a top level widget; redrawing it
        # failed "That window is closed.".
        redraw_windows()
        self.assertEqual(first.tree.version, model.tree_version)

    def test_tree_and_panels(self) -> None:
        """The tree tab's eye toggles the tree; a panel per tab (#G12)."""
        top: Window = Window(ShopApp(None, None))
        for gone in ("Tree", "+ Panel", "New Window"):
            self.assertNotIn(gone, top.buttons)
        self.assertFalse(top.tree_pane.isHidden())
        top.click_node("tools/a.toml")
        top.tab_eye(0)
        self.assertTrue(top.tree_pane.isHidden())
        top.tab_eye(0)
        self.assertFalse(top.tree_pane.isHidden())
        top.click_node("tools/b.toml")
        self.assertEqual(len(top.panels), 3)
        self.assertEqual(
            top.splitter.indexOf(top.tab_panels["tools/b.toml"]), 1
        )
        closer: QToolButton | None = top.tab_bar.closers[2]
        assert closer is not None
        closer.click()
        self.assertEqual(len(top.panels), 2)
        self.assertNotIn("tools/a.toml", top.tab_panels)

    def test_close_refused(self) -> None:
        """A window controlling a running machine refuses to close."""
        model: App = ShopApp(None, None)
        top: Window = Window(model, {"shop mill"})
        top.show()
        model.start_machine("shop mill")

        # [Exit] is refused, naming the machine; no question (#611).
        top.buttons[EXIT].click()
        self.assertTrue(top.isVisible())
        self.assertIn("Stop first: shop mill is running", model.latest().text)
        self.assertTrue(model.latest().problem)
        model.stop_machine("shop mill")
        top.buttons[EXIT].click()
        self.assertFalse(top.isVisible())
        self.assertNotIn(top.redraw, model.listeners)

    def test_machine_panel(self) -> None:
        """A machine's panel: never replaced, and busy refuses."""
        top: Window = Window(ShopApp(None, None))
        top.show()
        busy: list[str] = ["The mill is running"]
        stops: list[str] = []

        # Function `reason()`:
        def reason() -> str:
            """Return why it is busy, while it is."""
            return busy[0] if busy else ""

        # The controls: any widget (a panel will do).
        control: MachineControl = MachineControl(
            "Mill",
            Panel(9),
            reason,
            functools.partial(stops.append, "stop"),
            functools.partial(Due, "T05", 0.5, 2.0, False),
        )
        top.connect_machine(control)
        top.open_machine("Mill")
        machine_panel: Panel = top.tab_panels["(machine Mill)"]
        self.assertIs(top.free_panel(), machine_panel)
        machine_panel.show_dues(True)
        assert isinstance(machine_panel.header, MachineTab)
        meter = machine_panel.header.meter
        self.assertEqual(meter.format(), "▲ 0:30")
        self.assertEqual(meter.value(), 750)
        self.assertEqual(top.busy(), "The mill is running")

        # Active: the tree is forced on (#610); a refused [Exit] names
        # it (#611).
        top.click_node("tools/a.toml")
        top.tab_eye(0)
        self.assertTrue(top.tree_pane.isHidden())
        top.show_active()
        self.assertFalse(top.tree_pane.isHidden())
        self.assertEqual(top.tree.active, {"Mill"})
        top.buttons[EXIT].click()
        self.assertIn("The mill is running", top.model.latest().text)
        self.assertTrue(top.isVisible())

        # Stopped: it closes.
        busy.clear()
        top.show_active()
        self.assertEqual(top.tree.active, set())
        top.close()
        self.assertFalse(top.isVisible())

    def test_select(self) -> None:
        """A clicked item shows in the current panel; red for errors."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop").mkdir()
            shop: Path = top / "shop" / "shop.toml"
            shop.write_text('name = "Home"\n')
            (top / "shop" / "bad.toml").write_text("x = \n")
            design: Path = top / "plate.py"
            design.write_text(
                '"""A plate."""\n\ndef main() -> int:\n    return 0\n'
            )
            window: Window = Window(ShopApp(shop, design))
            self.assertEqual(
                qt_app.unwrapped(window.tree.labels()),
                [
                    ["Home (layer shop, editable)", ["bad.toml (error)"]],
                    ["plate (design)"],
                ],
            )

            # The design, in its own tab's panel (#G12).
            item = window.item_at(design)
            assert item is not None
            window.select_item(item)
            plate: Panel = window.panels[window.current]
            self.assertEqual(plate.text.toPlainText(), "A plate.")

            # The bad file in a new tab, current, in red.
            item = window.item_at(top / "shop" / "bad.toml")
            assert item is not None
            window.select_item(item)
            bad: Panel = window.panels[window.current]
            self.assertIsNot(bad, plate)
            self.assertIn("syntax error", bad.text.toPlainText())
            self.assertIn("#c00000", bad.title.styleSheet())
            self.assertEqual(plate.text.toPlainText(), "A plate.")

            # Clicking the plate's panel makes it current again.
            plate.clicked.emit()
            self.assertIs(window.panels[window.current], plate)

    def test_edit(self) -> None:
        """[Edit] for Python, in the editor chosen for pages (#c92a)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            design: Path = top / "plate.py"
            design.write_text("def main() -> int:\n    return 0\n")
            (top / "notes").mkdir()
            (top / "notes" / "a.py").write_text("")
            model: App = ShopApp(None, design)
            window: Window = Window(model)
            # The root: [Add Shop] (#h71), no [Edit].
            self.assertTrue(
                window.panels[window.current].edit_button.isHidden()
            )

            # A directory: no [Edit].
            item = window.item_at(top / "notes")
            assert item is not None
            window.select_item(item)
            self.assertTrue(window.panels[window.current].edit_row.isHidden())

            # The design: [Edit] runs the editor chosen for pages.
            item = window.item_at(design)
            assert item is not None
            window.select_item(item)
            self.assertFalse(window.panels[window.current].edit_row.isHidden())
            # No [Allow Changes] (#a27): [Edit] works at once.
            button: QPushButton = window.panels[window.current].edit_button
            self.assertTrue(button.isEnabled())
            with (
                mock.patch.object(
                    window, "editor_command", return_value="kate {file}"
                ),
                mock.patch("subprocess.Popen") as popen,
            ):
                button.click()
            # Blocked in tests (#j92): a stand-in ran, the editor recorded.
            self.assertEqual(popen.call_args.args[0][1:], ["-c", "pass"])
            self.assertEqual(launches.LAUNCHES[-1].what, ("kate", str(design)))
            self.assertEqual(
                model.latest().text,
                "Opened plate.py in kate; if its window is behind this one,"
                " switch to it.",
            )

            # None chosen yet: asked, "Other..." taking a command
            # (#c92a, #D11).
            prompt.ANSWERS.extend([OTHER_NAME, "  ed -s {file} "])
            self.addCleanup(prompt.ANSWERS.clear)
            with (
                mock.patch.object(window, "editor_command", return_value=""),
                mock.patch("subprocess.Popen") as popen,
            ):
                button.click()
            self.assertEqual(
                launches.LAUNCHES[-1].what, ("ed", "-s", str(design))
            )

            # The built-in tab is for pages: the desktop's default.
            with (
                mock.patch.object(
                    window, "editor_command", return_value=BUILT_IN
                ),
                mock.patch(
                    "PySide6.QtGui.QDesktopServices.openUrl",
                    return_value=True,
                ) as opened,
            ):
                button.click()
            # Blocked in tests (#j92): recorded, not opened.
            opened.assert_not_called()
            self.assertEqual(launches.LAUNCHES[-1].what, ("open", str(design)))
            self.assertIn("desktop's editor", model.latest().text)

    def test_read_only_shop(self) -> None:
        """A read only shop: nothing may be changed, nothing new (#683)."""
        model: App = ShopApp(EXAMPLE_SHOP_FILE, None)
        window: Window = Window(model)
        drill: Path = EXAMPLE_SHOP / tool_at(
            "tools", "drill", "15_64_in_hss_jobber_drill"
        )
        item = window.item_at(drill)
        assert item is not None

        # Read only, whatever `.allow_edits` says in this checkout.
        with (
            mock.patch(
                "easycadcam.program.gui.shop_panel.is_read_only",
                return_value=True,
            ),
            mock.patch(
                "easycadcam.program.shops.is_read_only", return_value=True
            ),
        ):
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            self.assertFalse(panel.edit_row.isHidden())
            self.assertFalse(panel.edit_button.isEnabled())
            self.assertFalse(panel.editing)
            with self.assertRaises(ValueError):
                model.new_machine("x", "mill", "linuxcnc")

        # A shop that may be changed: changed at once (#a27).
        with mock.patch(
            "easycadcam.program.gui.shop_panel.is_read_only",
            return_value=False,
        ):
            window.select_item(item)
            self.assertTrue(panel.editing)
            self.assertTrue(panel.edit_button.isEnabled())

    def test_copy_shop(self) -> None:
        """[Copy Shop]: red until the place is right, then copied."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            model: App = ShopApp(EXAMPLE_SHOP_FILE, None)
            model.settings = settings_file(top)
            window: Window = Window(model)
            item = window.item_at(EXAMPLE_SHOP_FILE)
            assert item is not None
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            self.assertTrue(
                panel.shop_buttons[ShopAction.COPY_SHOP].isVisibleTo(panel)
            )
            dialog: CopyShopDialog = CopyShopDialog(window, model)

            # Always into the user's shops (`T.d~8` #L5); no name,
            # then a bad one: [Copy] grey, saying why.
            shops: Path = (top / "easycadcam" / "shops").resolve()
            self.assertEqual(dialog.holder, str(shops))
            self.assertFalse(dialog.copy_button.isEnabled())
            dialog.name.setText("my/shop")
            self.assertIn("letters", dialog.problem.text())
            dialog.name.setText("mine")
            self.assertEqual(dialog.problem.text(), "")

            # [Copy]: the copy is shown; a second one by its name is
            # refused.
            dialog.copy_button.click()
            self.assertEqual(model.shop_title, "mine")
            self.assertTrue((shops / "mine/shop.toml").is_file())
            again: CopyShopDialog = CopyShopDialog(window, model)
            again.name.setText("mine")
            self.assertIn("not empty", again.problem.text())

    def test_outline_read_only(self) -> None:
        """`--outline` on an outline in the package: read only (#683)."""
        drill: Path = EXAMPLE_SHOP / "tools/drill/drill.mechdraw.toml"
        locked: bool
        for locked in (True, False):
            model: App = ShopApp(None, None)
            window: Window = Window(model)
            opener: OutlinePanel = OutlinePanel(
                drill, None, None, speech=False, headless=True
            )
            with mock.patch(
                "easycadcam.program.gui.outline_panel.is_read_only",
                return_value=locked,
            ):
                self.assertIsNone(opener.open(window))

            # In a tab of its own, beside the root's (#G12).
            self.assertIs(
                window.tab_panels["(Outline: drill.mechdraw.toml)"],
                window.panels[window.current],
            )
            editor = qt_app.shop_panel_of(
                window.panels[window.current]
            ).outline
            assert editor is not None
            self.assertEqual(editor.read_only, locked)
            self.assertEqual(
                "read only" in window.panels[window.current].title.text(),
                locked,
            )
            self.assertEqual(model.latest().text == READ_ONLY_OUTLINE, locked)
            window.close()

    def test_outline_item(self) -> None:
        """A kind's outline in the tree opens its editor (#730, #733)."""
        model: App = ShopApp(EXAMPLE_SHOP_FILE, None)
        window: Window = Window(model)
        outline: Path = EXAMPLE_SHOP / "tools/drill/drill.mechdraw.toml"
        item = window.item_at(outline)
        assert item is not None
        with mock.patch(
            "easycadcam.program.gui.shop_panel.is_read_only", return_value=True
        ):
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            self.assertEqual(panel.title.text(), "Drill outline")
            self.assertEqual(
                panel.title.toolTip(), "tools/drill/drill.mechdraw.toml"
            )
            editor = qt_app.shop_panel_of(panel).outline
            assert editor is not None
            self.assertIs(panel.tabs.currentWidget(), editor)
            self.assertTrue(editor.read_only)
        window.close()

    def test_watcher(self) -> None:
        """A file added, broken or removed outside shows in the tree."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            shop: Path = top / "shop.toml"
            shop.write_text('name = "Home"\n')
            model: App = ShopApp(shop, None)
            window: Window = Window(model)
            watcher: TreeWatcher = TreeWatcher(model)
            self.addCleanup(model.forget, watcher.follow)

            # Added, then broken, then removed.
            (top / "mill.toml").write_text('name = "Mill"\n')
            self.assertTrue(
                settle(window, ["Home (layer shop, editable)", ["Mill (file)"]])
            )
            (top / "mill.toml").write_text("name = \n")
            self.assertTrue(
                settle(window, ["Home (layer shop, editable)", ["mill.toml (error)"]])
            )
            (top / "mill.toml").unlink()
            self.assertTrue(settle(window, ["Home (layer shop, editable, empty)"]))


class RunTest(unittest.TestCase):
    """Tests of `run.start_file()`."""

    def test_start_file(self) -> None:
        """The last shop in the settings, else the example shop (#704)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            shop: Path = top / "shop.toml"
            shop.write_text('name = "Home"\n')

            # A scratch home's settings; never a search up (#693).
            settings: Path = settings_file(top)
            with mock.patch("easycadcam.program.run.settings_file") as where:
                where.return_value = settings
                self.assertEqual(run.start_file(), EXAMPLE_SHOP_FILE)
                write_settings(Settings(top), settings)
                self.assertEqual(run.start_file(), shop)
                settings.write_text("last_shop = [")
                self.assertEqual(run.start_file(), EXAMPLE_SHOP_FILE)


class CopyToTest(unittest.TestCase):
    """[Copy to ▸] in a library item's panel (#G3)."""

    def test_copy_to(self) -> None:
        """The menu lists the shop; choosing it copies the drill."""
        with tempfile.TemporaryDirectory() as temporary:
            place: Path
            model: App
            place, model = qt_app.garage(temporary)
            qt_app.drill_template(place)  # Drills go only there (#D18).
            window: Window = Window(model)
            self.addCleanup(window.close)
            drill: Path = qt_app.example_drill()
            item = window.item_at(drill)
            assert item is not None
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            self.assertFalse(panel.copy_button.isHidden())
            panel.copy_menu.aboutToShow.emit()
            actions = {
                action.text(): action for action in panel.copy_menu.actions()
            }
            self.assertTrue(actions["garage"].isEnabled())
            actions["garage"].trigger()
            self.assertTrue(
                (place / drill.relative_to(EXAMPLE_SHOP)).is_file()
            )

            # The copy's panel says where it came from (#G5).
            copied = window.item_at(place / drill.relative_to(EXAMPLE_SHOP))
            assert copied is not None
            window.select_item(copied)
            panel = window.panels[window.current]
            self.assertFalse(panel.origin_row.isHidden())
            self.assertIn("Same as in", panel.origin_line.text())
            self.assertFalse(panel.update_button.isEnabled())
            # Copied, the library's drill is shown once, as the shop's
            # (`T.d~8` #h27); copying it again is refused, saying why.
            self.assertIn(
                "Already here", window.tree.drop_problem([drill], place)
            )

    def test_drop(self) -> None:
        """A drill dropped on a shop's root is copied; dragged over it
        again, the refusal is said on the top line (#a45)."""
        with tempfile.TemporaryDirectory() as temporary:
            place: Path
            model: App
            place, model = qt_app.garage(temporary)
            qt_app.drill_template(place)  # Drills go only there (#D18).
            window: Window = Window(model)
            self.addCleanup(window.close)
            # A drill dropped on the shop's root is copied.
            other: Path = max(
                (EXAMPLE_SHOP / "tools" / "drill").glob(
                    "instances/*_drill/*_drill.toml"
                )
            )
            window.show()
            qt_app.process_events()
            root = window.item_at(place / "shop.toml")
            assert root is not None
            dragged = window.item_at(other)
            assert dragged is not None
            browse_tree = dragged.treeWidget()
            assert isinstance(browse_tree, TreeView)
            data: QMimeData = browse_tree.mimeData([dragged])
            drop: QDropEvent = QDropEvent(
                QPointF(window.tree.visualItemRect(root).center()),
                Qt.DropAction.CopyAction,
                data,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            window.tree.dropEvent(drop)
            self.assertTrue(
                (place / other.relative_to(EXAMPLE_SHOP)).is_file()
            )

            # Dragged over it again: refused, said on the top line
            # (#a45).
            root = window.item_at(place / "shop.toml")
            assert root is not None
            moving: QDragMoveEvent = QDragMoveEvent(
                window.tree.visualItemRect(root).center(),
                Qt.DropAction.CopyAction,
                data,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            window.tree.dragMoveEvent(moving)
            self.assertIn("Can not drop here", model.latest().text)
            self.assertTrue(model.latest().problem)


class NextNewTest(unittest.TestCase):
    """New items in the library: [Next New], [Clear New] (#G6)."""

    def test_next_and_clear(self) -> None:
        """Drills unseen: [Next New] shows the first, marking it seen;
        [Clear New] clears the rest; [Undo] brings the marks back."""
        with tempfile.TemporaryDirectory() as temporary:
            model: App
            _, model = qt_app.garage(temporary)
            model.seen_directory = Path(temporary) / "seen"

            # Seen: everything but three drills.
            drills: list[Path] = sorted(
                (EXAMPLE_SHOP / "tools" / "drill").glob(
                    "instances/*_drill/*_drill.toml"
                )
            )[:3]
            seen: Seen = model.seen_of(EXAMPLE_SHOP)
            seen.look(
                [
                    path
                    for path in EXAMPLE_SHOP.rglob("*")
                    if path.is_file() and path not in drills
                ]
            )
            model.reload_tree()
            window: Window = Window(model)
            self.addCleanup(window.close)
            # The library is a top node of its own (`T.d~8` #i49).
            root = window.item_at(EXAMPLE_SHOP / "shop.toml")
            assert root is not None
            merged = window.tree.node_of(root)
            assert merged is not None
            fresh: int = merged.fresh_count()
            self.assertGreaterEqual(fresh, 2)
            self.assertIn(f"({fresh} new)", root.text(0))

            # The library clicked: [Next New] walks its New items.
            window.select_item(root)
            self.assertFalse(window.buttons["Prev New"].isEnabled())
            window.step_new(1)
            shown = window.panels[window.current].node
            assert shown is not None
            self.assertIn(shown.path, drills)
            self.assertIn(f"({fresh - 1} new)", root.text(0))
            self.assertTrue(window.buttons["Next New"].isEnabled())

            # [Clear New]: none left; [Undo]: the two come back.
            window.select_item(root)
            window.clear_new()
            self.assertFalse(window.buttons["Clear New"].isEnabled())
            model.history.undo()
            model.reload_tree()
            window.redraw()
            root = window.item_at(EXAMPLE_SHOP / "shop.toml")
            assert root is not None
            self.assertIn(f"({fresh - 1} new)", root.text(0))


class HideTest(unittest.TestCase):
    """[Hide] and [Unhide] on a library item (#G7)."""

    def test_hide_and_unhide(self) -> None:
        """A hidden drill goes into "1 hidden" at the end of its
        directory; [Unhide] brings it back; [Undo] hides it again."""
        with tempfile.TemporaryDirectory() as temporary:
            model: App = ShopApp(EXAMPLE_SHOP_FILE, None)
            model.seen_directory = Path(temporary) / "seen"
            model.reload_tree()
            window: Window = Window(model)
            self.addCleanup(window.close)
            drill: Path = qt_app.example_drill()
            item = window.item_at(drill)
            assert item is not None
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            self.assertEqual(panel.hide_button.text(), "Hide")
            panel.hide_button.click()

            # Under "1 hidden", the last item of its directory,
            # `instances/` (shown, `T.d~8` #i99).
            holder: Path = item_home(drill).parent
            hidden = window.item_at(holder / "(hidden)")
            assert hidden is not None
            self.assertEqual(hidden.text(0), "1 hidden")
            parent = hidden.parent()
            assert parent is not None
            self.assertIs(parent.child(parent.childCount() - 1), hidden)
            item = window.item_at(drill)
            assert item is not None
            window.select_item(item)
            self.assertEqual(panel.hide_button.text(), "Unhide")
            panel.hide_button.click()
            self.assertIsNone(window.item_at(holder / "(hidden)"))
            model.history.undo()
            model.reload_tree()
            self.assertTrue(model.is_hidden(drill))


class SourceButtonTest(unittest.TestCase):
    """[Add Source] and [Update Source] on shop roots (#G8)."""

    def test_source_buttons(self) -> None:
        """A followed shop, fetched from a .zip, mixed into one's own
        (`T.d~8` #S5): no [Add Source] on the shop's panel (it is on
        the switch row, #S4)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            cache: Path = top / "cache"
            made: Path = top / "made" / "theirs"
            made.mkdir(parents=True)
            (made / "shop.toml").write_text('name = "Theirs"\n')
            archive: Path = top / "theirs.zip"
            with zipfile.ZipFile(archive, "w") as packed:
                packed.write(made / "shop.toml", "theirs/shop.toml")
            garage: Path = top / "garage"
            garage.mkdir()
            (garage / "shop.toml").write_text('name = "Garage"\n')
            with (
                mock.patch(
                    "easycadcam.program.shops.SOURCES_DIRECTORY", cache
                ),
                mock.patch(
                    "easycadcam.program.gui.shop_panel.SOURCES_DIRECTORY",
                    cache,
                ),
            ):
                model: App = ShopApp(garage / "shop.toml", None)
                model.sources_directory = cache
                window: Window = Window(model)
                self.addCleanup(window.close)
                item = window.item_at(garage / "shop.toml")
                assert item is not None
                window.select_item(item)
                panel: Panel = window.panels[window.current]
                self.assertTrue(panel.source_button.isHidden())
                model.add_source(garage, "Theirs", str(archive))
                self.assertEqual(len(model.source_roots), 1)
                self.assertIsNone(
                    window.item_at(model.source_roots[0].path.parent)
                )


class NewToolTest(unittest.TestCase):
    """[New KIND] on a kind's outline (#G9)."""

    def test_new_drill(self) -> None:
        """A drill made from the outline's defaults, shown at once;
        greyed in a read only shop; [Undo] takes it away."""
        with tempfile.TemporaryDirectory() as temporary:
            place: Path
            model: App
            place, model = qt_app.garage_with_drill(temporary)
            window: Window = Window(model)
            self.addCleanup(window.close)
            outline: Path = place / "tools" / "drill" / "drill.mechdraw.toml"
            item = window.item_at(outline)
            assert item is not None
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            self.assertEqual(panel.new_button.text(), "New drill")
            self.assertTrue(panel.new_button.isEnabled())
            panel.new_button.click()

            # Made, with the defaults and a free id, and shown.
            made: Path = place / tool_at("tools", "drill", "new_drill")
            text: str = made.read_text()
            self.assertIn('name = "New drill"', text)
            self.assertIn('D = "1/4 in"', text)
            shown = window.panels[window.current].node
            assert shown is not None
            self.assertEqual(shown.path, made)
            self.assertIsNotNone(model.tabs.find(str(made)))
            model.history.undo()
            self.assertFalse(made.exists())

            # [Undo] closed its tab once the tree was read again; [Redo]
            # brings it back (#b12, #G14).
            model.reload_tree()
            self.assertIsNone(model.tabs.find(str(made)))
            model.history.redo()
            model.reload_tree()
            self.assertIsNotNone(model.tabs.find(str(made)))
            self.assertIn(str(made), window.tab_panels)

            # In a read only shop: greyed, saying why.
            with mock.patch(
                "easycadcam.program.shops.is_read_only", return_value=True
            ):
                self.assertIn("read only", model.new_tool_problem(outline))


class UndoShowsTest(unittest.TestCase):
    """[Undo] and [Redo] show what they changed (#a16, #G10)."""

    def test_undo_redo_show(self) -> None:
        """Undoing a copy puts the tree back as it was before it (the
        drill selected, #a59); redoing it, as it was after."""
        with tempfile.TemporaryDirectory() as temporary:
            place: Path
            model: App
            place, model = qt_app.garage(temporary)
            window: Window = Window(model)
            self.addCleanup(window.close)
            drill: Path = qt_app.example_drill()
            item = window.item_at(drill)
            assert item is not None
            window.tree.setCurrentItem(item)
            window.select_item(item)
            qt_app.drill_template(place)
            model.copy_item(drill, place)
            elsewhere = window.item_at(place / "shop.toml")
            assert elsewhere is not None
            window.tree.setCurrentItem(elsewhere)
            window.select_item(elsewhere)
            window.undo_bar.undo()
            shown = window.panels[window.current].node
            assert shown is not None
            self.assertEqual(shown.path, drill)
            window.undo_bar.redo()
            shown = window.panels[window.current].node
            assert shown is not None
            # Copied again: the library's drill stays shown, and the
            # copy is back in Garage (`T.d~8` #i49: nothing mixed).
            self.assertEqual(shown.path, drill)
            self.assertIsNotNone(
                window.item_at(
                    (place / drill.relative_to(EXAMPLE_SHOP)).resolve()
                )
            )


class CompareTest(unittest.TestCase):
    """A copy changed here and there, side by side (#a33)."""

    def test_compare_in_panel(self) -> None:
        """The panel shows both, the changed row marked, with [Take
        Theirs] and [Keep Mine]."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            places: dict[str, Path] = {}
            for name in ("source", "garage"):
                places[name] = top / name
                (places[name] / "tools").mkdir(parents=True)
                (places[name] / "shop.toml").write_text(f'name = "{name}"\n')
            original: Path = places["source"] / "tools" / "a.toml"
            original.write_text("x = 1\n")
            model: App = ShopApp(places["garage"] / "shop.toml", None)
            model.copy_item(original, places["garage"])
            copy: Path = places["garage"] / "tools" / "a.toml"
            copy.write_text("x = 9\n")
            original.write_text("x = 2\n")
            window: Window = Window(model)
            self.addCleanup(window.close)
            item = window.item_at(copy)
            assert item is not None
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            self.assertFalse(panel.compare_box.isHidden())
            self.assertIn("▶ x = 9", panel.compare_box.toPlainText())
            self.assertIn("│ x = 2", panel.compare_box.toPlainText())
            self.assertFalse(panel.take_button.isHidden())
            self.assertTrue(panel.keep_button.isEnabled())
            panel.take_button.click()
            self.assertEqual(copy.read_text(), "x = 2\n")


class NewShopTest(unittest.TestCase):
    """[Add Shop] (#G2; was [New Shop], `T.d~8` #S11c)."""

    def test_remove_asks(self) -> None:
        """[Remove from Tree] asks first, in the shop's panel (#a63):
        [Cancel] keeps it; [Remove] takes it out."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            mine: Path = top / "garage"
            other: Path = top / "bench"
            for place in (mine, other):
                place.mkdir()
                (place / "shop.toml").write_text(f'name = "{place.name}"\n')
            model: App = ShopApp(mine / "shop.toml", None)
            model.settings = settings_file(top)
            window: Window = Window(model)
            self.addCleanup(window.close)
            model.add_shop(other)
            asking: RemoveShopDialog = RemoveShopDialog(
                window, model, other, "bench (shop)"
            )
            asking.reject()
            self.assertEqual(len(model.other_roots), 1)
            asking = RemoveShopDialog(window, model, other, "bench (shop)")
            asking.remove()
            self.assertEqual(model.other_roots, [])

    def test_rename_clash(self) -> None:
        """Renaming a shop to another's name is refused, said in red,
        its file left alone (#a64)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            mine: Path = top / "garage"
            other: Path = top / "bench"
            for place in (mine, other):
                place.mkdir()
                (place / "shop.toml").write_text(
                    f'name = "{place.name}"\nkind = "shop"\n'
                )
            model: App = ShopApp(mine / "shop.toml", None)
            model.settings = settings_file(top)
            model.add_shop(other)
            window: Window = Window(model)
            self.addCleanup(window.close)
            item = window.item_at(other / "shop.toml")
            assert item is not None
            window.select_item(item)
            panel: Panel = window.panels[window.current]
            before: str = (other / "shop.toml").read_text()
            panel.typed("name", "Garage")
            panel.write("name")
            self.assertEqual((other / "shop.toml").read_text(), before)
            self.assertIn("already in the tree", model.latest().text)

    def test_add_shop_floats(self) -> None:
        """[Add Shop] floats inside the window, kept inside it, and
        goes on Cancel (#971)."""
        model: App = ShopApp(EXAMPLE_SHOP_FILE, None)
        window: Window = Window(model)
        self.addCleanup(window.close)
        window.add_shop()
        boxes: list[prompt.FloatingBox] = window.findChildren(
            prompt.FloatingBox
        )
        self.assertEqual(len(boxes), 1)
        box: prompt.FloatingBox = boxes[0]
        box.move(window.width() + 500, -500)
        box.keep_inside()
        self.assertTrue(window.rect().contains(box.geometry()))
        box.dialog.reject()
        qt_app.process_events()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertEqual(window.findChildren(prompt.FloatingBox), [])

    def test_new_shop(self) -> None:
        """An empty shop in mm, opened as the home shop with the
        library beside it; bad units and a used place are refused."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            model: App = ShopApp(EXAMPLE_SHOP_FILE, None)
            model.settings = settings_file(top)
            window: Window = Window(model)
            self.addCleanup(window.close)
            # [Add Shop] on the top line (`T.d~8` #i03).
            self.assertTrue(window.buttons["Add Shop"].isVisibleTo(window))
            dialog: AddShopDialog = AddShopDialog(window, model)

            # In: always the user's shops (`T.d~8` #L5); [Make] greyed
            # until named, then the place shown in full (#a60).
            shops: Path = top / "easycadcam" / "shops"
            self.assertEqual(dialog.holder, str(shops))
            self.assertFalse(dialog.copy_button.isEnabled())
            dialog.name.setText("garage")
            self.assertEqual(dialog.target.text(), f"Makes {shops / 'garage'}")
            dialog.units.setCurrentText("mm")
            dialog.copy_button.click()

            # Shown as the first shop, the library beside it.
            shop: Path = shops / "garage" / "shop.toml"
            self.assertEqual(model.shop, shop)
            self.assertIn('units = "mm"', shop.read_text())
            self.assertTrue((shop.parent / "tools" / "materials").is_dir())
            self.assertIsNotNone(model.library_root)
            assert model.shop_root is not None
            self.assertEqual(model.shop_root.label(), "garage (layer shop, editable)")

            # A shop that is there is added, not made.
            other: Path = shops / "bench"
            other.mkdir()
            (other / "shop.toml").write_text('name = "bench"\n')
            adding: AddShopDialog = AddShopDialog(window, model)
            adding.name.setText("bench")
            self.assertEqual(adding.copy_button.text(), "Add")
            self.assertFalse(adding.units.isEnabled())
            adding.copy_button.click()
            self.assertEqual(
                [root.path.parent for root in model.other_roots], [other]
            )

            # Its root selected, the actions act on it (#G2).
            window.redraw()
            item = window.item_at(other / "shop.toml")
            assert item is not None
            window.select_item(item)
            self.assertEqual(window.selected_shop(), other / "shop.toml")
            model.history.undo()
            model.reload_tree()
            self.assertEqual(model.other_roots, [])

            # Refused: bad units, a place already used.
            with self.assertRaises(ValueError):
                model.new_shop("other", "cm")
            with self.assertRaises(ValueError):
                model.new_shop("garage", "in")


if __name__ == "__main__":
    unittest.main()
