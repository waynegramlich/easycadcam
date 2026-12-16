"""Tests of `layeredtree.gui.diagram_editor`, driven through its MCP
calls (`layeredtree.gui.editor_exposed`, `T.ge~4` #S4); in
`layeredtree`'s own Qt tests since #m67."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainterPath
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QGraphicsEllipseItem, QToolButton, QWidget

from layeredtree import kept_tabs
from layeredtree.drawing.diagram_file import (
    Diagram,
    diagram_from_text,
)
from layeredtree.drawing.diagram_svg import DARK_PAPER, label_box
from layeredtree.drawing.geometry_file import Polygon
from layeredtree.drawing.looks import (
    Heads,
    LineStyle,
)
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import editor_exposed, views
from layeredtree.gui.diagram_editor import (
    open_diagram,
)
from layeredtree.gui.geometry_editor import (
    ALWAYS_WORDS,
    BUTTON_TABS,
    DARK_MODE,
    DARK_WORD,
    LABEL,
    LIGHT_MODE,
    LOOK_ONLY_MESSAGE,
    MIDDLE,
    NO_DARK_IMAGE,
    NO_FILE,
    POLYGON,
    SHOW_WORD,
    SQUARE_PIXELS,
    CornerCircle,
    EdgeHandle,
    GeometryEditor,
    GeometryView,
    LookHandle,
    MiddleCircle,
    arrowhead,
)
from layeredtree.gui.theme import colors
from layeredtree.gui.tree import DIRECTORY, FILE, Node, shop_children
from layeredtree.gui.views import diagrams_place, new_diagram
from layeredtree.overrides import override
from tests import qt_app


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
        scratch: Path = qt_app.scratch_top(self)
        self.path: Path = scratch / "layers.diagram.toml"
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
        """A drag of a corner's circle, nothing else chosen, moves that
        corner alone."""
        self.press("New Box")
        click_at(self.handle, 40.0, 40.0)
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


# The box's sides and the arrow, kept for every test.
# pylint: disable-next=too-many-instance-attributes
class BoxAndArrow(unittest.TestCase):
    """A box and an arrow beside it, for the tests below."""

    @override
    def setUp(self) -> None:
        """A 4 by 2 box, and an arrow to its right, bound to nothing."""
        scratch: Path = qt_app.scratch_top(self)
        self.path: Path = scratch / "a.diagram.toml"
        self.editor: GeometryEditor = open_diagram(self.path)
        self.editor.show()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")
        self.view: GeometryView = self.editor.view
        xs: list[float] = [point[0] for point in self.view.drawing.points]
        ys: list[float] = [point[1] for point in self.view.drawing.points]
        self.left: float = min(xs)
        self.right: float = max(xs)
        self.top: float = min(ys)
        self.mid_y: float = (min(ys) + max(ys)) / 2.0
        editor_exposed.button(self.handle, "New Arrow")
        self.arrow = self.view.drawing.arrows[0]
        self.arrow.start = (self.right + 3.0, self.mid_y)
        self.arrow.end = (self.right + 6.0, self.mid_y)
        self.arrow.start_on = ""
        self.arrow.end_on = ""
        self.view.refresh()
        self.let_go()

    def let_go(self) -> None:
        """Click empty space: nothing chosen."""
        click_at(self.handle, self.right + 40.0, self.mid_y + 40.0)

    def box_name(self, index: int = 0) -> str:
        """Return a box's name."""
        return self.view.drawing.polygons[index].name

    def corner(self, x: float, y: float) -> str:
        """Return the name of the corner at a point."""
        return self.view.drawing.names[self.view.drawing.points.index((x, y))]

    def drag_box(self, dx: float, dy: float, index: int = 0) -> None:
        """Drag a box by its middle circle."""
        middle: QPointF = self.view.middle_circles[index].pos()
        drag_at(
            self.handle,
            middle.x(),
            middle.y(),
            to_x=middle.x() + dx,
            to_y=middle.y() + dy,
        )
        self.let_go()


