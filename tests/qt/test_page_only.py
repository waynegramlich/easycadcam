"""Tests of nodes that are only pages: [Page] alone (`T.d~8` #e41)."""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QDialog,
    QPushButton,
    QRadioButton,
    QTreeWidgetItem,
    QWidget,
)

from scraftcam.program.gui import prompt, window
from scraftcam.program.gui.app import App
from scraftcam.program.gui.tree import ROOT_PATH
from scraftcam.program.gui.views import Panel
from scraftcam.program.settings import ShownPages, read_settings
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class PageOnlyTest(unittest.TestCase):
    """The root shows [Page] alone; a tool shows [Fields] again."""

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


class PagesQuestionTest(ScratchDirTest):
    """From a source checkout, which pages: two buttons, kept in the
    settings, asked once (`T.d~8` #e40)."""

    def test_choose_pages(self) -> None:
        """The answer is kept; a wrong one, or none, keeps nothing."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(prompt.ANSWERS.clear)
        self.addCleanup(prompt.ASKED.clear)
        model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        model.settings = self.top / ".scraftcam" / "settings.toml"
        top: window.Window = window.Window(model)
        prompt.ANSWERS.append("Show them all")
        top.choose_pages()
        self.assertEqual(
            read_settings(model.settings).pages, ShownPages.UNASKED
        )
        self.assertIn("Detected", prompt.ASKED[-1])
        prompt.ANSWERS.append(window.COPIED_PAGES)
        top.choose_pages()
        self.assertEqual(
            read_settings(model.settings).pages, ShownPages.COPIES
        )
        top.choose_pages()  # Asked once only.
        self.assertEqual(len(prompt.ASKED), 2)


class RadioTest(unittest.TestCase):
    """`prompt.ask_radio()`: [Continue] ungreys once one is chosen
    (`T.d~8` #e44, found on the tour)."""

    def test_continue(self) -> None:
        """Greyed at first; a choice ungreys it; the choice is given."""
        host: QWidget = QWidget()
        seen: list[bool] = []

        # Choose the second, once the question is up.
        def choose() -> None:
            """Note [Continue] before and after a choice, then press it."""
            box: QDialog = host.findChildren(QDialog)[0]
            go: QPushButton = next(
                button
                for button in box.findChildren(QPushButton)
                if button.text() == "Continue"
            )
            seen.append(go.isEnabled())
            box.findChildren(QRadioButton)[1].click()
            seen.append(go.isEnabled())
            go.click()

        self.enterContext(mock.patch.object(prompt, "UNATTENDED", False))
        QTimer.singleShot(0, choose)
        answer: str | None = prompt.ask_radio(
            host, "T", "M", [("a", "x"), ("b", "y")]
        )
        self.assertEqual(seen, [False, True])
        self.assertEqual(answer, "b")


if __name__ == "__main__":
    unittest.main()
