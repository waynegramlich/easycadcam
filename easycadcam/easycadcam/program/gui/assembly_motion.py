"""Moving an assembly's parts in SolidCraft (`T.sa~6.11` #892).

An assembly is put in SolidCraft a part at a time, each part (each
leaf, through assembly parts, #901) its own component, so that a
slider moving a motion letter (#891) moves occurrences without making
or inserting anything again: only the parts whose places changed are
moved, each by `solidcraft_link.move_occurrence()`.  `.step` parts are
not shown yet.  No Qt.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

from ..model import Placement
from ..model_cache import InsertedModel
from ..pybind.scraftpybind import JSON, PyBind
from ..solidcraft_link import move_occurrence
from .assembly_file import (
    Assembly,
    Body,
    Nested,
    assembly_placements,
)
from .outline_file import Outline
from .outline_polygon import outline_cacheable
from .solid_viewer import SolidViewer, ViewerError, stopped, twice


# Class `MovingLeaf`:
@dataclass(frozen=True, slots=True)
class MovingLeaf:
    """One part shown on its own: an outline, placed in the whole
    assembly.

    Attributes:
    * `name` (`str`): Its parts' names from the top, joined by `_`.
    * `outline` (`Outline`): Its outline, letters set.
    * `placement` (`Placement`): Where it sits in the assembly.

    Constructor:
    * `MovingLeaf(name, outline, placement)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    outline: Outline = field(init=True)
    placement: Placement = field(init=True)


# Function `moving_leaves()`:
def moving_leaves(
    assembly: Assembly,
    directory: Path,
    bodies: dict[str, Body],
    base: Placement | None = None,
    prefix: str = "",
) -> list[MovingLeaf]:
    """Return every outline part, through assembly parts, placed in
    the whole assembly (`.step` parts are left out).

    Arguments:
    * `assembly` (`Assembly`): The assembly, its letters set.
    * `directory` (`Path`): Its file's directory.
    * `bodies` (`dict[str, Body]`): Its parts' outlines and
      assemblies, filled the first time (`assembly_placements()`).
    * `base` (`Placement | None`): Where the assembly sits (`None`:
      at the origin).
    * `prefix` (`str`): Its parts' names' prefix.

    Returns:
    * (`list[MovingLeaf]`): The leaves, in the parts' order.

    Raises:
    * `OutlineError`: If an outline can not be read.
    * `ValueError`: If a mate can not be worked out.
    """
    at: Placement = Placement() if base is None else base
    leaves: list[MovingLeaf] = []
    part_name: str
    here: Placement
    for part_name, here in zip(
        (part.name for part in assembly.parts),
        assembly_placements(assembly, directory, bodies),
        strict=True,
    ):
        body: Body | None = bodies.get(part_name)
        world: Placement = at.compose(here)
        if isinstance(body, Nested):
            leaves += moving_leaves(
                body.assembly,
                body.directory,
                body.bodies,
                world,
                f"{prefix}{part_name}_",
            )
        elif body is not None:
            leaves.append(MovingLeaf(f"{prefix}{part_name}", body, world))
    return leaves


# Class `AssemblyMotion`:
@dataclass(slots=True)
class AssemblyMotion:
    """An assembly shown in SolidCraft a part at a time, so that its
    parts move smoothly (#892).

    Attributes:
    * `viewer` (`SolidViewer`): The SolidCraft window and its cache.
    * `assembly` (`Assembly`): The assembly, its letters set (a
      slider changes them).
    * `directory` (`Path`): Its file's directory.
    * `name` (`str`): Its name, each part's model `NAME_PART`.
    * `bodies` (`dict[str, Body]`): Its parts' outlines and
      assemblies, read once.
    * `shown` (`dict[str, tuple[int, Placement]]`): Each leaf put in,
      by name: its occurrence and where it is.
    * `moves` (`int`): How many occurrence moves have been sent.

    Constructor:
    * `AssemblyMotion(viewer, assembly, directory, name)`
    """

    # Constructor arguments:
    viewer: SolidViewer = field(init=True)
    assembly: Assembly = field(init=True)
    directory: Path = field(init=True)
    name: str = field(init=True)

    # Remaining attributes (alphabetized):
    bodies: dict[str, Body] = field(init=False, default_factory=dict)
    moves: int = field(init=False, default=0)
    shown: dict[str, tuple[int, Placement]] = field(
        init=False, default_factory=dict
    )

    # Method `AssemblyMotion.show()`:
    def show(self) -> None:
        """Put each part in as its own component, where it sits (each
        made headless into the cache), hiding what else is shown.

        Raises:
        * `ViewerError`: If SolidCraft can not be reached, or a part
          can not be put in.
        """
        twice(self.put_in, self.forget)

    # Method `AssemblyMotion.forget()`:
    def forget(self) -> None:
        """Forget a SolidCraft that went away, and what was put in it."""
        self.viewer.forget()
        self.shown.clear()

    # Method `AssemblyMotion.put_in()`:
    def put_in(self) -> None:
        """Put each part in (see `show()`), on the connection as it is.

        Raises:
        * `ConnectionError`: If SolidCraft went away.
        * `ViewerError`: If a part can not be put in.
        """
        solidcraft: PyBind = self.viewer.start()
        others: list[str] = [
            body
            for _, inserted in self.viewer.shown.values()
            for body in inserted.bodies
        ]
        if others:
            solidcraft.browser.visibility(
                visible=False, items=cast(JSON, others)
            )
        leaf: MovingLeaf
        for leaf in moving_leaves(self.assembly, self.directory, self.bodies):
            if leaf.name in self.shown:
                continue
            inserted: InsertedModel | None = self.viewer.cache.insert(
                solidcraft,
                outline_cacheable(leaf.outline, f"{self.name}_{leaf.name}"),
                matrix=[list(row) for row in leaf.placement.matrix()],
            )
            if inserted is None:
                raise ViewerError(f"{leaf.name}: not put in SolidCraft")
            self.shown[leaf.name] = (inserted.occurrence, leaf.placement)

    # Method `AssemblyMotion.move()`:
    def move(self) -> int:
        """Move the parts whose places changed with the letters.

        Returns:
        * (`int`): How many were moved.

        Raises:
        * `ViewerError`: If SolidCraft can not be reached, or went
          away (pressing [Solid] again starts one).
        """
        try:
            return self.send_moves()
        except (ConnectionError, OSError) as error:
            self.forget()
            raise ViewerError(stopped(error)) from error

    # Method `AssemblyMotion.send_moves()`:
    def send_moves(self) -> int:
        """Move the changed parts (see `move()`).

        Returns:
        * (`int`): How many were moved.

        Raises:
        * `ConnectionError`: If SolidCraft went away.
        """
        solidcraft: PyBind = self.viewer.start()
        moved: int = 0
        leaf: MovingLeaf
        for leaf in moving_leaves(self.assembly, self.directory, self.bodies):
            found: tuple[int, Placement] | None = self.shown.get(leaf.name)
            if found is None or found[1] == leaf.placement:
                continue
            move_occurrence(solidcraft, found[0], found[1], leaf.placement)
            self.shown[leaf.name] = (found[0], leaf.placement)
            moved += 1
        self.moves += moved
        return moved
