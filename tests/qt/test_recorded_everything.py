"""Every action in the GUI is recorded as its MCP call (`R.ldr`,
`T.ge~4` #u34): each control shown is clicked while a run is recorded,
and each must take a step; the drawing editors' own calls replay what
a person does in a drawing."""

import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractButton,
    QDialog,
    QFileDialog,
    QMessageBox,
    QWidget,
)

from layeredtree import launches
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import (
    editor_exposed,
    gui_recorder,
    recorded_actions,
    window,
    window_exposed,
)
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.gui.mode_tabs import ModeTab
from layeredtree.gui.views import new_diagram
from layeredtree.overrides import override
from tests import qt_app

# The window's calls, registered by importing them.
EXPOSED: object = window_exposed

# Never pressed here: they end the run.
NOT_PRESSED: frozenset[str] = frozenset({"Exit", "Stop All"})


# Function `label()`:
def label(widget: QWidget) -> str:
    """Return how a control is named in a failure.

    Arguments:
    * `widget` (`QWidget`): The control.

    Returns:
    * (`str`): Its kind and label.
    """
    if isinstance(widget, ModeTab):
        return f"tab [{widget.owner.strip.names[widget.place]}]"
    if isinstance(widget, QAbstractButton):
        return f"{type(widget).__name__} [{widget.text()}]"
    return type(widget).__name__


class RecordedEverythingTest(unittest.TestCase):
    """A window on a scratch copy of the example tree, recorded."""

    @override
    def setUp(self) -> None:
        """The copy in a window, a run recorded, and every step taken
        noted; dialogs, file choosers and launches stubbed."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.top.resize(1400, 900)
        self.addCleanup(gui_recorder.end)
        gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.place.parent
        )
        recorded_actions.watch(window.WINDOWS)
        self.taken: list[str] = []
        real = gui_recorder.Recording.note

        def note(
            made: gui_recorder.Recording, taken: gui_recorder.Step
        ) -> None:
            """Note the step's call, then take it."""
            self.taken.append(str(taken.call))
            real(made, taken)

        stack: ExitStack = self.enterContext(ExitStack())
        stack.enter_context(
            mock.patch.object(gui_recorder.Recording, "note", note)
        )
        stack.enter_context(mock.patch.object(QDialog, "exec", return_value=0))
        stack.enter_context(
            mock.patch.object(QMessageBox, "exec", return_value=0)
        )
        stack.enter_context(
            mock.patch.object(
                QFileDialog, "getExistingDirectory", return_value=""
            )
        )
        stack.enter_context(
            mock.patch.object(
                QFileDialog, "getOpenFileName", return_value=("", "")
            )
        )
        was: bool = launches.BLOCKED[0]
        launches.BLOCKED[0] = True
        self.addCleanup(launches.BLOCKED.__setitem__, 0, was)

    def unrecorded(self, root: QWidget, *, tabs: bool = True) -> list[str]:
        """Click each control shown and enabled under `root`, once, and
        return those whose click took no step.

        Arguments:
        * `root` (`QWidget`): Where to look.
        * `tabs` (`bool`): False to leave the mode tabs alone.

        Returns:
        * (`list[str]`): The controls not recorded.
        """
        qt_app.process_events()
        missed: list[str] = []
        found: list[QWidget] = [
            widget
            for widget in root.findChildren(QWidget)
            if (
                isinstance(widget, QAbstractButton)
                or (tabs and isinstance(widget, ModeTab))
            )
            and widget.isVisible()
            and widget.isEnabled()
        ]
        widget: QWidget
        for widget in found:
            try:
                if not widget.isVisible() or not widget.isEnabled():
                    continue
            except RuntimeError:
                continue  # Deleted by an earlier click.
            name: str = label(widget)
            if any(word in name for word in NOT_PRESSED):
                continue
            self.taken.clear()
            spot: QPoint = (
                widget.name.geometry().center()
                if isinstance(widget, ModeTab)
                else widget.rect().center()
            )
            QTest.mouseClick(widget, Qt.MouseButton.LeftButton, pos=spot)
            qt_app.process_events()
            if not self.taken:
                missed.append(name)
        return missed

    def test_window_preview_panel(self) -> None:
        """The window's, the Preview's and a panel's controls."""
        missed: list[str] = self.unrecorded(self.top)
        if not self.top.preview_box.isChecked():
            self.top.preview_box.click()
        self.top.preview_click(str(self.place / "fruit"))
        missed += self.unrecorded(self.top)
        self.top.preview_box.click()
        self.top.open_path(str(self.place / "fruit"))
        missed += self.unrecorded(self.top)
        self.assertEqual(missed, [])

    def test_preview_button(self) -> None:
        """`preview_button` presses a button on the Preview's bar by its
        label; an unknown or greyed one is refused, saying why."""
        if not self.top.preview_box.isChecked():
            self.top.preview_box.click()
        self.top.preview_click(str(self.place / "fruit"))
        qt_app.process_events()
        self.assertEqual(window_exposed.preview_button("Up"), "pressed Up")
        with self.assertRaisesRegex(ExposedError, "no button `Nothing`"):
            window_exposed.preview_button("Nothing")
        self.top.preview_click(str(self.place / "fruit"))
        qt_app.process_events()
        pane = self.top.preview_pane
        pane.edit_button.setEnabled(False)
        pane.edit_button.setToolTip("Greyed: test")
        with self.assertRaisesRegex(ExposedError, "Greyed: test"):
            window_exposed.preview_button("Edit")

    def test_diagram_editor(self) -> None:
        """The diagram editor's tabs and buttons, in every mode."""
        made: Path = new_diagram(self.place / "fruit")
        self.top.open_path(str(made))
        qt_app.process_events()
        editor: GeometryEditor | None = self.top.panels[
            self.top.current
        ].diagram
        assert editor is not None
        missed: list[str] = [
            f"tabs: {each}" for each in self.unrecorded(editor.mode_tabs)
        ]
        name: str
        for name in list(editor.mode_tabs.strip.names):
            editor.mode_tabs.click_name(name)
            missed += [
                f"{name}: {each}"
                for each in self.unrecorded(editor, tabs=False)
            ]
        self.assertEqual(missed, [])


