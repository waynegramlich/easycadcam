"""The person's presses in panels and forms recorded as their MCP
calls (`layeredtree.gui.recorded_actions`, `T.t~5` #S7), on the
example: before, only `easycadcam`'s shop tests reached it."""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit

from layeredtree.doc_editor import BUILT_IN
from layeredtree.exposed import exposed
from layeredtree.gui import (
    gui_recorder,
    recorded_actions,
    window,
    window_exposed,
)
from layeredtree.gui.mode_tabs import ModeTab, ModeTabs
from layeredtree.gui.views import Panel
from layeredtree.overrides import override
from layeredtree.tests import qt_app

# The window's calls, registered by importing them.
EXPOSED: object = window_exposed


class RecordedPressesTest(unittest.TestCase):
    """A window on a scratch copy of the example tree."""

    @override
    def setUp(self) -> None:
        """The copy in a window; the fruit group, which has its page."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.top.resize(1200, 800)
        self.fruit: Path = self.place / "fruit"
        self.addCleanup(gui_recorder.end)

    def panel(self) -> Panel:
        """Return the window's current panel."""
        return self.top.panels[self.top.current]

    def test_presses_recorded(self) -> None:
        """An inner tab and a panel's button, pressed with the mouse,
        are recorded once each as their MCP calls."""
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.place.parent
        )
        recorded_actions.watch(window.WINDOWS)
        exposed.call("select", {"path": str(self.fruit)})

        # [Page]'s circle, clicked: chosen, not recorded.
        panel: Panel = self.panel()
        row: ModeTabs | None = panel.tabs.row
        assert row is not None
        tab: ModeTab = row.tabs[row.strip.place("Page")]
        QTest.mouseClick(
            tab, Qt.MouseButton.LeftButton, pos=tab.circle.geometry().center()
        )
        self.assertIsNot(panel.tabs.currentWidget(), panel.page_view)

        # [Page], clicked on its name.
        row = panel.tabs.row
        assert row is not None
        tab = row.tabs[row.strip.place("Page")]
        QTest.mouseClick(
            tab, Qt.MouseButton.LeftButton, pos=tab.name.geometry().center()
        )
        self.assertIs(panel.tabs.currentWidget(), panel.page_view)

        # [Edit: Markdown], the built-in editor chosen.
        assert panel.page_view is not None
        with mock.patch.object(
            self.top, "editor_command", return_value=BUILT_IN
        ):
            QTest.mouseClick(
                panel.page_view.edit_button,
                Qt.MouseButton.LeftButton,
                pos=QPoint(4, 4),
            )
        self.assertIsNotNone(panel.page_edit)
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [step["call"] for step in recorded],
            ["select", "panel_tab", "panel_button"],
        )
        self.assertEqual(
            recorded[1]["arguments"], {"label": "Page", "window_number": 0}
        )
        self.assertEqual(
            recorded[2]["arguments"],
            {"label": "Edit: Markdown", "window_number": 0},
        )

    def test_field_label(self) -> None:
        """A form's field is named by its label, as `form_fill` takes
        it; a field with no label has none."""
        form: QDialog = QDialog(self.top)
        self.addCleanup(form.deleteLater)
        layout: QFormLayout = QFormLayout(form)
        name: QLineEdit = QLineEdit()
        layout.addRow("Name:", name)
        self.assertEqual(recorded_actions.field_label(name), "Name")
        self.assertEqual(recorded_actions.field_label(QLineEdit()), "")


if __name__ == "__main__":
    unittest.main()
