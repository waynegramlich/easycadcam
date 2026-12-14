"""Tests of `layeredtree.gui.diagram_editor`, driven through its MCP
calls (`layeredtree.gui.editor_exposed`, `T.ge~4` #S4); in
`layeredtree`'s own Qt tests since #m67."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainterPath
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QGraphicsEllipseItem, QToolButton, QWidget

from layeredtree import kept_tabs
from layeredtree.drawing.diagram_file import (
    diagram_from_text,
)
from layeredtree.drawing.diagram_svg import label_box
from layeredtree.drawing.geometry_file import Polygon
from layeredtree.drawing.looks import (
    Heads,
    LineStyle,
)
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import editor_exposed
from layeredtree.gui.diagram_editor import (
    open_diagram,
)
from layeredtree.gui.geometry_editor import (
    ALWAYS_WORDS,
    BUTTON_TABS,
    EDGE_REACH,
    LOOK_ONLY_MESSAGE,
    POLYGON,
    SQUARE_PIXELS,
    CornerCircle,
    EdgeHandle,
    GeometryEditor,
    GeometryView,
    LookHandle,
    MiddleCircle,
    arrowhead,
    segment_distance,
)
from layeredtree.gui.theme import colors
from layeredtree.gui.tree import DIRECTORY, FILE, Node, shop_children
from layeredtree.gui.views import diagrams_place, new_diagram
from layeredtree.overrides import override
from layeredtree.tab_policy import ALWAYS_ONE
from layeredtree.tests import qt_app


def click_at(handle: str, x: float, y: float) -> str:
    """Click the drawing's point (`x`, `y`) over MCP (`T.ge~4` #m72)."""
    return editor_exposed.click(handle, f"({x!r}, {y!r})")


def drag_at(
    handle: str, x: float, y: float, *, to_x: float, to_y: float
) -> str:
    """Drag the drawing's point (`x`, `y`) to (`to_x`, `to_y`) over
    MCP (`T.ge~4` #m72)."""
    return editor_exposed.drag(
        handle, f"({x!r}, {y!r})", to=f"({to_x!r}, {to_y!r})"
    )


