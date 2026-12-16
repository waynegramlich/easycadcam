"""An outline file drawn as a diagram (`T.sfoe~6.4`): no Qt here.

`outline_sheet()` turns what an outline file holds (`Outline`) into a
`diagram.Sheet`: the outline, its dimensions with their letters and
its marks, the same shapes the editor shows (#S2).  The sheet is in
drawing steps, its corners as drawn (an outline file is a template,
#457), so each dimension's `offset` and `along` apply as they are
(#292).
"""

from dataclasses import replace

from layeredtree.drawing.appearance import STANDARD_HATCHES, Hatch
from layeredtree.drawing.diagram import (
    FONT_STEP,
    TEXT,
    Sheet,
    Stroke,
    Weight,
    center_mark,
    note,
    on_paper,
    placed,
    starting_height,
)
from layeredtree.drawing.dimension_diagram import (
    NOTE,
    Fillet,
    circle_radius,
    circle_stroke,
    dimension_strokes,
    drawing_scale,
    fillet_arcs,
    letter_title,
    rounded,
    turned_strokes,
)
from layeredtree.drawing.dimensions import (
    ON_AXIS,
    RADIUS,
    Dimension,
    is_mark,
)
from layeredtree.drawing.geometry import (
    ArcSegment,
    LineSegment,
    Point,
    XYSegment,
)
from layeredtree.drawing.geometry_file import Circle
from layeredtree.drawing.values import (
    evaluate,
    letter_values,
)

from ..model import Length
from ..screws import Screw, screw
from .outline_attachments import attachment_strokes
from .outline_cuts import cut_strokes
from .outline_file import (
    COUNTERBORED,
    Cut,
    Hole,
    Outline,
)
from .outline_section import (
    GAP,
    Shape,
    cut_line_strokes,
    ring_of,
    section_strokes,
)


# Function `outline_sheet()`:
def outline_sheet(
    outline: Outline,
    text_height: float = 0.0,
    *,
    hatch: Hatch | None = None,
) -> Sheet:
    """Return an outline's diagram.

    Arguments:
    * `outline` (`Outline`): What its file holds.
    * `text_height` (`float`):
      The text height (drawing steps); 0 takes the outline's own, or
      when it has none picks one from its size (#280).
    * `hatch` (`Hatch | None`):
      The hatch of the material it is drawn for (a tool's,
      `appearance.material_look()`), over every polygon
      (`T.sa~6.11` #808, #840); `None` hatches nothing.

    Returns:
    * (`Sheet`): The diagram, its paper the drawing plus a margin.
    """
    # The outline itself, drawn as drawn: an outline file is a template
    # (#457), so the values never move its corners (#299 undone),
    # and a revolved outline's mirror half.
    fillets: dict[int, Fillet] = fillet_arcs(outline)
    strokes: list[Stroke] = outline_strokes(outline, fillets, thin_shared=True)
    if text_height <= 0.0:
        text_height = outline.text_height
    if text_height <= 0.0:
        text_height = starting_height(
            tuple(
                stroke for stroke in strokes if stroke.weight == Weight.THICK
            )
        )

    # Each polygon with a material hatched, under the ink (#808).
    if hatch is not None:
        strokes[:0] = hatch_strokes(outline, fillets, hatch)

    # The holes, each with its center mark (#290).
    scale: float = drawing_scale(outline)
    hole: Hole
    for hole in outline.holes:
        strokes.extend(hole_strokes(outline, hole, scale, text_height))

    # Each cut line's ends, arrows and letters, and its section right
    # of the outline (`T.sa~6.11` #776, #861).
    strokes.extend(
        _sections(outline, fillets, scale, text_height, hatch, strokes)
    )

    # Each circle's center mark (`T.sa~6.11` #789); the circles are
    # among the outline's own strokes.
    strokes.extend(_circle_marks(outline, scale, text_height))
    # Each attachment's symbol (`T.sa~6.11` #889, #895b).
    strokes.extend(attachment_strokes(outline, text_height))

    # Then each dimension, its letter grown or shrunk by its font
    # steps, and the fillets' note; marks are read from the drawing,
    # as on any technical drawing, so not drawn (`T.tfo~6.5` #451).
    # Each letter's text carries its name, value and help as a title
    # (#267).
    titles: dict[str, str] = {
        letter.letter: letter_title(letter) for letter in outline.letters
    }
    # Left out of the diagram, though kept, when not shown (#m58).
    dimension: Dimension
    for dimension in outline.dimensions:
        if is_mark(dimension) or not outline.show_dimensions:
            continue
        height: float = text_height * FONT_STEP**dimension.font_step
        found: list[Stroke] = dimension_strokes(
            outline, dimension, fillets, height
        )
        title: str = titles.get(dimension.letter, "")
        strokes.extend(
            (
                replace(stroke, title=title)
                if title and stroke.role == TEXT
                else stroke
            )
            for stroke in found
        )
    if any(
        dimension.kind == RADIUS and dimension.letter == outline.note_radius
        for dimension in outline.dimensions
    ):
        strokes.extend(
            note(
                tuple(strokes),
                NOTE.format(outline.note_radius),
                text_height,
            )
        )
    cut: list[Stroke] = cut_strokes(outline, strokes, text_height)
    _turn: int
    for _turn in range(outline.turns % 4):
        cut = turned_strokes(cut)
    return on_paper(tuple(cut), text_height)


