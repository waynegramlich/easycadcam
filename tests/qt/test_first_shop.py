"""The empty first shop, made at the first drop (`T.d~8` #S7).

Run alone with `python3 -m unittest tests.qt.test_first_shop`.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

from scraftcam.program.gui import window
from scraftcam.program.gui.app import FIRST_SHOP, LIBRARY, App
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app


class FirstShopTest(unittest.TestCase):
    """With only the library, `Your_Shop_Please_Rename` takes a drop."""

    def test_first_drop(self) -> None:
        """The empty shop shows; any drop on it is allowed; the first
        makes it, under `git`, and copies; then it is gone."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            model: App = App(LIBRARY, None)
            model.settings = top / ".scraftcam" / "settings.toml"
            model.reload_tree()
            shown: window.Window = window.Window(model)
            place: Path = top / "scraftcam" / "shops" / FIRST_SHOP
            assert model.root is not None
            labels: list[str] = [
                child.label() for child in model.root.children
            ]
            self.assertIn(f"{FIRST_SHOP} (drag things here)", labels)
            hss: Path = (
                EXAMPLE_SHOP / "tools" / "materials" / "hss" / "hss.toml"
            )
            # Even a drill, whose template a made shop would need first.
            drill: Path = qt_app.example_drill()
            self.assertEqual(model.drops_problem([hss, drill], place), "")

            shown.copy_items([hss], place)
            self.assertTrue((place / "shop.toml").is_file())
            self.assertTrue((place / hss.relative_to(EXAMPLE_SHOP)).is_file())
            if shutil.which("git") is not None:
                self.assertTrue((place / ".git").is_dir())
            self.assertIsNone(model.first_shop())


if __name__ == "__main__":
    unittest.main()
