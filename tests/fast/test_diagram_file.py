"""Tests of `layeredtree.drawing.diagram_file` and `diagram_svg`:
overview diagrams, written, read and drawn (`T.ge~4` #S4)."""

import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from layeredtree.drawing.diagram_file import (
    Diagram,
    diagram_from_text,
    diagram_text,
    drawing_path,
    is_diagram,
    writable,
)
from layeredtree.drawing.diagram_svg import (
    Mark,
    arrow_marks,
    bounds,
    diagram_svg,
    label_marks,
    marks,
    rounded,
)
from layeredtree.drawing.dimensions import HORIZONTAL, Dimension
from layeredtree.drawing.geometry_file import Circle, GeometryError, Polygon
from layeredtree.drawing.letters import Letter
from layeredtree.drawing.looks import (
    Arrow,
    Heads,
    Label,
    LineStyle,
    Style,
    next_heads,
    next_line,
)

# A box with a circle beside it, a label and an arrow between them.
BOX: Diagram = Diagram(
    [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0), (8.0, 1.0)],
    polygons=[Polygon("box", ["V1", "V2", "V3", "V4"])],
    circles=[Circle("ring", "V5", "2")],
    styles=[
        Style("box", "#1f5fbf", "#dce8ff", LineStyle.DASHED, 2.0),
    ],
    labels=[Label("Tree", (2.0, 1.0), 0.8, "#c0392b", 1.5, 0.2)],
    arrows=[Arrow((4.0, 1.0), (7.0, 1.0), heads=Heads.BOTH)],
)


