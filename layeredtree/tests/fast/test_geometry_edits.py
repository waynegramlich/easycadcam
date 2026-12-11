"""Tests of `Geometry`'s own edits (`T.ge~4` #S3, #m48c, #m48d):
snapshots, corners added and removed, circles."""

import unittest
from dataclasses import dataclass, field

from layeredtree.drawing.dimensions import ANGLE, HORIZONTAL, Dimension
from layeredtree.drawing.geometry_file import Circle, Geometry, Polygon


# Function `square()`:
def square() -> Geometry:
    """Return a 4 by 4 square, its bottom dimensioned by `W`.

    Returns:
    * (`Geometry`): The square.
    """
    return Geometry(
        [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)],
        polygons=[Polygon("P1", ["V1", "V2", "V3", "V4"])],
        dimensions=[Dimension("W", HORIZONTAL, 0, 1, 1.0, 0.5)],
    )


# Class `Edited`:
@dataclass(slots=True)
class Edited(Geometry):
    """A drawing with an editor's own state, which undo leaves be.

    Attributes:
    * `scale` (`float`): The editor's state.

    Constructor:
    * `Edited(points, names, polygons, circles, text_height, turns,
      letters, dimensions, note_radius)`
    """

    # Remaining attributes (alphabetized):
    scale: float = field(init=False, default=0.0)


class GeometryEditsTest(unittest.TestCase):
    """What every editor does to a drawing."""

    def test_snapshot(self) -> None:
        """A snapshot is unchanged by later edits; restoring it brings
        back what it held, in the same lists."""
        geometry: Geometry = square()
        points: list[tuple[float, float]] = geometry.points
        saved: Geometry = geometry.snapshot()
        geometry.points[0] = (9.0, 9.0)
        geometry.polygons[0].vertices.pop()
        self.assertEqual(saved.points[0], (0.0, 0.0))
        self.assertEqual(len(saved.polygons[0].vertices), 4)
        geometry.restore(saved)
        self.assertIs(geometry.points, points)
        self.assertEqual(geometry, square())

    def test_editor_state_kept(self) -> None:
        """Restoring leaves what is not in the file (an editor's own
        state) as it is."""
        edited: Edited = Edited([(0.0, 0.0)])
        saved: Edited = edited.snapshot()
        edited.scale = 2.0
        edited.points[0] = (1.0, 1.0)
        edited.restore(saved)
        self.assertEqual(edited.points[0], (0.0, 0.0))
        self.assertEqual(edited.scale, 2.0)

    def test_insert(self) -> None:
        """A corner splitting an edge goes last, joins the polygon
        between the edge's ends, and an angle on the edge reaches
        it."""
        geometry: Geometry = square()
        geometry.dimensions.append(
            Dimension("A", ANGLE, 1, 2, 1.0, 0.5, start_to=2, end_to=3)
        )
        index: int = geometry.insert((2.0, 4.0), (2, 3))
        self.assertEqual(index, 4)
        self.assertEqual(geometry.polygons[0].vertices[3], "V5")
        self.assertEqual(geometry.dimensions[1].end_to, 4)

    def test_remove(self) -> None:
        """A removed corner takes its dimensions and polygon place;
        the others are renumbered."""
        geometry: Geometry = square()
        geometry.dimensions.append(Dimension("H", HORIZONTAL, 2, 3, 1.0, 0.5))
        geometry.remove(0)
        self.assertEqual(geometry.points[0], (4.0, 0.0))
        self.assertEqual(geometry.polygons[0].vertices, ["V2", "V3", "V4"])
        self.assertEqual(len(geometry.dimensions), 1)
        self.assertEqual(
            (geometry.dimensions[0].start, geometry.dimensions[0].end),
            (1, 2),
        )

    def test_circle(self) -> None:
        """A new circle stands at its polygon's middle, its diameter in
        plain grid steps; its center vertex removed, it goes."""
        geometry: Geometry = square()
        self.assertEqual(geometry.new_circle(7), "")
        name: str = geometry.new_circle(0)
        self.assertEqual(geometry.points[-1], (2.0, 2.0))
        self.assertEqual(
            geometry.circles, [Circle(name, geometry.names[-1], "0.6667")]
        )
        geometry.remove(len(geometry.points) - 1)
        self.assertEqual(geometry.circles, [])


if __name__ == "__main__":
    unittest.main()
