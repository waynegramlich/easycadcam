"""Recordings of tab actions: written as Markdown, replayed over MCP
as a test, their states compared (`T.g~6` #b36, `T.mi~7`)."""

import dataclasses
import functools
import unittest

from overlay_tree_gui.exposed import steps
from overlay_tree_gui.exposed.steps import Player, Recording, Step
from overlay_tree_gui.gui import window, window_exposed
from overlay_tree_gui.overrides import override
from scraftcam.program.gui.shop_app import ShopApp
from tests import qt_app

# A recording made of tab steps alone.
TAB_STEPS: str = """\
# Tabs

Opening, hiding, moving and closing a tab.

* Drop an item on the tab bar, first.
  <!-- do: node_to_tabs tools/a.toml, 0 -->
* Click it: focused, it closes.
  <!-- do: tab_name tools/a.toml -->
* Click it again: it opens.
  <!-- do: tab_name tools/a.toml -->
* Drag it to the end of the bar.
  <!-- do: tab_drag tools/a.toml, 0, 9 -->
* Close it with its X.
  <!-- do: tab_close tools/a.toml -->

<!-- recording
format = 2
scraftcam = "0.1.0"
outline = ""
-->
"""


# Function `nothing()`:
def nothing() -> None:
    """Undo nothing: these steps change no file."""


class TabRecordingTest(unittest.TestCase):
    """A recording of tab steps replays as a test."""

    @override
    def setUp(self) -> None:
        """A window with no shop, its root tab open."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.assertTrue(window_exposed.__name__)

    def player(self, recording: Recording) -> Player:
        """Return a player for a fresh window.

        Arguments:
        * `recording` (`Recording`): The steps.

        Returns:
        * (`Player`): Its player.
        """
        qt_app.close_every_window()
        window.WINDOWS.clear()
        window.Window(ShopApp(None, None)).show()
        return Player(recording, {}, functools.partial(int, 0), nothing)

    def test_replays(self) -> None:
        """Read from Markdown, run once to record each step's state,
        written back and read again, replayed on a fresh window with
        no mismatch; a changed state is named."""
        read: Recording = steps.recording_from_markdown(TAB_STEPS)
        self.assertEqual(
            [step.call for step in read.steps],
            ["node_to_tabs", "tab_name", "tab_name", "tab_drag", "tab_close"],
        )

        # Recorded: each step's state is what it gave.
        first: Player = self.player(read)
        states: list[str] = [first.forward() for _ in read.steps]
        recorded: Recording = dataclasses.replace(
            read,
            steps=tuple(
                dataclasses.replace(step, state=state)
                for step, state in zip(read.steps, states, strict=True)
            ),
        )
        again: Recording = steps.recording_from_markdown(
            steps.recording_markdown(recorded)
        )
        self.assertEqual(
            [step.state for step in again.steps],
            [step.state for step in recorded.steps],
        )
        self.assertEqual(self.player(again).mismatches(), [])

        # A step whose state differs is named.
        changed: Step = dataclasses.replace(
            again.steps[1], state=again.steps[0].state
        )
        wrong: Recording = dataclasses.replace(
            again, steps=(again.steps[0], changed, *again.steps[2:])
        )
        found: list[str] = self.player(wrong).mismatches()
        self.assertEqual(len(found), 1)
        self.assertIn("step 2: tab_name", found[0])


if __name__ == "__main__":
    unittest.main()
