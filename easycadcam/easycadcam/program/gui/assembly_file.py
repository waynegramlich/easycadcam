"""Assembly files (`T.sa~6.11` #S6, #783): outlines put together.

An assembly file, `KIND.assembly.toml`, is needed only when parts
move, mix kinds (revolved and flat), repeat, or come from a `.step`
(#783a).  It has its own letters, the ones it exports (#783b), and
its parts, each an outline file with its letters given as formulas
in the assembly's, or a `.step` from elsewhere, as it is (#783f):

```
kind = "assembly"
format = "2.0"

[letters.H]
name = "Height"
default = "2 in"
help = "From the base to the plunger's top."

[[parts]]
name = "block"
outline = "z_setter_block.mechdraw.toml"
letters = { W = "W", BH = "H - PR" }

[[parts]]
name = "plunger"
outline = "z_setter_plunger.mechdraw.toml"
letters = { PR = "PR" }
on = "block"
at = "plunger_seat"
face = "body"
```

Parts form a tree of mates, placed in order with no solver (#783c).
A part with `on` stands on that earlier part (#769b): its attachment
`attach` (absent: its origin and +X) put on the parent's attachment
`at` (`T.sa~6.11` #889, #898: a vertex and a direction in the
outline), lifted to the `z` of the parent's polygon or circle `face`
(absent: 0, its base), its +Z the parent's (`flip = true`: the
parent's -Z), turned `turn` (a formula, an angle) about it, then moved
by its joint (#890, URDF's words): `joint = "prismatic"` slides it
along `axis` (`x`, `y` or `z` of that frame) by `value`, a formula,
`"revolute"` turns it about the axis; `lower` and `upper` bound the
value.  A part that moves is moved by a letter (#783d) used only to
move parts, never to size one (#891).  `keep_out` polygons
and circles of flat parts are its keep-outs (`keep_out_zones()`,
#783g).  An extruded outline's +Z is its extrusion; a
revolved one's is its axis (#783k).  A part with no `on` sits at the
assembly's origin.  `outline` is relative to the assembly file, or
`library:PATH`, relative to the shipped example shop (#791).  No
Qt.
"""

import math
import os
from dataclasses import dataclass, field
from enum import StrEnum
from fractions import Fraction
from pathlib import Path
from typing import TypeAlias, assert_never

from layeredtree import formats
from layeredtree.drawing import geometry
from layeredtree.drawing.appearance import Color
from layeredtree.drawing.geometry import Corner
from layeredtree.drawing.geometry_file import (
    VERTEX_NAME,
    letter_lines,
    toml_string,
)
from layeredtree.drawing.letters import Letter
from layeredtree.drawing.values import (
    evaluate,
    formula_names,
    letter_values,
    real_corners,
    set_letters,
)

from ..model import Angle, Length, Placement, Rotation
from ..model_cache import Cacheable
from ..shops import ASSEMBLY_SUFFIX, EXAMPLE_SHOP
from ..solid import (
    STEP_SUFFIXES,
    Level,
    Placed,
    Region,
    Solid,
    SolidAssembly,
    SolidRoundedPolygon,
    SolidStep,
)
from .outline_file import (
    Attachment,
    Outline,
    OutlineError,
    Role,
    _Reader,
    outline_from_text,
    toml_reader,
)
from .outline_polygon import outline_solid, solid_cacheable

# The assembly file format's version; only it is read: 2 since parts
# are put on attachments, not vertices (`T.sa~6.11` #898).
ASSEMBLY_VERSION: int = 2

# Written as `format = "2.0"` (`T.d~8` #f73a).
ASSEMBLY_FORMAT: formats.Format = formats.Format(ASSEMBLY_VERSION, 0)


# Class `JointKind`:
class JointKind(StrEnum):
    """How a part moves on its parent (`T.sa~6.11` #890), in URDF's
    words.

    Attributes:
    * `FIXED`: It does not move.
    * `REVOLUTE`: It turns about an axis by its `value` (an angle).
    * `PRISMATIC`: It slides along an axis by its `value` (a length).
    """

    FIXED = "fixed"
    REVOLUTE = "revolute"
    PRISMATIC = "prismatic"


# Class `Axis`:
class Axis(StrEnum):
    """An axis of a mate's frame (#890).

    Attributes:
    * `X`: Along the parent's attachment, turned and flipped.
    * `Y`: Across it.
    * `Z`: Out of the face it stands on.
    """

    X = "x"
    Y = "y"
    Z = "z"


# Each axis as a unit vector.
AXIS_VECTORS: dict[Axis, tuple[float, float, float]] = {
    Axis.X: (1.0, 0.0, 0.0),
    Axis.Y: (0.0, 1.0, 0.0),
    Axis.Z: (0.0, 0.0, 1.0),
}