class DiagramFileTest(unittest.TestCase):
    """Diagram files."""

    def test_solid_corners(self) -> None:
        """The corners shapes are made of: the polygons' and the
        circles' centers, never a free corner nor a center that names
        no corner (`T.t~5` #q19)."""
        loose: Diagram = Diagram(
            [*BOX.points, (9.0, 9.0)],
            polygons=[Polygon("box", ["V1", "V2", "V3", "V4"])],
            circles=[Circle("ring", "V5", "2"), Circle("gone", "V99", "1")],
        )
        self.assertEqual(loose.solid_corners(), {0, 1, 2, 3, 4})

    def test_round_trip(self) -> None:
        """What is written reads back the same, and writes the same."""
        text: str = diagram_text(BOX)
        self.assertTrue(text.startswith('kind = "diagram"\nformat = "1.5"'))
        back: Diagram = diagram_from_text(text, "box.diagram.toml")
        self.assertEqual(back, BOX)
        self.assertEqual(diagram_text(back), text)
        self.assertTrue(writable(text))
        self.assertFalse(writable(text.replace('"1.5"', '"1.9"')))
        self.assertTrue(writable(text.replace('"1.5"', '"1.1"')))

    def test_letters_and_dimensions(self) -> None:
        """A diagram's letters and dimensions (format 1.1, `T.ge~4`
        #m63) read back the same; a dimension's letter must exist."""
        sized: Diagram = diagram_from_text(diagram_text(BOX), "x")
        sized.letters.append(Letter("W", "Width", "4", "The box."))
        sized.dimensions.append(Dimension("W", HORIZONTAL, 0, 1, 1.0, 0.5))
        text: str = diagram_text(sized)
        self.assertIn("[letters.W]", text)
        self.assertIn('from = "V1"', text)
        back: Diagram = diagram_from_text(text, "x")
        self.assertEqual(back, sized)
        self.assertEqual(diagram_text(back), text)
        with self.assertRaises(GeometryError) as caught:
            diagram_from_text(text.replace("[letters.W]", "[letters.Q]"), "x")
        self.assertIn("letter 'W' is not in [letters]", str(caught.exception))

    def test_show_dimensions(self) -> None:
        """[Show Dimensions] off is kept in the file (`T.ge~4` #m58);
        on, the default, writes nothing; anything else is noted."""
        self.assertNotIn("show_dimensions", diagram_text(BOX))
        hidden: Diagram = diagram_from_text(diagram_text(BOX), "x")
        hidden.show_dimensions = False
        text: str = diagram_text(hidden)
        self.assertIn("show_dimensions = false", text)
        self.assertFalse(diagram_from_text(text, "x").show_dimensions)
        with self.assertRaises(GeometryError) as caught:
            diagram_from_text(text.replace("= false", '= "no"'), "x")
        self.assertIn("show_dimensions", str(caught.exception))

    def test_attached(self) -> None:
        """A label in a box and an arrow's end on it (`T.ge~4` #m50,
        #m51) are kept, follow the box's new name, and are let go
        when it is deleted; a shape that is not there is noted."""
        sized: Diagram = diagram_from_text(diagram_text(BOX), "x")
        sized.labels[0].inside = "box"
        sized.arrows[0].end_on = "ring"
        text: str = diagram_text(sized)
        self.assertIn('inside = "box"', text)
        self.assertIn('end_on = "ring"', text)
        self.assertNotIn("start_on", text)
        back: Diagram = diagram_from_text(text, "x")
        self.assertEqual(back, sized)
        with self.assertRaises(GeometryError) as caught:
            diagram_from_text(
                text.replace('end_on = "ring"', 'end_on = "nothing"'), "x"
            )
        self.assertIn(
            "end_on = 'nothing': is not a shape", str(caught.exception)
        )
        back.rename_shape("box", "frame")
        self.assertEqual(back.labels[0].inside, "frame")
        back.drop_shape("ring")
        self.assertEqual(back.arrows[0].end_on, "")

    def test_rounded(self) -> None:
        """A box's rounded corners (`T.ge~4` #m55) are kept, and drawn
        cut back along its edges, inside its corners; 0 keeps them
        sharp; a bad rounding is noted."""
        self.assertNotIn("rounding", diagram_text(BOX))
        sized: Diagram = diagram_from_text(diagram_text(BOX), "x")
        sized.style_of("box").rounding = 0.5
        text: str = diagram_text(sized)
        self.assertIn("rounding = 0.5", text)
        self.assertEqual(diagram_from_text(text, "x"), sized)
        with self.assertRaises(GeometryError) as caught:
            diagram_from_text(text.replace("rounding = 0.5", "rounding = -1"))
        self.assertIn("rounding = -1", str(caught.exception))
        square: tuple[tuple[float, float], ...] = (
            (0.0, 0.0),
            (4.0, 0.0),
            (4.0, 2.0),
            (0.0, 2.0),
        )
        self.assertEqual(rounded(square, 0.0), square)
        outline = rounded(square, 0.5)
        self.assertGreater(len(outline), 4)
        self.assertIn((0.5, 0.0), outline)
        self.assertIn((0.0, 0.5), outline)
        self.assertNotIn((0.0, 0.0), outline)
        self.assertTrue(
            all(0.0 <= x <= 4.0 and 0.0 <= y <= 2.0 for x, y in outline)
        )
        # At most half an edge: a 2 tall box's ends meet in the middle.
        self.assertIn((4.0, 1.0), rounded(square, 5.0))
        self.assertNotIn((4.0, 0.0), rounded(square, 5.0))
        self.assertGreater(len(marks(sized)[0].points), 4)

    def test_only_text(self) -> None:
        """A diagram may be only a label: no corners or polygons, and
        none is made for it."""
        text: str = diagram_text(Diagram(labels=[Label("Alone", (0.0, 0.0))]))
        self.assertNotIn("[[polygons]]", text)
        back: Diagram = diagram_from_text(text, "x")
        self.assertEqual(back.polygons, [])
        self.assertEqual(back.labels[0].text, "Alone")

    def test_problems(self) -> None:
        """Bad colours, styles of no shape, slants, heads and points
        are each noted, naming the entry."""
        text: str = diagram_text(BOX)
        bad: dict[str, str] = {
            'stroke = "#1f5fbf"': 'stroke = "blue"',
            'shape = "box"': 'shape = "nothing"',
            "slant = 0.2": "slant = 0.9",
            'heads = "both"': 'heads = "many"',
            "end = [7.0, 1.0]": "end = [7.0]",
            'diameter = "2"': 'diameter = "big"',
            'kind = "diagram"': 'kind = "outline"',
        }
        old: str
        new: str
        for old, new in bad.items():
            with self.subTest(new=new):
                self.assertIn(old, text)
                with self.assertRaises(GeometryError) as caught:
                    diagram_from_text(text.replace(old, new), "d")
                self.assertIn("d: ", str(caught.exception))
        with self.assertRaises(GeometryError):
            diagram_from_text("kind = [", "d")

    def test_names(self) -> None:
        """A diagram's drawing is `NAME.svg` beside it."""
        path: Path = Path("guide/layers.diagram.toml")
        self.assertTrue(is_diagram(path))
        self.assertFalse(is_diagram(Path("drill.mechdraw.toml")))
        self.assertEqual(drawing_path(path), Path("guide/layers.svg"))

    def test_cycles(self) -> None:
        """[Line] and [Heads] come back to the start."""
        line: LineStyle = LineStyle.SOLID
        heads: Heads = Heads.END
        seen_lines: set[LineStyle] = set()
        seen_heads: set[Heads] = set()
        for _ in range(3):
            seen_lines.add(line)
            seen_heads.add(heads)
            line = next_line(line)
            heads = next_heads(heads)
        self.assertEqual(line, LineStyle.SOLID)
        self.assertEqual(heads, Heads.END)
        self.assertEqual(seen_lines, set(LineStyle))
        self.assertEqual(seen_heads, set(Heads))

    def test_shapes_follow(self) -> None:
        """A shape's look follows its renaming and goes with it."""
        diagram: Diagram = diagram_from_text(diagram_text(BOX), "x")
        diagram.rename_shape("box", "frame")
        self.assertEqual(diagram.look_of("frame").stroke, "#1f5fbf")
        diagram.drop_shape("frame")
        self.assertEqual(diagram.styles, [])
        self.assertEqual(diagram.look_of("ring").stroke, "#000000")
        diagram.style_of("ring").fill = "#ffffff"
        self.assertEqual(len(diagram.styles), 1)


