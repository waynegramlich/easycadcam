"""Tests of `layeredtree/drawing/bindings.py`: where a point is, and
what moves with what (`T.ge~4` #q92-#q97), as tables of cases."""

import math
import unittest

from layeredtree.drawing.anchors import Anchor, BindingError, Place
from layeredtree.drawing.bindings import (
    Layout,
    Moves,
    fraction_along,
    layout_of,
    locate,
    moves,
    rider_shift,
    standing_on,
)
from layeredtree.drawing.geometry_file import Circle, Geometry, Polygon

# Two boxes sharing an edge (P1-P2), a box inside the left one, a
# circle inside the right one, and a "C" apart.
POINTS: list[tuple[float, float]] = [
    (0.0, 0.0),
    (4.0, 0.0),
    (4.0, 4.0),
    (0.0, 4.0),
    (8.0, 0.0),
    (8.0, 4.0),
    (1.0, 1.0),
    (2.0, 1.0),
    (2.0, 2.0),
    (1.0, 2.0),
    (6.0, 2.0),
    (10.0, 0.0),
    (14.0, 0.0),
    (14.0, 1.0),
    (11.0, 1.0),
    (11.0, 3.0),
    (14.0, 3.0),
    (14.0, 4.0),
    (10.0, 4.0),
]
NAMES: list[str] = [f"P{at}" for at in range(len(POINTS))]


# Function `layout()`:
def layout() -> Layout:
    """Return the drawing above, the inner box standing on the left
    one."""
    return Layout(
        list(POINTS),
        list(NAMES),
        {
            "left": [0, 1, 2, 3],
            "right": [1, 4, 5, 2],
            "inner": [6, 7, 8, 9],
            "cee": list(range(11, 19)),
        },
        {"dot": (10, 1.0)},
        {"inner": "left"},
    )


class LocateTest(unittest.TestCase):
    """Where a point is, most exact first."""

    def test_places(self) -> None:
        """Corner, edge (a shared one too), the smallest shape holding
        it, a circle's rim, a "C"'s gap, nowhere."""
        cases: list[tuple[tuple[float, float], Anchor]] = [
            ((0.1, 0.0), Anchor(Place.CORNER, "P0")),
            ((4.1, 2.0), Anchor(Place.EDGE, "P1", "P2", 0.5)),
            ((1.0, 0.0), Anchor(Place.EDGE, "P0", "P1", 0.25)),
            ((1.5, 1.5), Anchor(Place.SHAPE, "inner")),
            ((3.0, 3.0), Anchor(Place.SHAPE, "left")),
            ((6.5, 2.0), Anchor(Place.SHAPE, "dot")),
            ((7.1, 2.0), Anchor(Place.SHAPE, "dot")),
            ((7.0, 3.5), Anchor(Place.SHAPE, "right")),
            ((10.5, 2.0), Anchor(Place.SHAPE, "cee")),
            ((12.0, 2.0), Anchor()),
            ((20.0, 20.0), Anchor()),
        ]
        point: tuple[float, float]
        anchor: Anchor
        for point, anchor in cases:
            with self.subTest(point=point):
                self.assertEqual(locate(layout(), point, 0.25), anchor)

    def test_reach(self) -> None:
        """Just beyond the reach is not on; the nearer of two corners
        wins."""
        self.assertEqual(locate(layout(), (-0.3, -0.3), 0.25), Anchor())
        self.assertEqual(
            locate(layout(), (0.2, 0.0), 4.0), Anchor(Place.CORNER, "P0")
        )

    def test_fraction_along(self) -> None:
        """Along an edge, kept to its ends; an edge of no length: 0."""
        cases: list[tuple[tuple[float, float], str, float]] = [
            ((1.0, 5.0), "P1", 0.25),
            ((-3.0, 0.0), "P1", 0.0),
            ((9.0, 0.0), "P1", 1.0),
            ((2.0, 2.0), "P0", 0.0),
        ]
        point: tuple[float, float]
        end: str
        far: float
        for point, end, far in cases:
            with self.subTest(point=point):
                self.assertEqual(
                    fraction_along(layout(), point, "P0", end), far
                )

    def test_stray_corner(self) -> None:
        """A corner of no shape is never a place."""
        stray: Layout = Layout([(0.0, 0.0)], ["Q"])
        self.assertEqual(locate(stray, (0.0, 0.0), 1.0), Anchor())


