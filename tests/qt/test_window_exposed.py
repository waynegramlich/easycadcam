"""Tests of `layeredtree.gui.window_exposed` and `--mcp`."""

import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import identity
from layeredtree.exposed import exposed
from layeredtree.exposed.exposed import ExposedError
from layeredtree.exposed.server import Server
from layeredtree.gui import window, window_exposed
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.gui.theme import colors
from layeredtree.gui.views import Panel
from layeredtree.history import Source
from layeredtree.overrides import override
from layeredtree.tabs import LAST_EYE
from tests import qt_app

# The application's root, as a tab names it.
ROOT: str = f"/({identity.current().name})"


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


class ExposedTest(ActingTest):
    """Tests of the functions, called as the MCP server calls them."""

    @override
    def setUp(self) -> None:
        """One window, with no shop, and no Guide or library in the tree."""
        window.WINDOWS.clear()
        self.model: App = App(None)
        self.top: window.Window = window.Window(self.model, {"shop mill"})
        self.top.show()
        self.addCleanup(window.WINDOWS.clear)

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
        exposed.call("tab_close", {"node": ROOT})
        self.top.click_node("tools/a.toml")
        self.assertEqual(
            exposed.call("tabs", {}),
            [
                {
                    "tabs": ["(workspace)", "tools/a.toml"],
                    "focus": "tools/a.toml",
                }
            ],
        )

        # A click on the open tree focuses it; on the focused tree,
        # closes it (`T.g~6` #g47).
        exposed.call("tab_name", {"node": "(workspace)"})
        self.assertFalse(self.top.tree_pane.isHidden())
        exposed.call("tab_name", {"node": "(workspace)"})
        self.assertTrue(self.top.tree_pane.isHidden())

        # `a`, the last open tab, focused and clicked, closes: the tree
        # opens (#b08i); the tree alone open may not close, said on the
        # top line (#g48).
        exposed.call("tab_name", {"node": "tools/a.toml"})
        exposed.call("tab_name", {"node": "tools/a.toml"})
        self.assertFalse(self.top.tree_pane.isHidden())
        exposed.call("tab_name", {"node": "(workspace)"})
        exposed.call("tab_name", {"node": "(workspace)"})
        self.assertFalse(self.top.tree_pane.isHidden())
        self.assertEqual(self.message_shown(), LAST_EYE)

        # A name shows its tab; the X closes it; the tree has none.
        self.assertEqual(
            exposed.call("tab_name", {"node": "tools/a.toml"}),
            [
                {
                    "tabs": ["(workspace)", "tools/a.toml"],
                    "focus": "tools/a.toml",
                }
            ],
        )
        self.assertEqual(
            exposed.call("tab_close", {"node": "tools/a.toml"}),
            [{"tabs": ["(workspace)"], "focus": "(workspace)"}],
        )
        with self.assertRaises(ExposedError):
            exposed.call("tab_close", {"node": "(workspace)"})

    def test_tab_view_and_picture(self) -> None:
        """`tab_view` tells a tab's eye as the model has it, its colour
        as drawn (`T.g~6` #g47), and what its view shows;
        `tab_picture` saves a PNG (#c35)."""
        self.top.click_node("tools/a.toml")
        told: object = exposed.call("tab_view", {"node": "(workspace)"})
        assert isinstance(told, dict)
        self.assertEqual(
            (told["model_eye"], told["tab_colour"]),
            (True, colors().open_tab),
        )
        shows: object = told["shows"]
        assert isinstance(shows, dict)
        self.assertIn("rows_in_sight", shows)
        exposed.call("tab_name", {"node": "(workspace)"})
        exposed.call("tab_name", {"node": "(workspace)"})
        told = exposed.call("tab_view", {"node": "(workspace)"})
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
        chosen, beside its own tree tab, and stay chosen; one
        [Undo] brings both back (#c19, #c20, `T.d~8` #i88, #i94)."""
        a: str = "tools/a.toml"
        b: str = "tools/b.toml"
        self.top.click_node(a)
        self.top.click_node(b)
        exposed.call("tab_select", {"node": b, "on": True})
        told: object = exposed.call("tab_select", {"node": a, "on": True})
        assert isinstance(told, list)
        self.assertEqual(told[0]["selected"], [a, b])
        self.assert_shown("gui", selection=[b, a])
        exposed.call("tab_to_desktop", {"nodes": [b, a]})
        self.assertEqual(
            self.tabs_shown(1),
            ["(workspace)", b, a],
        )
        # They stay chosen where they land (`T.was~7` #w95).
        self.addCleanup(window.SELECTION.clear)
        self.assert_shown("gui", selection=[b, a])
        exposed.call("selection_clear", {})

        # One selection for every window: a tab here and one there.
        self.top.click_node("tools/c.toml")
        exposed.call("tab_select", {"node": a, "on": True, "window_number": 1})
        exposed.call("tab_select", {"node": "tools/c.toml", "on": True})
        self.assert_shown("gui", selection=[a, "tools/c.toml"])
        exposed.call("selection_clear", {})

        # One [Undo] step for both.
        self.assertIn(
            "opened 2 items in a new window", self.top.undo_bar.line.full
        )

    def test_one_of_the_selected(self) -> None:
        """A call takes just the tabs it names, whatever is selected
        (`T.mi~2` #y08); none, or one with no tab here, is refused."""
        self.addCleanup(window.SELECTION.clear)
        a: str = "tools/a.toml"
        b: str = "tools/b.toml"
        self.top.click_node(a)
        self.top.click_node(b)
        exposed.call("tab_select", {"node": a, "on": True})
        exposed.call("tab_select", {"node": a, "on": True})
        self.assert_shown("gui", selection=[a])
        exposed.call("tab_to_desktop", {"nodes": [b]})
        self.assertEqual(
            self.tabs_shown(1),
            ["(workspace)", b],
        )
        self.assert_shown("gui", selection=[a])
        for nodes in ([], ["tools/none.toml"]):
            with self.subTest(nodes=nodes), self.assertRaises(ExposedError):
                exposed.call("tab_to_desktop", {"nodes": nodes})

    def test_says_what_changed(self) -> None:
        """Over MCP, a changing call's answer ends with what it
        changed (`T.mi~2` #y06); one that only reads, not."""
        told: Server = Server()
        answer: str = told.tool(
            "call",
            {
                "name": "workspace_tab_choose",
                "arguments": {"name": "Views", "on": True},
            },
        )
        self.assertEqual(
            answer.splitlines(),
            [
                "chosen Views",
                "",
                "Changed:",
                "window 0 > workspace: chosen: [] -> ['Views']",
            ],
        )
        answer = told.tool(
            "call",
            {"name": "workspace_tab", "arguments": {"name": "Tree"}},
        )
        self.assertTrue(answer.endswith("Changed:\n(nothing)"), answer)
        self.assertNotIn("Changed:", told.tool("call", {"name": "tabs"}))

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
        root: str = ROOT
        self.top.click_node("tools/a.toml")
        panel: Panel = self.top.tab_panels["tools/a.toml"]

        # Reordered: the panel follows in the splitter.
        self.assertEqual(
            exposed.call(
                "tab_drag", {"node": "tools/a.toml", "to_window": 0, "at": 3}
            ),
            [
                {
                    "tabs": ["(workspace)", root, "tools/a.toml"],
                    "focus": "tools/a.toml",
                }
            ],
        )
        self.assertEqual(self.top.splitter.indexOf(panel), 2)

        # To the desktop: a new window, the same panel.
        exposed.call("tab_to_desktop", {"nodes": ["tools/a.toml"]})
        self.assert_shown("gui", windows=2)
        second: window.Window = window.WINDOWS[1]
        self.addCleanup(second.close)
        self.assertIs(second.tab_panels["tools/a.toml"], panel)
        self.assertEqual(
            tabs_of(1),
            {
                "tabs": ["(workspace) (hidden)", "tools/a.toml"],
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
            {"tabs": ["(workspace)"], "focus": "(workspace)"},
        )
        exposed.call(
            "tab_drag",
            {
                "node": "(workspace)",
                "to_window": 0,
                "at": 0,
                "window_number": 1,
            },
        )
        self.assertIn("far left", self.message_shown())

        # A tree node onto a bar, and onto the desktop.
        exposed.call(
            "node_to_tabs",
            {"path": "tools/b.toml", "at": 0, "window_number": 1},
        )
        self.assertEqual(
            tabs_of(1),
            {"tabs": ["(workspace)", "tools/b.toml"], "focus": "tools/b.toml"},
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
        self.assertEqual(steps, ["(workspace)", ROOT, "(workspace)"])
        exposed.call("tab_key", {"keys": "Ctrl+W"})
        self.assertIsNotNone(self.model.tabs.find("tools/a.toml"))
        exposed.call("tab_key", {"keys": "Ctrl+Shift+Tab"})
        exposed.call("tab_key", {"keys": "Ctrl+W"})
        self.assertIsNone(self.model.tabs.find("tools/a.toml"))
        with self.assertRaises(ExposedError):
            exposed.call("tab_key", {"keys": "Ctrl+Q"})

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
                        "Exit",
                        "Add Tree",
                        "Add Source",
                        "Prev New",
                        "Next New",
                        "Clear New",
                        "Prev Hit",
                        "Next Hit",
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


if __name__ == "__main__":
    unittest.main()
