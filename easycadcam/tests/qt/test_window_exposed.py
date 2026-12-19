"""Tests of `layeredtree.gui.window_exposed` and `--mcp`."""

import json
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree.exposed import client, exposed
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import window, window_exposed
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.overrides import override
from layeredtree.workspace import (
    Workspace,
    read_workspace,
    start_shop,
    workspace_file,
)

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.shops import EXAMPLE_SHOP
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


class ExposedTest(ActingTest):
    """Tests of the shop's own calls, called as the MCP server calls
    them; the generic calls' tests are `layeredtree`'s (`T.t~5` #S7)."""

    @override
    def setUp(self) -> None:
        """One window, with no shop, and no Guide or library in the tree."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.model: App = ShopApp(None)
        self.top: window.Window = window.Window(self.model, {"shop mill"})
        self.top.show()
        self.addCleanup(window.WINDOWS.clear)

    def test_forms_over_mcp(self) -> None:
        """A panel's button, its floating form's fields and buttons, all
        over MCP; a refused [Follow] says why in the form, and a change
        that works clears the red top line (tour 3)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            self.model.workspace = workspace_file(top)
            # [Add Shop] is on the top line (`T.d~8` #i03).
            exposed.call("top_button", {"label": "Add Shop"})
            exposed.call("form_fill", {"field": "Name", "text": "mine"})
            exposed.call("form_press", {"label": "Add Shop"})
            # Always in the user's shops (`T.d~8` #L5).
            mine: Path = top / "easycadcam" / "shops" / "mine" / "shop.toml"
            self.assertTrue(mine.is_file())
            exposed.call("select", {"path": str(mine)})
            # [Add Source] is on the switch row (`T.d~8` #S4).
            exposed.call("source_add", {})
            exposed.call("form_fill", {"field": "URL", "text": "/no/such"})
            exposed.call("form_press", {"label": "Follow"})
            shown: object = exposed.call("form", {})
            assert isinstance(shown, dict)
            self.assertTrue(any("/no/such" in line for line in shown["lines"]))
            self.assertTrue(self.shown("gui")["problem"])
            exposed.call("form_press", {"label": "Cancel"})
            self.act("history_button", label="Undo")
            self.assertFalse(self.shown("gui")["problem"])

    def test_select_many_and_drag(self) -> None:
        """Several items selected and dragged as one drop over MCP;
        again, refused as the same; one edited, refused by name (#a69)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            self.model.workspace = workspace_file(top)
            # [Add Shop] is on the top line (`T.d~8` #i03).
            exposed.call("top_button", {"label": "Add Shop"})
            exposed.call("form_fill", {"field": "Name", "text": "mine"})
            exposed.call("form_press", {"label": "Add Shop"})
            mine: Path = top / "easycadcam" / "shops" / "mine"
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

    def test_registered(self) -> None:
        """Every function is found by its short name."""
        name: str
        for name in NAMES:
            self.assertTrue(
                exposed.lookup(name).name.startswith(window_exposed.__name__),
                name,
            )

        # The application's own, imported with them (#j79k);
        # `open_shop` is the base's (`T.t~5` #S11).
        self.assertTrue(
            exposed.lookup("shop_layout").name.startswith(
                "easycadcam.program.gui.shop_exposed."
            )
        )
        self.assertTrue(
            exposed.lookup("open_shop").name.startswith(
                window_exposed.__name__
            )
        )

    def test_open_shop(self) -> None:
        """`open_shop` shows a shop and remembers it (#704, #707)."""
        with tempfile.TemporaryDirectory() as temporary:
            home: Path = Path(temporary)
            self.model.workspace = workspace_file(home)
            mine: Path = home / "shops" / "mine"
            mine.mkdir(parents=True)
            (mine / "shop.toml").write_text('name = "Mine"\n')
            opened: object = exposed.call("open_shop", {"shop": str(mine)})
            self.assertEqual(opened, str((mine / "shop.toml").resolve()))
            self.assertEqual(self.model.shop_title, "Mine")
            remembered: Workspace = read_workspace(self.model.workspace)
            self.assertEqual(remembered.last_shop, mine.resolve())
            self.assertEqual(start_shop(remembered), mine / "shop.toml")

            # No shop there: refused, and nothing remembered.
            with self.assertRaises(ExposedError):
                exposed.call("open_shop", {"shop": str(home)})
            self.assertEqual(
                read_workspace(self.model.workspace).last_shop, mine.resolve()
            )
            self.model.workspace = None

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
                        "Lab (source shop, editable)",
                        ["controllers (directory)", ["LinuxCNC (file)"]],
                    ]
                ],
            )
            shown: object = exposed.call(
                "select", {"path": str(directory / "shop.toml")}
            )
            assert isinstance(shown, dict)
            self.assertEqual(shown["label"], "Lab (source shop, editable)")
            fields: object = shown["fields"]
            assert isinstance(fields, dict)
            self.assertEqual(fields["name"], "Lab")
            with self.assertRaises(ExposedError):
                exposed.call("select", {"path": "/nowhere"})


class RunTest(unittest.TestCase):
    """`easycadcam.program.run --headless --mcp PORT`, through the client."""

    def test_start_call_stop(self) -> None:
        """The client starts the GUI, calls `status`, and stops it."""
        port: int = free_port()
        # A scratch directory lasting as long as the test, since
        # stopping the GUI at its cleanup reads the `.pid` there.
        # pylint: disable-next=consider-using-with
        temporary: str = self.enterContext(tempfile.TemporaryDirectory())

        # The client's process files in the scratch directory, not
        # the real `~/.easycadcam/drive/` (#b49).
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
            "easycadcam",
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
                "easycadcam",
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
