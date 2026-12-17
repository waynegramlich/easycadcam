"""The generic recorder of a drawing view's gestures
(`layeredtree.gui.recorder.Recorder`, `T.t~5` #S7), through a small
subclass for the diagram editor: before, only `easycadcam`'s outline
recorder ran it."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QGraphicsView

from layeredtree.exposed.steps import Recording, View, load
from layeredtree.gui import editor_exposed
from layeredtree.gui.diagram_editor import open_diagram
from layeredtree.gui.geometry_editor import GeometryEditor, spot_text
from layeredtree.gui.recorder import Recorder
from layeredtree.overrides import override
from tests import qt_app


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
        """Name the point itself (unused: a drawing editor's presses
        are gestures)."""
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
        """A click and a drag of the box, each a `gesture` step naming
        it, dropped in the drawing's units, checked as it settled
        (`T.ge~4` #u38n); the editor is added at replay."""
        view = self.editor.view
        port = view.viewport()
        middle: QPoint = port.rect().center()
        scene = view.mapToScene(middle)
        grab: str = view.part_at((scene.x(), scene.y()))
        self.assertTrue(grab.startswith("Shape"), grab)
        QTest.mouseClick(port, Qt.MouseButton.LeftButton, pos=middle)
        qt_app.process_events()
        self.drag(middle, middle + QPoint(40, 0))
        said: str = self.recorder.finish()
        self.assertTrue(said)
        recording: Recording = load(self.path)
        calls: list[str] = [step.call for step in recording.steps]
        self.assertEqual(calls, ["gesture", "gesture"])
        click: dict[str, object] = recording.steps[0].arguments
        self.assertEqual(click["grab"], grab)
        self.assertEqual(click["drop"], "")
        self.assertNotEqual(click["lands"], "*")
        self.assertEqual(
            recording.steps[0].narration, f"Click {grab} in the editor."
        )
        drag: dict[str, object] = recording.steps[1].arguments
        self.assertEqual(drag["grab"], grab)
        self.assertTrue(str(drag["drop"]).startswith("("), drag)
        self.assertNotEqual(drag["lands"], click["lands"])
        self.assertEqual(drag["grid"], f"{view.step():g}")
        text: str = self.path.read_text(encoding="utf-8")
        self.assertIn(f"gesture {grab} -> {drag['drop']}", text)

    def test_pan_not_a_step(self) -> None:
        """Empty space dragged pans: no step (the next step keeps the
        view); a click there is a gesture letting everything go."""
        port = self.editor.view.viewport()
        corner: QPoint = QPoint(5, 5)
        self.drag(corner, corner + QPoint(40, 30))
        QTest.mouseClick(port, Qt.MouseButton.LeftButton, pos=corner)
        qt_app.process_events()
        self.recorder.finish()
        recording: Recording = load(self.path)
        self.assertEqual([step.call for step in recording.steps], ["gesture"])
        grab: object = recording.steps[0].arguments["grab"]
        self.assertTrue(str(grab).startswith("Empty ("), grab)

    def test_shift_not_snapped(self) -> None:
        """A drag with Shift held at its press, or only at its release,
        is not snapped: no grid; one without Shift has its grid."""
        port = self.editor.view.viewport()
        middle: QPoint = port.rect().center()
        shift = Qt.KeyboardModifier.ShiftModifier
        none = Qt.KeyboardModifier.NoModifier
        held: tuple[Qt.KeyboardModifier, Qt.KeyboardModifier]
        for held in ((shift, none), (none, shift), (none, none)):
            end: QPoint = middle + QPoint(40, 7)
            QTest.mousePress(port, Qt.MouseButton.LeftButton, held[0], middle)
            QTest.mouseMove(port, middle + QPoint(20, 3))
            QTest.mouseMove(port, end)
            QTest.mouseRelease(port, Qt.MouseButton.LeftButton, held[1], end)
            qt_app.process_events()
            middle = end
        self.recorder.finish()
        recording: Recording = load(self.path)
        grids: list[object] = [
            step.arguments["grid"] for step in recording.steps
        ]
        self.assertEqual(grids[:2], ["", ""])
        self.assertNotEqual(grids[2], "")

    def test_drop_settled(self) -> None:
        """A corner dragged is recorded dropped where it snapped; an
        edge dragged, where its new corner is (`gesture_settled()`)."""
        view = self.editor.view
        part: str
        for part in ("Corner V1", "Edge V2-V3"):
            spot: tuple[float, float] | None = view.part_point(part)
            assert spot is not None, part
            start: QPoint = view.mapFromScene(QPointF(*spot))
            self.drag(start, start + QPoint(37, 23))
        self.recorder.finish()
        recording: Recording = load(self.path)
        steps: list[dict[str, object]] = [
            step.arguments for step in recording.steps
        ]
        self.assertEqual(
            [step["grab"] for step in steps], ["Corner V1", "Edge V2-V3"]
        )
        self.assertEqual(steps[0]["drop"], steps[0]["lands"])
        newest: tuple[float, float] = view.shown_drawing().points[-1]
        self.assertEqual(steps[1]["drop"], spot_text(newest))

    def test_unnamed_press(self) -> None:
        """A press grabbing nothing named (a subclass's own circle) is
        a `click` or `drag` step naming its point, as before
        gestures."""
        port = self.editor.view.viewport()
        middle: QPoint = port.rect().center()
        with mock.patch.object(
            self.editor.view, "part_point", return_value=None
        ):
            QTest.mouseClick(port, Qt.MouseButton.LeftButton, pos=middle)
            qt_app.process_events()
            self.drag(middle, middle + QPoint(40, 0))
        self.recorder.finish()
        recording: Recording = load(self.path)
        self.assertEqual(
            [step.call for step in recording.steps], ["click", "drag"]
        )
        target: object = recording.steps[0].arguments["target"]
        self.assertTrue(str(target).startswith("("), target)

    def drag(self, start: QPoint, end: QPoint) -> None:
        """Drag the left button in the view from `start` to `end`.

        Arguments:
        * `start` (`QPoint`): The press, in the viewport.
        * `end` (`QPoint`): The release.
        """
        port = self.editor.view.viewport()
        QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(port, (start + end) / 2)
        QTest.mouseMove(port, end)
        QTest.mouseRelease(port, Qt.MouseButton.LeftButton, pos=end)
        qt_app.process_events()


if __name__ == "__main__":
    unittest.main()