class DiagramEditorTest(unittest.TestCase):
    """Drawing a diagram: every change saved with its `.svg`."""

    @override
    def setUp(self) -> None:
        """An editor on a new file in a scratch directory."""
        self.addCleanup(qt_app.close_every_window)
        # Removed by `addCleanup()`, as `setUp()` can not use `with`.
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.path: Path = Path(scratch.name) / "layers.diagram.toml"
        self.editor: GeometryEditor = open_diagram(self.path)
        self.editor.show()
        qt_app.process_events()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        self.assertIn(self.handle, editor_exposed.editors())

    def press(self, word: str) -> str:
        """Press a button.

        Arguments:
        * `word` (`str`): Its word.

        Returns:
        * (`str`): The editor's state after.
        """
        return editor_exposed.button(self.handle, word)

    def test_box_saved(self) -> None:
        """[New Box] adds a chosen box, saved with its `.svg`; its ink,
        fill and line follow the buttons; [Undo] takes it back."""
        state: str = self.press("New Box")
        self.assertIn("chosen: polygon 1", state)
        self.assertTrue(self.path.with_name("layers.svg").is_file())
        self.press("Ink Blue")
        self.press("Fill Blue")
        self.press("Line")
        self.press("Width +")
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.styles[0].stroke, "#1f5fbf")
        self.assertEqual(saved.styles[0].fill, "#dce8ff")
        self.assertEqual(saved.styles[0].line, LineStyle.DASHED)
        self.assertAlmostEqual(saved.styles[0].width, 1.25)
        self.assertIn("#dce8ff", self.path.with_name("layers.svg").read_text())
        for _ in range(5):
            self.press("Undo")
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.polygons, [])
        self.press("Redo")
        self.assertEqual(len(self.editor.drawing.polygons), 1)

    def test_label_and_arrow(self) -> None:
        """A label takes the field's text, grows and leans; an arrow's
        heads cycle; [Fill] is refused for a label, saying why."""
        editor_exposed.label(self.handle, "Ignored")
        self.assertIn("Choose a label first.", self.press("Fit"))
        self.editor.text.setText("Tree")
        self.press("New Label")
        self.press("Font +")
        self.press("Italic")
        state: str = editor_exposed.label(self.handle, "Layers")
        self.assertIn('text = "Layers"', state)
        self.assertIn("slant = 0.2", state)
        self.assertIn("height = 1.25", state)
        self.assertIn("Only a box or circle", self.press("Fill Red"))
        self.press("New Arrow")
        self.press("Heads")
        self.assertEqual(self.editor.drawing.arrows[0].heads, Heads.BOTH)

    def test_choose_and_drag(self) -> None:
        """A click chooses what is there; a drag of a box moves its
        corners, snapped; a drag of empty space chooses nothing."""
        self.press("New Box")
        x: float
        y: float
        x, y = self.editor.view.middle()
        click_at(self.handle, x + 50.0, y + 50.0)
        self.assertIsNone(self.editor.view.chosen)
        click_at(self.handle, x + 0.3, y + 0.2)
        self.assertEqual(self.editor.view.chosen, ("polygon", 0))
        before: list[tuple[float, float]] = list(self.editor.drawing.points)
        drag_at(self.handle, x + 0.3, y + 0.2, to_x=x + 3.3, to_y=y + 1.2)
        after: list[tuple[float, float]] = self.editor.drawing.points
        self.assertAlmostEqual(after[0][0] - before[0][0], 3.0)
        self.assertAlmostEqual(after[0][1] - before[0][1], 1.0)
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.points, after)
        self.press("Delete")
        self.assertEqual(self.editor.drawing.points, [])

    def test_middle_circle(self) -> None:
        """A box's middle circle (`T.ge~4` #m64, #m68) sits in its
        middle, on top there; a drag of it moves the whole box as one
        change; [Middles] hides it."""
        self.press("New Box")
        view = self.editor.view
        self.assertEqual(len(view.middle_circles), 1)
        circle: MiddleCircle = view.middle_circles[0]
        self.assertTrue(circle.isVisible())
        x: float
        y: float
        x, y = view.middle()
        self.assertAlmostEqual(circle.pos().x(), x, places=3)
        self.assertAlmostEqual(circle.pos().y(), y, places=3)
        spot: QPoint = view.mapFromScene(circle.pos())
        self.assertIsInstance(view.itemAt(spot), MiddleCircle)
        before: list[tuple[float, float]] = list(view.drawing.points)
        drag_at(self.handle, x, y, to_x=x + 2.0, to_y=y)
        self.assertEqual(
            view.drawing.points, [(px + 2.0, py) for px, py in before]
        )
        self.assertAlmostEqual(circle.pos().x(), x + 2.0, places=3)
        self.press("Undo")
        self.assertEqual(view.drawing.points, before)
        self.press("Middles")
        self.assertFalse(view.middle_circles[0].isVisible())

    def test_carried(self) -> None:
        """[New Label] on a chosen box writes in it (`T.ge~4` #m51); an
        arrow's end dropped on the box is on it (#m50); a drag of the
        box takes both along, and an end dragged off lets go."""
        self.press("New Box")
        view = self.editor.view
        x: float
        y: float
        x, y = view.middle()
        self.press("New Label")
        label = view.drawing.labels[0]
        self.assertEqual(label.inside, view.drawing.polygons[0].name)
        self.assertEqual(label.at, (x, y))
        self.press("New Arrow")
        arrow = view.drawing.arrows[0]
        drag_at(self.handle, *arrow.start, to_x=x - 5.0, to_y=y)
        start: tuple[float, float] = arrow.start
        self.assertEqual(start, (x - 5.0, y))
        drag_at(self.handle, *arrow.end, to_x=x + 1.0, to_y=y + 0.5)
        self.assertEqual(arrow.end_on, view.drawing.polygons[0].name)
        self.assertEqual(arrow.start_on, "")
        dropped: tuple[float, float] = arrow.end

        # Empty space lets the arrow go, so the box moves alone.
        click_at(self.handle, x + 50.0, y + 50.0)
        middle = view.middle_circles[0].pos()
        drag_at(self.handle, middle.x(), middle.y(), to_x=x + 3.0, to_y=y)
        self.assertEqual(label.at, (x + 3.0, y))
        moved: tuple[float, float] = (dropped[0] + 3.0, dropped[1])
        self.assertEqual(arrow.end, moved)
        self.assertEqual(arrow.start, start)
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.arrows[0].end, moved)
        click_at(self.handle, x + 50.0, y + 50.0)
        drag_at(self.handle, *moved, to_x=x + 9.0, to_y=y + 5.0)
        self.assertEqual(arrow.end_on, "")
        click_at(self.handle, x + 50.0, y + 50.0)

        # The label, by the right end of its text (its middle is the
        # box's circle's), dragged out of the box lets go too.
        high: tuple[float, float] = label_box(label)[1]
        grip: tuple[float, float] = (high[0] - 0.1, label.at[1])
        drag_at(self.handle, *grip, to_x=grip[0] + 8.0, to_y=grip[1] + 6.0)
        self.assertEqual(view.chosen, ("label", 0))
        self.assertEqual(label.inside, "")

    def test_middles_chosen_together(self) -> None:
        """Each box's middle circle clicked adds its box to what is
        chosen; a drag of one moves them all; one clicked again, not
        dragged, is let go (`T.ge~4` #q52, #o98c)."""
        view = self.editor.view
        self.press("New Box")
        x: float
        y: float
        x, y = view.middle()
        drag_at(self.handle, x, y, to_x=x - 6.0, to_y=y)
        self.press("New Box")
        click_at(self.handle, x + 50.0, y + 50.0)
        first: QPointF = view.middle_circles[0].pos()
        second: QPointF = view.middle_circles[1].pos()
        click_at(self.handle, first.x(), first.y())
        click_at(self.handle, second.x(), second.y())
        self.assertEqual(
            view.everything_chosen(), [("polygon", 0), ("polygon", 1)]
        )
        before: list[tuple[float, float]] = list(view.drawing.points)
        drag_at(
            self.handle,
            second.x(),
            second.y(),
            to_x=second.x(),
            to_y=second.y() + 2.0,
        )
        self.assertEqual(
            view.drawing.points, [(px, py + 2.0) for px, py in before]
        )
        self.assertEqual(len(view.everything_chosen()), 2)
        moved: QPointF = view.middle_circles[0].pos()
        click_at(self.handle, moved.x(), moved.y())
        self.assertEqual(view.everything_chosen(), [("polygon", 1)])

    def test_arrow_end_adds(self) -> None:
        """An arrow's end pressed adds its arrow to what is chosen; a
        drag moves that end alone; pressed again, undragged, the arrow
        is let go (`T.ge~4` #q52)."""
        view = self.editor.view
        self.press("New Box")
        self.press("New Arrow")
        arrow = view.drawing.arrows[0]
        x: float
        y: float
        x, y = view.middle()
        click_at(self.handle, x + 50.0, y + 50.0)
        middle: QPointF = view.middle_circles[0].pos()
        click_at(self.handle, middle.x(), middle.y())
        start: tuple[float, float] = arrow.start
        end: tuple[float, float] = arrow.end
        drag_at(self.handle, *end, to_x=end[0] + 1.0, to_y=end[1] + 1.0)
        self.assertEqual(
            view.everything_chosen(), [("polygon", 0), ("arrow", 0)]
        )
        self.assertEqual(arrow.start, start)
        self.assertEqual(arrow.end, (end[0] + 1.0, end[1] + 1.0))
        click_at(self.handle, *arrow.end)
        self.assertEqual(view.everything_chosen(), [("polygon", 0)])

    def test_label_drags_chosen(self) -> None:
        """A label's circle adds it to what is chosen; dragged, all
        that is chosen moves (`T.ge~4` #q52)."""
        view = self.editor.view
        self.press("New Circle")
        self.editor.text.setText("Note")
        click_at(self.handle, *view.middle())
        x: float
        y: float
        x, y = view.middle()
        self.press("New Label")
        label = view.drawing.labels[0]
        label.at = (x + 6.0, y)
        label.inside = ""
        view.refresh()
        click_at(self.handle, x + 50.0, y + 50.0)
        click_at(self.handle, x + 0.5, y)
        circle_before: list[tuple[float, float]] = list(view.drawing.points)
        handle: LookHandle = next(
            item
            for item in view.look_handles
            if item.kind == "middle" and item.index == 0
        )
        self.assertIs(view.itemAt(view.mapFromScene(handle.pos())), handle)
        drag_at(self.handle, *label.at, to_x=label.at[0], to_y=y + 3.0)
        self.assertEqual(label.at, (x + 6.0, y + 3.0))
        self.assertEqual(
            view.drawing.points, [(px, py + 3.0) for px, py in circle_before]
        )

    def test_several_chosen(self) -> None:
        """Every click adds to what is chosen, and a click on one chosen
        takes it away (`T.ge~4` #m52, #m80); empty space chooses
        nothing, but a Shift slip there keeps it; a drag moves them all,
        a look and [Delete] act on all."""
        self.press("New Box")
        view = self.editor.view
        x: float
        y: float
        x, y = view.middle()
        drag_at(self.handle, x, y, to_x=x - 6.0, to_y=y)
        self.press("New Circle")
        box: list[tuple[float, float]] = list(view.drawing.points[:4])
        self.click(x + 5.0, y + 5.0)
        self.assertEqual(view.everything_chosen(), [])
        self.click(x - 5.5, y + 0.5)
        self.click(x + 0.5, y)
        self.assertEqual(
            view.everything_chosen(), [("polygon", 0), ("circle", 0)]
        )
        self.click(x + 5.0, y + 5.0, shift=True)
        self.assertEqual(len(view.everything_chosen()), 2)
        self.click(x + 0.5, y)
        self.assertEqual(view.everything_chosen(), [("polygon", 0)])
        self.click(x + 0.5, y, shift=True)
        self.assertEqual(
            view.everything_chosen(), [("polygon", 0), ("circle", 0)]
        )
        drag_at(self.handle, x + 0.5, y, to_x=x + 2.5, to_y=y)
        self.assertEqual(
            view.drawing.points[:4], [(px + 2.0, py) for px, py in box]
        )
        self.press("Ink Red")
        self.assertEqual(
            [style.stroke for style in view.drawing.styles], ["#c0392b"] * 2
        )
        self.press("Delete")
        self.assertEqual(view.drawing.polygons, [])
        self.assertEqual(view.drawing.circles, [])
        self.press("Undo")
        self.assertEqual(len(view.drawing.polygons), 1)

    def test_duplicate(self) -> None:
        """[Duplicate] (`T.ge~4` #m53) copies what is chosen a step
        right and down, its look too, and chooses the copy; [Undo]
        takes it back."""
        self.press("New Box")
        self.press("Ink Red")
        view = self.editor.view
        before: list[tuple[float, float]] = list(view.drawing.points)
        self.press("Duplicate")
        self.assertEqual(len(view.drawing.polygons), 2)
        self.assertEqual(view.chosen, ("polygon", 1))
        self.assertEqual(
            view.drawing.points[4:],
            [(px + 1.0, py - 1.0) for px, py in before],
        )
        self.assertEqual(
            view.drawing.look_of(view.drawing.polygons[1].name).stroke,
            "#c0392b",
        )
        self.press("Undo")
        self.assertEqual(len(view.drawing.polygons), 1)

    def test_keys(self) -> None:
        """While the drawing has the focus (`T.ge~4` #m54): an arrow key
        moves what is chosen a grid step, Ctrl+D duplicates, Ctrl+Z
        undoes, Escape chooses nothing, Delete deletes."""
        self.press("New Box")
        view = self.editor.view
        view.setFocus()
        before: list[tuple[float, float]] = list(view.drawing.points)
        step: float = view.step()
        QTest.keyClick(view, Qt.Key.Key_Right)
        self.assertEqual(
            view.drawing.points, [(px + step, py) for px, py in before]
        )
        QTest.keyClick(view, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(view.drawing.polygons), 2)
        QTest.keyClick(view, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(view.drawing.polygons), 1)
        view.choose(("polygon", 0))
        QTest.keyClick(view, Qt.Key.Key_Escape)
        self.assertIsNone(view.chosen)
        view.choose(("polygon", 0))
        QTest.keyClick(view, Qt.Key.Key_Delete)
        self.assertEqual(view.drawing.polygons, [])

    def click(self, x: float, y: float, *, shift: bool = False) -> None:
        """Click a point of the drawing, Shift held or not.

        Arguments:
        * `x` (`float`): Its X, in grid steps.
        * `y` (`float`): Its Y.
        * `shift` (`bool`): Whether Shift is held.
        """
        view = self.editor.view
        QTest.mouseClick(
            view.viewport(),
            Qt.MouseButton.LeftButton,
            (
                Qt.KeyboardModifier.ShiftModifier
                if shift
                else Qt.KeyboardModifier.NoModifier
            ),
            view.mapFromScene(QPointF(x, y)),
        )

    def test_rounded(self) -> None:
        """[Rounded] (`T.ge~4` #m55) rounds a chosen box's corners more
        each press, then sharp again; with no box chosen it says so."""
        self.assertIn("Choose a box first.", self.press("Rounded"))
        self.press("New Box")
        view = self.editor.view
        name: str = view.drawing.polygons[0].name
        found: list[float] = []
        for _press in range(4):
            self.press("Rounded")
            found.append(view.drawing.look_of(name).rounding)
        self.assertEqual(found, [0.25, 0.5, 1.0, 0.0])

    def test_corner_handle(self) -> None:
        """A drag of a corner's circle moves that corner alone."""
        self.press("New Box")
        corner: tuple[float, float] = self.editor.drawing.points[0]
        others: list[tuple[float, float]] = self.editor.drawing.points[1:]
        drag_at(
            self.handle,
            corner[0],
            corner[1],
            to_x=corner[0] - 1.0,
            to_y=corner[1] - 1.0,
        )
        self.assertEqual(
            self.editor.drawing.points[0], (corner[0] - 1.0, corner[1] - 1.0)
        )
        self.assertEqual(self.editor.drawing.points[1:], others)
        self.press("Undo")
        self.assertEqual(self.editor.drawing.points[0], corner)

    def test_edge_pull(self) -> None:
        """A drag of an edge's handle pulls a new corner out of it, one
        change; a click on it selects the edge (`T.ge~4` #m48b)."""
        self.press("New Box")
        first: tuple[float, float] = self.editor.drawing.points[0]
        second: tuple[float, float] = self.editor.drawing.points[1]
        middle: tuple[float, float] = (
            (first[0] + second[0]) / 2.0,
            (first[1] + second[1]) / 2.0,
        )
        click_at(self.handle, *middle)
        self.assertEqual(self.editor.view.chosen_edges, [(0, 1)])
        drag_at(
            self.handle,
            *middle,
            to_x=middle[0],
            to_y=middle[1] - 1.0,
        )
        self.assertEqual(len(self.editor.drawing.points), 5)
        self.assertEqual(
            self.editor.drawing.points[4], (middle[0], middle[1] - 1.0)
        )
        self.assertEqual(
            self.editor.drawing.polygons[0].vertices[1],
            self.editor.drawing.names[4],
        )
        self.assertIn("V5", self.path.read_text(encoding="utf-8"))
        self.press("Undo")
        self.assertEqual(len(self.editor.drawing.points), 4)

    def test_removal_problem(self) -> None:
        """A corner two polygons share, or one leaving a polygon too
        few, may not be deleted, saying why."""
        self.press("New Box")
        view = self.editor.view
        self.assertIn("needs at least 3", view.removal_problem([0, 1]))
        self.assertEqual(view.removal_problem([0]), "")
        self.editor.drawing.polygons.append(
            Polygon("P2", list(self.editor.drawing.names[:3]))
        )
        self.assertIn("shared corner", view.removal_problem([0]))

    def test_names(self) -> None:
        """[Names] writes the corners' names; a clicked corner's name
        shows in the vertex field, and is renamed there (one change),
        a bad name refused, saying why (`T.ge~4` #m48h, #m48i)."""
        self.press("New Box")
        self.press("Names")
        self.assertTrue(self.editor.view.names_shown)
        corner: tuple[float, float] = self.editor.drawing.points[0]
        click_at(self.handle, *corner)
        self.assertEqual(self.editor.vertex_name.text(), "V1")
        self.editor.vertex_name.setText("Top")
        self.editor.vertex_name.returnPressed.emit()
        self.assertEqual(self.editor.drawing.names[0], "Top")
        self.assertIn('"Top"', self.path.read_text(encoding="utf-8"))
        self.editor.vertex_name.setText("2bad")
        self.editor.vertex_name.returnPressed.emit()
        self.assertIn("is not a vertex name", self.editor.status.text())
        self.press("Undo")
        self.assertEqual(self.editor.drawing.names[0], "V1")

    def test_read_only(self) -> None:
        """Read only, the changing buttons are greyed and a drag goes
        nowhere."""
        self.press("New Box")
        self.editor.set_read_only(True)
        self.assertFalse(self.editor.buttons["New Box"].isEnabled())
        self.assertTrue(self.editor.buttons["Fit"].isEnabled())
        x: float
        y: float
        x, y = self.editor.view.middle()
        before: list[tuple[float, float]] = list(self.editor.drawing.points)
        drag_at(self.handle, x, y, to_x=x + 2.0, to_y=y)
        self.assertEqual(self.editor.drawing.points, before)
        corner: tuple[float, float] = before[0]
        drag_at(self.handle, *corner, to_x=corner[0] - 2.0, to_y=corner[1])
        self.assertEqual(self.editor.drawing.points, before)
        self.assertIn("read only", self.editor.status.text())
        self.assertIn("read only: yes", editor_exposed.state(self.handle))
        with self.assertRaises(ExposedError):
            self.press("New Box")


