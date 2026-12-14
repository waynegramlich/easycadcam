"""Tests of the CAD outline editor choosing and dragging shapes as
every drawing view does (`T.ge~4` #S15): a press in a shape or on its
⊕ chooses it, a drag moves all that is chosen and what is bound to
it, a dropped shape stands on the smallest one holding it."""

import unittest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from easycadcam.program.gui.outline_editor import (
    CADEditor,
    Drawing,
    OutlineView,
    drawing_from_text,
)
from easycadcam.program.gui.outline_file import PLAIN, outline_text
from easycadcam.tests import qt_app
from easycadcam.tests.qt.test_outline_tree import VISE_BLOCK
from layeredtree.drawing.dimensions import ORIGIN
from layeredtree.drawing.looks import Arrow, Label
from layeredtree.gui.geometry_editor import CIRCLE, POLYGON
from layeredtree.overrides import override

# Two squares side by side sharing the edge V2-V3, a small one inside
# the left, and a hole in the small one.
TWO_SQUARES: str = """\
kind = "outline"
format = "7.3"
revolve = false

[letters.D]
name = "Diameter"
default = "1 in"
help = "The hole."

[[vertices]]
name = "V1"
at = [0.0, 0.0]

[[vertices]]
name = "V2"
at = [10.0, 0.0]

[[vertices]]
name = "V3"
at = [10.0, 10.0]

[[vertices]]
name = "V4"
at = [0.0, 10.0]

[[vertices]]
name = "V5"
at = [20.0, 0.0]

[[vertices]]
name = "V6"
at = [20.0, 10.0]

[[vertices]]
name = "V7"
at = [2.0, 2.0]

[[vertices]]
name = "V8"
at = [5.0, 2.0]

[[vertices]]
name = "V9"
at = [5.0, 5.0]

[[vertices]]
name = "V10"
at = [2.0, 5.0]

[[polygons]]
name = "left"
vertices = ["V1", "V2", "V3", "V4"]

[[polygons]]
name = "right"
vertices = ["V2", "V5", "V6", "V3"]

[[polygons]]
name = "inner"
vertices = ["V7", "V8", "V9", "V10"]
on = "left"

[[holes]]
kind = "plain"
at = [3.0, 3.0]
letter = "D"
on = "inner"

[[holes]]
kind = "plain"
at = [15.0, 5.0]
letter = "D"
"""


# Function `two_squares()`:
def two_squares() -> CADEditor:
    """Return an editor of `TWO_SQUARES`, shown so that presses land."""
    editor: CADEditor = CADEditor(drawing_from_text(TWO_SQUARES, "two"))
    editor.resize(900, 700)
    editor.show()
    qt_app.process_events()
    editor.view.fit()
    qt_app.process_events()
    return editor


# Function `pixel()`:
def pixel(view: OutlineView, x: float, y: float) -> QPoint:
    """Return the viewport pixel showing a drawing point."""
    return view.mapFromScene(QPointF(x, y))


# Function `overlapping()`:
def overlapping(view: OutlineView) -> list[tuple[str, str]]:
    """Return the pairs of shown circles lying on one another."""
    shown = [
        item
        for item in [
            *view.squares,
            *view.mirror_squares,
            *view.handles,
            *view.mirror_handles,
            *view.middle_circles,
            *view.circles,
            *view.tips,
        ]
        if item.isVisible()
    ]
    screen = view.viewportTransform()
    found: list[tuple[str, str]] = []
    for first, one in enumerate(shown):
        for other in shown[first + 1 :]:
            gap = screen.map(one.pos()) - screen.map(other.pos())
            room = (one.rect().width() + other.rect().width()) / 2.0
            if (gap.x() ** 2 + gap.y() ** 2) ** 0.5 < room:
                found.append((repr(one), repr(other)))
    return found


# Function `drag()`:
def drag(view: OutlineView, start: QPoint, end: QPoint) -> None:
    """Press, move in two steps and release on the viewport."""
    port = view.viewport()
    QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(port, (start + end) / 2)
    QTest.mouseMove(port, end)
    QTest.mouseRelease(port, Qt.MouseButton.LeftButton, pos=end)
    qt_app.process_events()