class NamesGivenTest(unittest.TestCase):
    """Every label and arrow has a name, and no name is given twice,
    even after a save and a read (`T.ge~4` #u43a)."""

    def test_named(self) -> None:
        """A drawing names its labels and arrows; the file keeps the
        names and the counts."""
        self.assertEqual(BOX.labels[0].name, "L1")
        self.assertEqual(BOX.arrows[0].name, "A1")
        text: str = diagram_text(BOX)
        self.assertIn("names_given = { A = 1, L = 1, V = 5 }", text)
        self.assertIn('[[labels]]\nname = "L1"', text)
        self.assertIn('[[arrows]]\nname = "A1"', text)

    def test_never_again(self) -> None:
        """A deleted label's, arrow's, corner's or shape's name is not
        given again, after a save and a read too."""
        drawing: Diagram = Diagram(
            [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)],
            polygons=[Polygon("P1", ["V1", "V2", "V3"])],
            labels=[Label("a", (1.0, 1.0)), Label("b", (2.0, 1.0))],
            arrows=[Arrow((0.0, 0.0), (1.0, 1.0))],
        )
        self.assertEqual([each.name for each in drawing.labels], ["L1", "L2"])
        self.assertEqual(drawing.new_polygon_name(), "P2")
        drawing.labels.pop()
        drawing.arrows.pop()
        drawing.points.pop()
        drawing.names.pop()
        back: Diagram = diagram_from_text(diagram_text(drawing), "d")
        back.labels.append(Label("c", (3.0, 1.0)))
        back.arrows.append(Arrow((0.0, 0.0), (2.0, 2.0)))
        back.fill_names()
        self.assertEqual(back.labels[-1].name, "L3")
        self.assertEqual(back.arrows[-1].name, "A2")
        self.assertEqual(back.new_name(), "V5")
        self.assertEqual(back.new_polygon_name(), "P3")
        self.assertEqual(back.new_circle_name(), "C2")

    def test_named_when_written(self) -> None:
        """A label added without a name is named as the file is
        written, and counted."""
        drawing: Diagram = diagram_from_text(diagram_text(BOX), "d")
        drawing.labels.append(Label("new", (1.0, 1.0)))
        text: str = diagram_text(drawing)
        self.assertIn('name = "L2"', text)
        self.assertIn("L = 2", text)

    def test_copies_renamed(self) -> None:
        """A label with another's name (a copy) is given a new one;
        a name of its own kept."""
        drawing: Diagram = Diagram(
            labels=[
                Label("a", (1.0, 1.0), name="L7"),
                Label("b", (2.0, 1.0), name="L7"),
                Label("c", (2.0, 1.0), name="Title"),
            ],
        )
        self.assertEqual(
            [each.name for each in drawing.labels], ["L7", "L8", "Title"]
        )

    def test_older_file(self) -> None:
        """A 1.4 file, with no names, reads with them given."""
        text: str = (
            'kind = "diagram"\nformat = "1.4"\n\n[[labels]]\n'
            'text = "x"\nat = [1.0, 1.0]\n'
        )
        self.assertEqual(diagram_from_text(text, "d").labels[0].name, "L1")

    def test_bad_counts(self) -> None:
        """A bad `names_given`, or a name that is not text, is
        refused, saying where."""
        bad: str
        for bad in ("names_given = 3", "names_given = { V = -1 }"):
            with self.assertRaisesRegex(GeometryError, "names_given"):
                diagram_from_text(
                    f'kind = "diagram"\nformat = "1.5"\n{bad}\n', "d"
                )
        with self.assertRaisesRegex(GeometryError, "is not text"):
            diagram_from_text(
                'kind = "diagram"\nformat = "1.5"\n\n[[labels]]\n'
                'name = 3\ntext = "x"\nat = [1.0, 1.0]\n',
                "d",
            )