class RubberBandTest(unittest.TestCase):
    """An arrow's end on a box's edge rides with the box, as a rubber
    band, and stays on it (`T.ge~4` #q50, #o98a)."""

    @override
    def setUp(self) -> None:
        """A box, and an arrow drawn from its right edge, on nothing."""
        self.addCleanup(qt_app.close_every_window)
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.path: Path = Path(scratch.name) / "a.diagram.toml"
        self.editor: GeometryEditor = open_diagram(self.path)
        self.editor.show()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")
        self.view: GeometryView = self.editor.view
        xs: list[float] = [point[0] for point in self.view.drawing.points]
        ys: list[float] = [point[1] for point in self.view.drawing.points]
        self.right: float = max(xs)
        self.mid_y: float = (min(ys) + max(ys)) / 2.0
        editor_exposed.button(self.handle, "New Arrow")
        self.arrow = self.view.drawing.arrows[0]
        self.arrow.start = (self.right, self.mid_y)
        self.arrow.end = (self.right + 6.0, self.mid_y)
        self.arrow.start_on = ""
        self.arrow.end_on = ""
        self.view.refresh()
        x: float
        y: float
        x, y = self.view.middle()
        click_at(self.handle, x + 50.0, y + 50.0)

    def drag_box(self, dx: float, dy: float) -> None:
        """Drag the box by its middle circle."""
        middle: QPointF = self.view.middle_circles[0].pos()
        drag_at(
            self.handle,
            middle.x(),
            middle.y(),
            to_x=middle.x() + dx,
            to_y=middle.y() + dy,
        )

    def test_edge_end_rides(self) -> None:
        """The start on the edge moves with the box; the far end
        stays; the start is on the box from then on, saved."""
        start: tuple[float, float] = self.arrow.start
        end: tuple[float, float] = self.arrow.end
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start, (start[0], start[1] + 2.0))
        self.assertEqual(self.arrow.end, end)
        box: str = self.view.drawing.polygons[0].name
        self.assertEqual(self.arrow.start_on, box)
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.arrows[0].start_on, box)

    def test_near_edge(self) -> None:
        """An end just off the edge rides too; one farther stays."""
        self.arrow.start = (self.right + EDGE_REACH / 2.0, self.mid_y)
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start[1], self.mid_y + 2.0)
        self.assertLessEqual(EDGE_REACH, 0.3)
        self.arrow.start = (self.right + 0.5, self.mid_y + 2.0)
        self.arrow.start_on = ""
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start[1], self.mid_y + 2.0)

    def test_dropped_on_edge(self) -> None:
        """Either end dropped on the edge is on the box."""
        far: tuple[float, float] = self.arrow.end
        drag_at(self.handle, *far, to_x=self.right, to_y=self.mid_y + 0.5)
        box: str = self.view.drawing.polygons[0].name
        self.assertEqual(self.arrow.end_on, box)
        self.assertEqual(self.arrow.start_on, box)

    def test_already_on_another(self) -> None:
        """An end on another shape stays on it."""
        self.arrow.start_on = "elsewhere"
        start: tuple[float, float] = self.arrow.start
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start, start)
        self.assertEqual(self.arrow.start_on, "elsewhere")

    def test_chosen_arrow_moves_once(self) -> None:
        """An arrow chosen with the box moves with the choice, once."""
        middle: QPointF = self.view.middle_circles[0].pos()
        click_at(self.handle, middle.x(), middle.y())
        mid: tuple[float, float] = (
            (self.arrow.start[0] + self.arrow.end[0]) / 2.0,
            self.mid_y,
        )
        click_at(self.handle, *mid)
        self.assertEqual(len(self.view.everything_chosen()), 2)
        start: tuple[float, float] = self.arrow.start
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start, (start[0], start[1] + 2.0))

    def test_circle_edge(self) -> None:
        """An end on a circle's edge rides with the circle."""
        editor_exposed.button(self.handle, "New Circle")
        circle = self.view.drawing.circles[0]
        cx: float = self.right + 10.0
        cy: float = self.mid_y + 10.0
        radius: float = float(circle.diameter) / 2.0
        self.view.drawing.points[
            self.view.drawing.names.index(circle.center)
        ] = (cx, cy)
        self.arrow.start = (cx, cy - radius - 8.0)
        self.arrow.end = (cx, cy - radius)
        self.view.refresh()
        click_at(self.handle, cx + 50.0, cy + 50.0)
        grip: tuple[float, float] = (cx, cy + radius / 2.0)
        click_at(self.handle, *grip)
        self.assertEqual(self.view.everything_chosen(), [("circle", 0)])
        drag_at(self.handle, *grip, to_x=grip[0], to_y=grip[1] + 1.0)
        self.assertEqual(self.arrow.end, (cx, cy - radius + 1.0))
        self.assertEqual(self.arrow.start, (cx, cy - radius - 8.0))
        self.assertEqual(self.arrow.end_on, circle.name)

    def test_closing_edge(self) -> None:
        """An end on the edge from the last corner back to the first
        rides too."""
        loop: list[int] = self.view.drawing.loops()[0]
        last: tuple[float, float] = self.view.drawing.points[loop[-1]]
        first: tuple[float, float] = self.view.drawing.points[loop[0]]
        self.arrow.start = (
            (last[0] + first[0]) / 2.0,
            (last[1] + first[1]) / 2.0,
        )
        start: tuple[float, float] = self.arrow.start
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start, (start[0], start[1] + 2.0))

    def line_handle(self) -> LookHandle:
        """Return the arrow's middle circle, checked to be on top."""
        handle: LookHandle = next(
            item for item in self.view.look_handles if item.kind == "line"
        )
        self.assertIs(
            self.view.itemAt(self.view.mapFromScene(handle.pos())), handle
        )
        return handle

    def test_arrow_middle(self) -> None:
        """The arrow's middle circle, smaller, grabs the whole arrow:
        its ends leave the box and land where dropped (`T.ge~4` #q51);
        a click chooses it, a second lets it go."""
        box: str = self.view.drawing.polygons[0].name
        self.arrow.start_on = box
        handle: LookHandle = self.line_handle()
        self.assertLess(handle.rect().width(), SQUARE_PIXELS)
        start: tuple[float, float] = self.arrow.start
        end: tuple[float, float] = self.arrow.end
        self.assertEqual(
            (handle.pos().x(), handle.pos().y()),
            ((start[0] + end[0]) / 2.0, start[1]),
        )
        at: QPointF = handle.pos()
        drag_at(self.handle, at.x(), at.y(), to_x=at.x() + 3.0, to_y=at.y())
        self.assertEqual(self.arrow.start, (start[0] + 3.0, start[1]))
        self.assertEqual(self.arrow.end, (end[0] + 3.0, end[1]))
        self.assertEqual(self.arrow.start_on, "")
        self.assertEqual(self.view.everything_chosen(), [("arrow", 0)])
        at = self.line_handle().pos()
        drag_at(self.handle, at.x(), at.y(), to_x=at.x() - 3.0, to_y=at.y())
        self.assertEqual(self.arrow.start_on, box)
        self.assertEqual(self.arrow.end_on, "")
        at = self.line_handle().pos()
        click_at(self.handle, at.x(), at.y())
        self.assertEqual(self.view.everything_chosen(), [])
        click_at(self.handle, at.x(), at.y())
        self.assertEqual(self.view.everything_chosen(), [("arrow", 0)])
        self.assertEqual(
            self.view.circle_look(self.line_handle()),
            (colors().handle, True),
        )

    def test_segment_distance(self) -> None:
        """The distance to a segment: across it, or to its nearer end."""
        cases: list[tuple[tuple[float, float], float]] = [
            ((1.0, 1.0), 1.0),
            ((-3.0, 0.0), 3.0),
            ((5.0, 4.0), 5.0),
            ((2.0, 0.0), 0.0),
        ]
        point: tuple[float, float]
        far: float
        for point, far in cases:
            with self.subTest(point=point):
                self.assertAlmostEqual(
                    segment_distance(point, (0.0, 0.0), (2.0, 0.0)), far
                )
        self.assertAlmostEqual(
            segment_distance((3.0, 4.0), (0.0, 0.0), (0.0, 0.0)), 5.0
        )