class EditorGestureTest(unittest.TestCase):
    """`editor_mouse` and `editor_wheel` (`T.ge~4` #u34): a press,
    drag and release, and the wheel, as recorded and replayed."""

    @override
    def setUp(self) -> None:
        """An editor with a box, named as it was made."""
        scratch: Path = qt_app.scratch_top(self)
        self.editor: GeometryEditor = GeometryEditor(
            path=scratch / "g.diagram.toml"
        )
        self.addCleanup(self.editor.deleteLater)
        self.editor.show()
        qt_app.process_events()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")

    def test_named_when_made(self) -> None:
        """An editor has its handle from the start."""
        later: GeometryEditor = GeometryEditor()
        self.addCleanup(later.deleteLater)
        self.assertIn(later, editor_exposed.HANDLES.names)

    def test_drag_pans(self) -> None:
        """A press on empty space, a move and a release pan the view;
        an unknown kind is refused."""
        scroll = self.editor.view.horizontalScrollBar()
        scroll.setRange(-1000, 1000)
        before: int = scroll.value()
        editor_exposed.editor_mouse(self.handle, "press", 5, 5)
        editor_exposed.editor_mouse(self.handle, "move", 60, 5)
        editor_exposed.editor_mouse(self.handle, "release", 60, 5)
        self.assertNotEqual(scroll.value(), before)
        with self.assertRaisesRegex(ExposedError, "no mouse kind"):
            editor_exposed.editor_mouse(self.handle, "hover", 5, 5)

    def test_wheel_zooms(self) -> None:
        """A notch of the wheel zooms in."""
        before: float = self.editor.view.zoom()
        editor_exposed.editor_wheel(self.handle, 50, 50, 120)
        self.assertGreater(self.editor.view.zoom(), before)

    def test_recorded(self) -> None:
        """A person's wheel and press in the drawing are recorded as
        the calls that replay them."""
        taken: list[tuple[str, dict[str, object]]] = []
        real = gui_recorder.Recording.note

        def note(
            made: gui_recorder.Recording, step: gui_recorder.Step
        ) -> None:
            """Note the step, then take it."""
            taken.append((str(step.call), dict(step.arguments)))
            real(made, step)

        place: Path = qt_app.scratch_top(self)
        self.addCleanup(gui_recorder.end)
        gui_recorder.begin("", list, shop=None, directory=place)
        recorded_actions.watch(window.WINDOWS)
        port: QWidget = self.editor.view.viewport()
        with mock.patch.object(gui_recorder.Recording, "note", note):
            QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=QPoint(7, 8))
            QTest.mouseRelease(
                port, Qt.MouseButton.LeftButton, pos=QPoint(7, 8)
            )
            editor_exposed.turn_wheel(port, 20, 30, 120)
        self.assertEqual(
            taken,
            [
                (
                    "editor_mouse",
                    {"editor": self.handle, "kind": "press", "x": 7, "y": 8},
                ),
                (
                    "editor_mouse",
                    {"editor": self.handle, "kind": "release", "x": 7, "y": 8},
                ),
                (
                    "editor_wheel",
                    {"editor": self.handle, "x": 20, "y": 30, "delta": 120},
                ),
            ],
        )


if __name__ == "__main__":
    unittest.main()
