"""Tests of `layeredtree.drawing.geometry_file`: corners, polygons and
circles, written and read (`T.ge~4` #S2)."""

import tomllib
import unittest

from layeredtree.drawing.geometry_file import (
    FIRST_POLYGON,
    Circle,
    Geometry,
    GeometryReader,
    Polygon,
    shape_lines,
)

# Two squares sharing an edge, and a circle about a corner.
SQUARES: Geometry = Geometry(
    [(0.0, 0.0), (0.0, 2.0), (2.0, 2.0), (2.0, 0.0), (4.0, 0.0), (4.0, 2.0)],
    polygons=[
        Polygon("left", ["V1", "V2", "V3", "V4"]),
        Polygon("right", ["V4", "V3", "V6", "V5"]),
    ],
    circles=[Circle("hole", "V3", "0.5")],
)


# Function `read()`:
def read(lines: list[str]) -> tuple[Geometry, list[str]]:
    """Return what a reader makes of `shape_lines()`'s text.

    Arguments:
    * `lines` (`list[str]`): The lines.

    Returns:
    * (`tuple[Geometry, list[str]]`): The geometry and the problems.
    """
    data: dict[str, object] = tomllib.loads("\n".join(lines))
    reader: GeometryReader = GeometryReader("test")
    names: list[str] = []
    points: list[tuple[float, float]] = reader.vertices(
        data.get("vertices", []), names
    )
    geometry: Geometry = Geometry(points, names, polygons=[])
    geometry.polygons.clear()
    reader.polygons(data.get("polygons"), geometry)
    reader.circles(data.get("circles", []), geometry)
    return geometry, reader.problems


class GeometryFileTest(unittest.TestCase):
    """The base of every geometry file."""

    def test_round_trip(self) -> None:
        """The lines read back as the same geometry."""
        back: Geometry
        problems: list[str]
        back, problems = read(shape_lines(SQUARES))
        self.assertEqual(problems, [])
        self.assertEqual(back, SQUARES)

    def test_first_polygon(self) -> None:
        """Corners with no polygon get one through them all, named
        `FIRST_POLYGON`, and fresh `V` names."""
        geometry: Geometry = Geometry([(0.0, 0.0), (1.0, 0.0), (0, 1.0)])
        self.assertEqual(geometry.names, ["V1", "V2", "V3"])
        self.assertEqual(
            geometry.polygons, [Polygon(FIRST_POLYGON, ["V1", "V2", "V3"])]
        )

    def test_shapes(self) -> None:
        """Loops, shared edges once, neighbours, names and renames."""
        geometry: Geometry = read(shape_lines(SQUARES))[0]
        self.assertEqual(geometry.loops(), [[0, 1, 2, 3], [3, 2, 5, 4]])
        self.assertEqual(len(geometry.edges()), 7)
        self.assertEqual(geometry.sharing(2), ["left", "right"])
        self.assertEqual(geometry.neighbours(4), (5, 3))
        self.assertEqual(geometry.new_polygon_name(), "P2")
        self.assertEqual(geometry.new_name(), "V7")
        geometry.rename_vertex("V3", "Top")
        self.assertEqual(geometry.circles[0].center, "Top")
        self.assertIn("Top", geometry.polygons[1].vertices)

    def test_problems(self) -> None:
        """Bad names, too few corners and unknown vertices are noted,
        each naming its entry."""
        problems: list[str] = read(
            [
                "[[vertices]]",
                'name = "1x"',
                "at = [0.0, 0.0]",
                "[[polygons]]",
                'name = "P1"',
                'vertices = ["V1", "V2", "V3"]',
                "[[circles]]",
                'name = "C1"',
                'center = "nowhere"',
                'diameter = "1"',
            ]
        )[1]
        self.assertTrue(any("vertices[0]: name" in each for each in problems))
        self.assertTrue(any("3 at least" in each for each in problems))
        self.assertTrue(any("polygons[0]" in each for each in problems))
        self.assertTrue(any("circles[0]: center" in each for each in problems))
        twice: list[str] = read(
            [
                f'[[vertices]]\nname = "A"\nat = [{index}.0, 0.0]'
                for index in range(3)
            ]
        )[1]
        self.assertEqual(
            twice,
            [
                "test: vertices[1]: name = 'A': is used twice",
                "test: vertices[2]: name = 'A': is used twice",
                "test: polygons: needs at least one [[polygons]] table",
            ],
        )


if __name__ == "__main__":
    unittest.main()