class DiagramSvgTest(unittest.TestCase):
    """A diagram's marks and its `.svg`."""

    def test_marks(self) -> None:
        """The box in its look, the circle, the arrow's line and two
        heads, then the label's strokes, in that order."""
        found: list[Mark] = marks(BOX)
        self.assertEqual(found[0].fill, "#dce8ff")
        self.assertEqual(found[0].line, LineStyle.DASHED)
        self.assertTrue(found[1].closed)
        self.assertEqual(len(arrow_marks(BOX.arrows[0])), 3)
        self.assertEqual(found[2:5], arrow_marks(BOX.arrows[0]))
        self.assertEqual(found[5:], label_marks(BOX.labels[0]))

    def test_slant(self) -> None:
        """A slanted label leans right: its tops move right, its base
        line stays."""
        upright: Label = Label("I", (0.0, 0.0), 1.0)
        leaning: Label = Label("I", (0.0, 0.0), 1.0, slant=0.25)
        low: tuple[float, float]
        high: tuple[float, float]
        low, high = bounds(label_marks(upright))
        lean_low: tuple[float, float]
        lean_high: tuple[float, float]
        lean_low, lean_high = bounds(label_marks(leaning))
        self.assertAlmostEqual(lean_low[0], low[0])
        self.assertAlmostEqual(lean_high[0], high[0] + 0.25)

    def test_svg(self) -> None:
        """The `.svg` is XML, on white, with the box's colours and
        dashes, sized in millimeters."""
        text: str = diagram_svg(BOX)
        root: ET.Element = ET.fromstring(text)
        self.assertTrue(root.attrib["width"].endswith("mm"))
        paths: list[ET.Element] = root.findall(
            "{http://www.w3.org/2000/svg}path"
        )
        self.assertEqual(len(paths), len(marks(BOX)))
        self.assertEqual(paths[0].attrib["fill"], "#dce8ff")
        self.assertEqual(paths[0].attrib["stroke"], "#1f5fbf")
        self.assertIn("stroke-dasharray", paths[0].attrib)
        self.assertNotIn("stroke-dasharray", paths[1].attrib)
        self.assertEqual(diagram_svg(Diagram()).count("<path"), 0)


class ParentsTest(unittest.TestCase):
    """What a shape stands on (`T.ge~4` #q97, #s03): kept on the
    shape, written and read, followed by renames and deletions."""

    def nested(self) -> Diagram:
        """Return a box holding a box holding a circle."""
        return Diagram(
            [
                (0.0, 0.0),
                (8.0, 0.0),
                (8.0, 8.0),
                (0.0, 8.0),
                (1.0, 1.0),
                (5.0, 1.0),
                (5.0, 5.0),
                (1.0, 5.0),
                (3.0, 3.0),
            ],
            [f"V{at}" for at in range(9)],
            [
                Polygon("outer", ["V0", "V1", "V2", "V3"]),
                Polygon("inner", ["V4", "V5", "V6", "V7"], "outer"),
            ],
            [Circle("dot", "V8", "1", "inner")],
        )

    def test_round_trip(self) -> None:
        """Written as each shape's `on`, read back the same."""
        nested: Diagram = self.nested()
        text: str = diagram_text(nested)
        self.assertIn('name = "inner"\nvertices = ', text)
        self.assertIn('diameter = "1"\non = "inner"\n', text)
        self.assertEqual(text.count("on = "), 2)
        self.assertEqual(diagram_from_text(text), nested)
        self.assertEqual(
            nested.parents(), {"outer": "", "inner": "outer", "dot": "inner"}
        )
        self.assertEqual(nested.parent_of("none"), "")
        nested.set_parent("none", "outer")
        self.assertEqual(nested.parents()["dot"], "inner")
        nested.set_parent("inner", "")
        self.assertEqual(nested.parent_of("inner"), "")

    def test_center_forgotten(self) -> None:
        """A circle gone with its center: what stood on it stands on
        what it stood on."""
        nested: Diagram = self.nested()
        nested.polygons[1].on = "dot"
        nested.circles[0].on = "outer"
        nested.forget_vertex("V8")
        self.assertEqual(nested.circles, [])
        self.assertEqual(nested.parent_of("inner"), "outer")

    def test_renamed_and_dropped(self) -> None:
        """A renamed parent is followed; a deleted one's children stand
        on its parent."""
        nested: Diagram = self.nested()
        nested.rename_shape("inner", "middle")
        nested.polygons[1].name = "middle"
        self.assertEqual(nested.parent_of("dot"), "middle")
        nested.polygons.pop(1)
        nested.drop_shape("middle", "outer")
        self.assertEqual(nested.parent_of("dot"), "outer")

    def test_refused(self) -> None:
        """A parent that is no shape, not a name, or a loop of them,
        each named."""
        text: str = diagram_text(self.nested())
        cases: list[tuple[str, str, str]] = [
            ('on = "inner"', 'on = "nothing"', "is not a shape"),
            ('on = "inner"', "on = 3", "is not a shape's name"),
            (
                'vertices = ["V0", "V1", "V2", "V3"]\n',
                'vertices = ["V0", "V1", "V2", "V3"]\non = "dot"\n',
                "go round in a loop",
            ),
        ]
        old: str
        new: str
        said: str
        for old, new, said in cases:
            with (
                self.subTest(new=new),
                self.assertRaisesRegex(GeometryError, said),
            ):
                diagram_from_text(text.replace(old, new))


