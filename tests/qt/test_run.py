"""The program's own loop, `window.run()`, on the example (`T.t~5`
#S7): headless, a first window shown, until the last one closes."""

import shutil
import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from layeredtree.example import TREE
from layeredtree.gui import window
from layeredtree.gui.app import App
from layeredtree.overrides import override
from tests import qt_app


class FirstStop:
    """A first panel that checks itself and stops at once, as a
    tutorial checked headless does.

    Attributes:
    * `opened` (`list[window.Window]`): The windows it opened in.
    * `finished` (`int`): How many times it was finished.
    """

    def __init__(self) -> None:
        """Nothing opened yet."""
        self.opened: list[window.Window] = []
        self.finished: int = 0

    def open(self, top: window.Window) -> int | None:
        """Open in the first window, and stop.

        Arguments:
        * `top` (`window.Window`): The window.

        Returns:
        * (`int | None`): 3, the status it stops with.
        """
        self.opened.append(top)
        return 3

    def finish(self) -> None:
        """Note the finish."""
        self.finished += 1


class RunTest(unittest.TestCase):
    """`run()` on a scratch copy of the example tree."""

    @override
    def setUp(self) -> None:
        """The copy, its model, no windows yet."""
        qt_app.close_every_window()
        self.addCleanup(qt_app.close_every_window)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        place: Path = Path(scratch) / "tree"
        shutil.copytree(TREE, place)
        self.model: App = App(place / "tree.toml", None)

    def test_until_closed(self) -> None:
        """A first window shown, its root's page open; Qt runs until
        the last window closes, then 0."""
        seen: list[int] = []

        def close() -> None:
            """Note the windows, then close every one."""
            seen.append(len(window.WINDOWS))
            for top in list(window.WINDOWS):
                top.close()
            QApplication.closeAllWindows()

        QTimer.singleShot(100, close)
        status: int = window.run(self.model, headless=True, mcp_port=0)
        self.assertEqual(status, 0)
        self.assertEqual(seen, [1])

    def test_first_panel_stops(self) -> None:
        """A first panel that stops at once ends the run with its
        status, before Qt's loop."""
        first: FirstStop = FirstStop()
        # Should it not stop, the run still ends, and the test fails;
        # the timer is stopped after, never to close a later test's
        # windows (it did, `T.was~7`).
        guard: QTimer = QTimer()
        guard.setSingleShot(True)
        guard.timeout.connect(QApplication.closeAllWindows)
        guard.start(2000)
        self.addCleanup(guard.stop)
        status: int = window.run(
            self.model, headless=True, mcp_port=0, first_panel=first
        )
        self.assertEqual(status, 3)
        self.assertEqual(len(first.opened), 1)
        self.assertEqual(first.finished, 0)


if __name__ == "__main__":
    unittest.main()
