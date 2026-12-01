"""Tests for the layout kept between runs: windows, their tabs, eyes,
widths and focus (`T.g~6` #186, #b28)."""

import json
import tempfile
import unittest
from pathlib import Path

from scraftcam.gui import window
from scraftcam.gui.app import App
from scraftcam.gui.layout import LAYOUT_VERSION, read_layout, save_layout
from scraftcam.gui.tree import ROOT_PATH, SHOPS_PATH
from tests import qt_app

# The two real nodes every tree has.
ROOT: str = str(ROOT_PATH)
SHOPS: str = str(SHOPS_PATH)


class LayoutTest(unittest.TestCase):
    """A window's tabs kept and brought back."""

    def setUp(self) -> None:
        """A window with the root's tab and Shops' tab, Shops hidden."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.top: window.Window = window.Window(App(None, None))
        self.top.show()
        self.top.click_node(SHOPS)
        self.top.tab_eye(2)
        self.top.tab_name(1)
        qt_app.process_events()

    def fresh(self) -> window.Window:
        """Return a new window of a new model, as at the next start.

        Returns:
        * (`window.Window`): The window, showing the root's tab.
        """
        window.WINDOWS.clear()
        fresh: window.Window = window.Window(App(None, None))
        fresh.show()
        qt_app.process_events()
        return fresh

    def test_snapshot(self) -> None:
        """A window's snapshot: its tabs, eyes, widths and focus."""
        kept: dict[str, object] = self.top.snapshot()
        tabs: object = kept["tabs"]
        assert isinstance(tabs, list)
        self.assertEqual(
            [(tab["node"], tab["eye"]) for tab in tabs],
            [("(tree)", True), (ROOT, True), (SHOPS, False)],
        )
        self.assertGreater(tabs[1]["width"], 0)
        self.assertEqual(tabs[2]["width"], 0)
        self.assertEqual(kept["focus"], 1)

    def test_round_trip(self) -> None:
        """Restored at the next start: the same tabs, eyes and focus."""
        kept: dict[str, object] = self.top.snapshot()
        fresh: window.Window = self.fresh()
        fresh.restore(kept)
        self.assertEqual(
            fresh.model.tabs.state(),
            [{"tabs": ["(tree)", ROOT, f"{SHOPS} (hidden)"], "focus": ROOT}],
        )
        self.assertEqual(sorted(fresh.tab_panels), sorted([ROOT, SHOPS]))

    def test_gone_skipped(self) -> None:
        """Items no longer there are skipped; a window always gets its
        tree tab and an open eye (#187, #b08i)."""
        fresh: window.Window = self.fresh()
        fresh.restore(
            {"tabs": [{"node": "/nowhere.toml", "eye": True}], "focus": 5}
        )
        self.assertEqual(
            fresh.model.tabs.state(), [{"tabs": ["(tree)"], "focus": "(tree)"}]
        )

    def test_file_round_trip(self) -> None:
        """The file keeps the windows; an older version's file is
        skipped quietly, so no panel comes back without its tab."""
        with tempfile.TemporaryDirectory() as temporary:
            file: Path = Path(temporary) / "layout.json"
            shop: Path = Path(temporary) / "shop.toml"
            self.assertTrue(save_layout(shop, [self.top.snapshot()], file))
            rows: list[dict[str, object]] = read_layout(shop, file)
            self.assertEqual(rows[0]["focus"], 1)

            # Version 2 (panels and pins, before tabs): skipped.
            old: dict[str, object] = json.loads(file.read_text())
            self.assertEqual(old["version"], LAYOUT_VERSION)
            old["version"] = 2
            file.write_text(json.dumps(old))
            self.assertEqual(read_layout(shop, file), [])


if __name__ == "__main__":
    unittest.main()