# Class `Part`:
# One attribute per key of its table, which has nine.
@dataclass(slots=True)
class Part:  # pylint: disable=too-many-instance-attributes
    """One part of an assembly: an outline, its letters and its mate.

    Attributes:
    * `name` (`str`): Its name, unique in the assembly (#783e).
    * `outline` (`str`): Its outline file, relative to the assembly's.
    * `letters` (`dict[str, str]`): Its letters' formulas in the
      assembly's letters, by its letter; others keep their defaults.
    * `on` (`str`): The part it stands on, "" for the origin.
    * `at` (`str`): The attachment of `on`'s outline it goes to
      (`T.sa~6.11` #889, #898).
    * `face` (`str`): The polygon or circle of `on` whose `z` it
      stands at ("" for 0).
    * `turn` (`str`): How far it is turned about its +Z, a formula
      ("" for none).
    * `flip` (`bool`): True to stand it upside down (+Z down).
    * `attach` (`str`): Its own attachment put on `at`, "" for its
      origin and +X.
    * `joint` (`JointKind`): How it moves on its parent (`T.sa~6.11`
      #890, URDF's words): fixed, or turning about (revolute) or
      sliding along (prismatic) `axis`, as a vise's jaw opens.
    * `axis` (`Axis`): The axis of the mate's frame it moves about or
      along.
    * `value` (`str`): How far it is turned or slid, a formula in the
      assembly's letters ("" when fixed).
    * `lower` (`str`): The least `value`, a formula ("" for none).
    * `upper` (`str`): The most `value`, a formula ("" for none).

    Constructor:
    * `Part(name, outline, letters, on, at, face, turn, flip, attach,
      joint, axis, value, lower, upper)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    outline: str = field(init=True)
    letters: dict[str, str] = field(init=True, default_factory=dict)
    on: str = field(init=True, default="")
    at: str = field(init=True, default="")
    face: str = field(init=True, default="")
    turn: str = field(init=True, default="")
    flip: bool = field(init=True, default=False)
    attach: str = field(init=True, default="")
    joint: JointKind = field(init=True, default=JointKind.FIXED)
    axis: Axis = field(init=True, default=Axis.X)
    value: str = field(init=True, default="")
    lower: str = field(init=True, default="")
    upper: str = field(init=True, default="")


# Class `Assembly`:
@dataclass(slots=True)
class Assembly:
    """What an assembly file holds.

    Attributes:
    * `letters` (`list[Letter]`): Its own letters, which it exports.
    * `parts` (`list[Part]`): Its parts, each after the one it
      stands on.
    * `attachments` (`list[Offered]`): Its parts' attachments it
      offers, for an assembly it is a part of (`T.sa~6.11` #901).

    Constructor:
    * `Assembly(letters, parts, attachments)`
    """

    # Constructor arguments:
    letters: list[Letter] = field(init=True, default_factory=list)
    parts: list[Part] = field(init=True, default_factory=list)
    attachments: list["Offered"] = field(init=True, default_factory=list)


# Class `Offered`:
@dataclass(slots=True)
class Offered:
    """An attachment an assembly offers (#901): one of a part's, at a
    face of that part.

    Attributes:
    * `name` (`str`): Its name in the assembly.
    * `part` (`str`): The part it is on.
    * `attachment` (`str`): The part's attachment.
    * `face` (`str`): The part's shape whose height it is at ("" for
      its base).

    Constructor:
    * `Offered(name, part, attachment, face)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    part: str = field(init=True)
    attachment: str = field(init=True)
    face: str = field(init=True, default="")


# Class `Nested`:
@dataclass(slots=True)
class Nested:
    """A part that is an assembly (#901), read, its letters set from
    its part's formulas, and its parts placed.

    Attributes:
    * `assembly` (`Assembly`): The assembly.
    * `directory` (`Path`): Its file's directory.
    * `bodies` (`dict[str, Body]`): Its parts' outlines and
      assemblies, by part (none for a `.step`).
    * `placements` (`list[Placement]`): Where each of its parts sits.

    Constructor:
    * `Nested(assembly, directory, bodies, placements)`
    """

    # Constructor arguments:
    assembly: Assembly = field(init=True)
    directory: Path = field(init=True)
    bodies: dict[str, "Body"] = field(init=True, default_factory=dict)
    placements: list[Placement] = field(init=True, default_factory=list)


# What a part is made from, other than a `.step`.
Body: TypeAlias = Outline | Nested


# Function `assembly_from_text()`:
def assembly_from_text(text: str, source: str = "") -> Assembly:
    """Read an assembly from TOML text, checking its parts' names and
    mates (not yet their outlines).

    Arguments:
    * `text` (`str`): The file's text.
    * `source` (`str`): The file's name, for messages.

    Returns:
    * (`Assembly`): The assembly.

    Raises:
    * `OutlineError`: Every problem found, a line each.
    """
    data: dict[str, object]
    reader: _Reader
    data, reader = toml_reader(text, source)
    if data.get("kind") != "assembly":
        reader.note("kind", 'is not "assembly"')
    problem: str = formats.problem(data, ASSEMBLY_FORMAT)
    if problem:
        reader.note(formats.KEY, problem)
    assembly: Assembly = Assembly(reader.letters(data.get("letters", {})))
    found: object = data.get("parts")
    if not isinstance(found, list) or not found:
        reader.note("parts", "needs at least one [[parts]] table")
        found = []
    index: int
    table: object
    for index, table in enumerate(found):
        part: Part | None = _part(reader, f"parts[{index}]", table, assembly)
        if part is not None:
            assembly.parts.append(part)
    _offered(reader, data.get("attachments", []), assembly)
    if reader.problems:
        raise OutlineError("\n".join(reader.problems))
    return assembly


# Function `_offered()`:
def _offered(reader: _Reader, found: object, assembly: Assembly) -> None:
    """Read the attachments an assembly offers (#901): each a unique
    `name`, a `part`, the part's `attachment` and an optional `face`.

    Arguments:
    * `reader` (`_Reader`): Notes problems.
    * `found` (`object`): The file's `attachments`.
    * `assembly` (`Assembly`): Given the good ones.
    """
    if not isinstance(found, list):
        reader.note("attachments", "is not a list of tables")
        return
    parts: list[str] = [part.name for part in assembly.parts]
    index: int
    table: object
    for index, table in enumerate(found):
        where: str = f"attachments[{index}]"
        if not isinstance(table, dict):
            reader.note(where, "is not a table")
            continue
        fields: list[object] = [
            table.get(key, "")
            for key in ("name", "part", "attachment", "face")
        ]
        if not all(isinstance(value, str) for value in fields):
            reader.note(where, "name, part, attachment and face are strings")
            continue
        name: str
        part: str
        attachment: str
        face: str
        name, part, attachment, face = (str(value) for value in fields)
        if not VERTEX_NAME.fullmatch(name) or any(
            each.name == name for each in assembly.attachments
        ):
            reader.note(where, f"name = {name!r}: not a new name")
        elif part not in parts:
            reader.note(where, f"part = {part!r}: is not a part")
        elif not attachment:
            reader.note(where, "needs attachment, one of the part's")
        else:
            assembly.attachments.append(Offered(name, part, attachment, face))


# Function `motion_letters()`:
def motion_letters(
    assembly: Assembly, directory: Path | None = None
) -> list[str]:
    """Return the letters that move joints (#890, #891): each one a
    slider moves, placing parts again without making them again.

    Arguments:
    * `assembly` (`Assembly`): The assembly.
    * `directory` (`Path | None`): Its file's directory, to look into
      assembly parts (#901); `None` looks only at its own joints.

    Returns:
    * (`list[str]`): The assembly's letters named in a joint's
      `value`, or in the formula of an assembly part's motion letter,
      and in no part's other letters (those size a part, which a
      slider never does), in the letters' order.
    """
    named: set[str] = set()
    sizes: set[str] = set()
    part: Part
    for part in assembly.parts:
        if part.joint is not JointKind.FIXED:
            named.update(formula_names(part.value))
        inner: list[str] = []
        if directory is not None and part.outline.endswith(ASSEMBLY_SUFFIX):
            path: Path = outline_path(part, directory)
            inner = motion_letters(
                assembly_from_text(path.read_text(encoding="utf-8")),
                path.parent,
            )
        letter: str
        formula: str
        for letter, formula in part.letters.items():
            (named if letter in inner else sizes).update(
                formula_names(formula)
            )
    return [
        letter.letter
        for letter in assembly.letters
        if letter.letter in named and letter.letter not in sizes
    ]


# Function `joint_range()`:
def joint_range(
    assembly: Assembly, part: Part
) -> tuple[float | None, float | None]:
    """Return a joint's limits (#890), worked out.

    Arguments:
    * `assembly` (`Assembly`): The assembly, for its letters.
    * `part` (`Part`): The part.

    Returns:
    * (`tuple[float | None, float | None]`): Its least and most
      `value` (millimeters or radians), `None` where it has none.
    """
    values: dict[str, float] = letter_values(assembly.letters)
    return (
        evaluate(part.lower, values) if part.lower else None,
        evaluate(part.upper, values) if part.upper else None,
    )


# Function `assembly_text()`:
def assembly_text(assembly: Assembly) -> str:
    """Return an assembly as TOML text, its fields in a fixed order
    (for [Move] and [Rename], #783h).

    Arguments:
    * `assembly` (`Assembly`): The assembly.

    Returns:
    * (`str`): The file's text.
    """
    lines: list[str] = [
        'kind = "assembly"',
        f'{formats.KEY} = "{ASSEMBLY_FORMAT}"',
    ]
    letter: Letter
    for letter in assembly.letters:
        lines += letter_lines(letter)
    part: Part
    for part in assembly.parts:
        lines += [
            "",
            "[[parts]]",
            f"name = {toml_string(part.name)}",
            f"outline = {toml_string(part.outline)}",
        ]
        if part.letters:
            lines.append(
                "letters = { "
                + ", ".join(
                    f"{letter} = {toml_string(formula)}"
                    for letter, formula in part.letters.items()
                )
                + " }"
            )
        key: str
        value: str
        for key, value in (
            ("on", part.on),
            ("at", part.at),
            ("attach", part.attach),
            ("face", part.face),
            ("turn", part.turn),
        ):
            if value:
                lines.append(f"{key} = {toml_string(value)}")
        if part.flip:
            lines.append("flip = true")
        if part.joint is not JointKind.FIXED:
            lines += [
                f"joint = {toml_string(part.joint.value)}",
                f"axis = {toml_string(part.axis.value)}",
                f"value = {toml_string(part.value)}",
            ]
            lines += [
                f"{key} = {toml_string(value)}"
                for key, value in (
                    ("lower", part.lower),
                    ("upper", part.upper),
                )
                if value
            ]
    offered: Offered
    for offered in assembly.attachments:
        lines += [
            "",
            "[[attachments]]",
            f"name = {toml_string(offered.name)}",
            f"part = {toml_string(offered.part)}",
            f"attachment = {toml_string(offered.attachment)}",
        ]
        if offered.face:
            lines.append(f"face = {toml_string(offered.face)}")
    return "\n".join(lines) + "\n"


# Function `used_by()`:
def used_by(outline: Path, shop: Path) -> list[Path]:
    """Return the assembly files of a shop that use an outline file
    (`T.sa~6.11` #783h, "used by").

    Arguments:
    * `outline` (`Path`): The outline file.
    * `shop` (`Path`): The shop's directory.

    Returns:
    * (`list[Path]`): The assemblies, in name order; one that can not
      be read is left out.
    """
    found: list[Path] = []
    path: Path
    for path in sorted(shop.rglob(f"*{ASSEMBLY_SUFFIX}"), key=Path.as_posix):
        try:
            assembly: Assembly = assembly_from_text(
                path.read_text(encoding="utf-8"), str(path)
            )
        except (OSError, OutlineError):
            continue
        if any(
            outline_path(part, path.parent).resolve() == outline.resolve()
            for part in assembly.parts
        ):
            found.append(path)
    return found


# Function `move_outline()`:
def move_outline(old: Path, new: Path, shop: Path) -> list[Path]:
    """Move (or rename) an outline file and its `.svg`, rewriting each
    assembly that uses it (`T.sa~6.11` #783h, [Move] and [Rename]).

    Arguments:
    * `old` (`Path`): The outline file.
    * `new` (`Path`): Where it goes (`NAME.mechdraw.toml`).
    * `shop` (`Path`): The shop's directory, searched for assemblies.

    Returns:
    * (`list[Path]`): The assemblies rewritten.

    Raises:
    * `FileExistsError`: If `new` is there already.
    * `OSError`: If a file can not be moved or written.
    """
    if new.exists():
        raise FileExistsError(f"{new} is there already")
    users: list[Path] = used_by(old, shop)
    new.parent.mkdir(parents=True, exist_ok=True)
    old.rename(new)
    picture: Path = old.with_suffix(".svg")
    if picture.exists():
        picture.rename(new.with_suffix(".svg"))
    path: Path
    for path in users:
        assembly: Assembly = assembly_from_text(
            path.read_text(encoding="utf-8"), str(path)
        )
        part: Part
        for part in assembly.parts:
            if outline_path(part, path.parent).resolve() == old.resolve():
                part.outline = os.path.relpath(new, path.parent)
        path.write_text(
            assembly_text(assembly), encoding="utf-8", newline="\n"
        )
    return users


# Function `_part()`:
def _part(
    reader: _Reader, where: str, table: object, assembly: Assembly
) -> Part | None:
    """Read one part, noting its problems.

    Arguments:
    * `reader` (`_Reader`): Notes the problems.
    * `where` (`str`): The entry, for messages.
    * `table` (`object`): Its table.
    * `assembly` (`Assembly`): The parts read so far.

    Returns:
    * (`Part | None`): The part; `None` when it is bad.
    """
    if not isinstance(table, dict):
        reader.note(where, "is not a table")
        return None
    strings: dict[str, str] = {}
    key: str
    for key in (
        "name",
        "outline",
        "on",
        "at",
        "attach",
        "face",
        "turn",
        "joint",
        "axis",
        "value",
        "lower",
        "upper",
    ):
        value: object = table.get(key, "")
        if not isinstance(value, str):
            reader.note(where, f"{key} = {value!r}: is not a string")
            return None
        strings[key] = value
    letters: object = table.get("letters", {})
    flip: object = table.get("flip", False)
    names: list[str] = [part.name for part in assembly.parts]
    problem: str = ""
    if not VERTEX_NAME.fullmatch(strings["name"]):
        problem = f"name = {strings['name']!r}: not a letter, then letters"
    elif strings["name"] in names:
        problem = f"name = {strings['name']!r}: is used twice"
    elif not strings["outline"]:
        problem = "needs outline, the part's outline file"
    elif not isinstance(letters, dict) or not all(
        isinstance(value, str) for value in letters.values()
    ):
        problem = "letters is not a table of formulas"
    elif not isinstance(flip, bool):
        problem = "flip is not true or false"
    elif strings["on"] and strings["on"] not in names:
        problem = f"on = {strings['on']!r}: is not an earlier part"
    elif strings["on"] and not strings["at"]:
        problem = "needs at, the attachment of its parent it goes on"

    problem = problem or _joint_problem(strings, "slide" in table)
    if problem:
        reader.note(where, problem)
        return None
    formulas: dict[str, str] = {}
    if isinstance(letters, dict):
        formulas = {
            str(letter): str(value) for letter, value in letters.items()
        }
    return Part(
        strings["name"],
        strings["outline"],
        formulas,
        strings["on"],
        strings["at"],
        strings["face"],
        strings["turn"],
        bool(flip),
        strings["attach"],
        JointKind(strings["joint"] or JointKind.FIXED.value),
        Axis(strings["axis"] or Axis.X.value),
        strings["value"],
        strings["lower"],
        strings["upper"],
    )


# Function `_joint_problem()`:
def _joint_problem(strings: dict[str, str], slide: bool) -> str:
    """Return what is wrong with a part's joint (#890), or "".

    Arguments:
    * `strings` (`dict[str, str]`): The part's string fields.
    * `slide` (`bool`): True when it has the old `slide`.

    Returns:
    * (`str`): The problem: an unknown joint or axis, a moving joint
      with no `value` or `on`, or a fixed one with a value or limits.
    """
    joints: str = ", ".join(kind.value for kind in JointKind)
    axes: str = ", ".join(axis.value for axis in Axis)
    kind: str = strings["joint"] or JointKind.FIXED.value
    moves: bool = kind != JointKind.FIXED.value
    checks: tuple[tuple[bool, str], ...] = (
        (
            slide,
            (
                'slide is a joint now: joint = "prismatic", axis = "x",'
                " value = ... (#890)"
            ),
        ),
        (
            kind not in tuple(JointKind),
            f"joint = {kind!r}: not one of {joints}",
        ),
        (
            bool(strings["axis"]) and strings["axis"] not in tuple(Axis),
            f"axis = {strings['axis']!r}: not one of {axes}",
        ),
        (
            moves and not strings["value"],
            f"a {kind} joint needs value, how far it moves",
        ),
        (
            moves and not strings["on"],
            f"a {kind} joint needs on, the part it moves on",
        ),
        (
            not moves
            and any(
                strings[key] for key in ("axis", "value", "lower", "upper")
            ),
            "a fixed part has no axis, value or limits",
        ),
    )
    return next((said for broken, said in checks if broken), "")


# A part's outline shipped with `easycadcam` starts so (#791).
LIBRARY: str = "library:"


# Function `outline_path()`:
def outline_path(part: Part, directory: Path) -> Path:
    """Return the file a part's outline names.

    Arguments:
    * `part` (`Part`): The part.
    * `directory` (`Path`): The assembly file's directory.

    Returns:
    * (`Path`): Beside the assembly, or in the shipped library.
    """
    if part.outline.startswith(LIBRARY):
        return EXAMPLE_SHOP / part.outline.removeprefix(LIBRARY)
    return directory / part.outline


# Function `part_outline()`:
def part_outline(assembly: Assembly, part: Part, directory: Path) -> Outline:
    """Return a part's outline, its letters given the part's values.

    Arguments:
    * `assembly` (`Assembly`): The assembly, for its letters.
    * `part` (`Part`): The part.
    * `directory` (`Path`): The assembly file's directory.

    Returns:
    * (`Outline`): The outline, its letters set.

    Raises:
    * `OutlineError`: If the outline file can not be read.
    * `ValueError`: If a formula can not be worked out, or names a
      letter the outline does not have.
    """
    path: Path = outline_path(part, directory)
    try:
        text: str = path.read_text(encoding="utf-8")
    except OSError as error:
        raise OutlineError(f"{part.name}: {error}") from error
    outline: Outline = outline_from_text(text, str(path))
    values: dict[str, float] = letter_values(assembly.letters)
    known: set[str] = {letter.letter for letter in outline.letters}
    given: dict[str, str] = {}
    letter: str
    formula: str
    for letter, formula in part.letters.items():
        if letter not in known:
            raise ValueError(
                f"{part.name}: {part.outline} has no letter {letter}"
            )
        given[letter] = _as_value(
            evaluate(formula, values), outline.letters, letter
        )
    set_letters(outline.letters, given)
    return outline


# Function `_as_value()`:
def _as_value(value: float, letters: list[Letter], letter: str) -> str:
    """Return a worked-out formula as a letter's value with its unit.

    Arguments:
    * `value` (`float`): Millimeters, or radians for an angle.
    * `letters` (`list[Letter]`): The letters it is one of.
    * `letter` (`str`): Which letter it is for.

    Returns:
    * (`str`): `N mm`, or `N deg` for an angle letter.
    """
    default: str = next(
        each.default for each in letters if each.letter == letter
    )
    if default.split()[-1:] == ["deg"]:
        return f"{math.degrees(value):.9g} deg"
    return f"{value:.9g} mm"


# Function `assembly_solid()`:
def assembly_solid(
    assembly: Assembly,
    name: str,
    directory: Path,
    *,
    color: Color | None = None,
) -> SolidAssembly:
    """Return an assembly's solid: each part's outline's solid, placed
    by its mate (`T.sa~6.11` #769b, #783c).

    Arguments:
    * `assembly` (`Assembly`): The assembly.
    * `name` (`str`): The solid's name; a part is `NAME_PART`.
    * `directory` (`Path`): The assembly file's directory.
    * `color` (`Color | None`): Its material's colour, if any.

    Returns:
    * (`SolidAssembly`): The parts, placed.

    Raises:
    * `OutlineError`: If a part's outline can not be read.
    * `ValueError`: If a part makes no solid, or its mate can not be
      worked out.
    """
    bodies: dict[str, Body] = {}
    places: list[Placement] = assembly_placements(assembly, directory, bodies)
    placed: list[Placed] = []
    part: Part
    here: Placement
    for part, here in zip(assembly.parts, places, strict=True):
        body: Body | None = bodies.get(part.name)
        solid: Solid
        if body is None:
            # A vendor's model, as it is (#783f).
            solid = SolidStep(
                f"{name}_{part.name}", outline_path(part, directory)
            )
        elif isinstance(body, Nested):
            # An assembly, kept as one in SolidCraft's tree (#901, #364).
            solid = assembly_solid(
                body.assembly,
                f"{name}_{part.name}",
                body.directory,
                color=color,
            )
        else:
            solid = outline_solid(body, f"{name}_{part.name}", color=color)
        placed.append(Placed(solid, here))
    return SolidAssembly(name, placed)


# Function `keep_out_zones()`:
def keep_out_zones(
    assembly: Assembly, directory: Path
) -> list[geometry.RoundedPolygon]:
    """Return an assembly's keep-outs (`T.sa~6.11` #783g): each flat
    part's `keep_out` polygon or circle, placed, from its parent's `z`
    to its own, as `keepout.py` checks them (which grows each by the
    cutter's radius).

    Arguments:
    * `assembly` (`Assembly`): The assembly.
    * `directory` (`Path`): The assembly file's directory.

    Returns:
    * (`list[geometry.RoundedPolygon]`): The zones, in millimeters in
      the assembly's frame, each named `PART_SHAPE`.

    Raises:
    * `OutlineError`: As `assembly_solid()`.
    * `ValueError`: As `assembly_solid()`.
    """
    solid: SolidAssembly = assembly_solid(assembly, "zone", directory)
    zones: list[geometry.RoundedPolygon] = []
    part: Part
    placed: Placed
    for part, placed in zip(assembly.parts, solid.parts, strict=True):
        if part.outline.endswith(ASSEMBLY_SUFFIX):
            # An assembly part's own keep-outs, placed with it (#901).
            body: Body = part_body(assembly, part, directory)
            assert isinstance(body, Nested)  # Its file is an assembly.
            zones.extend(
                _moved_zone(f"{part.name}_{zone.name}", zone, placed)
                for zone in keep_out_zones(body.assembly, body.directory)
            )
            continue
        if not isinstance(placed.solid, SolidRoundedPolygon):
            continue
        outline: Outline = part_outline(assembly, part, directory)
        prefix: str = f"{placed.solid.name}_"
        region: Region
        top: float
        base: float
        for region, top, base in _regions(
            placed.solid.base(), placed.solid.root.z.mm(), 0.0
        ):
            shape: str = region.polygon.name.removeprefix(prefix)
            if outline.role_of(shape) is Role.KEEP_OUT:
                zones.append(
                    _zone(f"{part.name}_{shape}", region, (base, top), placed)
                )
    return zones


# Function `_moved_zone()`:
def _moved_zone(
    name: str, zone: geometry.RoundedPolygon, placed: Placed
) -> geometry.RoundedPolygon:
    """Return an assembly part's keep-out placed in the assembly it is
    a part of (#901).

    Arguments:
    * `name` (`str`): The zone's new name.
    * `zone` (`geometry.RoundedPolygon`): The zone, in the part's
      frame.
    * `placed` (`Placed`): The part's placement.

    Returns:
    * (`geometry.RoundedPolygon`): The zone, moved and turned, between
      its two heights moved.
    """
    dx: float
    dy: float
    dz: float
    dx, dy, dz = placed.placement.mm()
    rotation: Rotation = placed.placement.rotation
    corners: list[Corner] = []
    corner: Corner
    for corner in zone.corners:
        x: float
        y: float
        x, y, _ = rotation.apply((corner.x, corner.y, 0.0))
        corners.append(Corner(x + dx, y + dy, corner.radius))
    heights: list[float] = [
        rotation.apply((0.0, 0.0, height))[2] + dz
        for height in (zone.z_start, zone.z_end)
    ]
    return geometry.RoundedPolygon(name, corners, min(heights), max(heights))


# Function `_regions()`:
def _regions(
    region: Region, top: float, base: float
) -> list[tuple[Region, float, float]]:
    """Return a region and every region on it, each with its level's
    `z` and the `z` it starts at (mm).

    Arguments:
    * `region` (`Region`): The region.
    * `top` (`float`): Its level's `z`.
    * `base` (`float`): The `z` it starts at (0 for the root).

    Returns:
    * (`list[tuple[Region, float, float]]`): In tree order.
    """
    found: list[tuple[Region, float, float]] = [(region, top, base)]
    level: Level
    child: Region
    for level in region.levels:
        for child in level.regions:
            found += _regions(child, level.z.mm(), top)
    return found


# Function `_zone()`:
def _zone(
    name: str, region: Region, span: tuple[float, float], placed: Placed
) -> geometry.RoundedPolygon:
    """Return one region as a zone, placed in the assembly.

    Arguments:
    * `name` (`str`): The zone's name.
    * `region` (`Region`): The region (its own frame is its part's).
    * `span` (`tuple[float, float]`): The `z` it starts and ends at
      (mm).
    * `placed` (`Placed`): Its part's placement.

    Returns:
    * (`geometry.RoundedPolygon`): The zone, sharp or rounded as the
      region is, between its two heights.
    """
    turned: list[tuple[float, float, float]] = [
        placed.placement.rotation.apply((each.x, each.y, 0.0))
        for each in region.polygon.corners
    ]
    dx: float
    dy: float
    dz: float
    dx, dy, dz = placed.placement.mm()
    heights: list[float] = [
        placed.placement.rotation.apply((0.0, 0.0, height))[2] + dz
        for height in span
    ]
    return geometry.RoundedPolygon(
        name,
        [
            Corner(point[0] + dx, point[1] + dy, each.radius)
            for point, each in zip(turned, region.polygon.corners, strict=True)
        ],
        min(heights),
        max(heights),
    )


# Function `assembly_placements()`:
def assembly_placements(
    assembly: Assembly,
    directory: Path,
    bodies: dict[str, Body] | None = None,
) -> list[Placement]:
    """Return where each part sits, without making a solid: what a
    slider moving a motion letter needs (`T.sa~6.11` #891, #892).

    Arguments:
    * `assembly` (`Assembly`): The assembly, its letters set.
    * `directory` (`Path`): The assembly file's directory.
    * `bodies` (`dict[str, Body] | None`): Each part's outline or
      assembly by part, filled the first time and used after: a
      motion letter sizes no part, so outlines stay good while one
      moves; an assembly part is placed again each time (#901).

    Returns:
    * (`list[Placement]`): A placement per part, in order.

    Raises:
    * `OutlineError`: If an outline can not be read.
    * `ValueError`: If a part stands on a `.step`, or its mate can
      not be worked out.
    """
    found: dict[str, Body] = {} if bodies is None else bodies
    places: dict[str, Placement] = {}
    placements: list[Placement] = []
    part: Part
    for part in assembly.parts:
        if part.on and part.on not in found:
            raise ValueError(
                f"{part.name}: {part.on} is a .step: nothing stands"
                " on one yet (#783f)"
            )
        step: bool = part.outline.lower().endswith(STEP_SUFFIXES)
        if not step and part.name not in found:
            found[part.name] = part_body(assembly, part, directory)
        body: Body | None = found.get(part.name)
        if isinstance(body, Nested):
            _place_nested(assembly, part, body)
        here: Placement = Placement()
        if part.on:
            here = places[part.on].compose(
                _mate(
                    assembly,
                    part,
                    found[part.on],
                    None if step else found[part.name],
                )
            )
        places[part.name] = here
        placements.append(here)
    return placements


# Function `part_body()`:
def part_body(assembly: Assembly, part: Part, directory: Path) -> Body:
    """Return what a part (not a `.step`) is made from: its outline,
    or its assembly (#901), letters set from the part's formulas.

    Arguments:
    * `assembly` (`Assembly`): The assembly, its letters set.
    * `part` (`Part`): The part.
    * `directory` (`Path`): The assembly file's directory.

    Returns:
    * (`Body`): The outline, or the assembly, its parts placed.

    Raises:
    * `OutlineError`: If its file can not be read.
    * `ValueError`: If a letter is not its own, or a value can not be
      worked out.
    """
    if not part.outline.endswith(ASSEMBLY_SUFFIX):
        return part_outline(assembly, part, directory)
    path: Path = outline_path(part, directory)
    try:
        text: str = path.read_text(encoding="utf-8")
    except OSError as error:
        raise OutlineError(f"{part.name}: {error}") from error
    nested: Nested = Nested(assembly_from_text(text, str(path)), path.parent)
    _place_nested(assembly, part, nested)
    return nested


# Function `_place_nested()`:
def _place_nested(assembly: Assembly, part: Part, nested: Nested) -> None:
    """Set an assembly part's letters from the part's formulas, and
    place its parts again (#901).

    Arguments:
    * `assembly` (`Assembly`): The assembly it is a part of.
    * `part` (`Part`): The part.
    * `nested` (`Nested`): Its assembly (changed).

    Raises:
    * `ValueError`: If a letter is not its own, or a value can not be
      worked out.
    """
    values: dict[str, float] = letter_values(assembly.letters)
    letters: list[Letter] = nested.assembly.letters
    known: set[str] = {letter.letter for letter in letters}
    given: dict[str, str] = {}
    letter: str
    formula: str
    for letter, formula in part.letters.items():
        if letter not in known:
            raise ValueError(
                f"{part.name}: {part.outline} has no letter {letter}"
            )
        given[letter] = _as_value(evaluate(formula, values), letters, letter)
    set_letters(letters, given)
    nested.placements = assembly_placements(
        nested.assembly, nested.directory, nested.bodies
    )


# Function `letter_range()`:
def letter_range(
    assembly: Assembly, letter: str, directory: Path | None = None
) -> tuple[float, float]:
    """Return how far a motion letter may go (#891): its value with
    every joint inside its limits, its assembly parts' too when
    `directory` is given (#901), found by searching out from its
    value (each joint's value only growing, or only shrinking, with
    it).

    Arguments:
    * `assembly` (`Assembly`): The assembly, its letters set.
    * `letter` (`str`): The motion letter.
    * `directory` (`Path | None`): Its file's directory, for its
      assembly parts.

    Returns:
    * (`tuple[float, float]`): Its least and most value (millimeters
      or radians); `RANGE_REACH` from its value where nothing limits
      it.
    """
    values: dict[str, float] = letter_values(assembly.letters)
    start: float = values[letter]

    # Function `inside()`:
    def inside(value: float) -> bool:
        """Return whether every joint is inside its limits."""
        return _limits_hold(assembly, {**values, letter: value}, directory)

    ends: list[float] = []
    sign: float
    for sign in (-1.0, 1.0):
        good: float = start
        step: float = 1.0
        while step < RANGE_REACH and inside(start + sign * step):
            good = start + sign * step
            step *= 2.0
        if step >= RANGE_REACH:
            ends.append(start + sign * RANGE_REACH)
            continue
        bad: float = start + sign * step
        _: int
        for _ in range(60):
            middle: float = (good + bad) / 2.0
            if inside(middle):
                good = middle
            else:
                bad = middle
        ends.append(good)
    return ends[0], ends[1]


# Function `_limits_hold()`:
def _limits_hold(
    assembly: Assembly, values: dict[str, float], directory: Path | None
) -> bool:
    """Return whether every joint of an assembly, and of its assembly
    parts when `directory` is given, is inside its limits.

    Arguments:
    * `assembly` (`Assembly`): The assembly.
    * `values` (`dict[str, float]`): Its letters' values to try.
    * `directory` (`Path | None`): Its file's directory, or `None`.

    Returns:
    * (`bool`): True when no joint is past a limit.
    """
    part: Part
    for part in assembly.parts:
        if part.joint is not JointKind.FIXED:
            at: float = evaluate(part.value, values)
            if (
                part.lower and at < evaluate(part.lower, values) - LIMIT_SLACK
            ) or (
                part.upper and at > evaluate(part.upper, values) + LIMIT_SLACK
            ):
                return False
        if directory is not None and part.outline.endswith(ASSEMBLY_SUFFIX):
            path: Path = outline_path(part, directory)
            inner: Assembly = assembly_from_text(
                path.read_text(encoding="utf-8")
            )
            given: dict[str, float] = letter_values(inner.letters)
            letter: str
            formula: str
            for letter, formula in part.letters.items():
                given[letter] = evaluate(formula, values)
            if not _limits_hold(inner, given, path.parent):
                return False
    return True


# How far a motion letter is searched (mm or radians), and how far
# past a limit still counts as on it.
RANGE_REACH: float = 1e5
LIMIT_SLACK: float = 1e-9


# Function `assembly_cacheable()`:
def assembly_cacheable(
    assembly: Assembly,
    name: str,
    directory: Path,
    *,
    color: Color | None = None,
) -> Cacheable:
    """Return an assembly's solid as a model for the cache: its
    `.step` made headless, kept by what shapes and places each part.

    Arguments:
    * `assembly` (`Assembly`): The assembly.
    * `name` (`str`): The solid's name.
    * `directory` (`Path`): The assembly file's directory.
    * `color` (`Color | None`): Its material's colour, if any.

    Returns:
    * (`Cacheable`): The model.

    Raises:
    * `OutlineError`: As `assembly_solid()`.
    * `ValueError`: As `assembly_solid()`.
    """
    return solid_cacheable(
        assembly_solid(assembly, name, directory, color=color), "assembly"
    )


# Function `_mate()`:
def _mate(
    assembly: Assembly, part: Part, parent: Body, child: Body | None
) -> Placement:
    """Return where a part sits on its parent, in the parent's frame:
    its own attachment put on the parent's (`T.sa~6.11` #889, #898).

    In the parent's frame, the part goes to the attachment, lifted to
    `face`'s height, turned to its direction; then it is flipped,
    turned `turn` and moved by its joint; last, its own attachment is
    brought to that spot.  Either may be an assembly's (#901).

    Arguments:
    * `assembly` (`Assembly`): The assembly, for its letters.
    * `part` (`Part`): The part.
    * `parent` (`Body`): Its parent's outline or assembly, letters set.
    * `child` (`Body | None`): Its own (`None` for a `.step`, which has
      no attachments).

    Returns:
    * (`Placement`): Where it sits.

    Raises:
    * `ValueError`: If an attachment or face is not there, or a value
      can not be worked out.
    """
    base: Placement = _frame_on(parent, part.at, part.face, part.name)
    values: dict[str, float] = letter_values(assembly.letters)
    turn: float = evaluate(part.turn, values) if part.turn else 0.0
    rotation: Rotation = _turned(turn)
    if part.flip:
        rotation = Rotation.about((1.0, 0.0, 0.0), Angle(Fraction(180))) * (
            rotation
        )
    here: Placement = base.compose(Placement(rotation=rotation)).compose(
        _joint_motion(part, values)
    )
    if not part.attach:
        return here
    if child is None:
        raise ValueError(
            f"{part.name}: attach = {part.attach!r}: a .step has no"
            " attachments"
        )
    return here.compose(_frame_on(child, part.attach, "", part.name).inverse())


# Function `_frame_on()`:
def _frame_on(body: Body, name: str, face: str, label: str) -> Placement:
    """Return an attachment's frame in a body's coordinates: an
    outline's at its face's height (#889), an assembly's through the
    part it names (#901).

    Arguments:
    * `body` (`Body`): The outline or assembly, letters set.
    * `name` (`str`): The attachment.
    * `face` (`str`): The shape whose height it is at ("": an
      outline's base, or the assembly's own `face`).
    * `label` (`str`): Who asks, for messages.

    Returns:
    * (`Placement`): Its place and turn about +Z; a revolved outline's
      drawing Y is its axis, Z (#783k).

    Raises:
    * `ValueError`: If there is no such attachment or face.
    """
    if isinstance(body, Nested):
        found: list[Offered] = [
            each for each in body.assembly.attachments if each.name == name
        ]
        if not found:
            raise ValueError(f"{label}: {name!r}: no such attachment")
        offered: Offered = found[0]
        index: int = [part.name for part in body.assembly.parts].index(
            offered.part
        )
        inner: Body | None = body.bodies.get(offered.part)
        if inner is None:
            raise ValueError(
                f"{label}: {name!r}: {offered.part} is a .step, which has"
                " no attachments"
            )
        return body.placements[index].compose(
            _frame_on(inner, offered.attachment, face or offered.face, label)
        )
    x: float
    y: float
    angle: float
    x, y, angle = attachment_frame(body, name, label)
    z: float = _face_height(body, face, label)
    if body.revolve:
        y, z = 0.0, y
    return Placement((_mm(x), _mm(y), _mm(z)), _turned(angle))


# Function `_joint_motion()`:
def _joint_motion(part: Part, values: dict[str, float]) -> Placement:
    """Return how far a part's joint has moved it (#890).

    Arguments:
    * `part` (`Part`): The part.
    * `values` (`dict[str, float]`): The assembly's letters' values.

    Returns:
    * (`Placement`): A turn about, or a slide along, its axis by its
      `value`; nothing for a fixed part.
    """
    axis: tuple[float, float, float] = AXIS_VECTORS[part.axis]
    match part.joint:
        case JointKind.FIXED:
            return Placement()
        case JointKind.REVOLUTE:
            turn: float = evaluate(part.value, values)
            return Placement(
                rotation=Rotation.about(
                    axis, Angle(Fraction(math.degrees(turn)))
                )
            )
        case JointKind.PRISMATIC:
            far: float = evaluate(part.value, values)
            return Placement(
                (_mm(axis[0] * far), _mm(axis[1] * far), _mm(axis[2] * far))
            )
        case _:
            assert_never(part.joint)


# Function `_turned()`:
def _turned(angle: float) -> Rotation:
    """Return a turn about +Z.

    Arguments:
    * `angle` (`float`): The angle (radians), counter-clockwise.

    Returns:
    * (`Rotation`): The turn.
    """
    return Rotation.about(
        (0.0, 0.0, 1.0), Angle(Fraction(math.degrees(angle)))
    )


# Function `attachment_frame()`:
def attachment_frame(
    outline: Outline, name: str, label: str = ""
) -> tuple[float, float, float]:
    """Return an attachment's place and direction (#889).

    Arguments:
    * `outline` (`Outline`): The outline, letters set.
    * `name` (`str`): The attachment's name.
    * `label` (`str`): Who asks, for messages.

    Returns:
    * (`tuple[float, float, float]`): Its vertex's real X and Y (mm)
      and its X axis's angle (radians, counter-clockwise from +X):
      toward its `toward` vertex, then turned by `angle`.

    Raises:
    * `ValueError`: If there is no such attachment, a vertex is not
      dimensioned, or its angle can not be worked out.
    """
    found: list[Attachment] = [
        each for each in outline.attachments if each.name == name
    ]
    if not found:
        raise ValueError(f"{label}: {name!r}: no such attachment")
    attachment: Attachment = found[0]
    ends: set[int] = {outline.names.index(attachment.at)}
    if attachment.toward:
        ends.add(outline.names.index(attachment.toward))
    corners: list[tuple[float, float]] | None = real_corners(
        outline.points,
        outline.letters,
        outline.dimensions,
        outline.loops(),
        needed=outline.solid_corners() | ends,
    )
    if corners is None:
        raise ValueError(f"{label}: attachment {name} is not dimensioned")
    x: float
    y: float
    x, y = corners[outline.names.index(attachment.at)]
    angle: float = 0.0
    if attachment.toward:
        tx: float
        ty: float
        tx, ty = corners[outline.names.index(attachment.toward)]
        angle = math.atan2(ty - y, tx - x)
    if attachment.angle:
        angle += evaluate(attachment.angle, letter_values(outline.letters))
    return x, y, angle


# Function `_face_height()`:
def _face_height(outline: Outline, face: str, label: str) -> float:
    """Return the `z` (mm) of an outline's face.

    Arguments:
    * `outline` (`Outline`): The outline, letters set.
    * `face` (`str`): Its polygon or circle ("" for its base, 0).
    * `label` (`str`): Who asks, for messages.

    Returns:
    * (`float`): The height.

    Raises:
    * `ValueError`: If there is no such shape, or it has no `z`.
    """
    if not face:
        return 0.0
    if face not in outline.shape_names():
        raise ValueError(f"{label}: face = {face!r}: no such shape")
    return evaluate(outline.z_of(face), letter_values(outline.letters))


# Function `_mm()`:
def _mm(value: float) -> Length:
    """Return millimeters as a length, rounded to a millionth.

    Arguments:
    * `value` (`float`): Millimeters.

    Returns:
    * (`Length`): The length.
    """
    return Length(Fraction(value).limit_denominator(1_000_000), "mm")
