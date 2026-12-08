"""Tests of `overlay_tree_gui.gui.window_exposed` and `--mcp`."""

import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from overlay_tree_gui.exposed import client, exposed
from overlay_tree_gui.exposed.exposed import ExposedError
from overlay_tree_gui.gui import window, window_exposed
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.gui.theme import colors
from overlay_tree_gui.gui.views import Panel
from overlay_tree_gui.history import Source
from overlay_tree_gui.overrides import override
from overlay_tree_gui.settings import (
    Settings,
    read_settings,
    settings_file,
    start_shop,
)
from overlay_tree_gui.tabs import LAST_EYE
from scraftcam.program.gui.shop_app import ShopApp
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app

# What the module exposes, under the names a caller uses.
NAMES: tuple[str, ...] = (
    "status",
    "top_button",
    "copy_shop",
    "tree",
    "select",
    "panel_tab",
    "open_machine",
    "to_front",
    "quit_all",
    "tabs",
    "tab_name",
    "tab_close",
    "tab_drag",
    "tab_to_desktop",
    "node_to_tabs",
    "node_to_desktop",
    "tab_key",
)


# Function `tabs_of()`:
def tabs_of(number: int) -> object:
    """Return one window's tabs, as the `tabs` call tells them.

    Arguments:
    * `number` (`int`): The window, from 0.

    Returns:
    * (`object`): Its tabs and focus.
    """
    told: object = exposed.call("tabs", {})
    assert isinstance(told, list)
    return told[number]


# Function `free_port()`:
def free_port() -> int:
    """Return a port that is free now.

    Returns:
    * (`int`): The port.
    """
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        port: int = unused.getsockname()[1]
        return port