# Class `ChoosingTest`:
class ChoosingTest(unittest.TestCase):
    """Shapes chosen and dragged in the CAD view."""

    @override
    def setUp(self) -> None:
        """Open the two squares."""
        self.editor: CADEditor = two_squares()
        self.view: OutlineView = self.editor.view
        self.drawing: Drawing = self.view.drawing

    @override
    def tearDown(self) -> None:
        """Close the editor."""
        self.editor.close()
        self.editor.deleteLater()
        qt_app.process_events()

    def corner(self, name: str) -> tuple[float, float]:
        """Return where a corner is."""
        return self.drawing.points[self.drawing.names.index(name)]

    def test_press_chooses_shape(self) -> None:
        """A press inside a shape chooses it, the smallest on top; empty
        space lets it go; the state says so (#s07)."""
        port = self.view.viewport()
        QTest.mouseClick(
            port, Qt.MouseButton.LeftButton, pos=pixel(self.view, 4.5, 4.5)
        )
        self.assertEqual(self.view.everything_chosen(), [(POLYGON, 2)])
        self.assertIn("chosen shapes: [inner]", self.editor.exposed_state())
        QTest.mouseClick(
            port, Qt.MouseButton.LeftButton, pos=pixel(self.view, 15.0, 8.0)
        )
        self.assertEqual(
            self.view.everything_chosen(), [(POLYGON, 2), (POLYGON, 1)]
        )
        QTest.mouseClick(
            port, Qt.MouseButton.LeftButton, pos=pixel(self.view, 30.0, 30.0)
        )
        self.assertEqual(self.view.everything_chosen(), [])
        self.assertIn("chosen shapes: []", self.editor.exposed_state())

    def test_origin_still_chosen(self) -> None:
        """A press on the origin chooses it, as before: it is a point
        for [Dimension], not the shape around it."""
        self.drawing.points[0] = (-5.0, -5.0)
        self.view.place_handles()
        QTest.mouseClick(
            self.view.viewport(),
            Qt.MouseButton.LeftButton,
            pos=pixel(self.view, 0.0, 0.0),
        )
        self.assertEqual(self.view.chosen_points, [ORIGIN])
        self.assertEqual(self.view.everything_chosen(), [])

    def test_middle_drags_whole(self) -> None:
        """Each polygon has a ⊕; dragging the right square's moves it,
        the left one sharing two corners stretches, and its inner square
        and hole stay; the move is one undo."""
        self.assertEqual(len(self.view.middle_circles), 3)
        middle = self.view.middle_circles[1]
        start: QPoint = self.view.mapFromScene(middle.scenePos())
        end: QPoint = pixel(self.view, 15.0, 7.0)
        drag(self.view, start, end)
        self.assertEqual(self.view.everything_chosen(), [(POLYGON, 1)])
        self.assertEqual(self.corner("V5"), (20.0, 2.0))
        self.assertEqual(self.corner("V3"), (10.0, 12.0))
        self.assertEqual(self.corner("V1"), (0.0, 0.0))
        self.assertEqual(self.corner("V7"), (2.0, 2.0))
        self.assertEqual(self.drawing.holes[0].at, (3.0, 3.0))
        self.view.undo()
        self.assertEqual(self.corner("V5"), (20.0, 0.0))

    def test_riders_move(self) -> None:
        """Dragging the left square moves what stands on it and the
        hole in that; the right one's hole, bound at load to its shape
        (#s04), stays, though the right square stretches."""
        self.assertEqual(self.drawing.holes[1].on, "right")
        drag(self.view, pixel(self.view, 8.0, 8.0), pixel(self.view, 8.0, 5.0))
        self.assertEqual(self.view.everything_chosen(), [(POLYGON, 0)])
        self.assertEqual(self.corner("V7"), (2.0, -1.0))
        self.assertEqual(self.drawing.holes[0].at, (3.0, 0.0))
        self.assertEqual(self.drawing.holes[1].at, (15.0, 5.0))
        self.assertEqual(self.corner("V5"), (20.0, 0.0))
        self.assertIn('on = "right"', outline_text(self.drawing))

    def test_dropped_inside(self) -> None:
        """A shape dropped wholly inside another stands on it."""
        drag(
            self.view, pixel(self.view, 4.5, 4.5), pixel(self.view, 14.5, 4.5)
        )
        self.assertEqual(self.corner("V7"), (12.0, 2.0))
        self.assertEqual(self.drawing.parent_of("inner"), "right")
        self.assertEqual(self.drawing.holes[0].at, (13.0, 3.0))

    def test_corner_drag_moves_chosen(self) -> None:
        """A corner dragged while another is chosen takes it along
        (#s01), snapped as one corner is."""
        self.view.select_point(self.drawing.names.index("V7"))
        square = self.view.squares[self.drawing.names.index("V10")]
        drag(
            self.view,
            self.view.mapFromScene(square.scenePos()),
            pixel(self.view, 1.0, 6.0),
        )
        self.assertEqual(self.view.everything_chosen(), [])
        self.assertEqual(self.corner("V10"), (1.0, 6.0))
        self.assertEqual(self.corner("V7"), (1.0, 3.0))
        self.assertEqual(self.corner("V8"), (5.0, 2.0))

    def test_bound_halo(self) -> None:
        """What rides with a chosen shape is outlined for the lighter
        halo: the shape standing on it and the hole in that, never the
        other square's hole (`T.ge~4` #q91)."""
        self.assertIsNone(self.view.bound_path())
        self.view.choose((POLYGON, 0))
        bound = self.view.bound_path()
        assert bound is not None
        self.assertTrue(bound.contains(QPointF(3.0, 3.0)))
        self.assertTrue(bound.contains(QPointF(4.5, 4.5)))
        self.assertFalse(bound.contains(QPointF(15.0, 5.0)))
        self.drawing.labels.append(Label("note", (15.0, 8.0), inside="right"))
        self.drawing.labels.append(Label("other", (4.0, 8.0)))
        self.view.choose((POLYGON, 1))
        bound = self.view.bound_path()
        assert bound is not None
        self.assertTrue(bound.contains(QPointF(15.0, 5.0)))
        self.assertTrue(bound.contains(QPointF(15.0, 8.0)))
        self.assertFalse(bound.contains(QPointF(4.0, 8.0)))

    def test_halo_drawn(self) -> None:
        """The halo shows in CAD too, though its labels' box is empty:
        a chosen square's inside turns yellow."""
        at: QPoint = pixel(self.view, 17.0, 8.0)
        before = self.view.grab().toImage().pixelColor(at)
        self.view.choose((POLYGON, 1))
        qt_app.process_events()
        after = self.view.grab().toImage().pixelColor(at)
        self.assertNotEqual(before.rgb(), after.rgb())
        self.assertGreater(after.red(), after.blue())
        # Qt paints an item only inside its box: the halo's is in it.
        chosen = self.view.chosen_path()
        assert chosen is not None
        self.assertTrue(
            self.view.item.boundingRect().contains(chosen.boundingRect())
        )

    def test_circles_apart(self) -> None:
        """No circle lies on another, at any zoom: the left square's ⊕,
        whose spot is the inner square's corner V9, is nudged off it
        (`T.ge~4` #q89); a corner's circle stays on its corner."""
        nine: int = self.drawing.names.index("V9")
        self.assertEqual(overlapping(self.view), [])
        self.assertEqual(self.view.squares[nine].pos(), QPointF(5.0, 5.0))
        self.assertNotEqual(
            self.view.middle_circles[0].pos(), QPointF(5.0, 5.0)
        )
        self.view.scale(0.5, 0.5)
        self.view.place_handles()
        self.assertEqual(overlapping(self.view), [])
        # A hidden circle is in nobody's way.
        self.view.squares[nine].setVisible(False)
        self.view.place_middles()
        self.view.spread_circles()
        self.assertEqual(self.view.middle_circles[0].pos(), QPointF(5.0, 5.0))

    def test_labels_only_drawn(self) -> None:
        """A press on a label or an arrow chooses the shape under it,
        not the label or arrow (#s06)."""
        self.drawing.labels.append(Label("note", (15.0, 8.0)))
        self.drawing.arrows.append(Arrow((12.0, 2.0), (18.0, 2.0)))
        port = self.view.viewport()
        QTest.mouseClick(
            port, Qt.MouseButton.LeftButton, pos=pixel(self.view, 15.0, 8.0)
        )
        self.assertEqual(self.view.everything_chosen(), [(POLYGON, 1)])
        QTest.mouseClick(
            port, Qt.MouseButton.LeftButton, pos=pixel(self.view, 30.0, 30.0)
        )
        QTest.mouseClick(
            port, Qt.MouseButton.LeftButton, pos=pixel(self.view, 15.0, 2.0)
        )
        self.assertEqual(self.view.everything_chosen(), [(POLYGON, 1)])

    def test_middle_filled(self) -> None:
        """A chosen polygon's ⊕ is filled, the others hollow."""
        QTest.mouseClick(
            self.view.viewport(),
            Qt.MouseButton.LeftButton,
            pos=pixel(self.view, 15.0, 8.0),
        )
        self.assertEqual(
            [
                middle.brush().style() == Qt.BrushStyle.NoBrush
                for middle in self.view.middle_circles
            ],
            [True, False, True],
        )

    def test_cleared(self) -> None:
        """Selecting nothing lets the shapes go too; a chosen shape that
        is gone is let go when the circles are made again."""
        self.view.choose((POLYGON, 2))
        self.view.clear_selection()
        self.assertEqual(self.view.everything_chosen(), [])
        self.view.choose((POLYGON, 0))
        self.view.choose((POLYGON, 2), add=True)
        self.drawing.polygons.pop()
        self.view.make_squares()
        self.assertEqual(self.view.everything_chosen(), [(POLYGON, 0)])