class ContentsTest(unittest.TestCase):
    """A shape's ⊕ takes everything inside it (`T.ge~4` #q83): the
    shapes wholly inside, the labels and arrows' ends on it."""

    @override
    def setUp(self) -> None:
        """An outer box holding an inner box with a label, a label of
        its own; a third box half in it; a label well outside."""
        self.addCleanup(qt_app.close_every_window)
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.path: Path = Path(scratch.name) / "a.diagram.toml"
        self.editor: GeometryEditor = open_diagram(self.path)
        self.editor.show()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        self.view: GeometryView = self.editor.view
        x: float
        y: float
        x, y = self.view.middle()
        self.origin: tuple[float, float] = (x, y)
        for _ in range(3):
            editor_exposed.button(self.handle, "New Box")
        self.box(0, (0.0, 0.0), (10.0, 6.0))
        self.box(1, (1.0, 1.0), (3.0, 3.0))
        self.box(2, (9.0, 1.0), (12.0, 3.0))
        self.editor.text.setText("Note")
        for _ in range(3):
            editor_exposed.button(self.handle, "New Label")
        spots: list[tuple[float, float]] = [
            (2.5, 2.5),
            (8.0, 4.0),
            (20.0, 3.0),
        ]
        spot: tuple[float, float]
        for label, spot in zip(self.view.drawing.labels, spots, strict=True):
            label.at = (x + spot[0], y + spot[1])
            label.inside = ""
        self.view.refresh()
        click_at(self.handle, x + 40.0, y + 40.0)

    def box(
        self, index: int, low: tuple[float, float], high: tuple[float, float]
    ) -> None:
        """Make a box a rectangle, from the origin."""
        x: float
        y: float
        x, y = self.origin
        corners: list[tuple[float, float]] = [
            (x + low[0], y + low[1]),
            (x + high[0], y + low[1]),
            (x + high[0], y + high[1]),
            (x + low[0], y + high[1]),
        ]
        names: list[str] = self.view.drawing.polygons[index].vertices
        name: str
        corner: tuple[float, float]
        for name, corner in zip(names, corners, strict=True):
            self.view.drawing.points[self.view.drawing.names.index(name)] = (
                corner
            )

    def corners(self, index: int) -> list[tuple[float, float]]:
        """Return a box's corners."""
        return [
            self.view.drawing.points[self.view.drawing.names.index(name)]
            for name in self.view.drawing.polygons[index].vertices
        ]

    def test_everything_inside(self) -> None:
        """Dragged by its ⊕, the outer box takes the inner box and both
        labels, each now on its box, saved; the box half in it and the
        label outside stay."""
        inner: list[tuple[float, float]] = self.corners(1)
        half: list[tuple[float, float]] = self.corners(2)
        labels: list[tuple[float, float]] = [
            label.at for label in self.view.drawing.labels
        ]
        middle: QPointF = self.view.middle_circles[0].pos()
        drag_at(
            self.handle,
            middle.x(),
            middle.y(),
            to_x=middle.x(),
            to_y=middle.y() + 20.0,
        )
        self.assertEqual(self.corners(1), [(x, y + 20.0) for x, y in inner])
        self.assertEqual(self.corners(2), half)
        moved: list[tuple[float, float]] = [
            label.at for label in self.view.drawing.labels
        ]
        self.assertEqual(
            moved,
            [
                (labels[0][0], labels[0][1] + 20.0),
                (labels[1][0], labels[1][1] + 20.0),
                labels[2],
            ],
        )
        names: list[str] = [
            polygon.name for polygon in self.view.drawing.polygons
        ]
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(
            [label.inside for label in saved.labels],
            [names[1], names[0], ""],
        )

    def test_circle_inside(self) -> None:
        """A circle wholly inside goes too; one reaching out stays."""
        x: float
        y: float
        x, y = self.origin
        editor_exposed.button(self.handle, "New Circle")
        editor_exposed.button(self.handle, "New Circle")
        circles = self.view.drawing.circles
        centers: list[tuple[float, float]] = [(x + 6.0, y + 2.0), (x, y)]
        for circle, center in zip(circles, centers, strict=True):
            circle.diameter = "2"
            self.view.drawing.points[
                self.view.drawing.names.index(circle.center)
            ] = center
        self.view.refresh()
        click_at(self.handle, x + 40.0, y + 40.0)
        middle: QPointF = self.view.middle_circles[0].pos()
        drag_at(
            self.handle,
            middle.x(),
            middle.y(),
            to_x=middle.x() + 20.0,
            to_y=middle.y(),
        )
        moved: list[tuple[float, float]] = [
            self.view.drawing.points[self.view.drawing.names.index(c.center)]
            for c in circles
        ]
        self.assertEqual(moved, [(x + 26.0, y + 2.0), (x, y)])

    def test_circles_reaching_out(self) -> None:
        """A circle reaching out of the box on any one side stays."""
        x: float
        y: float
        x, y = self.origin
        centers: list[tuple[float, float]] = [
            (x + 0.5, y + 3.0),
            (x + 9.5, y + 4.5),
            (x + 5.0, y + 0.5),
            (x + 5.0, y + 5.5),
        ]
        for _ in centers:
            editor_exposed.button(self.handle, "New Circle")
        circles = self.view.drawing.circles
        for circle, center in zip(circles, centers, strict=True):
            circle.diameter = "2"
            self.view.drawing.points[
                self.view.drawing.names.index(circle.center)
            ] = center
        self.view.refresh()
        click_at(self.handle, x + 40.0, y + 40.0)
        self.assertEqual(
            self.view.shapes_inside([self.view.drawing.polygons[0].name]),
            [(POLYGON, 1)],
        )

    def test_circle_holds(self) -> None:
        """A circle dragged takes the box inside it."""
        x: float
        y: float
        x, y = self.origin
        editor_exposed.button(self.handle, "New Circle")
        circle = self.view.drawing.circles[0]
        circle.diameter = "8"
        self.view.drawing.points[
            self.view.drawing.names.index(circle.center)
        ] = (x + 30.0, y + 3.0)
        self.box(2, (29.0, 2.0), (31.0, 4.0))
        self.view.refresh()
        click_at(self.handle, x + 40.0, y + 40.0)
        drag_at(self.handle, x + 27.0, y + 3.0, to_x=x + 27.0, to_y=y + 13.0)
        self.assertEqual(
            self.corners(2),
            [
                (x + 29.0, y + 12.0),
                (x + 31.0, y + 12.0),
                (x + 31.0, y + 14.0),
                (x + 29.0, y + 14.0),
            ],
        )

    def test_on_another_stays(self) -> None:
        """A label on a shape that stays, though over the moving box,
        stays on it."""
        x: float
        y: float
        x, y = self.origin
        label = self.view.drawing.labels[2]
        label.at = (x + 9.5, y + 2.0)
        label.inside = self.view.drawing.polygons[2].name
        middle: QPointF = self.view.middle_circles[0].pos()
        drag_at(
            self.handle,
            middle.x(),
            middle.y(),
            to_x=middle.x(),
            to_y=middle.y() + 20.0,
        )
        self.assertEqual(label.at, (x + 9.5, y + 2.0))
        self.assertEqual(label.inside, self.view.drawing.polygons[2].name)

    def test_never_swept(self) -> None:
        """What a moving box passes over is not taken along: only what
        was inside at the drag's start."""
        outside = self.view.drawing.labels[2]
        before: tuple[float, float] = outside.at
        middle: QPointF = self.view.middle_circles[0].pos()
        self.view.press_thing((POLYGON, 0), middle)
        self.view.drag_chosen(middle + QPointF(15.0, 0.0))
        self.view.drag_chosen(middle + QPointF(30.0, 0.0))
        self.view.after_release()
        self.assertEqual(outside.at, before)
        self.assertEqual(outside.inside, "")
        self.assertEqual(
            self.view.drawing.labels[1].inside,
            self.view.drawing.polygons[0].name,
        )


