"""Tests of `layeredtree.gui.window` (offscreen) and `run`."""

import time
import unittest

from layeredtree.gui import window
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.gui.window import (
    EXIT,
    Window,
    redraw_windows,
)
from layeredtree.gui_states import Area
from layeredtree.overrides import override
from tests import qt_app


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


class WindowTest(ActingTest):
    """Tests of `Window`."""

    @override
    def setUp(self) -> None:
        """No window left from another test."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)

    def test_redraw_skips_closed_windows(self) -> None:
        """A light/dark switch redraws only open windows (#b59)."""
        model: App = App(None)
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
        top: Window = Window(App(None))
        for gone in ("Tree", "+ Panel", "New Window"):
            self.assertNotIn(gone, top.buttons)
        self.assertFalse(top.tree_pane.isHidden())
        top.show()
        top.click_node("tools/a.toml")
        self.act("tab_name", node="(workspace)")
        self.act("tab_name", node="(workspace)")
        self.assertTrue(top.tree_pane.isHidden())
        self.act("tab_name", node="(workspace)")
        self.assertFalse(top.tree_pane.isHidden())
        top.click_node("tools/b.toml")
        self.assertEqual(len(top.panels), 3)
        self.assertEqual(
            top.splitter.indexOf(top.tab_panels["tools/b.toml"]), 1
        )
        self.act("tab_close", node="tools/a.toml")
        self.assertEqual(len(top.panels), 2)
        self.assertNotIn("tools/a.toml", top.tab_panels)

    def test_close_refused(self) -> None:
        """A window controlling a running machine refuses to close."""
        model: App = App(None)
        top: Window = Window(model, {"shop mill"})
        top.show()
        model.start_machine("shop mill")

        # [Exit] is refused, naming the machine; no question (#611).
        self.act("top_button", label=EXIT)
        self.assertTrue(top.isVisible())
        shown: Area = self.shown("gui")
        self.assertIn(
            "Stop first: shop mill is running", str(shown["message"])
        )
        self.assertTrue(shown["problem"])
        model.stop_machine("shop mill")
        self.act("top_button", label=EXIT)
        self.assertFalse(top.isVisible())
        self.assertNotIn(top.redraw, model.listeners)


class RunTest(unittest.TestCase):
    """Tests of `run.start_file()`."""


class CopyToTest(unittest.TestCase):
    """[Copy to ▸] in a library item's panel (#G3)."""


class NextNewTest(unittest.TestCase):
    """New items in the library: [Next New], [Clear New] (#G6)."""


class HideTest(unittest.TestCase):
    """[Hide] and [Unhide] on a library item (#G7)."""


class SourceButtonTest(unittest.TestCase):
    """[Add Source] and [Update Source] on shop roots (#G8)."""


class NewToolTest(unittest.TestCase):
    """[New KIND] on a kind's outline (#G9)."""


class UndoShowsTest(unittest.TestCase):
    """[Undo] and [Redo] show what they changed (#a16, #G10)."""


class CompareTest(unittest.TestCase):
    """A copy changed here and there, side by side (#a33)."""


class NewShopTest(unittest.TestCase):
    """[Add Shop] (#G2; was [New Shop], `T.d~8` #S11c)."""


if __name__ == "__main__":
    unittest.main()