class AnchorTextTest(unittest.TestCase):
    """Anchors as files say them."""

    def test_round_trip(self) -> None:
        """Each kind written and read back; a bare name is a shape."""
        cases: list[tuple[Anchor, str]] = [
            (Anchor(), ""),
            (Anchor(Place.SHAPE, "tree"), "tree"),
            (Anchor(Place.CORNER, "P1"), "corner P1"),
            (Anchor(Place.EDGE, "P1", "P2", 0.25), "edge P1 P2 0.25"),
            (Anchor(Place.EDGE, "P1", "P2", 1.0), "edge P1 P2 1"),
        ]
        anchor: Anchor
        text: str
        for anchor, text in cases:
            with self.subTest(text=text):
                self.assertEqual(anchor.text(), text)
                self.assertEqual(Anchor.parse(text), anchor)
        self.assertEqual(Anchor.parse("  "), Anchor())

    def test_bad(self) -> None:
        """What is not an anchor is refused, saying so."""
        bad: str
        for bad in (
            "corner",
            "corner A B",
            "edge A B",
            "edge A B x",
            "edge A B 1.5",
            "edge A B -0.5",
            "edge A B 0.5 x",
            "a b",
        ):
            with self.subTest(text=bad), self.assertRaises(BindingError):
                Anchor.parse(bad)


class MovesTest(unittest.TestCase):
    """What moves, and how far a rider goes."""

    def test_whole_and_stretched(self) -> None:
        """The left box takes the box standing on it; the right box,
        sharing two corners, stretches; a chosen corner moves too."""
        moved: Moves = moves(layout(), {"left"}, {"P4"})
        self.assertEqual(moved.whole, {"left", "inner"})
        self.assertEqual(
            moved.corners,
            {"P0", "P1", "P2", "P3", "P4", "P6", "P7", "P8", "P9"},
        )
        circle: Moves = moves(layout(), {"dot"}, set())
        self.assertEqual(circle.corners, {"P10"})

    def test_shift(self) -> None:
        """Each anchor's share of the move."""
        moved: Moves = moves(layout(), {"left"}, set())
        by: tuple[float, float] = (2.0, -4.0)
        cases: list[tuple[Anchor, tuple[float, float]]] = [
            (Anchor(), (0.0, 0.0)),
            (Anchor(Place.SHAPE, "inner"), (2.0, -4.0)),
            (Anchor(Place.SHAPE, "right"), (0.0, 0.0)),
            (Anchor(Place.CORNER, "P1"), (2.0, -4.0)),
            (Anchor(Place.CORNER, "P4"), (0.0, 0.0)),
            (Anchor(Place.EDGE, "P1", "P4", 0.25), (1.5, -3.0)),
            (Anchor(Place.EDGE, "P4", "P1", 0.25), (0.5, -1.0)),
            (Anchor(Place.EDGE, "P1", "P2", 0.5), (2.0, -4.0)),
        ]
        anchor: Anchor
        far: tuple[float, float]
        for anchor, far in cases:
            with self.subTest(anchor=anchor):
                self.assertEqual(rider_shift(anchor, moved, by), far)

    def test_standing_on(self) -> None:
        """At any depth, a loop followed once, never the shapes
        themselves."""
        deep: Layout = Layout([], [], parents={"b": "a", "c": "b", "d": ""})
        self.assertEqual(standing_on(deep, {"a"}), {"b", "c"})
        loop: Layout = Layout([], [], parents={"a": "b", "b": "a"})
        self.assertEqual(standing_on(loop, {"a"}), {"b"})


class LayoutTest(unittest.TestCase):
    """A drawing's layout."""

    def test_layout_of(self) -> None:
        """Polygons by their corners, circles by center and radius,
        the parents kept."""
        drawing: Geometry = Geometry(
            [(0.0, 0.0), (2.0, 0.0), (0.0, 2.0)],
            ["A", "B", "C"],
            [Polygon("tri", ["A", "B", "C"])],
            [Circle("o", "B", "3")],
        )
        plain: Layout = layout_of(drawing, parents={"o": "tri"})
        self.assertEqual(plain.polygons, {"tri": [0, 1, 2]})
        self.assertEqual(plain.circles, {"o": (1, 1.5)})
        self.assertEqual(plain.parents, {"o": "tri"})
        self.assertEqual(plain.corners_of("o"), ["B"])
        self.assertEqual(plain.corners_of("none"), [])

        # Function `drawn()`:
        def drawn(_circle: Circle) -> float:
            """A radius as drawn."""
            return 5.0

        self.assertEqual(layout_of(drawing, drawn).circles, {"o": (1, 5.0)})

    def test_area_and_edges(self) -> None:
        """Areas; a shared edge listed once."""
        shapes: Layout = layout()
        self.assertEqual(shapes.area("left"), 16.0)
        self.assertEqual(shapes.area("dot"), math.pi)
        self.assertEqual(
            Layout([(0.0, 0.0)], ["O"], circles={"o": (0, 2.0)}).area("o"),
            4.0 * math.pi,
        )
        self.assertEqual(len(shapes.edges()), 4 + 3 + 4 + 8)
        self.assertTrue(shapes.holds("left", (4.0, 2.0)))
        self.assertFalse(shapes.holds("left", (4.2, 2.0)))
        self.assertTrue(shapes.holds("left", (4.2, 2.0), 0.25))


if __name__ == "__main__":
    unittest.main()