# Function `hatch_strokes()`:
def hatch_strokes(
    outline: Outline, fillets: dict[int, Fillet], hatch: Hatch
) -> list[Stroke]:
    """Return a hatched area per polygon, all one material's hatch
    (`T.sa~6.11` #840).

    Arguments:
    * `outline` (`Outline`): The outline.
    * `fillets` (`dict[int, Fillet]`): From `fillet_arcs()`.
    * `hatch` (`Hatch`): The material's hatch.

    Returns:
    * (`list[Stroke]`): The hatched areas, corners rounded.
    """
    return [
        Stroke(
            rounded(outline.points, loop, fillets), Weight.THIN, hatch=hatch
        )
        for loop in outline.loops()
    ]


# Function `outline_strokes()`:
def outline_strokes(
    outline: Outline,
    fillets: dict[int, Fillet],
    *,
    thin_shared: bool = False,
) -> list[Stroke]:
    """Return the outline's own strokes, shared by the SVG and the
    editor (#S4): first a thick closed stroke per polygon (#765),
    corners rounded; then, when revolved, the mirror half, thin and
    dashed, each segment not on the axis reflected across it (#294).

    Arguments:
    * `outline` (`Outline`): The outline.
    * `fillets` (`dict[int, Fillet]`): From `fillet_arcs()`.
    * `thin_shared` (`bool`): True (drawings, not [Edit]) to draw an
      edge two polygons share once, thin: it parts one piece, not
      its outside (`T.sa~6.11` #845, #851).  The polygons' strokes
      are then their other edges, in runs.

    Returns:
    * (`list[Stroke]`): The polygons, then the mirror half's strokes
      (and, with `thin_shared`, the shared edges last).
    """
    # The polygons, then their mirror image.
    strokes: list[Stroke] = [
        Stroke(rounded(outline.points, loop, fillets), Weight.THICK)
        for loop in outline.loops()
    ]
    # Each edge once: two polygons share one (#845).
    seen: set[frozenset[Point]] = set()
    segments: list[XYSegment] = []
    stroke: Stroke
    for stroke in strokes:
        segment: XYSegment
        for segment in stroke.segments:
            ends: frozenset[Point] = frozenset((segment.start, segment.end))
            if isinstance(segment, ArcSegment) or ends not in seen:
                seen.add(ends)
                segments.append(segment)
    shared: list[Stroke] = []
    if thin_shared:
        strokes, shared = _thin_shared(outline, strokes)

    # Each cut line, thin and dashed (#776, #861).
    cut: Cut
    for cut in outline.cuts:
        strokes.append(
            Stroke(
                (LineSegment(*_cut_ends(outline, cut)[:2]),),
                Weight.THIN,
                dashed=True,
            )
        )

    # The circles, thick (`T.sa~6.11` #789).
    if outline.circles:
        scale: float = drawing_scale(outline)
        circle: Circle
        for circle in outline.circles:
            strokes.append(
                circle_stroke(
                    outline.points[outline.names.index(circle.center)],
                    circle_radius(outline, circle, scale),
                )
            )
    if outline.revolve:
        strokes.extend(
            Stroke(
                (placed(segment, (0.0, 0.0), mirror=True),),
                Weight.THIN,
                dashed=True,
            )
            for segment in segments
            if abs(segment.start[0]) > ON_AXIS or abs(segment.end[0]) > ON_AXIS
        )
    return strokes + shared


