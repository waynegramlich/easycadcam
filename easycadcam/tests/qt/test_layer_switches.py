"""The layers' switches' controls each have an MCP call (`T.d~8`
#S4, #i58); the rest of the switches' tests are `layeredtree`'s
(`T.t~5` #S7).

Run alone with `python3 -m unittest tests.qt.test_layer_switches`.
"""

import unittest
from pathlib import Path

from easycadcam.tests import qt_app
from easycadcam.tests.qt.test_mcp_audit import missing
from layeredtree.gui import window
from layeredtree.gui.app import App


class RoutedTest(unittest.TestCase):
    """Garage following Pat's notes: every control has its MCP call."""

    def test_every_control_routed(self) -> None:
        """[Add Source] on the top line has its MCP call."""
        top: window.Window
        pat_notes: Path
        _, top, _, pat_notes = qt_app.pat_garage(self)
        model: App = top.model
        model.add_source(None, "", str(pat_notes), "directory")
        top.redraw()
        self.assertEqual(missing(top), [])


if __name__ == "__main__":
    unittest.main()
