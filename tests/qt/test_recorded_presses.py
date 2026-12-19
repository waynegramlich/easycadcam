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
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import (
    gui_recorder,
    recorded_actions,
    window,
    window_exposed,
)
from layeredtree.gui.mode_tabs import ModeTab, ModeTabs
from layeredtree.gui.views import Panel
from layeredtree.overrides import override
from tests import qt_app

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

        # [Page]'s circle, clicked: chosen (`T.ge~4` #u37).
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

        # [Edit]: Markdown, the built-in editor chosen.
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
            ["select", "panel_tab_choose", "panel_tab", "panel_button"],
        )
        self.assertEqual(
            recorded[1]["arguments"],
            {"label": "Page", "on": True, "window_number": 0},
        )
        self.assertEqual(
            recorded[2]["arguments"], {"label": "Page", "window_number": 0}
        )
        self.assertEqual(
            recorded[3]["arguments"],
            {"label": "Edit", "window_number": 0},
        )

    def test_empty_space(self) -> None:
        """A click on the empty space of each row of tabs is recorded
        as its own call, which lets every chosen tab go (`T.was~7`
        #w95)."""
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.place.parent
        )
        recorded_actions.watch(window.WINDOWS)
        self.addCleanup(window.SELECTION.clear)
        exposed.call("select", {"path": str(self.fruit)})
        panel_row: ModeTabs | None = self.panel().tabs.row
        assert panel_row is not None
        row: ModeTabs
        for row in (panel_row, self.top.sub_tabs):
            row.set_chosen(0, on=True)
            qt_app.process_events()  # Laid out.
            empty: QPoint = QPoint(row.width() - 2, row.height() // 2)
            self.assertIsNone(row.childAt(empty))
            QTest.mouseClick(row, Qt.MouseButton.LeftButton, pos=empty)
            self.assertFalse(any(row.strip.chosen))

        # The window's own tabs.
        window.SELECTION.append(str(self.fruit))
        QTest.mouseClick(self.top.tab_bar, Qt.MouseButton.LeftButton)
        self.assertEqual(window.SELECTION, [])
        gui_recorder.end()
        self.assertEqual(
            [
                (step["call"], step["arguments"])
                for step in gui_recorder.steps(path)[1:]
            ],
            [
                ("panel_tabs_let_go", {"window_number": 0}),
                ("workspace_tabs_let_go", {"window_number": 0}),
                ("selection_clear", {"window_number": 0}),
            ],
        )

        # Over MCP.
        panel_row.set_chosen(0, on=True)
        self.assertEqual(window_exposed.panel_tabs_let_go(), "let go")
        self.assertFalse(any(panel_row.strip.chosen))

    def test_tab_dragged(self) -> None:
        """An inner tab dragged first is recorded as `panel_tab_move`,
        which does the same over MCP, refusing a tab or place not
        there (`T.ge~4` #u37)."""
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.place.parent
        )
        recorded_actions.watch(window.WINDOWS)
        exposed.call("select", {"path": str(self.fruit)})
        row: ModeTabs | None = self.panel().tabs.row
        assert row is not None
        before: list[str] = list(row.strip.names)
        last: str = before[-1]
        tab: ModeTab = row.tabs[row.strip.place(last)]
        first: ModeTab = row.tabs[0]
        start: QPoint = tab.name.geometry().center()
        end: QPoint = tab.mapFrom(row, first.geometry().topLeft())
        end += QPoint(2, start.y())
        QTest.mousePress(tab, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(tab, (start + end) / 2)
        QTest.mouseMove(tab, end)
        QTest.mouseRelease(tab, Qt.MouseButton.LeftButton, pos=end)
        qt_app.process_events()
        self.assertEqual(row.strip.names[0], last)
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [step["call"] for step in recorded], ["select", "panel_tab_move"]
        )
        self.assertEqual(
            recorded[1]["arguments"],
            {"labels": [last], "to": 0, "window_number": 0},
        )

        # Back over MCP, and what is refused.
        self.assertEqual(
            window_exposed.panel_tab_move([last], len(before)),
            ", ".join(before),
        )
        self.assertEqual(
            window_exposed.panel_tab_choose(last, True), f"chosen {last}"
        )
        self.assertEqual(
            window_exposed.panel_tab_choose(last, False), f"let go {last}"
        )
        with self.assertRaisesRegex(ExposedError, "no tab \\[Nope\\]"):
            window_exposed.panel_tab_choose("Nope", True)
        with self.assertRaisesRegex(ExposedError, "is not from 0"):
            window_exposed.panel_tab_move([last], len(before) + 1)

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
