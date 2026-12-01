"""Every control the GUI shows has an MCP call (the user's rule,
`T.g~6` #0, #b34): a new button with no MCP route fails here."""

import unittest

from PySide6.QtWidgets import (
    QAbstractButton,
    QPushButton,
    QToolButton,
    QWidget,
)

from scraftcam.exposed import exposed
from scraftcam.gui import window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.outline_editor import OutlineEditor
from scraftcam.gui.tab_bar import TabBar
from scraftcam.gui.views import HELP_ARROW, Panel
from scraftcam.shops import EXAMPLE_SHOP
from tests import qt_app


# Function `inside()`:
def inside(widget: QWidget, kind: type[QWidget]) -> bool:
    """Tell whether a widget is inside one of a kind.

    Arguments:
    * `widget` (`QWidget`): The widget.
    * `kind` (`type[QWidget]`): The kind looked for.

    Returns:
    * (`bool`): True when one of its parents is of that kind.
    """
    parent: QWidget | None = widget.parentWidget()
    while parent is not None:
        if isinstance(parent, kind):
            return True
        parent = parent.parentWidget()
    return False


class AuditTest(unittest.TestCase):
    """Every shown button reached by an MCP call."""

    def setUp(self) -> None:
        """A window on the example shop showing a tool, `machines/` and
        the shop's root, each in its tab."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.assertTrue(window_exposed.__name__)
        self.model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        self.top: window.Window = window.Window(self.model)
        self.top.show()
        nodes: list[str] = list(self.top.tree.nodes)
        self.drill: str = next(
            path for path in nodes if path.endswith("_drill.toml")
        )
        for path in (
            self.drill,
            next(path for path in nodes if path.endswith("/machines")),
            str(EXAMPLE_SHOP / "shop.toml"),
        ):
            self.top.click_node(path)
        qt_app.process_events()

    def route(self, button: QAbstractButton) -> str:
        """Return the MCP call that presses a button, "" for none.

        Arguments:
        * `button` (`QAbstractButton`): The button.

        Returns:
        * (`str`): The call's name.
        """
        top: window.Window = self.top
        tabs: TabBar = top.tab_bar
        routes: list[tuple[bool, str]] = [
            (button in top.buttons.values(), "top_button"),
            (
                button in (top.undo_bar.undo_button, top.undo_bar.redo_button),
                "history_button",
            ),
            (button in tabs.eyes, "tab_eye"),
            (button in tabs.closers, "tab_close"),
            (button.objectName().startswith(HELP_ARROW), "field_help"),
            (inside(button, OutlineEditor), "button"),
            (
                inside(button, Panel) and isinstance(button, QPushButton),
                "panel_button",
            ),
        ]
        return next((name for found, name in routes if found), "")

    def test_every_button_has_a_call(self) -> None:
        """No shown button lacks an MCP call."""
        missing: list[str] = [
            f"{type(button).__name__} {button.text() or button.toolTip()}"
            for button in self.top.findChildren(QAbstractButton)
            if button.isVisibleTo(self.top) and not self.route(button)
        ]
        self.assertEqual(missing, [])
        for name in (
            "top_button",
            "history_button",
            "tab_eye",
            "tab_close",
            "field_help",
            "panel_button",
        ):
            self.assertTrue(exposed.lookup(name).name, name)

    def test_field_help_and_history(self) -> None:
        """`field_help` opens and closes a field's ▶; `history_button`
        refuses a greyed [Undo], saying why."""
        self.top.click_node(self.drill)
        self.assertTrue(exposed.call("field_help", {"key": "name"}))
        self.assertFalse(exposed.call("field_help", {"key": "name"}))
        with self.assertRaises(exposed.ExposedError):
            exposed.call("field_help", {"key": "no_such_field"})
        with self.assertRaisesRegex(exposed.ExposedError, "greyed"):
            exposed.call("history_button", {"label": "Undo"})
        arrow: QToolButton | None = self.top.tab_panels[self.drill].findChild(
            QToolButton, f"{HELP_ARROW}name"
        )
        self.assertIsNotNone(arrow)


if __name__ == "__main__":
    unittest.main()
