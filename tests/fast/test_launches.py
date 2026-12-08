"""Tests of `overlay_tree_gui.launches` (`T.g~6` #j92): no test puts
an outside program on the screen."""

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from overlay_tree_gui import doc_editor, emacs_link, launches
from overlay_tree_gui.overrides import override


class LaunchesTest(unittest.TestCase):
    """Starts are blocked in tests, recorded with the test's name."""

    @override
    def setUp(self) -> None:
        """Forget the starts recorded so far, and give them back after."""
        kept: list[launches.Launch] = list(launches.LAUNCHES)
        launches.LAUNCHES.clear()
        self.addCleanup(launches.LAUNCHES.extend, kept)

    def test_blocked_in_tests(self) -> None:
        """`tests/__init__.py` blocks starts; each names its test."""
        self.assertTrue(launches.BLOCKED[0])
        self.assertTrue(launches.blocked(["konsole", "-e", "vim", "x.md"]))
        test: str = "tests.fast.test_launches.LaunchesTest"
        self.assertEqual(
            launches.report(),
            [f"{test}.test_blocked_in_tests: konsole -e vim x.md"],
        )

    def test_editor_not_started(self) -> None:
        """The page editor runs a stand-in that ends at once.  `Popen`
        is a mock: nothing starts even if the guard were broken."""
        with mock.patch.object(subprocess, "Popen") as popen:
            doc_editor.launch("konsole -e vim {file}", Path("page.md"))
        started: object = popen.call_args.args[0]
        assert isinstance(started, list)
        self.assertEqual(started, [sys.executable, "-c", "pass"])
        self.assertEqual(
            launches.LAUNCHES[0].what, ("konsole", "-e", "vim", "page.md")
        )

    def test_emacs_not_reached(self) -> None:
        """`emacsclient` is not run, nor Emacs started."""
        with mock.patch.object(subprocess, "run") as run:
            self.assertEqual(
                emacs_link.run(["emacsclient", "-e", "t"]), (-1, "")
            )
        run.assert_not_called()
        with mock.patch.object(subprocess, "Popen") as popen:
            emacs_link.detached(["emacs", "page.md"])
        popen.assert_not_called()
        self.assertEqual(len(launches.LAUNCHES), 2)


if __name__ == "__main__":
    unittest.main()
