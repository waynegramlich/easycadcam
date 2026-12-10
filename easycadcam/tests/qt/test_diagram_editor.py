"""Tests of `layeredtree.gui.diagram_editor`, driven through its MCP
calls (`layeredtree.gui.diagram_exposed`, `T.ge~4` #S4)."""

import tempfile
import unittest
from pathlib import Path

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.tests import qt_app
from layeredtree.drawing.diagram_file import (
    Heads,
    LineStyle,
    diagram_from_text,
)
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import diagram_exposed, window
from layeredtree.gui.diagram_editor import (
    DiagramEditor,
    open_diagram,
)
from layeredtree.gui.views import Panel
from layeredtree.overrides import override


class DiagramEditorTest(unittest.TestCase):
    """Drawing a diagram: every change saved with its `.svg`."""

    @override
    def setUp(self) -> None:
        """An editor on a new file in a scratch directory."""
        self.addCleanup(qt_app.close_every_window)
        scratch: tempfile.TemporaryDirectory[str] = (
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.path: Path = Path(scratch.name) / "layers.diagram.toml"
        self.editor: DiagramEditor = open_diagram(self.path)
        self.editor.show()
        qt_app.process_events()
        self.handle: str = diagram_exposed.HANDLES.handle(self.editor)
        self.assertIn(self.handle, diagram_exposed.diagram_editors())

    def press(self, word: str) -> str:
        """Press a button.

        Arguments:
        * `word` (`str`): Its word.

        Returns:
        * (`str`): The editor's state after.
        """
        return diagram_exposed.diagram_button(self.handle, word)

    def test_box_saved(self) -> None:
        """[New Box] adds a chosen box, saved with its `.svg`; its ink,
        fill and line follow the buttons; [Undo] takes it back."""
        state: str = self.press("New Box")
        self.assertIn("chosen: polygon 1", state)
        self.assertTrue(self.path.with_name("layers.svg").is_file())
        self.press("Ink Blue")
        self.press("Fill Blue")
        self.press("Line")
        self.press("Width +")
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.styles[0].stroke, "#1f5fbf")
        self.assertEqual(saved.styles[0].fill, "#dce8ff")
        self.assertEqual(saved.styles[0].line, LineStyle.DASHED)
        self.assertAlmostEqual(saved.styles[0].width, 1.25)
        self.assertIn("#dce8ff", self.path.with_name("layers.svg").read_text())
        for _ in range(5):
            self.press("Undo")
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.polygons, [])
        self.press("Redo")
        self.assertEqual(len(self.editor.diagram.polygons), 1)

    def test_label_and_arrow(self) -> None:
        """A label takes the field's text, grows and leans; an arrow's
        heads cycle; [Fill] is refused for a label, saying why."""
        diagram_exposed.diagram_type(self.handle, "Ignored")
        self.assertIn("Choose a label first.", self.press("Fit"))
        self.editor.text.setText("Tree")
        self.press("New Label")
        self.press("Font +")
        self.press("Italic")
        state: str = diagram_exposed.diagram_type(self.handle, "Layers")
        self.assertIn('text = "Layers"', state)
        self.assertIn("slant = 0.2", state)
        self.assertIn("height = 1.25", state)
        self.assertIn("Only a box or circle", self.press("Fill Red"))
        self.press("New Arrow")
        self.press("Heads")
        self.assertEqual(self.editor.diagram.arrows[0].heads, Heads.BOTH)

    def test_choose_and_drag(self) -> None:
        """A click chooses what is there; a drag of a box moves its
        corners, snapped; a drag of empty space chooses nothing."""
        self.press("New Box")
        x: float
        y: float
        x, y = self.editor.view.middle()
        diagram_exposed.diagram_click(self.handle, x + 50.0, y + 50.0)
        self.assertIsNone(self.editor.view.chosen)
        diagram_exposed.diagram_click(self.handle, x + 0.3, y + 0.2)
        self.assertEqual(self.editor.view.chosen, ("polygon", 0))
        before: list[tuple[float, float]] = list(self.editor.diagram.points)
        diagram_exposed.diagram_drag(
            self.handle, x + 0.3, y + 0.2, to_x=x + 3.3, to_y=y + 1.2
        )
        after: list[tuple[float, float]] = self.editor.diagram.points
        self.assertAlmostEqual(after[0][0] - before[0][0], 3.0)
        self.assertAlmostEqual(after[0][1] - before[0][1], 1.0)
        self.press("Delete")
        self.assertEqual(self.editor.diagram.points, [])

    def test_corner_handle(self) -> None:
        """A drag of a corner's circle moves that corner alone."""
        self.press("New Box")
        corner: tuple[float, float] = self.editor.diagram.points[0]
        others: list[tuple[float, float]] = self.editor.diagram.points[1:]
        diagram_exposed.diagram_drag(
            self.handle,
            corner[0],
            corner[1],
            to_x=corner[0] - 1.0,
            to_y=corner[1] - 1.0,
        )
        self.assertEqual(
            self.editor.diagram.points[0], (corner[0] - 1.0, corner[1] - 1.0)
        )
        self.assertEqual(self.editor.diagram.points[1:], others)
        self.press("Undo")
        self.assertEqual(self.editor.diagram.points[0], corner)

    def test_read_only(self) -> None:
        """Read only, the changing buttons are greyed and a drag goes
        nowhere."""
        self.press("New Box")
        self.editor.set_read_only(True)
        self.assertFalse(self.editor.buttons["New Box"].isEnabled())
        self.assertTrue(self.editor.buttons["Fit"].isEnabled())
        x: float
        y: float
        x, y = self.editor.view.middle()
        before: list[tuple[float, float]] = list(self.editor.diagram.points)
        diagram_exposed.diagram_drag(self.handle, x, y, to_x=x + 2.0, to_y=y)
        self.assertEqual(self.editor.diagram.points, before)
        self.assertIn("read only", self.editor.status.text())
        self.assertIn(
            "read only: yes", diagram_exposed.diagram_state(self.handle)
        )
        with self.assertRaises(ExposedError):
            self.press("New Box")


class DiagramPanelTest(unittest.TestCase):
    """A diagram's file opens in its panel's [Diagram] tab."""

    def test_panel(self) -> None:
        """Clicking a shop's diagram shows its editor, writable; a
        page's node shows none."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        temporary: str = self.enterContext(tempfile.TemporaryDirectory())
        place: Path = qt_app.garage(temporary)[0]
        (place / "README.md").write_text("# Garage\n", encoding="utf-8")
        (place / "layers.diagram.toml").write_text(
            'kind = "diagram"\nformat = "1.0"\n\n[[labels]]\n'
            'text = "Tree"\nat = [0.0, 0.0]\n',
            encoding="utf-8",
        )
        top: window.Window = window.Window(ShopApp(place / "shop.toml", None))
        top.show()
        node: str = next(
            path
            for path in top.tree.nodes
            if path.endswith("layers.diagram.toml")
        )
        top.click_node(node)
        qt_app.process_events()
        panel: Panel = top.tab_panels[node]
        assert panel.diagram is not None
        self.assertEqual(panel.tabs.currentWidget(), panel.diagram)
        self.assertFalse(panel.diagram.read_only)
        self.assertEqual(panel.diagram.diagram.labels[0].text, "Tree")
        handle: str = diagram_exposed.HANDLES.handle(panel.diagram)
        diagram_exposed.diagram_button(handle, "New Box")
        self.assertTrue((place / "layers.svg").is_file())


if __name__ == "__main__":
    unittest.main()