# Class `CircleTest`:
class CircleTest(unittest.TestCase):
    """A circle's diameter is a formula, drawn at the drawing's scale."""

    def test_radius_as_drawn(self) -> None:
        """Its radius as drawn, in the layout too; a press inside it
        chooses it."""
        editor: CADEditor = CADEditor(
            drawing_from_text(VISE_BLOCK.read_text(), "vise")
        )
        view: OutlineView = editor.view
        drawing: Drawing = view.drawing
        drawing.scale = 10.0 / 25.4
        circle = drawing.circles[0]
        circle.diameter = "2 in"
        self.assertAlmostEqual(view.circle_radius(circle), 10.0)
        self.assertAlmostEqual(
            view.shape_layout().circles[circle.name][1], 10.0
        )
        center: tuple[float, float] = drawing.points[
            drawing.names.index(circle.center)
        ]
        self.assertEqual(
            view.thing_at((center[0] + 9.0, center[1])), (CIRCLE, 0)
        )
        editor.deleteLater()
        qt_app.process_events()


# Class `HoleTest`:
class HoleTest(unittest.TestCase):
    """Holes bound once at load."""

    def test_bound_at_load(self) -> None:
        """A hole bound to nothing is bound where it is; one bound
        already keeps its binding; one outside every shape stays
        unbound."""
        text: str = TWO_SQUARES + (
            '\n[[holes]]\nkind = "plain"\nat = [50.0, 50.0]\nletter = "D"\n'
        )
        view: OutlineView = OutlineView(drawing_from_text(text, "two"))
        self.assertEqual(
            [(hole.kind, hole.on) for hole in view.drawing.holes],
            [(PLAIN, "inner"), (PLAIN, "right"), (PLAIN, "")],
        )
        view.deleteLater()
        qt_app.process_events()


if __name__ == "__main__":
    unittest.main()
