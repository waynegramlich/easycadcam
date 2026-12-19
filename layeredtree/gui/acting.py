"""Act on the GUI as MCP does, and check what it then shows, in a
test (`R.ltr`, `T.mi~2` #S8).

```
class TabsTest(acting.ActingTest):
    def test_choose(self) -> None:
        did = self.act("tab_select", node="a.md", on=True)
        self.assertEqual(
            did.lines("window 0"), ["chosen: [] -> ['a.md']"]
        )
        self.assert_shown("window 0", chosen=["a.md"])
        self.assert_refused("no tab", "tab_name", node="none.md")
```

An action is an MCP call by its name, so a test does what a recording
replays; what it did is read from `gui_state`, never from widgets.  It
ships with `layeredtree`, for the tests of every application built on
it.
"""

import unittest
from dataclasses import dataclass, field

from ..exposed import exposed
from ..exposed.exposed import ExposedError
from ..gui_states import (
    GUI,
    Area,
    Change,
    State,
    StateError,
    changes,
    pick,
    window_area,
)
from ..packages import require
from ..replays import SIZED

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtWidgets import QApplication  # noqa: E402

from . import state, window_exposed  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


# Class `Acted`:
@dataclass(frozen=True, slots=True)
class Acted:
    """What one MCP call gave and changed.

    Attributes:
    * `result` (`object`): What the call returned.
    * `changes` (`list[Change]`): Every field that changed.

    Constructor:
    * `Acted(result, changes)`
    """

    # Constructor arguments:
    result: object = field(init=True)
    changes: list[Change] = field(init=True)

    # Method `Acted.lines()`:
    def lines(self, area: str = "", *, sized: bool = False) -> list[str]:
        """Return what changed, a line each.

        Arguments:
        * `area` (`str`): The one area wanted, its lines without its
          name; "" for every area, each line with its area's.
        * `sized` (`bool`): Whether widths and scrolling count too.

        Returns:
        * (`list[str]`): `FIELD: BEFORE -> AFTER`, in the state's
          order; empty when nothing changed.
        """
        found: list[str] = [
            each.text()
            for each in self.changes
            if (sized or each.name not in SIZED) and area in ("", each.area)
        ]
        if not area:
            return found
        return [line.removeprefix(f"{area}: ") for line in found]


# Class `ActingTest`:
class ActingTest(unittest.TestCase):
    """A test that acts through MCP's calls and checks `gui_state`."""

    # Method `ActingTest.look()`:
    def look(self) -> State:
        """Return all the GUI shows, once Qt has settled.

        Returns:
        * (`State`): The state.
        """
        QApplication.processEvents()
        return state.gather()

    # Method `ActingTest.act()`:
    def act(self, call: str, /, **arguments: object) -> Acted:
        """Make an MCP call.

        Arguments:
        * `call` (`str`): Its name.
        * `arguments` (`object`): Its arguments by name.

        Returns:
        * (`Acted`): What it gave and changed.
        """
        before: State = self.look()
        result: object = exposed.call(call, arguments)
        return Acted(result, changes(before, self.look()))

    # Method `ActingTest.shown()`:
    def shown(self, area: str) -> Area:
        """Return what an area shows.

        Arguments:
        * `area` (`str`): The area's name, as `gui_states.py` lists
          them.

        Returns:
        * (`Area`): Its fields; the test fails when it is not there.
        """
        try:
            return pick(self.look(), area)[area]
        except (KeyError, StateError) as error:
            self.fail(str(error))

    # Method `ActingTest.tabs_shown()`:
    def tabs_shown(self, window_number: int = 0) -> list[str]:
        """Return a window's tabs, each a node, left to right.

        Arguments:
        * `window_number` (`int`): The window, from 0.

        Returns:
        * (`list[str]`): The nodes.
        """
        tabs: object = self.shown(window_area(window_number))["tabs"]
        assert isinstance(tabs, list)
        return tabs

    # Method `ActingTest.message_shown()`:
    def message_shown(self) -> str:
        """Return the latest message.

        Returns:
        * (`str`): Its whole text.
        """
        return str(self.shown(GUI)["message"])

    # Method `ActingTest.assert_shown()`:
    def assert_shown(self, area: str, /, **fields: object) -> None:
        """Check some of an area's fields, all at once: a failure
        shows each that differs.

        Arguments:
        * `area` (`str`): The area's name.
        * `fields` (`object`): What each field should hold.
        """
        shown: Area = self.shown(area)
        self.assertEqual({name: shown.get(name) for name in fields}, fields)

    # Method `ActingTest.assert_refused()`:
    def assert_refused(
        self, pattern: str, call: str, /, **arguments: object
    ) -> None:
        """Check that a call is refused, saying why, and changes
        nothing.

        Arguments:
        * `pattern` (`str`): What its message holds (a regular
          expression).
        * `call` (`str`): Its name.
        * `arguments` (`object`): Its arguments by name.
        """
        before: State = self.look()
        with self.assertRaisesRegex(ExposedError, pattern):
            exposed.call(call, arguments)
        self.assertEqual(
            [each.text() for each in changes(before, self.look())], []
        )


# The GUI's calls are known once their module is imported.
CALLS: str = window_exposed.__name__