class ModeTabsTest(unittest.TestCase):
    """The editor's modes as tabs (`T.ge~4` #S3, #q57-#q68)."""

    @override
    def setUp(self) -> None:
        """An editor on a new file, its tabs kept in a scratch file."""
        self.addCleanup(qt_app.close_every_window)
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.top: Path = Path(scratch.name)
        keeping = mock.patch.object(
            kept_tabs, "FILE", self.top / "editor_tabs.toml"
        )
        keeping.start()
        self.addCleanup(keeping.stop)
        self.editor: GeometryEditor = self.opened()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)

    def opened(self) -> GeometryEditor:
        """Return a new editor on the scratch diagram, shown."""
        editor: GeometryEditor = open_diagram(self.top / "a.diagram.toml")
        editor.show()
        qt_app.process_events()
        return editor

    def shown_words(self, editor: GeometryEditor) -> list[str]:
        """Return the words of the buttons the open mode shows."""
        page: QWidget | None = editor.mode_pages.currentWidget()
        assert page is not None
        return [
            button.defaultAction().text()
            for button in page.findChildren(QToolButton)
        ]

    def test_first(self) -> None:
        """The tabs are the modes, [Most Common] open; `state` says
        it."""
        titles: list[str] = [title for title, _words in BUTTON_TABS]
        self.assertEqual(self.editor.mode_tabs.strip.names, titles)
        self.assertEqual(self.editor.mode(), "Most Common")
        self.assertIn("mode: Most Common", editor_exposed.state(self.handle))
        self.assertEqual(
            self.shown_words(self.editor),
            [w for w in BUTTON_TABS[1][1] if w not in ALWAYS_WORDS],
        )

    def test_always_on_tab_line(self) -> None:
        """Undo, Redo, Delete, Fit sit on the tab line, in no mode."""
        word: str
        for word in ALWAYS_WORDS:
            with self.subTest(word=word):
                button: QToolButton = self.editor.buttons[word]
                line: QWidget | None = self.editor.mode_tabs.parentWidget()
                row: QWidget | None = button.parentWidget()
                assert row is not None
                self.assertIs(row.parentWidget(), line)
        every: list[str] = []
        place: int
        for place in range(self.editor.mode_pages.count()):
            self.editor.mode_pages.setCurrentIndex(place)
            every += self.shown_words(self.editor)
        self.assertFalse(set(every) & set(ALWAYS_WORDS))

    def test_editor_tab(self) -> None:
        """MCP `editor_tab` changes the mode and its controls; the
        open one, or an unknown one, is refused."""
        said: str = editor_exposed.editor_tab(self.handle, "View")
        self.assertIn("mode: View", said)
        self.assertEqual(
            self.shown_words(self.editor),
            ["Grid", "Snap", "Names", "Middles"],
        )
        with self.assertRaisesRegex(ExposedError, ALWAYS_ONE):
            editor_exposed.editor_tab(self.handle, "View")
        with self.assertRaisesRegex(ExposedError, "no tab"):
            editor_exposed.editor_tab(self.handle, "Nothing")

    def test_refusal_said(self) -> None:
        """A click on the open tab is said on the status line."""
        self.editor.mode_tabs.click(1)
        self.assertEqual(self.editor.status.text(), ALWAYS_ONE)

    def test_order_kept(self) -> None:
        """A move alone is kept too."""
        self.editor.mode_tabs.drop(1, 7)
        self.editor.close()
        again: GeometryEditor = self.opened()
        self.assertEqual(again.mode_tabs.strip.names[-1], "Most Common")
        self.assertEqual(again.mode(), "Most Common")

    def test_kept(self) -> None:
        """The order and mode come back in the next editor (#q63)."""
        self.editor.mode_tabs.drop(5, 0)
        editor_exposed.editor_tab(self.handle, "Ink")
        self.editor.close()
        again: GeometryEditor = self.opened()
        self.assertEqual(
            again.mode_tabs.strip.names[:3], ["View", "SVG", "Most Common"]
        )
        self.assertEqual(again.mode(), "Ink")
        self.assertEqual(self.shown_words(again), list(BUTTON_TABS[3][1]))