# Function `_thin_shared()`:
def _thin_shared(
    outline: Outline, strokes: list[Stroke]
) -> tuple[list[Stroke], list[Stroke]]:
    """Return the polygons' strokes without the edges two polygons
    share, in runs, and each shared edge once, thin (#845).

    Arguments:
    * `outline` (`Outline`): The outline.
    * `strokes` (`list[Stroke]`): A closed thick stroke per polygon.

    Returns:
    * (`tuple[list[Stroke], list[Stroke]]`): The thick runs, and the
      thin shared edges.
    """
    # A shared edge is straight (a shared corner has no fillet, #798),
    # so it is a line between two corners that both polygons have.
    seen: dict[frozenset[Point], int] = {}
    loop: list[int]
    for loop in outline.loops():
        index: int
        for index, corner in enumerate(loop):
            ends: frozenset[Point] = frozenset(
                (outline.points[corner], outline.points[loop[index - 1]])
            )
            seen[ends] = seen.get(ends, 0) + 1
    shared: set[frozenset[Point]] = {
        ends for ends, count in seen.items() if count > 1
    }
    if not shared:
        return strokes, []

    # Each polygon's other segments, in runs (one run may wrap round).
    thick: list[Stroke] = []
    stroke: Stroke
    for stroke in strokes:
        runs: list[list[XYSegment]] = [[]]
        segment: XYSegment
        for segment in stroke.segments:
            if frozenset((segment.start, segment.end)) in shared:
                runs.append([])
            else:
                runs[-1].append(segment)
        if len(runs) > 1 and runs[0] and runs[-1]:
            runs[0] = runs.pop() + runs[0]
        thick.extend(Stroke(tuple(run), Weight.THICK) for run in runs if run)
    thin: list[Stroke] = [
        Stroke((LineSegment(*sorted(ends)),), Weight.THIN)
        for ends in sorted(shared, key=sorted)
    ]
    return thick, thin


# Function `hole_sizes()`:
def hole_sizes(outline: Outline, hole: Hole) -> tuple[Length, ...]:
    """Return a hole's diameters, the through hole's first.

    A plain hole is its letter's value; a counterbored one is its
    screw's clearance and counterbore (`screws.py`, #328) unless the
    hole gives its own.

    Arguments:
    * `outline` (`Outline`): The outline, for its letters.
    * `hole` (`Hole`): The hole.

    Returns:
    * (`tuple[Length, ...]`): One diameter, or two for a
      counterbored hole; none when its letter or sizes are bad.
    """
    # The letter's value, then the screw's holes from it.
    values: dict[str, str] = {
        letter.letter: letter.default for letter in outline.letters
    }
    try:
        size: Length = Length.parse(values.get(hole.letter, ""))
        if hole.kind != COUNTERBORED:
            return (size,)
        found: Screw = screw(size)
        return (
            (
                Length.parse(hole.clearance)
                if hole.clearance
                else found.clearance
            ),
            (
                Length.parse(hole.counterbore)
                if hole.counterbore
                else found.counterbore
            ),
        )
    except (KeyError, ValueError):
        return ()


# Function `hole_strokes()`:
def hole_strokes(
    outline: Outline, hole: Hole, scale: float, height: float
) -> list[Stroke]:
    """Return a hole's circles, thick, and its center mark, thin.

    Arguments:
    * `outline` (`Outline`): The outline, for its letters.
    * `hole` (`Hole`): The hole.
    * `scale` (`float`): Drawing steps per millimeter (`drawing_scale()`);
      0 when nothing says, and the circles are then drawn one text
      height across, so they still show.
    * `height` (`float`): The text height (drawing steps).

    Returns:
    * (`list[Stroke]`): The circles, then the center mark.
    """
    # The radii, largest last, so the center lines reach past it.
    radii: list[float] = [
        size.mm() * scale / 2.0 for size in hole_sizes(outline, hole)
    ]
    if scale <= 0.0 or not radii:
        radii = [
            height / 2.0 * (index + 1) for index in range(len(radii) or 1)
        ]
    strokes: list[Stroke] = [
        circle_stroke(hole.at, radius) for radius in radii if radius > 0.0
    ]
    return strokes + center_mark(hole.at, max(radii), height)


# Function `_circle_marks()`:
def _circle_marks(
    outline: Outline, scale: float, height: float
) -> list[Stroke]:
    """Return each circle's center mark (`T.sa~6.11` #789).

    Arguments:
    * `outline` (`Outline`): The outline.
    * `scale` (`float`): Drawing steps per millimeter.
    * `height` (`float`): The text height.

    Returns:
    * (`list[Stroke]`): The marks.
    """
    strokes: list[Stroke] = []
    circle: Circle
    for circle in outline.circles:
        center: Point = outline.points[outline.names.index(circle.center)]
        strokes.extend(
            center_mark(center, circle_radius(outline, circle, scale), height)
        )
    return strokes


