"""The GUI's recording of tab, handle and window actions as MCP calls,
and their replay (`T.g~6` #b94)."""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui.exposed import exposed
from overlay_tree_gui.gui import gui_recorder, window, window_exposed
from overlay_tree_gui.overrides import override
from scraftcam.program.gui.shop_app import ShopApp
from tests import qt_app

# The module's functions are registered when it is imported.
EXPOSED: object = window_exposed


class RecorderTest(unittest.TestCase):
    """Actions recorded once each, then replayed to the same tabs."""

    @override
    def setUp(self) -> None:
        """A scratch directory for the recording; no shop."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(gui_recorder.end)
        # Left by `enterContext()`, which cleans it up after the test.
        scratch: tempfile.TemporaryDirectory[str] = (
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.directory: Path = Path(self.enterContext(scratch))

    def fresh(self) -> window.Window:
        """Return a new window with a tab beside the tree, as both the
        recording and its replay start.

        Returns:
        * (`window.Window`): The window.
        """
        qt_app.close_every_window()
        window.WINDOWS.clear()
        top: window.Window = window.Window(ShopApp(None, None), {"shop mill"})
        top.show()
        top.resize(900, 400)
        top.click_node("tools/a.toml")
        qt_app.process_events()
        return top

    def test_record_and_replay(self) -> None:
        """Each action is one step (none inside another recorded);
        replayed in a fresh window, the tabs end the same."""
        self.fresh()
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.directory
        )

        # A handle dragged, the tree's tab clicked, a tab moved (not the
        # tree's, glued far left, `T.g~6` #g88n), [Undo].
        exposed.call("handle_drag", {"handle": 1, "by": 30})
        exposed.call("tab_name", {"node": "(tree)"})
        exposed.call(
            "tab_drag", {"node": "tools/a.toml", "to_window": 0, "at": 3}
        )
        exposed.call("history_button", {"label": "Undo"})
        qt_app.process_events()
        ended: object = exposed.call("tabs", {})
        gui_recorder.end()

        # Recorded once each, as made.
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [step["call"] for step in recorded],
            ["handle_drag", "tab_name", "tab_drag", "history_button"],
        )
        self.assertEqual(
            recorded[0]["arguments"],
            {
                "handle": 1,
                "by": 30,
                "window_number": 0,
            },
        )
        self.assertEqual(
            recorded[1]["arguments"],
            {
                "node": "(tree)",
                "window_number": 0,
            },
        )

        # Replayed from the same start: the same tabs, nothing refused.
        self.fresh()
        told: object = exposed.call("replay", {"file": str(path)})
        assert isinstance(told, list)
        self.assertEqual(len(told), 4)
        self.assertFalse([line for line in told if "refused" in line])
        self.assertEqual(exposed.call("tabs", {}), ended)

    def test_quiet_inside(self) -> None:
        """Nothing is recorded inside `quiet()`, nor without a
        recording."""
        self.fresh()
        exposed.call("tab_name", {"node": "(tree)"})
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.directory
        )
        with gui_recorder.quiet():
            exposed.call("tab_name", {"node": "(tree)"})
        gui_recorder.end()
        self.assertEqual(gui_recorder.steps(path), [])


if __name__ == "__main__":
    unittest.main()
