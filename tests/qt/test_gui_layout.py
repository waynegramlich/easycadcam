"""Tests for the layout kept between runs: windows, their tabs, eyes,
widths and focus (`T.g~6` #186, #b28)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from overlay_tree_gui import books
from overlay_tree_gui.gui import layout, window
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.gui.layout import (
    LAYOUT_VERSION,
    read_layout,
    save_layout,
)
from overlay_tree_gui.gui.tree import ROOT_PATH
from overlay_tree_gui.overrides import override
from scraftcam.program.gui.shop_app import ShopApp
from tests import qt_app

# The two real nodes every tree has.
ROOT: str = str(ROOT_PATH)
# A second node with a tab: a Guide page (Shops went, `T.d~8` #h70).
SHOPS: str = str(books.DOCS / "basics.md")


class LayoutTest(unittest.TestCase):
    """A window's tabs kept and brought back."""

    @override
    def setUp(self) -> None:
        """A window with the root's tab and Shops' tab, Shops hidden: a
        tree click opens its tab right of the tree tab (`T.g~6`
        #g88q), so Shops' is first."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.top: window.Window = window.Window(ShopApp(None, None))
        self.top.show()
        self.top.click_node(SHOPS)
        self.top.tab_eye(1)
        self.top.tab_name(2)
        qt_app.process_events()

    def fresh(self) -> window.Window:
        """Return a new window of a new model, as at the next start.

        Returns:
        * (`window.Window`): The window, showing the root's tab.
        """
        window.WINDOWS.clear()
        fresh: window.Window = window.Window(ShopApp(None, None))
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
            [("(tree)", True), (SHOPS, False), (ROOT, True)],
        )
        self.assertGreater(tabs[2]["width"], 0)
        self.assertEqual(tabs[1]["width"], 0)
        self.assertEqual(kept["focus"], 2)

    def test_round_trip(self) -> None:
        """Restored at the next start: the same tabs, eyes and focus."""
        kept: dict[str, object] = self.top.snapshot()
        fresh: window.Window = self.fresh()
        fresh.restore(kept)
        self.assertEqual(
            fresh.model.tabs.state(),
            [{"tabs": ["(tree)", f"{SHOPS} (hidden)", ROOT], "focus": ROOT}],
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
            self.assertEqual(rows[0]["focus"], 2)

            # Version 2 (panels and pins, before tabs): skipped.
            old: dict[str, object] = json.loads(file.read_text())
            self.assertEqual(old["version"], LAYOUT_VERSION)
            old["version"] = 2
            file.write_text(json.dumps(old))
            self.assertEqual(read_layout(shop, file), [])


class StartUpTest(unittest.TestCase):
    """The layout kept by one run brought back at the next start, with
    several windows (#b33)."""

    def test_windows_come_back(self) -> None:
        """Two windows, the tree tab moved, a machine's tab (never
        restored: no file), kept by `save_layout()` and brought back by
        `restore_layout()`."""
        qt_app.shop_alone(self)
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            shop: Path = top / "shop.toml"
            shop.write_text('name = "Home"\n')
            notes: Path = top / "notes.md"
            notes.write_text("# Notes\n")
            self.enterContext(
                mock.patch.object(layout, "LAYOUT_DIRECTORY", top / "layouts")
            )

            # One run: two windows, the second's tree tab moved last.
            window.WINDOWS.clear()
            first: window.Window = window.Window(ShopApp(shop, None))
            first.click_node(str(notes))
            first.click_node("(machine Mill)")
            second: window.Window = first.tab_to_desktop(
                [tab.node for tab in first.tab_holder.tabs].index(str(notes))
            )
            second.move_tab(0, second, 2)
            kept: list[dict[str, object]] = [
                each.snapshot() for each in window.WINDOWS
            ]
            self.assertTrue(layout.save_layout(shop, kept))

            # The next start.
            qt_app.close_every_window()
            window.WINDOWS.clear()
            model: App = ShopApp(shop, None)
            model.keep_layout = True
            again: window.Window = window.Window(model)
            window.restore_layout(again)
            self.assertEqual(len(window.WINDOWS), 2)
            # The tree tab is glued far left, a restored layout too
            # (`T.g~6` #g88n, #g88t): the move did not stick.
            self.assertEqual(
                [tab.node for tab in window.WINDOWS[1].tab_holder.tabs],
                ["(tree)", str(notes)],
            )
            self.assertNotIn(
                "(machine Mill)",
                [tab.node for tab in window.WINDOWS[0].tab_holder.tabs],
            )


if __name__ == "__main__":
    unittest.main()