class SvgModeTest(unittest.TestCase):
    """[SVG]: the drawing as its `.svg`, look only (`T.ge~4` #q53)."""

    @override
    def setUp(self) -> None:
        """An editor on a new file with a box."""
        self.addCleanup(qt_app.close_every_window)
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.editor: GeometryEditor = open_diagram(
            Path(scratch.name) / "a.diagram.toml"
        )
        self.editor.show()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")

    def test_svg_shown(self) -> None:
        """[SVG] shows the picture of the drawing's `.svg`, its
        changes greyed; back in a mode, the drawing, changes allowed."""
        loaded: list[bytes] = []
        with mock.patch.object(
            self.editor.picture, "load", side_effect=loaded.append
        ):
            editor_exposed.editor_tab(self.handle, "SVG")
        self.assertEqual(loaded, [self.editor.drawing_svg().encode("utf-8")])
        self.assertIs(self.editor.stack.currentWidget(), self.editor.picture)
        self.assertTrue(self.editor.read_only)
        self.assertFalse(self.editor.button_actions["Delete"].isEnabled())
        self.assertFalse(self.editor.text.isEnabled())
        editor_exposed.editor_tab(self.handle, "Draw")
        self.assertIs(self.editor.stack.currentWidget(), self.editor.view)
        self.assertFalse(self.editor.read_only)
        self.assertTrue(self.editor.button_actions["New Box"].isEnabled())

    def test_press_refused(self) -> None:
        """A press on the picture says, in red, that it only shows."""
        editor_exposed.editor_tab(self.handle, "SVG")
        qt_app.process_events()
        self.assertFalse(self.editor.status.problem)
        QTest.mouseClick(self.editor.picture, Qt.MouseButton.LeftButton)
        self.assertEqual(
            self.editor.status.text(), LOOK_ONLY_MESSAGE.format(mode="SVG")
        )
        self.assertTrue(self.editor.status.problem)

    def test_read_only_kept(self) -> None:
        """A read only drawing stays so out of [SVG]."""
        self.editor.set_read_only(True)
        editor_exposed.editor_tab(self.handle, "SVG")
        editor_exposed.editor_tab(self.handle, "Draw")
        self.assertTrue(self.editor.read_only)
        self.assertFalse(self.editor.button_actions["New Box"].isEnabled())

    def test_kept_shape(self) -> None:
        """The picture keeps the drawing's shape."""
        editor_exposed.editor_tab(self.handle, "SVG")
        self.assertEqual(
            self.editor.picture.renderer().aspectRatioMode(),
            Qt.AspectRatioMode.KeepAspectRatio,
        )