# Function `_cut_ends()`:
def _cut_ends(outline: Outline, cut: Cut) -> tuple[Point, Point, Point]:
    """Return a cut line's ends and its side point, as drawn.

    Arguments:
    * `outline` (`Outline`): The outline.
    * `cut` (`Cut`): The cut line.

    Returns:
    * (`tuple[Point, Point, Point]`): Its start, end and side point.
    """
    found: list[Point] = [
        outline.points[outline.names.index(name)] for name in cut.vertices
    ]
    return found[0], found[1], found[2]


# Function `_sections()`:
# The outline and how its diagram is drawn.
# pylint: disable-next=too-many-arguments,too-many-positional-arguments
def _sections(
    outline: Outline,
    fillets: dict[int, Fillet],
    scale: float,
    height: float,
    hatch: Hatch | None,
    drawn: list[Stroke],
) -> list[Stroke]:
    """Return each cut line's marks and section (#776, #861); only
    the marks while a `z` can not be worked out.

    Arguments:
    * `outline` (`Outline`): The outline.
    * `fillets` (`dict[int, Fillet]`): From `fillet_arcs()`.
    * `scale` (`float`): Drawing steps per millimeter.
    * `height` (`float`): The text height.
    * `hatch` (`Hatch | None`): The material's hatch; `None` takes the
      first standard one (a section is always hatched).
    * `drawn` (`list[Stroke]`): What is drawn so far, to stand right of.

    Returns:
    * (`list[Stroke]`): The strokes.
    """
    if not outline.cuts:
        return []
    shapes: list[Shape] | None = _shapes(outline, fillets, scale)
    lowest: Point
    highest: Point
    lowest, highest = _extent(drawn)
    corner: Point = (highest[0] + GAP * height, lowest[1])
    strokes: list[Stroke] = []
    cut: Cut
    for cut in outline.cuts:
        ends: tuple[Point, Point, Point] = _cut_ends(outline, cut)
        strokes.extend(
            cut_line_strokes(cut.name, ends, height, with_line=False)
        )
        if shapes is None:
            continue
        section: list[Stroke] = section_strokes(
            cut.name,
            ends,
            shapes,
            scale=scale,
            corner=corner,
            height=height,
            hatch=STANDARD_HATCHES[0] if hatch is None else hatch,
        )
        strokes.extend(section)
        if section:
            right: Point = _extent(section)[1]
            corner = (right[0] + GAP * height, corner[1])
    return strokes


# Function `_extent()`:
def _extent(strokes: list[Stroke]) -> tuple[Point, Point]:
    """Return a box around strokes (an arc's whole circle counted).

    Arguments:
    * `strokes` (`list[Stroke]`): The strokes, at least one.

    Returns:
    * (`tuple[Point, Point]`): Its lowest and highest corners.
    """
    xs: list[float] = []
    ys: list[float] = []
    stroke: Stroke
    for stroke in strokes:
        segment: XYSegment
        for segment in stroke.segments:
            xs += [segment.start[0], segment.end[0]]
            ys += [segment.start[1], segment.end[1]]
            if isinstance(segment, ArcSegment):
                xs += [
                    segment.center[0] - segment.radius,
                    segment.center[0] + segment.radius,
                ]
                ys += [
                    segment.center[1] - segment.radius,
                    segment.center[1] + segment.radius,
                ]
    return (min(xs), min(ys)), (max(xs), max(ys))


# Function `_shapes()`:
def _shapes(
    outline: Outline, fillets: dict[int, Fillet], scale: float
) -> list[Shape] | None:
    """Return the tree's polygons and circles as drawn, for sections.

    Arguments:
    * `outline` (`Outline`): The outline.
    * `fillets` (`dict[int, Fillet]`): From `fillet_arcs()`.
    * `scale` (`float`): Drawing steps per millimeter.

    Returns:
    * (`list[Shape] | None`): The shapes; `None` while a `z` is
      missing or can not be worked out.
    """
    values: dict[str, float] = letter_values(outline.letters)
    shapes: list[Shape] = []
    try:
        loop: list[int]
        for polygon, loop in zip(
            outline.polygons, outline.loops(), strict=True
        ):
            shapes.append(
                Shape(
                    polygon.name,
                    outline.parent_of(polygon.name),
                    evaluate(outline.z_of(polygon.name), values),
                    ring_of(rounded(outline.points, loop, fillets)),
                )
            )
        circle: Circle
        for circle in outline.circles:
            shapes.append(
                Shape(
                    circle.name,
                    outline.parent_of(circle.name),
                    evaluate(outline.z_of(circle.name), values),
                    ring_of(
                        circle_stroke(
                            outline.points[outline.names.index(circle.center)],
                            circle_radius(outline, circle, scale),
                        ).segments
                    ),
                )
            )
    except (ValueError, SyntaxError):
        return None
    return shapes
