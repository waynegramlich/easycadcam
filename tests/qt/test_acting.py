"""Tests of the tests' own helper, `gui/acting.py`: each of its checks
fails when it should (`T.mi~2` #S16)."""

import unittest
from unittest import mock

from layeredtree.exposed import exposed
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui.acting import ActingTest
from layeredtree.overrides import override
from tests import qt_app


class ActingHelperTest(ActingTest):
    """The example tree's window, acted on."""

    @override
    def setUp(self) -> None:
        """The example tree in a window."""
        qt_app.example_window(self)

    def test_lines(self) -> None:
        """What changed: with each area's name, or one area's without
        it; a width only when asked for."""
        area: str = "window 0 > workspace"
        acted = self.act("workspace_tab_choose", name="Views", on=True)
        self.assertEqual(acted.lines(area), ["chosen: [] -> ['Views']"])
        self.assertIn(f"{area}: chosen: [] -> ['Views']", acted.lines())
        self.assertEqual(acted.lines("gui"), [])
        resized = self.act("window_resize", width=1100, height=700)
        self.assertEqual(
            [each for each in resized.lines() if "width:" in each], []
        )
        self.assertTrue(
            [each for each in resized.lines(sized=True) if "width:" in each]
        )

    def test_shown_fails(self) -> None:
        """A field that is not as wanted fails, showing it; so does an
        area that is not there."""
        area: str = "window 0 > workspace"
        self.assert_shown(area, open="Tree", chosen=[])
        with self.assertRaisesRegex(self.failureException, "Views"):
            self.assert_shown(area, open="Views")
        with self.assertRaisesRegex(self.failureException, "None"):
            self.assert_shown(area, no_such_field="x")
        with self.assertRaisesRegex(self.failureException, "no area `x`"):
            self.shown("x")

    def test_refused_fails(self) -> None:
        """A call that is made, that is refused for another reason, or
        that changes something before it is refused, fails."""
        self.assert_refused("no item for", "select", path="/none")
        with self.assertRaises(self.failureException):
            self.assert_refused("", "workspace_tab", name="Views")
        with self.assertRaises(self.failureException):
            self.assert_refused("another reason", "select", path="/none")

        def half(call: str, _arguments: dict[str, object]) -> object:
            """Change something, then refuse."""
            real("workspace_tab", {"name": "Sources"})
            raise ExposedError(f"{call} refused")

        real = exposed.call
        with (
            mock.patch.object(exposed, "call", half),
            self.assertRaisesRegex(self.failureException, "Sources"),
        ):
            self.assert_refused("refused", "select", path="/none")


if __name__ == "__main__":
    unittest.main()
