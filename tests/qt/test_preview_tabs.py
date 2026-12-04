"""Tests of preview tabs: browsing leaves no trail (`T.d~8` #e49).

Run alone with `python3 -m unittest tests.qt.test_preview_tabs`: a
tab opened by a click in the tree is a preview, its name in italics,
replaced by the next click unless it was gone into.
"""

import unittest
from pathlib import Path

from scraftcam.gui import window, window_exposed
from scraftcam.gui.tree import ROOT_PATH
from scraftcam.shops import EXAMPLE_SHOP
from tests import qt_app

# Tree items to click, one after another.
ITEMS: tuple[Path, ...] = tuple(
    (EXAMPLE_SHOP / "tools" / name).resolve()
    for name in ("drill", "end_mill", "chamfer_mill", "shank_drill")
)


class PreviewTabsTest(unittest.TestCase):
    """Tree clicks, as MCP's `select` makes them."""

    def setUp(self) -> None:
        """A window on the example shop."""
        self.top: window.Window = qt_app.example_window(self)

    def count(self) -> int:
        """Return how many tabs the window has, the tree's too."""
        found: object = window_exposed.tabs()[0]["tabs"]
        assert isinstance(found, list)
        return len(found)

    def test_no_trail(self) -> None:
        """Each click replaces the preview; its name is in italics."""
        before: int = self.count()
        path: Path
        for path in ITEMS:
            window_exposed.select(str(path))
            self.assertLessEqual(self.count(), before + 1)
        self.assertEqual(self.top.tab_bar.preview, str(ITEMS[-1]))
        place: int = [tab.node for tab in self.top.tab_holder.tabs].index(
            str(ITEMS[-1])
        )
        self.assertTrue(self.top.tab_bar.names[place].font().italic())

    def test_start_tab_is_a_preview(self) -> None:
        """The root's tab at start is a preview: the first click
        replaces it (#e63)."""
        self.assertEqual(self.top.tab_bar.preview, str(ROOT_PATH))
        before: int = self.count()
        window_exposed.select(str(ITEMS[0]))
        self.assertEqual(self.count(), before)
        nodes: list[str] = [tab.node for tab in self.top.tab_holder.tabs]
        self.assertNotIn(str(ROOT_PATH), nodes)

    def test_kept_when_gone_into(self) -> None:
        """A press in its pane, or a click on its name, keeps a tab;
        clicking its item again, or double-clicking it, does not (the
        user: clicks on one item count as one)."""
        before: int = self.count()
        window_exposed.select(str(ITEMS[0]))
        self.top.panels[self.top.current].clicked.emit()  # Its pane.
        window_exposed.select(str(ITEMS[1]))
        place: int = [tab.node for tab in self.top.tab_holder.tabs].index(
            str(ITEMS[1])
        )
        self.top.tab_bar.on_name(place)  # Its name.
        window_exposed.select(str(ITEMS[2]))
        window_exposed.select(str(ITEMS[2]))  # Again: one click.
        item = self.top.tree.item_at_path(ITEMS[2])
        assert item is not None
        self.top.tree.itemDoubleClicked.emit(item, 0)
        self.assertEqual(self.top.tab_bar.preview, str(ITEMS[2]))
        window_exposed.select(str(ITEMS[3]))
        # The root's start-up preview was replaced by the first.
        self.assertEqual(self.count(), before + 2)
        self.assertFalse(self.top.tab_bar.names[1].font().italic())


if __name__ == "__main__":
    unittest.main()
