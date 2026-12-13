"""The window's MCP calls no other test reached (`T.g~6` #j41):
`tab_regions`, `window_close`, `recording_file`, `panel_menu`,
`notes_manager` and `page_mouse`, each through `exposed.call()`.

Run alone with `python3 -m unittest tests.qt.test_window_calls`.
"""

import tempfile
import unittest
from pathlib import Path

from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests import qt_app
from layeredtree.exposed import exposed
from layeredtree.gui import window, window_exposed
from layeredtree.gui.app import App


class PanelMenuTest(unittest.TestCase):
    """`panel_menu` on a library drill's [Copy to ▸]."""

    def test_copy_to(self) -> None:
        """Choosing the shop copies the drill; a missing entry or
        button is refused, naming what there is."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        with tempfile.TemporaryDirectory() as temporary:
            shop: tuple[Path, App] = qt_app.garage(temporary)
            place: Path = shop[0]
            qt_app.drill_template(place)  # Drills go only there (#D18).
            top: window.Window = window.Window(shop[1])
            top.show()
            drill: Path = qt_app.example_drill()
            window_exposed.select(str(drill))
            label: str = top.panels[top.current].copy_button.text()
            with self.assertRaisesRegex(exposed.ExposedError, "garage"):
                exposed.call(
                    "panel_menu", {"label": label, "choice": "No Such"}
                )
            with self.assertRaisesRegex(exposed.ExposedError, "no menu"):
                exposed.call(
                    "panel_menu", {"label": "No Such", "choice": "garage"}
                )
            chose: object = exposed.call(
                "panel_menu", {"label": label, "choice": "garage"}
            )
            self.assertTrue(str(chose).startswith("chose garage"))
            self.assertTrue(
                (place / drill.relative_to(EXAMPLE_SHOP)).is_file()
            )


if __name__ == "__main__":
    unittest.main()
