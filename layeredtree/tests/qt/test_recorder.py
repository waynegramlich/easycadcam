"""The generic recorder of a drawing view's gestures
(`layeredtree.gui.recorder.Recorder`, `T.t~5` #S7), through a small
subclass for the diagram editor: before, only `easycadcam`'s outline
recorder ran it."""

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QGraphicsView

from layeredtree.exposed.steps import Recording, View, load
from layeredtree.gui import editor_exposed
from layeredtree.gui.diagram_editor import open_diagram
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.gui.recorder import Recorder
from layeredtree.overrides import override
from layeredtree.tests import qt_app


class DiagramRecorder(Recorder):
    """A diagram editor's gestures, each a point of its drawing.

    Attributes:
    * (those of `Recorder`)
    """

    HANDLE_ARGUMENT: str = "editor"
    HANDLE_WORDS: str = "the editor"

    def editor(self) -> GeometryEditor:
        """Return the editor recorded."""
        assert isinstance(self.widget, GeometryEditor)
        return self.widget

    @override
    def register(self) -> str:
        """Return the editor's handle."""
        return editor_exposed.HANDLES.handle(self.editor())

    @override
    def start_text(self) -> str:
        """Return the drawing's text as it starts."""
        return self.editor().drawing_text()

    @override
    def view(self) -> QGraphicsView:
        """Return the editor's view."""
        return self.editor().view

    @override
    def view_now(self) -> View:
        """Return nothing of the view: no replay places it here."""
        return ()

    @override
    def target_at(
        self, x: float, y: float, skip: int | None = None
    ) -> tuple[str, int | None]:
        """Name the point itself."""
        del skip
        return f"({x!r}, {y!r})", None

    @override
    def state(self) -> str:
        """Return the editor's state, as its MCP `state` says it."""
        return self.editor().exposed_state()


class RecorderTest(unittest.TestCase):
    """A diagram editor with a box, recorded."""

    @override
    def setUp(self) -> None:
        """An editor on a new diagram, a box in it, its recorder."""
        self.addCleanup(qt_app.close_every_window)
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.editor: GeometryEditor = open_diagram(
            self.top / "box.diagram.toml"
        )
        self.editor.show()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")
        qt_app.process_events()
        self.path: Path = self.top / "box.steps.md"
        self.recorder: DiagramRecorder = DiagramRecorder(
            self.editor, self.path, "A Box"
        )

    def test_written_at_once(self) -> None:
        """The recording is written as it starts, with its title and
        no steps."""
        recording: Recording = load(self.path)
        self.assertEqual(recording.title, "A Box")
        self.assertEqual(len(recording.steps), 0)

    def test_click_and_drag(self) -> None:
        """A click and a drag in the drawing, each a step naming its
        point (the editor is added at replay)."""
        port = self.editor.view.viewport()
        middle: QPoint = port.rect().center()
        QTest.mouseClick(port, Qt.MouseButton.LeftButton, pos=middle)
        qt_app.process_events()
        QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=middle)
        QTest.mouseMove(port, middle + QPoint(20, 0))
        QTest.mouseMove(port, middle + QPoint(40, 0))
        QTest.mouseRelease(
            port, Qt.MouseButton.LeftButton, pos=middle + QPoint(40, 0)
        )
        qt_app.process_events()
        said: str = self.recorder.finish()
        self.assertTrue(said)
        recording: Recording = load(self.path)
        calls: list[str] = [step.call for step in recording.steps]
        self.assertEqual(calls[:2], ["click", "drag"])
        target: object = recording.steps[0].arguments["target"]
        self.assertTrue(str(target).startswith("("), target)


if __name__ == "__main__":
    unittest.main()
