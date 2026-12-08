"""The window's MCP calls no other test reached (`T.g~6` #j41):
`tab_regions`, `window_close`, `recording_file`, `panel_menu`,
`notes_manager` and `page_mouse`, each through `exposed.call()`.

Run alone with `python3 -m unittest tests.qt.test_window_calls`.
"""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui import books, notes
from overlay_tree_gui.exposed import exposed
from overlay_tree_gui.gui import gui_recorder, window, window_exposed
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.overrides import override
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class WindowsTest(unittest.TestCase):
    """Two windows on the example shop."""

    @override
    def setUp(self) -> None:
        """Two windows, shown."""
        first: window.Window = qt_app.example_window(self)
        window.Window(first.model).show()
        qt_app.process_events()

    def test_tab_regions(self) -> None:
        """Each window's width, splitter sizes, tabs and no problems."""
        regions: object = exposed.call("tab_regions", {})
        assert isinstance(regions, list)
        self.assertEqual(len(regions), 2)
        for each in regions:
            self.assertGreater(each["width"], 0)
            self.assertTrue(each["sizes"])
            self.assertTrue(each["tabs"])
            self.assertEqual(each["problems"], [])

    def test_window_close(self) -> None:
        """Closing the second window leaves the first."""
        self.assertEqual(len(exposed.call("tabs", {})), 2)  # type: ignore[arg-type]
        left: object = exposed.call("window_close", {"window_number": 1})
        assert isinstance(left, list)
        self.assertEqual(len(left), 1)
        self.assertEqual(len(window.WINDOWS), 1)

    def test_recording_file(self) -> None:
        """ "" with no recording; the file while one is made."""
        self.addCleanup(gui_recorder.end)
        gui_recorder.end()
        self.assertEqual(exposed.call("recording_file", {}), "")
        with tempfile.TemporaryDirectory() as temporary:
            path: Path = gui_recorder.begin(
                "", list, shop=None, directory=Path(temporary)
            )
            self.assertEqual(exposed.call("recording_file", {}), str(path))
            gui_recorder.end()
        self.assertEqual(exposed.call("recording_file", {}), "")


class PanelMenuTest(unittest.TestCase):
    """`panel_menu` on a library drill's [Copy to ▸]."""

    def test_copy_to(self) -> None:
        """Choosing the shop copies the drill; a missing entry or
        button is refused, naming what there is."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        with tempfile.TemporaryDirectory() as temporary:
            shop: tuple[Path, App] = qt_app.garage(temporary)
            place: Path = shop[0]
            qt_app.drill_template(place)  # Drills go only there (#D18).
            top: window.Window = window.Window(shop[1])
            top.show()
            drill: Path = qt_app.example_drill()
            window_exposed.select(str(drill))
            label: str = top.panels[top.current].copy_button.text()
            with self.assertRaisesRegex(exposed.ExposedError, "garage"):
                exposed.call(
                    "panel_menu", {"label": label, "choice": "No Such"}
                )
            with self.assertRaisesRegex(exposed.ExposedError, "no menu"):
                exposed.call(
                    "panel_menu", {"label": "No Such", "choice": "garage"}
                )
            chose: object = exposed.call(
                "panel_menu", {"label": label, "choice": "garage"}
            )
            self.assertTrue(str(chose).startswith("chose garage"))
            self.assertTrue(
                (place / drill.relative_to(EXAMPLE_SHOP)).is_file()
            )


class PageCallsTest(ScratchDirTest):
    """`notes_manager` and `page_mouse` on the Guide's basics page."""

    @override
    def setUp(self) -> None:
        """A window on the basics page, its settings scratch."""
        super().setUp()
        self.addCleanup(notes.use_notes, None)
        model: App = qt_app.example_window(self).model
        model.settings = self.top / ".scraftcam" / "settings.toml"
        model.reload_tree()
        window_exposed.select(str(books.DOCS / "basics.md"))
        qt_app.process_events()

    def test_notes_manager(self) -> None:
        """Its keys, with no notes yet."""
        described: object = exposed.call("notes_manager", {})
        assert isinstance(described, dict)
        self.assertEqual(set(described), {"shown", "said", "filter", "rows"})
        self.assertEqual(described["rows"], [])

    def test_page_mouse(self) -> None:
        """A press, drag and let go selects text; another kind is
        refused."""
        exposed.call("page_mouse", {"kind": "press", "x": 4, "y": 12})
        exposed.call("page_mouse", {"kind": "move", "x": 300, "y": 12})
        let_go: object = exposed.call(
            "page_mouse", {"kind": "release", "x": 300, "y": 12}
        )
        assert isinstance(let_go, dict)
        self.assertTrue(let_go["selected"])
        with self.assertRaisesRegex(exposed.ExposedError, "not press"):
            exposed.call("page_mouse", {"kind": "wiggle", "x": 0, "y": 0})


if __name__ == "__main__":
    unittest.main()
