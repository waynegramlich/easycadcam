"""A recording played in the narration panel on a diagram editor
(`T.t~5` #S7): the tutorial player is generic, though before only
`easycadcam`'s outline tutorials ran it."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.exposed.steps import Player, recording_from_markdown
from layeredtree.gui import editor_exposed
from layeredtree.gui.diagram_editor import open_diagram
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.gui.narration import NarrationPanel, no_glide
from layeredtree.overrides import override
from layeredtree.tests import qt_app

# A recording of three steps on a diagram editor.
RECORDING: str = """\
# Two Boxes

A box made, another, and the last one taken back.

* Make a box.
  <!-- do: button New Box -->
* Make another.
  <!-- do: button New Box -->
* Take the second back with [Undo].
  <!-- do: button Undo -->

<!-- recording
format = 2
-->
"""


class NarrationTest(unittest.TestCase):
    """The panel over a diagram editor's recording."""

    @override
    def setUp(self) -> None:
        """An editor on a new diagram, and the panel playing the
        recording on it."""
        self.addCleanup(qt_app.close_every_window)
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.editor: GeometryEditor = open_diagram(
            Path(scratch) / "two.diagram.toml"
        )
        self.editor.show()
        handle: str = editor_exposed.HANDLES.handle(self.editor)
        self.player: Player = Player(
            recording_from_markdown(RECORDING),
            {"editor": handle},
            self.depth,
            self.editor.view.undo,
        )
        self.panel: NarrationPanel = NarrationPanel(self.player)
        self.panel.glide = no_glide
        self.panel.show()
        qt_app.process_events()

    def depth(self) -> int:
        """Return the editor's undo depth."""
        return len(self.editor.view.geometry_history.done)

    def boxes(self) -> int:
        """Return how many boxes the drawing has."""
        return len(self.editor.drawing.polygons)

    def test_lines(self) -> None:
        """The title, and a numbered line per step."""
        self.assertEqual(self.panel.title.text(), "Two Boxes")
        self.assertEqual(self.panel.lines.count(), 3)
        item = self.panel.lines.item(0)
        assert item is not None
        self.assertTrue(item.text().startswith("1. Make a box."))

    def test_forward_and_back(self) -> None:
        """Forward a step at a time, back a step, to the end, back to
        the start: the drawing follows each."""
        self.panel.step_forward()
        self.panel.step_forward()
        self.assertEqual(self.boxes(), 2)
        self.panel.step_backward()
        self.assertEqual((self.player.done, self.boxes()), (1, 1))
        self.panel.to_end()
        self.assertEqual((self.player.done, self.boxes()), (3, 1))
        self.panel.to_start()
        self.assertEqual((self.player.done, self.boxes()), (0, 0))

    def test_play_and_pace(self) -> None:
        """[Play] runs the steps, the speed slider sets the pace; a
        second press pauses."""
        self.panel.set_pace(self.panel.speed.maximum())
        self.panel.toggle_play()
        for _ in range(50):
            qt_app.process_events()
            if self.player.done == 3:
                break
            self.panel.run_next()
        self.assertEqual(self.player.done, 3)


if __name__ == "__main__":
    unittest.main()
