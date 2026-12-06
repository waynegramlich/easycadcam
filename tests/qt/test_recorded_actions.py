"""Presses in panels and forms recorded as MCP calls (`T.d~8`
#d39), and what the tour's MCP calls tell (#d40-#d42)."""

import unittest
from pathlib import Path
from unittest import mock

from scraftcam.program.doc_editor import BUILT_IN
from scraftcam.program.doc_pages import SHIPPED_SHOP
from scraftcam.program.exposed import exposed
from scraftcam.program.gui import (
    gui_recorder,
    recorded_actions,
    window,
    window_exposed,
)
from scraftcam.program.gui.views import Panel
from scraftcam.program.item_dirs import tool_at
from scraftcam.program.packages import require
from tests import qt_app

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QEvent, QPoint, Qt  # noqa: E402
from PySide6.QtGui import QFocusEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QDialog,
    QFormLayout,
    QLineEdit,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The module's functions are registered when it is imported.
EXPOSED: object = window_exposed


class RecordedActionsTest(unittest.TestCase):
    """A garage shop with a drill that has its own page."""

    def setUp(self) -> None:
        """The garage in a window; the drill and its page."""
        qt_app.shop_alone(self)
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.drill: Path = self.place / tool_at("tools", "drill", "own")
        self.drill.parent.mkdir(parents=True)
        self.drill.write_text('kind = "drill"\nname = "Own"\n')
        (self.drill.parent / "README.md").write_text("# Own\n\nMine.\n")
        self.top.model.reload_tree()
        self.top.redraw()
        self.addCleanup(gui_recorder.end)

    def panel(self) -> Panel:
        """Return the window's current panel."""
        return self.top.panels[self.top.current]

    def test_presses_recorded(self) -> None:
        """A page icon, an inner tab and a panel's button, pressed with
        the mouse, are recorded once each as their MCP calls."""
        path: Path = gui_recorder.begin(
            "",
            window.problems_now,
            shop=None,
            directory=self.drill.parent,
        )
        recorded_actions.watch(window.WINDOWS)
        exposed.call("select", {"path": str(self.drill)})

        # [Fields] then [Page], clicked on the inner tab tab_bar.
        panel: Panel = self.panel()
        tab_bar = panel.tabs.tabBar()
        index: int = next(
            number
            for number in range(tab_bar.count())
            if tab_bar.tabText(number) == "Page"
        )
        QTest.mouseClick(
            tab_bar,
            Qt.MouseButton.LeftButton,
            pos=tab_bar.tabRect(index).center(),
        )
        self.assertIs(panel.tabs.currentWidget(), panel.page_view)

        # [Edit], the built-in editor chosen.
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

        # The page icon.
        exposed.call("doc_page", {"path": str(self.drill)})
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [step["call"] for step in recorded],
            ["select", "panel_tab", "panel_button", "doc_page"],
        )
        self.assertEqual(
            recorded[1]["arguments"], {"label": "Page", "window_number": 0}
        )
        self.assertEqual(
            recorded[2]["arguments"], {"label": "Edit", "window_number": 0}
        )
        self.assertEqual(
            recorded[3]["arguments"],
            {"path": str(self.drill), "window_number": 0},
        )

    def test_field_label(self) -> None:
        """A form's field is named by its label, as `form_fill` takes
        it."""
        form: QDialog = QDialog(self.top)
        self.addCleanup(form.deleteLater)
        layout: QFormLayout = QFormLayout(form)
        name: QLineEdit = QLineEdit()
        layout.addRow("Name:", name)
        self.assertEqual(recorded_actions.field_label(name), "Name")
        self.assertEqual(recorded_actions.field_label(QLineEdit()), "")

    def test_tour_calls(self) -> None:
        """`tree icons=true` gives each icon; `panel_state` says
        whether [Edit] is offered and what is edited; `shop_layout`
        names what is out of place (#d40-#d42)."""
        shown: object = exposed.call("tree", {"icons": True})
        text: str = str(shown)
        self.assertIn(
            f"[page {self.drill.parent / 'README.md'}: written,", text
        )
        exposed.call("select", {"path": str(self.drill)})
        exposed.call("panel_tab", {"label": "Page"})
        state: object = exposed.call("panel_state", {})
        assert isinstance(state, dict)
        self.assertTrue(state["editable"])
        self.assertEqual(state["editing"], "")
        self.assertEqual(
            exposed.call("shop_layout", {"shop": str(self.place)}), []
        )
        (self.place / "machines").mkdir(exist_ok=True)
        (self.place / "machines" / "old.toml").write_text("x = 1\n")
        self.assertEqual(
            exposed.call("shop_layout", {"shop": str(self.place)}),
            ["machines/old.toml"],
        )

    def test_settled_previews_recorded(self) -> None:
        """Only a [Preview] the pointer rested on is recorded, as
        `tree_hover`, and its going as `tree_hover` with no node; a
        tree click's hiding is part of the click (`T.g~6` #g88u)."""
        path: Path = gui_recorder.begin(
            "",
            window.problems_now,
            shop=None,
            directory=self.drill.parent,
        )
        node: str = str(self.drill)
        preview = self.top.preview
        preview.hovered(str(self.place))
        preview.hovered(node)
        preview.settled()
        with mock.patch.object(preview, "inside", return_value=False):
            preview.went_out()
            preview.left()
        preview.hovered(node)
        preview.settled()
        exposed.call("select", {"path": node})
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [step["call"] for step in recorded],
            ["tree_hover", "tree_hover", "tree_hover", "select"],
        )
        self.assertEqual(
            [step["arguments"] for step in recorded[:3]],
            [
                {"path": node, "window_number": 0},
                {"path": "", "window_number": 0},
                {"path": node, "window_number": 0},
            ],
        )


class CopyNameRecordedTest(unittest.TestCase):
    """The garage shop beside the Home shop, whose vise is copied."""

    def setUp(self) -> None:
        """The garage in a window."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.addCleanup(gui_recorder.end)

    def panel(self) -> Panel:
        """Return the window's current panel."""
        return self.top.panels[self.top.current]

    def test_copy_name_recorded(self) -> None:
        """The name typed beside [Copy to my shop] is recorded as
        `panel_copy_name` when the field is left (`T.d~8` #D16)."""
        path: Path = gui_recorder.begin(
            "",
            window.problems_now,
            shop=None,
            directory=self.place,
        )
        recorded_actions.watch(window.WINDOWS)
        vise: Path = SHIPPED_SHOP / "tooling" / "vise"
        exposed.call("select", {"path": str(vise)})
        exposed.call("panel_tab", {"label": "Page"})
        field: QLineEdit = self.panel().page_copy_name
        self.assertTrue(field.isVisibleTo(self.panel()))
        field.setText("Garage_Vise")
        QApplication.sendEvent(field, QFocusEvent(QEvent.Type.FocusOut))
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(recorded[-1]["call"], "panel_copy_name")
        self.assertEqual(
            recorded[-1]["arguments"],
            {"name": "Garage_Vise", "window_number": 0},
        )


if __name__ == "__main__":
    unittest.main()
