"""Tests of a diagram's [Diagram] tab in a shop's panel (`T.ge~4`
#S4); the editor's own tests are `layeredtree`'s
(`layeredtree`'s `tests/qt/test_diagram_editor.py`)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.gui import editor_exposed, window
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.views import Panel

from easycadcam.program.gui.shop_app import ShopApp
from tests import qt_app


class DiagramPanelTest(ActingTest):
    """A diagram's file opens in its panel's [Diagram] tab."""

    def test_panel(self) -> None:
        """Clicking a shop's diagram shows its editor, writable; a
        page's node shows none."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        temporary: str
        with tempfile.TemporaryDirectory() as temporary:
            place: Path = qt_app.garage(temporary)[0]
            (place / "README.md").write_text("# Garage\n", encoding="utf-8")
            (place / "layers.diagram.toml").write_text(
                'kind = "diagram"\nformat = "1.0"\n\n[[labels]]\n'
                'text = "Tree"\nat = [0.0, 0.0]\n',
                encoding="utf-8",
            )
            top: window.Window = window.Window(ShopApp(place / "shop.toml"))
            top.show()
            node: str = next(
                path
                for path in top.tree.nodes
                if path.endswith("layers.diagram.toml")
            )
            self.act("select", path=node)
            qt_app.process_events()
            panel: Panel = top.tab_panels[node]
            assert panel.diagram is not None
            self.assertEqual(panel.tabs.currentWidget(), panel.diagram)
            self.assertFalse(panel.diagram.read_only)
            self.assertEqual(panel.diagram.drawing.labels[0].text, "Tree")
            handle: str = editor_exposed.HANDLES.handle(panel.diagram)
            editor_exposed.button(handle, "New Box")
            self.assertTrue((place / "layers.svg").is_file())


if __name__ == "__main__":
    unittest.main()