class CircleLookTest(unittest.TestCase):
    """The diagram editor's circles follow `R.ldr` (`T.ge~4`
    #o81-#o93): yellow, hollow, filled when chosen; grey when the
    drawing is read only, saying why, and never chosen."""

    @override
    def setUp(self) -> None:
        """An editor with a new box (four corners, four edges, its
        middle circle), nothing chosen."""
        self.addCleanup(qt_app.close_every_window)
        # Removed by `addCleanup()`, as `setUp()` can not use `with`.
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.editor: GeometryEditor = open_diagram(
            Path(scratch.name) / "look.diagram.toml"
        )
        self.editor.show()
        qt_app.process_events()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")
        self.view: GeometryView = self.editor.view
        self.view.choose(None)
        self.view.clear_selection()
        qt_app.process_events()

    def looks(self) -> list[tuple[str, bool]]:
        """Return every circle's colour and fill, corners first.

        Returns:
        * (`list[tuple[str, bool]]`): Each one's look.
        """
        items: list[QGraphicsEllipseItem] = [
            *self.view.corner_circles,
            *self.view.edge_handles,
            *self.view.middle_circles,
        ]
        found: list[tuple[str, bool]] = []
        item: QGraphicsEllipseItem
        for item in items:
            look: tuple[str, bool] | None = self.view.circle_look(item)
            assert look is not None
            found.append(look)
        return found

    def test_hollow(self) -> None:
        """Nothing chosen: every circle yellow and hollow."""
        self.assertEqual(set(self.looks()), {(colors().handle, False)})

    def test_corner_chosen(self) -> None:
        """A chosen corner's circle is filled, and let go hollow."""
        self.view.select_point(0)
        self.assertEqual(
            self.view.circle_look(self.view.corner_circles[0]),
            (colors().handle, True),
        )
        self.assertEqual(
            self.view.circle_look(self.view.corner_circles[1]),
            (colors().handle, False),
        )
        self.view.clear_selection()
        self.assertEqual(
            self.view.circle_look(self.view.corner_circles[0]),
            (colors().handle, False),
        )

    def test_edge_and_box_chosen(self) -> None:
        """A chosen edge fills its circle; a chosen box its middle."""
        edge: EdgeHandle = self.view.edge_handles[0]
        self.view.select_edge((edge.index, edge.end))
        self.assertEqual(self.view.circle_look(edge), (colors().handle, True))
        self.view.choose((POLYGON, 0))
        self.assertEqual(
            self.view.circle_look(self.view.middle_circles[0]),
            (colors().handle, True),
        )

    def test_label_and_arrow(self) -> None:
        """A chosen label's or arrow's circles are filled."""
        self.editor.text.setText("Tree")
        editor_exposed.button(self.handle, "New Label")
        editor_exposed.button(self.handle, "New Arrow")
        chosen: list[tuple[str, bool] | None] = [
            self.view.circle_look(handle) for handle in self.view.look_handles
        ]
        self.assertEqual(
            chosen,
            [
                (colors().handle, False),
                (colors().handle, True),
                (colors().handle, True),
                (colors().handle, True),
            ],
        )

    def test_drawn(self) -> None:
        """What is drawn follows: a hollow corner's middle is not
        yellow, a chosen one's is."""
        circle: CornerCircle = self.view.corner_circles[0]
        middle: QPoint = self.view.mapFromScene(circle.scenePos())
        self.assertNotEqual(self.pixel(middle), colors().handle)
        self.view.select_point(0)
        qt_app.process_events()
        self.assertEqual(self.pixel(middle), colors().handle)

    def test_redrawn(self) -> None:
        """Choosing a corner or edge asks for the circles to be drawn
        again (a grab would draw them anyway)."""
        with mock.patch.object(self.view.viewport(), "update") as drawn:
            self.view.select_point(1)
        drawn.assert_called()

    def pixel(self, point: QPoint) -> str:
        """Return the colour drawn at a point of the view.

        Arguments:
        * `point` (`QPoint`): Where, in the viewport.

        Returns:
        * (`str`): Its colour, `#rrggbb`.
        """
        picture: QImage = self.view.viewport().grab().toImage()
        ratio: float = picture.devicePixelRatio()
        return picture.pixelColor(
            round(point.x() * ratio), round(point.y() * ratio)
        ).name()

    def test_read_only(self) -> None:
        """Read only: every circle grey, never filled, saying why; a
        press on a corner chooses nothing."""
        self.view.select_point(0)
        self.editor.lock_changes(True)
        self.assertEqual(set(self.looks()), {(colors().quiet, False)})
        self.assertEqual(
            self.view.corner_circles[1].toolTip(),
            self.view.read_only_message,
        )
        self.view.clear_selection()
        circle: CornerCircle = self.view.corner_circles[1]
        QTest.mouseClick(
            self.view.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            self.view.mapFromScene(circle.scenePos()),
        )
        qt_app.process_events()
        self.assertEqual(self.view.chosen_points, [])
        self.editor.lock_changes(False)
        self.assertEqual(self.view.corner_circles[1].toolTip(), "")
        self.assertEqual(set(self.looks()), {(colors().handle, False)})