class AnchorsTest(unittest.TestCase):
    """What a label or an arrow's end is bound to, in the file
    (`T.ge~4` #q96): a shape, a corner or an edge."""

    def bound(self) -> Diagram:
        """Return the box with a label on a corner, an arrow from an
        edge to the circle."""
        diagram: Diagram = Diagram(
            [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0), (8.0, 1.0)],
            ["A", "B", "C", "D", "E"],
            [Polygon("box", ["A", "B", "C", "D"])],
            [Circle("ring", "E", "2")],
            labels=[Label("x", (4.0, 0.0), inside="corner B")],
            arrows=[
                Arrow(
                    (4.0, 1.0),
                    (7.0, 1.0),
                    start_on="edge B C 0.5",
                    end_on="ring",
                )
            ],
        )
        return diagram

    def test_read_back(self) -> None:
        """Each kind written and read back."""
        bound: Diagram = self.bound()
        self.assertEqual(diagram_from_text(diagram_text(bound)), bound)

    def test_refused(self) -> None:
        """An anchor naming no corner, no shape, or not an anchor."""
        text: str = diagram_text(self.bound())
        cases: list[tuple[str, str]] = [
            ('"corner B"', '"corner Z"'),
            ('"edge B C 0.5"', '"edge B Z 0.5"'),
            ('"edge B C 0.5"', '"edge B C 7"'),
            ('end_on = "ring"', 'end_on = "nothing"'),
            ('end_on = "ring"', "end_on = 3"),
        ]
        old: str
        new: str
        for old, new in cases:
            with (
                self.subTest(new=new),
                self.assertRaisesRegex(
                    GeometryError, "is not a shape, corner or edge"
                ),
            ):
                diagram_from_text(text.replace(old, new))

    def test_corner_renamed_and_gone(self) -> None:
        """A renamed corner is followed; a gone one binds to nothing;
        others are left."""
        bound: Diagram = self.bound()
        bound.rename_vertex("C", "K")
        self.assertEqual(bound.arrows[0].start_on, "edge B K 0.5")
        bound.rename_vertex("B", "J")
        self.assertEqual(bound.labels[0].inside, "corner J")
        self.assertEqual(bound.arrows[0].start_on, "edge J K 0.5")
        self.assertEqual(bound.arrows[0].end_on, "ring")
        bound.change_anchors("A", "")
        self.assertEqual(bound.labels[0].inside, "corner J")
        bound.change_anchors("ring", "Q")
        self.assertEqual(bound.arrows[0].end_on, "ring")
        bound.arrows[0].end_on = "corner E"
        bound.rename_vertex("E", "F")
        self.assertEqual(bound.arrows[0].end_on, "corner F")
        bound.forget_vertex("K")
        self.assertEqual(bound.arrows[0].start_on, "")
        self.assertEqual(bound.labels[0].inside, "corner J")


if __name__ == "__main__":
    unittest.main()
