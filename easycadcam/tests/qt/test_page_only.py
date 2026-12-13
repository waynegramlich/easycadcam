"""Tests of nodes that are only pages: [Page] alone (`T.d~8` #e41)."""

import unittest
from pathlib import Path

from PySide6.QtWidgets import (
    QTreeWidgetItem,
)

from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests import qt_app
from layeredtree.gui import window
from layeredtree.gui.tree import ROOT_PATH
from layeredtree.gui.views import Panel
from layeredtree.overrides import override


class PageOnlyTest(unittest.TestCase):
    """The root shows [Page] alone; a tool shows [Fields] again."""

    @override
    def setUp(self) -> None:
        """A window on the example shop."""
        self.top: window.Window = qt_app.example_window(self)

    def click(self, path: Path) -> Panel:
        """Click a tree item, and return the current panel.

        Arguments:
        * `path` (`Path`): The item's path.

        Returns:
        * (`Panel`): The panel showing it.
        """
        item: QTreeWidgetItem | None = self.top.tree.item_at_path(path)
        assert item is not None
        self.top.select_item(item)
        qt_app.process_events()
        return self.top.panels[self.top.current]

    def test_root_page_alone(self) -> None:
        """No [Fields] on the root; it is back for a tool."""
        panel: Panel = self.click(ROOT_PATH)
        fields: int = panel.tabs.indexOf(panel.split)
        self.assertFalse(panel.tabs.isTabVisible(fields))
        self.assertIs(panel.tabs.currentWidget(), panel.page_view)
        drill: Path = next(
            (EXAMPLE_SHOP / "tools" / "drill" / "instances").glob("*/*.toml")
        )
        panel = self.click(drill.resolve())
        self.assertTrue(
            panel.tabs.isTabVisible(panel.tabs.indexOf(panel.split))
        )


if __name__ == "__main__":
    unittest.main()