class ExposedTest(unittest.TestCase):
    """Tests of the functions, called as the MCP server calls them."""

    @override
    def setUp(self) -> None:
        """One window, with no shop, and no Guide or library in the tree."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.model: App = ShopApp(None, None)
        self.top: window.Window = window.Window(self.model, {"shop mill"})
        self.top.show()
        self.addCleanup(window.WINDOWS.clear)

    def test_forms_over_mcp(self) -> None:
        """A panel's button, its floating form's fields and buttons, all
        over MCP; a refused [Follow] says why in the form, and a change
        that works clears the red top line (tour 3)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            self.model.settings = settings_file(top)
            # [Add Shop] is on the top line (`T.d~8` #i03).
            exposed.call("top_button", {"label": "Add Shop"})
            exposed.call("form_fill", {"field": "Name", "text": "mine"})
            exposed.call("form_press", {"label": "Make"})
            # Always in the user's shops (`T.d~8` #L5).
            mine: Path = top / "scraftcam" / "shops" / "mine" / "shop.toml"
            self.assertTrue(mine.is_file())
            exposed.call("select", {"path": str(mine)})
            # [Add Source] is on the switch row (`T.d~8` #S4).
            exposed.call("layer_add_source", {})
            exposed.call("form_fill", {"field": "URL", "text": "/no/such"})
            exposed.call("form_press", {"label": "Follow"})
            shown: object = exposed.call("form", {})
            assert isinstance(shown, dict)
            self.assertTrue(any("/no/such" in line for line in shown["lines"]))
            self.assertTrue(self.model.latest().problem)
            exposed.call("form_press", {"label": "Cancel"})
            self.model.history.undo()
            self.assertFalse(self.model.latest().problem)

    def test_select_many_and_drag(self) -> None:
        """Several items selected and dragged as one drop over MCP;
        again, refused as the same; one edited, refused by name (#a69)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            self.model.settings = settings_file(top)
            # [Add Shop] is on the top line (`T.d~8` #i03).
            exposed.call("top_button", {"label": "Add Shop"})
            exposed.call("form_fill", {"field": "Name", "text": "mine"})
            exposed.call("form_press", {"label": "Make"})
            mine: Path = top / "scraftcam" / "shops" / "mine"
            first: Path = mine / "tools" / "a.toml"
            first.parent.mkdir(parents=True, exist_ok=True)
            first.write_text("x = 1\n")
            second: Path = mine / "tools" / "b.toml"
            second.write_text("y = 1\n")
            exposed.call("open_shop", {"shop": str(mine), "remember": False})
            other: Path = top / "other"
            other.mkdir()
            (other / "shop.toml").write_text('name = "other"\n')
            self.model.add_shop(other)
            exposed.call("select_many", {"paths": [str(first), str(second)]})
            dropped: object = exposed.call(
                "tree_drag", {"onto": str(other / "shop.toml")}
            )
            self.assertIn("dropped", str(dropped))
            self.assertTrue((other / "tools" / "b.toml").is_file())
            again: object = exposed.call(
                "tree_drag", {"onto": str(other / "shop.toml")}
            )
            self.assertIn("the same", str(again))
            (other / "tools" / "a.toml").write_text("x = 9\n")
            edited: object = exposed.call(
                "tree_drag", {"onto": str(other / "shop.toml")}
            )
            self.assertIn("a.toml: Already here, edited", str(edited))

    def test_mcp_marks_history(self) -> None:
        """Inside an exposed call the GUI's changes are MCP's (#a28)."""
        self.assertEqual(self.model.history.source, Source.GUI)
        with exposed.AROUND[-1]():
            self.assertEqual(self.model.history.source, Source.MCP)
        self.assertEqual(self.model.history.source, Source.GUI)

    def test_tabs(self) -> None:
        """`tabs` tells the window's tabs; `tab_name`, `tab_eye`,
        `tab_close` click their parts (#G11, #G12)."""
        # The first window opens on the root's tab; closed here.
        exposed.call("tab_close", {"node": "/(scraftcam)"})
        self.top.click_node("tools/a.toml")
        self.assertEqual(
            exposed.call("tabs", {}),
            [{"tabs": ["(tree)", "tools/a.toml"], "focus": "tools/a.toml"}],
        )

        # A click on the open tree focuses it; on the focused tree,
        # closes it (`T.g~6` #g47).
        exposed.call("tab_name", {"node": "(tree)"})
        self.assertFalse(self.top.tree_pane.isHidden())
        exposed.call("tab_name", {"node": "(tree)"})
        self.assertTrue(self.top.tree_pane.isHidden())

        # `a`, the last open tab, focused and clicked, closes: the tree
        # opens (#b08i); the tree alone open may not close, said on the
        # top line (#g48).
        exposed.call("tab_name", {"node": "tools/a.toml"})
        exposed.call("tab_name", {"node": "tools/a.toml"})
        self.assertFalse(self.top.tree_pane.isHidden())
        exposed.call("tab_name", {"node": "(tree)"})
        exposed.call("tab_name", {"node": "(tree)"})
        self.assertFalse(self.top.tree_pane.isHidden())
        self.assertEqual(self.top.model.latest().text, LAST_EYE)

        # A name shows its tab; the X closes it; the tree has none.
        self.assertEqual(
            exposed.call("tab_name", {"node": "tools/a.toml"}),
            [{"tabs": ["(tree)", "tools/a.toml"], "focus": "tools/a.toml"}],
        )
        self.assertEqual(
            exposed.call("tab_close", {"node": "tools/a.toml"}),
            [{"tabs": ["(tree)"], "focus": "(tree)"}],
        )
        with self.assertRaises(ExposedError):
            exposed.call("tab_close", {"node": "(tree)"})

    def test_tab_view_and_picture(self) -> None:
        """`tab_view` tells a tab's eye as the model has it, its colour
        as drawn (`T.g~6` #g47), and what its view shows;
        `tab_picture` saves a PNG (#c35)."""
        self.top.click_node("tools/a.toml")
        told: object = exposed.call("tab_view", {"node": "(tree)"})
        assert isinstance(told, dict)
        self.assertEqual(
            (told["model_eye"], told["tab_colour"]),
            (True, colors().open_tab),
        )
        shows: object = told["shows"]
        assert isinstance(shows, dict)
        self.assertIn("rows_in_sight", shows)
        exposed.call("tab_name", {"node": "(tree)"})
        exposed.call("tab_name", {"node": "(tree)"})
        told = exposed.call("tab_view", {"node": "(tree)"})
        assert isinstance(told, dict)
        self.assertEqual(
            (told["model_eye"], told["tab_colour"]),
            (False, colors().closed_tab),
        )
        self.assertEqual(told["region_widget"], "")
        with mock.patch.object(
            window_exposed,
            "SHOTS",
            Path(self.enterContext(tempfile.TemporaryDirectory())),  # pylint: disable=consider-using-with
        ):
            path: object = exposed.call(
                "tab_picture", {"node": "tools/a.toml"}
            )
        assert isinstance(path, str)
        self.assertTrue(path.endswith(".png"))

    def test_selected_tabs_together(self) -> None:
        """Two selected tabs go to a new window together, in the order
        chosen, beside its own tree tab; the selection clears; one
        [Undo] brings both back (#c19, #c20, `T.d~8` #i88, #i94)."""
        a: str = "tools/a.toml"
        b: str = "tools/b.toml"
        self.top.click_node(a)
        self.top.click_node(b)
        exposed.call("tab_select", {"node": b})
        told: object = exposed.call("tab_select", {"node": a})
        assert isinstance(told, list)
        self.assertEqual(told[0]["selected"], [a, b])
        self.assertEqual(window.SELECTION, [b, a])
        exposed.call("tab_to_desktop", {"node": a})
        self.assertEqual(
            [tab.node for tab in window.WINDOWS[1].tab_holder.tabs],
            ["(tree)", b, a],
        )
        self.assertEqual(window.SELECTION, [])

        # One selection for every window: a tab here and one there.
        self.top.click_node("tools/c.toml")
        exposed.call("tab_select", {"node": a, "window_number": 1})
        exposed.call("tab_select", {"node": "tools/c.toml"})
        self.assertEqual(window.SELECTION, [a, "tools/c.toml"])
        exposed.call("selection_clear", {})

        # One [Undo] step for both.
        self.assertIn(
            "opened 2 items in a new window", self.top.undo_bar.line.full
        )

    def test_handle_drag_and_resize(self) -> None:
        """A handle dragged through Qt's mouse events moves the regions
        on each side; a window resized; both answer with the measured
        regions, which line up (#b93, #b95)."""
        self.top.click_node("tools/a.toml")
        self.top.resize(900, 400)
        qt_app.process_events()
        before: list[int] = self.top.splitter.sizes()
        told: object = exposed.call("handle_drag", {"handle": 1, "by": 40})
        assert isinstance(told, list)
        after: list[int] = self.top.splitter.sizes()
        self.assertEqual(after[0], before[0] + 40)
        self.assertEqual(after[1], before[1] - 40)
        self.assertEqual(told[0]["problems"], [])

        # A handle that is not there, refused.
        with self.assertRaises(ExposedError):
            exposed.call("handle_drag", {"handle": 5, "by": 10})

        # Wider: the regions still line up.
        told = exposed.call("window_resize", {"width": 1000, "height": 400})
        assert isinstance(told, list)
        self.assertEqual(told[0]["width"], 1000)
        self.assertEqual(told[0]["problems"], [])

    def test_tab_drags(self) -> None:
        """Tabs dragged along a bar, to another window, to the desktop;
        tree nodes dropped on a bar or the desktop (#G13)."""
        root: str = "/(scraftcam)"
        self.top.click_node("tools/a.toml")
        panel: Panel = self.top.tab_panels["tools/a.toml"]

        # Reordered: the panel follows in the splitter.
        self.assertEqual(
            exposed.call(
                "tab_drag", {"node": "tools/a.toml", "to_window": 0, "at": 3}
            ),
            [
                {
                    "tabs": ["(tree)", root, "tools/a.toml"],
                    "focus": "tools/a.toml",
                }
            ],
        )
        self.assertEqual(self.top.splitter.indexOf(panel), 2)

        # To the desktop: a new window, the same panel.
        exposed.call("tab_to_desktop", {"node": "tools/a.toml"})
        self.assertEqual(len(window.WINDOWS), 2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertIs(second.tab_panels["tools/a.toml"], panel)
        self.assertEqual(
            tabs_of(1),
            {
                "tabs": ["(tree) (hidden)", "tools/a.toml"],
                "focus": "tools/a.toml",
            },
        )

        # Back onto the first window's bar; the tree tab stays home.
        exposed.call(
            "tab_drag",
            {
                "node": "tools/a.toml",
                "to_window": 0,
                "at": 3,
                "window_number": 1,
            },
        )
        self.assertIs(self.top.tab_panels["tools/a.toml"], panel)
        self.assertEqual(
            tabs_of(1),
            {"tabs": ["(tree)"], "focus": "(tree)"},
        )
        exposed.call(
            "tab_drag",
            {"node": "(tree)", "to_window": 0, "at": 0, "window_number": 1},
        )
        self.assertIn("far left", self.model.latest().text)

        # A tree node onto a bar, and onto the desktop.
        exposed.call(
            "node_to_tabs",
            {"path": "tools/b.toml", "at": 0, "window_number": 1},
        )
        self.assertEqual(
            tabs_of(1),
            {"tabs": ["(tree)", "tools/b.toml"], "focus": "tools/b.toml"},
        )
        exposed.call("node_to_desktop", {"path": "tools/a.toml"})
        third: window.Window = window.WINDOWS[2]
        self.addCleanup(third.close)
        self.assertIs(third.tab_panels["tools/a.toml"], panel)
        self.assertNotIn("tools/a.toml", self.top.tab_panels)

    def test_tab_keys(self) -> None:
        """Ctrl+Tab and Ctrl+Shift+Tab step through the tabs, round
        the ends; Ctrl+W closes the focused one, never the tree tab
        (#b06)."""
        self.top.click_node("tools/a.toml")
        self.model.tabs.move(0, 1, to=0, at=3)
        self.top.show_tabs()
        steps: list[str] = []
        keys: str
        for keys in ("Ctrl+Tab", "Ctrl+Tab", "Ctrl+Shift+Tab"):
            told: object = exposed.call("tab_key", {"keys": keys})
            assert isinstance(told, list)
            steps.append(told[0]["focus"])
        self.assertEqual(steps, ["(tree)", "/(scraftcam)", "(tree)"])
        exposed.call("tab_key", {"keys": "Ctrl+W"})
        self.assertIsNotNone(self.model.tabs.find("tools/a.toml"))
        exposed.call("tab_key", {"keys": "Ctrl+Shift+Tab"})
        exposed.call("tab_key", {"keys": "Ctrl+W"})
        self.assertIsNone(self.model.tabs.find("tools/a.toml"))
        with self.assertRaises(ExposedError):
            exposed.call("tab_key", {"keys": "Ctrl+Q"})

    def test_registered(self) -> None:
        """Every function is found by its short name."""
        name: str
        for name in NAMES:
            self.assertTrue(
                exposed.lookup(name).name.startswith(window_exposed.__name__),
                name,
            )

        # The application's own, imported with them (#j79k).
        self.assertTrue(
            exposed.lookup("open_shop").name.startswith(
                "scraftcam.program.gui.shop_exposed."
            )
        )

    def test_status_press_quit(self) -> None:
        """`status`, `top_button` (hidden refused), `quit_all`."""
        status: object = exposed.call("status", {})
        assert isinstance(status, dict)
        self.assertEqual(status["shop"], "(none)")
        self.assertEqual(
            status["windows"],
            [
                {
                    "buttons": [
                        "Stop All",
                        "Add Shop",
                        "Add Source",
                        "Exit",
                        "Prev New",
                        "Next New",
                        "Clear New",
                        "Prev",
                        "Next",
                    ],
                    "tree": True,
                    "panels": 1,
                }
            ],
        )
        with self.assertRaises(ExposedError):
            exposed.call("top_button", {"label": "+ Panel"})
        with self.assertRaises(ExposedError):
            exposed.call("top_button", {"label": "Stop All"})
        with self.assertRaises(ExposedError):
            exposed.call("top_button", {"label": "Exit", "window_number": 3})

        # `quit_all` refused while the window's machine runs, then done.
        self.model.start_machine("shop mill")
        with self.assertRaisesRegex(ExposedError, "Stop the shop mill"):
            exposed.call("quit_all", {})
        self.model.stop_machine("shop mill")
        self.assertEqual(exposed.call("quit_all", {}), "quitting")
        _try: int
        for _try in range(100):
            qt_app.process_events()
            if not self.top.isVisible():
                break
            time.sleep(0.01)
        self.assertEqual(window.WINDOWS, [])

    def test_panel_tab_to_front(self) -> None:
        """`panel_tab` shows a tab, refusing one that is not there."""
        # A new window's panel shows only its guide (#586).
        self.assertEqual(
            exposed.call("panel_tab", {"label": "Guide"}), "showing Guide"
        )
        with self.assertRaisesRegex(ExposedError, "there are: Guide, Page$"):
            exposed.call("panel_tab", {"label": "Outline"})
        self.assertEqual(exposed.call("to_front", {}), "in front")
        # No connector (`run()` gives one): said so (#607).
        opened: object = exposed.call("open_machine", {"name": "Mill"})
        assert isinstance(opened, dict)
        self.assertIn("Mill is not connected", str(opened["message"]))

    def test_open_shop(self) -> None:
        """`open_shop` shows a shop and remembers it (#704, #707)."""
        with tempfile.TemporaryDirectory() as temporary:
            home: Path = Path(temporary)
            self.model.settings = settings_file(home)
            mine: Path = home / "shops" / "mine"
            mine.mkdir(parents=True)
            (mine / "shop.toml").write_text('name = "Mine"\n')
            opened: object = exposed.call("open_shop", {"shop": str(mine)})
            self.assertEqual(opened, str((mine / "shop.toml").resolve()))
            self.assertEqual(self.model.shop_title, "Mine")
            remembered: Settings = read_settings(self.model.settings)
            self.assertEqual(remembered.last_shop, mine.resolve())
            self.assertEqual(start_shop(remembered), mine / "shop.toml")

            # No shop there: refused, and nothing remembered.
            with self.assertRaises(ExposedError):
                exposed.call("open_shop", {"shop": str(home)})
            self.assertEqual(
                read_settings(self.model.settings).last_shop, mine.resolve()
            )
            self.model.settings = None

    def test_shop_tree_select(self) -> None:
        """`open_shop` shows a shop; `tree` lists it; `select` clicks."""
        with tempfile.TemporaryDirectory() as temporary:
            # A small shop: the example's `shop.toml`, named, and its
            # controller.
            directory: Path = Path(temporary) / "shop"
            (directory / "controllers").mkdir(parents=True)
            text: str = (EXAMPLE_SHOP / "shop.toml").read_text()
            (directory / "shop.toml").write_text(
                text.replace('name = "Home shop"', 'name = "Lab"', 1)
            )
            shutil.copy(
                EXAMPLE_SHOP / "controllers/linuxcnc/linuxcnc.toml",
                directory / "controllers",
            )
            made: object = exposed.call(
                "open_shop", {"shop": str(directory), "remember": False}
            )
            self.assertTrue(str(made).endswith("shop.toml"))
            self.assertEqual(self.model.shop_title, "Lab")

            # A copy to a bad name is refused.
            with self.assertRaises(ExposedError):
                exposed.call(
                    "copy_shop", {"directory": temporary, "name": "a/b"}
                )

            # The tree, then a click on the shop.
            self.assertEqual(
                qt_app.unwrapped(exposed.call("tree", {})),
                [
                    [
                        "Lab (layer shop)",
                        ["controllers (directory)", ["LinuxCNC (file)"]],
                    ]
                ],
            )
            shown: object = exposed.call(
                "select", {"path": str(directory / "shop.toml")}
            )
            assert isinstance(shown, dict)
            self.assertEqual(shown["label"], "Lab (layer shop)")
            fields: object = shown["fields"]
            assert isinstance(fields, dict)
            self.assertEqual(fields["name"], "Lab")
            with self.assertRaises(ExposedError):
                exposed.call("select", {"path": "/nowhere"})


class RunTest(unittest.TestCase):
    """`scraftcam.program.run --headless --mcp PORT`, through the client."""

    def test_start_call_stop(self) -> None:
        """The client starts the GUI, calls `status`, and stops it."""
        port: int = free_port()
        # A scratch directory lasting as long as the test, since
        # stopping the GUI at its cleanup reads the `.pid` there.
        # pylint: disable-next=consider-using-with
        temporary: str = self.enterContext(tempfile.TemporaryDirectory())

        # The client's process files in the scratch directory, not
        # the real `~/.scraftcam/drive/` (#b49).
        self.enterContext(
            mock.patch.object(client, "DRIVE", Path(temporary) / "drive")
        )

        # No shop there: refused, and stopped again (#718).
        refused: int = free_port()
        with self.assertRaises(client.ClientError):
            client.start(refused, Path(temporary) / "none", gui=True)

        # The example shop, opened over MCP and not remembered.
        started: str = client.start(port, EXAMPLE_SHOP, gui=True)
        self.addCleanup(client.stop, port)
        self.assertIn("status:", started)
        status: object = json.loads(
            client.tool(port, "call", {"name": "status", "arguments": {}})
        )
        assert isinstance(status, dict)
        self.assertEqual(len(status["windows"]), 1)

    def test_tutorial(self) -> None:
        """`--headless --tutorial` checks a recording (#595)."""
        # The kept recording matches; a missing one is refused.
        recording: Path = (
            Path(__file__).resolve().parents[1]
            / "steps/move_a_corner.steps.md"
        )
        command: list[str] = [
            sys.executable,
            "-m",
            "scraftcam",
            "--headless",
            "--tutorial",
        ]
        done: subprocess.CompletedProcess[str] = subprocess.run(
            [*command, str(recording)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("all match", done.stdout)
        done = subprocess.run(
            [*command, "/nowhere.steps.md"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(done.returncode, 1)

    def test_pages_refused(self) -> None:
        """`--pages` with no such catalog says so, and stops (#600)."""
        done: subprocess.CompletedProcess[str] = subprocess.run(
            [
                sys.executable,
                "-m",
                "scraftcam",
                "--headless",
                "--pages=/nowhere/catalog.toml",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(done.returncode, 1)
        self.assertIn("No catalog", done.stderr)


if __name__ == "__main__":
    unittest.main()