# Class `BindingTest`:
class BindingTest(BoxAndArrow):
    """What a thing is bound to, by dropping it (`T.ge~4` #q86, #q92,
    #q96, #q97), and what moves with what (#q50, #q93 A, #s01, #s02)."""

    def test_dropped_on_edge_rides(self) -> None:
        """An end dropped on an edge is bound to it, saved; it rides
        with the box, the other end stays (a rubber band, #q50)."""
        start: tuple[float, float] = self.arrow.start
        drag_at(self.handle, *start, to_x=self.right, to_y=self.mid_y)
        self.let_go()
        top: str = self.corner(self.right, self.top)
        self.assertIn(top, self.arrow.start_on)
        self.assertTrue(self.arrow.start_on.startswith("edge "))
        self.assertTrue(self.arrow.start_on.endswith(" 0.5"))
        saved = diagram_from_text(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved.arrows[0].start_on, self.arrow.start_on)
        end: tuple[float, float] = self.arrow.end
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start, (self.right, self.mid_y + 2.0))
        self.assertEqual(self.arrow.end, end)

    def test_unbound_stays(self) -> None:
        """An end lying on the edge but never dropped there stays, as
        a label a box was dropped over (#q86)."""
        self.arrow.start = (self.right, self.mid_y)
        self.editor.text.setText("Note")
        editor_exposed.button(self.handle, "New Label")
        label = self.view.drawing.labels[0]
        label.inside = ""
        at: tuple[float, float] = label.at
        self.view.refresh()
        self.let_go()
        self.drag_box(0.0, 2.0)
        self.assertEqual(self.arrow.start, (self.right, self.mid_y))
        self.assertEqual(label.at, at)
        self.assertEqual(label.inside, "")

    def test_stretched_edge(self) -> None:
        """A corner dragged alone moves an end on its edge by its
        share; an end on the corner all the way (#q96)."""
        bottom: float = self.mid_y * 2.0 - self.top
        self.arrow.start_on = (
            f"edge {self.corner(self.right, self.top)}"
            f" {self.corner(self.right, bottom)} 0.5"
        )
        self.arrow.start = (self.right, self.mid_y)
        self.arrow.end_on = f"corner {self.corner(self.right, self.top)}"
        self.arrow.end = (self.right, self.top)
        self.view.refresh()
        drag_at(
            self.handle,
            self.right,
            bottom,
            to_x=self.right + 2.0,
            to_y=bottom,
        )
        self.assertEqual(self.arrow.start, (self.right + 1.0, self.mid_y))
        self.assertEqual(self.arrow.end, (self.right, self.top))

    def test_label_dropped_in(self) -> None:
        """A label dropped in the box is bound to it and rides; dropped
        out, it is bound to nothing."""
        self.editor.text.setText("Note")
        editor_exposed.button(self.handle, "New Label")
        label = self.view.drawing.labels[0]
        label.at = (self.right + 10.0, self.mid_y)
        label.inside = ""
        self.view.refresh()
        self.let_go()
        drag_at(
            self.handle,
            *label.at,
            to_x=self.left + 1.0,
            to_y=self.mid_y,
        )
        self.let_go()
        self.assertEqual(label.inside, self.box_name())
        self.drag_box(0.0, 3.0)
        self.assertEqual(label.at, (self.left + 1.0, self.mid_y + 3.0))
        drag_at(
            self.handle,
            *label.at,
            to_x=self.right + 10.0,
            to_y=self.mid_y,
        )
        self.assertEqual(label.inside, "")

    def test_reach(self) -> None:
        """Within the reach (pixels on the screen) is on the edge;
        beyond it, nowhere."""
        self.view.snap_on = False
        reach: float = self.view.bind_reach()
        self.assertAlmostEqual(reach * self.view.zoom(), 6.0)
        start: tuple[float, float] = self.arrow.start
        drag_at(
            self.handle,
            *start,
            to_x=self.right + reach * 0.9,
            to_y=self.mid_y,
        )
        self.assertTrue(self.arrow.start_on.startswith("edge "))
        drag_at(
            self.handle,
            *self.arrow.start,
            to_x=self.right + reach * 1.5,
            to_y=self.mid_y,
        )
        self.assertEqual(self.arrow.start_on, "")

    def nest(self) -> None:
        """A second box, 1 by 1, dropped into the first."""
        self.view.snap_on = False
        editor_exposed.button(self.handle, "New Box")
        loop: list[int] = self.view.drawing.loops()[1]
        corners: list[tuple[float, float]] = [
            (self.right + 10.0, self.top),
            (self.right + 11.0, self.top),
            (self.right + 11.0, self.top + 1.0),
            (self.right + 10.0, self.top + 1.0),
        ]
        at: int
        corner: tuple[float, float]
        for at, corner in zip(loop, corners, strict=True):
            self.view.drawing.points[at] = corner
        self.view.refresh()
        self.let_go()
        middle: QPointF = self.view.middle_circles[1].pos()
        drag_at(
            self.handle,
            middle.x(),
            middle.y(),
            to_x=self.left + 1.0,
            to_y=self.mid_y,
        )
        self.let_go()
        self.view.snap_on = True

    def test_shape_dropped_in(self) -> None:
        """A box dropped wholly in another stands on it and moves with
        it; dropped half out, it stands on nothing (#q97)."""
        self.nest()
        self.assertEqual(
            self.view.drawing.parent_of(self.box_name(1)), self.box_name()
        )
        before: list[tuple[float, float]] = [
            self.view.drawing.points[at] for at in self.view.drawing.loops()[1]
        ]
        self.drag_box(0.0, 4.0)
        self.assertEqual(
            [
                self.view.drawing.points[at]
                for at in self.view.drawing.loops()[1]
            ],
            [(x, y + 4.0) for x, y in before],
        )
        self.drag_box(self.right - self.left - 1.0, 0.0, index=1)
        self.assertEqual(self.view.drawing.parent_of(self.box_name(1)), "")

    def test_chosen_edge_moves(self) -> None:
        """A chosen edge's corners move with the rest of what is
        chosen (#s01)."""
        handle: EdgeHandle = self.view.edge_handles[0]
        at: QPointF = handle.pos()
        click_at(self.handle, at.x(), at.y())
        ends: list[tuple[float, float]] = [
            self.view.drawing.points[corner]
            for corner in self.view.chosen_edges[0]
        ]
        arrow_middle: tuple[float, float] = (self.right + 4.5, self.mid_y)
        drag_at(
            self.handle,
            *arrow_middle,
            to_x=arrow_middle[0],
            to_y=arrow_middle[1] + 2.0,
        )
        self.assertEqual(
            [
                self.view.drawing.points[corner]
                for corner in self.view.chosen_edges[0]
            ],
            [(x, y + 2.0) for x, y in ends],
        )

    def test_smallest_holder(self) -> None:
        """A box dropped in a box in a box stands on the inner one."""
        self.nest()
        editor_exposed.button(self.handle, "New Box")
        loop: list[int] = self.view.drawing.loops()[2]
        middle: tuple[float, float] = (self.left + 1.0, self.mid_y)
        corners: list[tuple[float, float]] = [
            (middle[0] - 0.25, middle[1] - 0.25),
            (middle[0] + 0.25, middle[1] - 0.25),
            (middle[0] + 0.25, middle[1] + 0.25),
            (middle[0] - 0.25, middle[1] + 0.25),
        ]
        at: int
        corner: tuple[float, float]
        for at, corner in zip(loop, corners, strict=True):
            self.view.drawing.points[at] = corner
        self.view.refresh()
        self.view.choose(("polygon", 2))
        self.view.settle()
        self.assertEqual(
            self.view.drawing.parent_of(self.box_name(2)), self.box_name(1)
        )

    def test_circle_poking_out(self) -> None:
        """A circle reaching out of the box on any side stands on
        nothing; one wholly in, on the box."""
        editor_exposed.button(self.handle, "New Circle")
        circle = self.view.drawing.circles[0]
        circle.diameter = "1"
        name: str = circle.name
        inside: tuple[float, float] = (self.left + 2.0, self.mid_y)
        spots: list[tuple[tuple[float, float], str]] = [
            (inside, self.box_name()),
            ((self.left + 0.25, self.mid_y), ""),
            ((self.right - 0.25, self.mid_y), ""),
            ((self.left + 2.0, self.top + 0.25), ""),
            ((self.left + 2.0, 2.0 * self.mid_y - self.top - 0.25), ""),
        ]
        spot: tuple[float, float]
        parent: str
        for spot, parent in spots:
            with self.subTest(spot=spot):
                self.view.drawing.points[
                    self.view.drawing.names.index(circle.center)
                ] = spot
                self.view.choose(("circle", 0))
                self.view.settle()
                self.assertEqual(self.view.drawing.parent_of(name), parent)

    def test_corner_drags_all(self) -> None:
        """A chosen corner dragged moves all that is chosen (#s01);
        clicked again, undragged, it is let go (#s02)."""
        middle: QPointF = self.view.middle_circles[0].pos()
        click_at(self.handle, middle.x(), middle.y())
        arrow_middle: tuple[float, float] = (self.right + 4.5, self.mid_y)
        click_at(self.handle, *arrow_middle)
        start: tuple[float, float] = self.arrow.start
        drag_at(
            self.handle,
            self.right,
            self.top,
            to_x=self.right,
            to_y=self.top - 1.0,
        )
        self.assertEqual(self.arrow.start, (start[0], start[1] - 1.0))
        top: int = self.view.drawing.points.index((self.right, self.top - 1.0))
        self.assertIn(top, self.view.chosen_points)
        click_at(self.handle, self.right, self.top - 1.0)
        self.assertNotIn(top, self.view.chosen_points)

    def test_edge_let_go(self) -> None:
        """An edge clicked chooses it; clicked again, it is let go."""
        handle: EdgeHandle = self.view.edge_handles[0]
        at: QPointF = handle.pos()
        click_at(self.handle, at.x(), at.y())
        self.assertEqual(len(self.view.chosen_edges), 1)
        click_at(self.handle, at.x(), at.y())
        self.assertEqual(self.view.chosen_edges, [])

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
        its ends leave what they were on and are bound where dropped
        (`T.ge~4` #q51); a click chooses it, a second lets it go."""
        self.arrow.start = (self.right, self.mid_y)
        self.arrow.start_on = self.box_name()
        self.view.refresh()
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
        self.assertTrue(self.arrow.start_on.startswith("edge "))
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


# Class `HaloTest`:
class HaloTest(BoxAndArrow):
    """The halo on what is chosen, lighter on what is bound to it, and
    a chosen label's bold text (`T.ge~4` #q91)."""

    def image(self) -> QImage:
        """Return the view as drawn now, all of the drawing shown."""
        self.editor.resize(1400, 900)
        qt_app.process_events()
        self.view.fit()
        qt_app.process_events()
        return self.view.grab().toImage()

    def pixel_at(
        self, image: QImage, x: float, y: float, dx: int = 0, dy: int = 0
    ) -> tuple[int, int, int]:
        """Return the colour drawn a few pixels from a drawing point."""
        at: QPoint = self.view.mapFromScene(QPointF(x, y)) + QPoint(dx, dy)
        colour: QColor = image.pixelColor(at)
        return colour.red(), colour.green(), colour.blue()

    def test_halo(self) -> None:
        """What is chosen has a yellow band along it, beside its line,
        and a light yellow inside; what is bound to it a lighter band;
        nothing bound, none (`T.ge~4` #q91)."""
        drag_at(
            self.handle, *self.arrow.start, to_x=self.right, to_y=self.mid_y
        )
        self.let_go()
        plain: QImage = self.image()
        self.assertIsNone(self.view.bound_path())
        self.view.choose((POLYGON, 0))
        bound: QPainterPath | None = self.view.bound_path()
        assert bound is not None
        self.assertTrue(
            bound.boundingRect()
            .adjusted(-1.0, -1.0, 1.0, 1.0)
            .contains(QPointF(*self.arrow.end))
        )
        chosen: QImage = self.image()
        quarter: float = self.top + (self.mid_y - self.top) / 2.0
        inside_x: float = (3.0 * self.left + self.right) / 4.0
        spots: list[tuple[float, float, int, int]] = [
            (inside_x, quarter, 0, 0),
            (self.left, quarter, -12, 0),
            (
                (self.arrow.start[0] + self.arrow.end[0]) / 2.0,
                self.mid_y,
                0,
                8,
            ),
        ]
        changes: list[int] = []
        x: float
        y: float
        dx: int
        dy: int
        for x, y, dx, dy in spots:
            before: tuple[int, int, int] = self.pixel_at(plain, x, y, dx, dy)
            after: tuple[int, int, int] = self.pixel_at(chosen, x, y, dx, dy)
            self.assertGreater(after[0], after[2], (x, y))
            changes.append(sum(before) - sum(after))
        self.assertGreater(changes[1], changes[0])
        self.assertGreater(changes[1], changes[2])
        self.assertGreater(changes[2], 0)

    def test_label_circle_left(self) -> None:
        """A label's circle sits left of its text, level with its line
        (`T.ge~4` #q90); a label in the box's middle keeps its circle
        off the ⊕ and the edges' (#q89)."""
        self.editor.text.setText("Note")
        editor_exposed.button(self.handle, "New Label")
        label = self.view.drawing.labels[0]
        handle = next(
            each for each in self.view.look_handles if each.kind == MIDDLE
        )
        low: tuple[float, float]
        low, _ = label_box(label)
        self.assertLess(handle.pos().x(), low[0])
        self.assertAlmostEqual(handle.pos().y(), label.at[1])
        # Its spot right on the box's ⊕: one of them is nudged.
        middle: QPointF = self.view.middle_circles[0].pos()
        spot: tuple[float, float] = self.view.handle_spot(handle)
        label.at = (
            label.at[0] + middle.x() - spot[0],
            label.at[1] + middle.y() - spot[1],
        )
        self.view.refresh()
        screen = self.view.viewportTransform()
        shown = [
            item
            for item in [
                *self.view.corner_circles,
                *self.view.edge_handles,
                *self.view.look_handles,
                *self.view.middle_circles,
            ]
            if item.isVisible()
        ]
        first: int
        for first, one in enumerate(shown):
            for other in shown[first + 1 :]:
                gap = screen.map(one.pos()) - screen.map(other.pos())
                room = (one.rect().width() + other.rect().width()) / 2.0
                self.assertGreaterEqual(
                    (gap.x() ** 2 + gap.y() ** 2) ** 0.5, room
                )

    def test_label_bold(self) -> None:
        """A chosen label's text is drawn bold: more pixels are its
        colour."""
        self.editor.text.setText("Note")
        editor_exposed.button(self.handle, "New Label")
        label = self.view.drawing.labels[0]
        label.at = (self.right + 2.0, self.mid_y + 3.0)
        label.inside = ""
        self.view.refresh(handles=True)
        self.let_go()

        def inked(image: QImage) -> int:
            """Count the pixels of the text's colour in its box."""
            low: tuple[float, float]
            high: tuple[float, float]
            low, high = label_box(label)
            corner: QPoint = self.view.mapFromScene(QPointF(*low))
            other: QPoint = self.view.mapFromScene(QPointF(*high))
            ink: QColor = QColor(label.color)
            return sum(
                abs(image.pixelColor(x, y).red() - ink.red())
                + abs(image.pixelColor(x, y).green() - ink.green())
                + abs(image.pixelColor(x, y).blue() - ink.blue())
                < 90
                for x in range(
                    min(corner.x(), other.x()), max(corner.x(), other.x())
                )
                for y in range(
                    min(corner.y(), other.y()), max(corner.y(), other.y())
                )
            )

        plain: int = inked(self.image())
        self.assertGreater(plain, 20)
        self.view.choose((LABEL, 0))
        self.assertGreater(inked(self.image()), plain * 1.3)


# Class `TextLineTest`:
class TextLineTest(BoxAndArrow):
    """The "Text:" field and [Set Text], on the tab line in every mode
    (`T.ge~4` #q88)."""

    def test_every_mode(self) -> None:
        """The field and the button show whatever the mode ([Dark
        Preview] opened by [Dark Image])."""
        editor_exposed.button(self.handle, DARK_WORD)
        title: str
        for title, _words in BUTTON_TABS:
            editor_exposed.editor_tab(self.handle, title)
            self.assertTrue(self.editor.text.isVisibleTo(self.editor), title)
            self.assertTrue(
                self.editor.buttons["Set Text"].isVisibleTo(self.editor),
                title,
            )

    def test_set_text(self) -> None:
        """[New Label] says the field's words; [Set Text] is greyed,
        saying why, until a label is chosen, then gives it the field's
        words, as Enter does; read only, it is greyed again."""
        button: QToolButton = self.editor.buttons["Set Text"]
        self.assertFalse(button.isEnabled())
        self.assertEqual(button.toolTip(), "Choose a label first.")
        self.editor.text.setText("First")
        editor_exposed.button(self.handle, "New Label")
        label = self.view.drawing.labels[0]
        self.assertEqual(label.text, "First")
        self.assertEqual(self.view.chosen, (LABEL, 0))
        self.assertTrue(button.isEnabled())
        self.assertEqual(button.toolTip(), "")
        self.editor.text.setText("Second")
        button.click()
        self.assertEqual(label.text, "Second")
        self.editor.text.setText("Third")
        self.editor.text.returnPressed.emit()
        self.assertEqual(label.text, "Third")
        self.editor.set_read_only(True)
        self.assertFalse(button.isEnabled())
        self.assertEqual(button.toolTip(), self.view.read_only_message)


class ModeTabsTest(unittest.TestCase):
    """The editor's modes as tabs (`T.ge~4` #S3, #q57-#q68)."""

    @override
    def setUp(self) -> None:
        """An editor on a new file, its tabs kept in a scratch file."""
        scratch: Path = qt_app.scratch_top(self)
        self.top: Path = scratch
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
            [w for w in BUTTON_TABS[2][1] if w not in ALWAYS_WORDS],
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
        open one changes nothing (`T.ge~4` #u33); a barred or unknown
        one is refused."""
        said: str = editor_exposed.editor_tab(self.handle, "View")
        self.assertIn("mode: View", said)
        self.assertEqual(
            self.shown_words(self.editor),
            ["Grid", "Snap", "Names", "Middles"],
        )
        self.assertIn(
            "mode: View", editor_exposed.editor_tab(self.handle, "View")
        )
        with self.assertRaisesRegex(ExposedError, "No dark image"):
            editor_exposed.editor_tab(self.handle, DARK_MODE)
        with self.assertRaisesRegex(ExposedError, "no tab"):
            editor_exposed.editor_tab(self.handle, "Nothing")

    def test_refusal_said(self) -> None:
        """A click on a barred tab is said on the status line; on the
        open one, nothing is (`T.ge~4` #u33)."""
        self.editor.mode_tabs.click_name(self.editor.mode())
        self.assertEqual(self.editor.status.text(), "")
        self.editor.mode_tabs.click_name(DARK_MODE)
        self.assertEqual(self.editor.status.text(), NO_DARK_IMAGE)

    def test_order_kept(self) -> None:
        """A move alone is kept too."""
        self.editor.mode_tabs.drop(2, 8)
        self.editor.close()
        again: GeometryEditor = self.opened()
        self.assertEqual(again.mode_tabs.strip.names[-1], "Most Common")
        self.assertEqual(again.mode(), "Most Common")

    def test_kept(self) -> None:
        """The order and mode come back in the next editor (#q63)."""
        self.editor.mode_tabs.drop(6, 0)
        editor_exposed.editor_tab(self.handle, "Ink")
        self.editor.close()
        again: GeometryEditor = self.opened()
        self.assertEqual(
            again.mode_tabs.strip.names[:3],
            ["View", "Light Preview", "Dark Preview"],
        )
        self.assertEqual(again.mode(), "Ink")
        self.assertEqual(self.shown_words(again), list(BUTTON_TABS[4][1]))


class SvgModeTest(unittest.TestCase):
    """[Light Preview]: the drawing as its `.svg`, look only (`T.ge~4`
    #q53, #s34)."""

    @override
    def setUp(self) -> None:
        """An editor on a new file with a box."""
        scratch: Path = qt_app.scratch_top(self)
        self.editor: GeometryEditor = open_diagram(scratch / "a.diagram.toml")
        self.editor.show()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")

    def test_svg_shown(self) -> None:
        """[Light Preview] shows the picture of the drawing's `.svg`, its
        changes greyed; back in a mode, the drawing, changes allowed."""
        loaded: list[bytes] = []
        with mock.patch.object(
            self.editor.picture, "load", side_effect=loaded.append
        ):
            editor_exposed.editor_tab(self.handle, LIGHT_MODE)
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
        editor_exposed.editor_tab(self.handle, LIGHT_MODE)
        qt_app.process_events()
        self.assertFalse(self.editor.status.problem)
        QTest.mouseClick(self.editor.picture, Qt.MouseButton.LeftButton)
        self.assertEqual(
            self.editor.status.text(),
            LOOK_ONLY_MESSAGE.format(mode=LIGHT_MODE),
        )
        self.assertTrue(self.editor.status.problem)

    def test_read_only_kept(self) -> None:
        """A read only drawing stays so out of [Light Preview]."""
        self.editor.set_read_only(True)
        editor_exposed.editor_tab(self.handle, LIGHT_MODE)
        editor_exposed.editor_tab(self.handle, "Draw")
        self.assertTrue(self.editor.read_only)
        self.assertFalse(self.editor.button_actions["New Box"].isEnabled())

    def test_kept_shape(self) -> None:
        """The picture keeps the drawing's shape."""
        editor_exposed.editor_tab(self.handle, LIGHT_MODE)
        self.assertEqual(
            self.editor.picture.renderer().aspectRatioMode(),
            Qt.AspectRatioMode.KeepAspectRatio,
        )


class DarkPreviewTest(unittest.TestCase):
    """[Dark Image] and [Dark Preview] (`T.ge~4` #s34-#s36)."""

    @override
    def setUp(self) -> None:
        """An editor on a new file with a box, in its `_diagrams/`."""
        scratch: Path = qt_app.scratch_top(self)
        (scratch / "_diagrams").mkdir()
        self.path: Path = scratch / "_diagrams" / "a.diagram.toml"
        self.editor: GeometryEditor = open_diagram(self.path)
        self.editor.show()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")
        self.dark: Path = scratch / "a.dark.svg"

    def test_opened_dark(self) -> None:
        """A diagram saved with its dark image opens with [Dark Image]
        ticked and [Dark Preview] open to it."""
        self.editor.button_actions[DARK_WORD].trigger()
        qt_app.process_events()
        again: GeometryEditor = open_diagram(self.path, read_only=True)
        self.addCleanup(again.deleteLater)
        self.assertTrue(again.button_actions[DARK_WORD].isChecked())
        self.assertEqual(again.mode_tabs.click_name(DARK_MODE), "")

    def test_no_file(self) -> None:
        """An editor on no file: [Show in Page] greyed, saying why."""
        alone: GeometryEditor = GeometryEditor(Diagram())
        self.addCleanup(alone.deleteLater)
        self.assertFalse(alone.button_actions[SHOW_WORD].isEnabled())
        self.assertEqual(alone.button_actions[SHOW_WORD].toolTip(), NO_FILE)
        self.assertTrue(self.editor.button_actions[SHOW_WORD].isEnabled())

    def test_barred_at_first(self) -> None:
        """No dark image: [Dark Preview] refused, saying why; no
        `a.dark.svg`."""
        self.assertFalse(self.editor.button_actions[DARK_WORD].isChecked())
        self.assertEqual(
            self.editor.mode_tabs.click_name(DARK_MODE), NO_DARK_IMAGE
        )
        self.assertNotEqual(self.editor.mode(), DARK_MODE)
        self.assertFalse(self.dark.exists())
        self.assertTrue((self.path.parent.parent / "a.svg").is_file())

    def test_made_and_shown(self) -> None:
        """[Dark Image], pressed in [Light Preview] (look only, yet it
        works): `a.dark.svg` written, `dark_image = true` in the file,
        [Dark Preview] shows the dark drawing; [Undo] takes it away."""
        editor_exposed.editor_tab(self.handle, LIGHT_MODE)
        self.assertTrue(self.editor.button_actions[DARK_WORD].isEnabled())
        editor_exposed.button(self.handle, DARK_WORD)
        self.assertTrue(self.editor.button_actions[DARK_WORD].isChecked())
        self.assertIn("dark_image = true", self.path.read_text("utf-8"))
        self.assertEqual(
            self.dark.read_text("utf-8"),
            self.editor.drawing_svg(dark=True),
        )
        self.assertIn(DARK_PAPER, self.dark.read_text("utf-8"))
        loaded: list[bytes] = []
        with mock.patch.object(
            self.editor.picture, "load", side_effect=loaded.append
        ):
            editor_exposed.editor_tab(self.handle, DARK_MODE)
        self.assertEqual(self.editor.mode(), DARK_MODE)
        self.assertEqual(
            loaded, [self.editor.drawing_svg(dark=True).encode("utf-8")]
        )

        # Undone: the file gone, [Dark Preview] barred again.
        editor_exposed.editor_tab(self.handle, "Draw")
        editor_exposed.button(self.handle, "Undo")
        self.assertFalse(self.dark.exists())
        self.assertFalse(self.editor.button_actions[DARK_WORD].isChecked())
        self.assertEqual(
            self.editor.mode_tabs.click_name(DARK_MODE), NO_DARK_IMAGE
        )

    def test_unticked_in_dark(self) -> None:
        """Unticked while [Dark Preview] is open: it hands over."""
        editor_exposed.editor_tab(self.handle, LIGHT_MODE)
        editor_exposed.button(self.handle, DARK_WORD)
        editor_exposed.editor_tab(self.handle, DARK_MODE)
        self.editor.button_actions[DARK_WORD].trigger()
        self.assertNotEqual(self.editor.mode(), DARK_MODE)
        self.assertFalse(self.dark.exists())

    def test_read_only(self) -> None:
        """A read only drawing: [Dark Image] greyed."""
        self.editor.set_read_only(True)
        editor_exposed.editor_tab(self.handle, LIGHT_MODE)
        self.assertFalse(self.editor.button_actions[DARK_WORD].isEnabled())

    def test_new_diagram_follows_desktop(self) -> None:
        """[New Diagram] on a dark desktop: the dark drawing made."""
        place: Path = self.path.parent.parent / "node"
        place.mkdir()
        with mock.patch.object(views, "dark", return_value=True):
            made: Path = new_diagram(place)
        self.assertIn("dark_image = true", made.read_text("utf-8"))
        self.assertTrue((place / "diagram1.dark.svg").is_file())
        with mock.patch.object(views, "dark", return_value=False):
            light: Path = new_diagram(place)
        self.assertNotIn("dark_image", light.read_text("utf-8"))
        self.assertFalse((place / "diagram2.dark.svg").exists())


class CircleLookTest(unittest.TestCase):
    """The diagram editor's circles follow `R.ldr` (`T.ge~4`
    #o81-#o93): yellow, hollow, filled when chosen; grey when the
    drawing is read only, saying why, and never chosen."""

    @override
    def setUp(self) -> None:
        """An editor with a new box (four corners, four edges, its
        middle circle), nothing chosen."""
        scratch: Path = qt_app.scratch_top(self)
        self.editor: GeometryEditor = open_diagram(
            scratch / "look.diagram.toml"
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
    """A node's diagrams in its `_diagrams/` (`T.ge~4` #S9, #s45a)."""

    def test_new_diagrams(self) -> None:
        """[New Diagram] makes `diagram1`, then `diagram2`, each with
        its `.svg` beside the pages, in the node's `_diagrams/`; the tree
        shows them as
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
            self.assertTrue((item / "diagram1.svg").is_file())
            self.assertEqual(first.parent, item / "_diagrams")
            self.assertEqual(diagram_from_text(first.read_text()).points, [])
            inside: Node = Node("diagram1", FILE, first)
            self.assertEqual(diagrams_place(inside), item)
            found: list[Node] = [
                child
                for child in shop_children(item)
                if child.path.name == "_diagrams"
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
