"""Attachments as drawn (`T.sa~6.11` #889, #895b): our own symbol,
since ASME has none for a mating point.

An attachment is drawn as a filled dot at its vertex, a thin arrow
along its X axis marked `X`, a shorter one along its Y axis marked
`Y` (after Y14.5's labeled datum reference frame axes), and its name
beside the dot.  It is drawn in the outline's drawing steps, as the
outline is drawn (its values never move its corners), in drawings,
`.svg`s and [Edit] alike.  No Qt.
"""

import math

from layeredtree.drawing.diagram import Stroke, Weight, polyline, text
from layeredtree.drawing.geometry import ArcSegment, Point
from layeredtree.drawing.values import evaluate, letter_values

from .outline_file import Attachment, Outline

# The X arrow's length and the Y arrow's, in text heights.
X_LENGTH: float = 4.0
Y_LENGTH: float = 2.5

# The dot's radius, in text heights.
DOT: float = 0.25

# A stroke shorter than this is no stroke.
TINY: float = 1e-9


# Function `attachment_strokes()`:
def attachment_strokes(outline: Outline, height: float) -> list[Stroke]:
    """Return every attachment's symbol.

    Arguments:
    * `outline` (`Outline`): The outline.
    * `height` (`float`): The text height (drawing steps).

    Returns:
    * (`list[Stroke]`): The strokes, attachment by attachment.
    """
    strokes: list[Stroke] = []
    attachment: Attachment
    for attachment in outline.attachments:
        if attachment.at not in outline.names:
            continue
        strokes.extend(
            symbol_strokes(
                attachment.name,
                outline.points[outline.names.index(attachment.at)],
                drawn_angle(outline, attachment),
                height,
            )
        )
    return strokes


# Function `drawn_angle()`:
def drawn_angle(outline: Outline, attachment: Attachment) -> float:
    """Return an attachment's X axis as drawn: toward its `toward`
    vertex's drawn place, then turned by its `angle`.

    Arguments:
    * `outline` (`Outline`): The outline.
    * `attachment` (`Attachment`): The attachment.

    Returns:
    * (`float`): The angle (radians, counter-clockwise from +X); an
      `angle` that can not be worked out adds nothing.
    """
    angle: float = 0.0
    if attachment.toward in outline.names:
        x: float
        y: float
        x, y = outline.points[outline.names.index(attachment.at)]
        tx: float
        ty: float
        tx, ty = outline.points[outline.names.index(attachment.toward)]
        angle = math.atan2(ty - y, tx - x)
    if attachment.angle.strip():
        try:
            angle += evaluate(attachment.angle, letter_values(outline.letters))
        except (ValueError, KeyError, ZeroDivisionError):
            pass  # The editor names the bad formula; draw it unturned.
    return angle


# Function `symbol_strokes()`:
def symbol_strokes(
    name: str, at: Point, angle: float, height: float
) -> list[Stroke]:
    """Return one attachment's symbol.

    Arguments:
    * `name` (`str`): Its name, written beside the dot.
    * `at` (`Point`): Its vertex.
    * `angle` (`float`): Its X axis (radians).
    * `height` (`float`): The text height.

    Returns:
    * (`list[Stroke]`): The dot, the two arrows, their letters and the
      name.
    """
    if height < TINY:
        return []
    x_way: Point = (math.cos(angle), math.sin(angle))
    y_way: Point = (-x_way[1], x_way[0])
    strokes: list[Stroke] = [_dot(at, height * DOT)]
    way: Point
    length: float
    label: str
    for way, length, label in (
        (x_way, X_LENGTH, "X"),
        (y_way, Y_LENGTH, "Y"),
    ):
        tip: Point = _step(at, way, length * height)
        strokes.append(Stroke(polyline([at, tip]).segments, Weight.THIN))
        strokes.append(_arrowhead(tip, way, height))
        strokes.extend(text(label, _step(tip, way, height), height * 0.7))

    # The name below the X arrow's start, running along it, so that a
    # long name stays clear of the Y arrow and the dimensions beside it.
    size: float = height * 0.8
    middle: Point = _step(
        _step(at, y_way, -height * 1.3), x_way, len(name) * size * 0.4
    )
    strokes.extend(text(name, middle, size))
    return strokes


# Function `_dot()`:
def _dot(center: Point, radius: float) -> Stroke:
    """Return a filled dot.

    Arguments:
    * `center` (`Point`): Its center.
    * `radius` (`float`): Its radius.

    Returns:
    * (`Stroke`): Two half circles, filled.
    """
    left: Point = (center[0] - radius, center[1])
    right: Point = (center[0] + radius, center[1])
    return Stroke(
        (
            ArcSegment(right, left, center, radius, math.pi),
            ArcSegment(left, right, center, radius, math.pi),
        ),
        Weight.THIN,
        filled=True,
    )


# Function `_arrowhead()`:
def _arrowhead(tip: Point, way: Point, height: float) -> Stroke:
    """Return a filled arrowhead at a tip.

    Arguments:
    * `tip` (`Point`): Its point.
    * `way` (`Point`): The unit direction it points.
    * `height` (`float`): The text height (its length).

    Returns:
    * (`Stroke`): The closed, filled triangle.
    """
    base: Point = _step(tip, way, -height * 0.8)
    across: Point = (-way[1], way[0])
    return Stroke(
        polyline(
            [
                tip,
                _step(base, across, height / 6.0),
                _step(base, across, -height / 6.0),
                tip,
            ]
        ).segments,
        Weight.THIN,
        filled=True,
    )


# Function `_step()`:
def _step(point: Point, way: Point, distance: float) -> Point:
    """Return a point moved along a direction.

    Arguments:
    * `point` (`Point`): The start.
    * `way` (`Point`): The unit direction.
    * `distance` (`float`): How far.

    Returns:
    * (`Point`): The point moved.
    """
    return (point[0] + way[0] * distance, point[1] + way[1] * distance)
