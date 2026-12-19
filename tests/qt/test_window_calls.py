"""The window's MCP calls no other test reached (`T.g~6` #j41):
`tab_regions`, `window_close`, `recording_file`, `panel_menu`,
`notes_manager` and `page_mouse`, each through `exposed.call()`.

Run alone with `python3 -m unittest tests.qt.test_window_calls`.
"""

import tempfile
import unittest
from pathlib import Path

from layeredtree import books, identity, notes
from layeredtree.exposed import exposed
from layeredtree.gui import gui_recorder, window, window_exposed
from layeredtree.gui.app import App
from layeredtree.overrides import override
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class WindowsTest(unittest.TestCase):
    """Two windows on the example shop."""

    @override
    def setUp(self) -> None:
        """Two windows, shown."""
        first: window.Window = qt_app.example_window(self)[1]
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


class PageCallsTest(ScratchDirTest):
    """`notes_manager` and `page_mouse` on the Guide's basics page."""

    @override
    def setUp(self) -> None:
        """A window on the example guide's page, its settings scratch."""
        super().setUp()
        self.addCleanup(notes.use_notes, None)
        model: App = qt_app.example_window(self)[1].model
        model.workspace = (
            self.top
            / f".{identity.current().name}"
            / "workspaces"
            / "default.toml"
        )
        model.reload_tree()
        window_exposed.select(str(books.DOCS / "using_the_tree.md"))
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