class DiagramsPlaceTest(unittest.TestCase):
    """A node's diagrams in its `diagrams/` (`T.ge~4` #S9)."""

    def test_new_diagrams(self) -> None:
        """[New Diagram] makes `diagram1`, then `diagram2`, each with
        its `.svg`, in the node's `diagrams/`; the tree shows them as
        "Diagrams (2)"; another layer's node gets none."""
        with tempfile.TemporaryDirectory() as scratch:
            item: Path = Path(scratch) / "tools" / "drill"
            item.mkdir(parents=True)
            (item / "README.md").write_text("# Drill\n", encoding="utf-8")
            node: Node = Node("drill", DIRECTORY, item)
            self.assertEqual(diagrams_place(node), item)
            first: Path = new_diagram(item)
            second: Path = new_diagram(item)
            self.assertEqual(first.name, "diagram1.diagram.toml")
            self.assertEqual(second.name, "diagram2.diagram.toml")
            self.assertTrue((item / "diagrams" / "diagram1.svg").is_file())
            self.assertEqual(diagram_from_text(first.read_text()).points, [])
            inside: Node = Node("diagram1", FILE, first)
            self.assertEqual(diagrams_place(inside), item)
            found: list[Node] = [
                child
                for child in shop_children(item)
                if child.path.name == "diagrams"
            ]
            self.assertEqual([each.shown for each in found], ["Diagrams (2)"])
            node.layer = "library"
            self.assertIsNone(diagrams_place(node))


class ArrowheadTest(unittest.TestCase):
    """`geometry_editor.arrowhead()`, the head of a line."""

    def test_head(self) -> None:
        """A closed triangle at the line's end, its length back along
        the line; no head for a line of no length."""
        head: QPainterPath = arrowhead(
            QPointF(0.0, 0.0), QPointF(10.0, 0.0), 3.0
        )
        box: QRectF = head.boundingRect()
        self.assertAlmostEqual(box.right(), 10.0)
        self.assertAlmostEqual(box.left(), 7.0)
        self.assertAlmostEqual(box.height(), 2.0)
        self.assertTrue(
            arrowhead(QPointF(1.0, 1.0), QPointF(1.0, 1.0), 3.0).isEmpty()
        )


if __name__ == "__main__":
    unittest.main()
