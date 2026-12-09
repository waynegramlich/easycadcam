"""Tests of `easycadcam.program.gui.assembly_motion`: an assembly's parts moved
in SolidCraft (`T.sa~6.11` #892), against a stand-in for SolidCraft."""

import unittest
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast
from unittest import mock

from easycadcam.program.gui.assembly_file import Assembly, assembly_from_text
from easycadcam.program.gui.assembly_motion import (
    AssemblyMotion,
    MovingLeaf,
    moving_leaves,
)
from easycadcam.program.gui.assembly_panel import AssemblyView
from easycadcam.program.gui.solid_viewer import SolidViewer, ViewerError
from easycadcam.program.model_cache import Cacheable, InsertedModel
from easycadcam.program.pybind.scraftpybind import JSON
from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests import qt_app

# The shipped vise, whose moving jaw slides with OPEN.
VISE: Path = EXAMPLE_SHOP / "tooling" / "vise" / "vise.assembly.toml"

# A 3x4 matrix, column vectors, translation on the right.
Rows = list[list[float]]


# Function `compose()`:
def compose(a: Rows, b: Rows) -> Rows:
    """Return `a` after `b`.

    Arguments:
    * `a` (`Rows`): The second move.
    * `b` (`Rows`): The first.

    Returns:
    * (`Rows`): The two together.
    """
    return [
        [
            sum(a[i][k] * b[k][j] for k in range(3))
            + (a[i][3] if j == 3 else 0.0)
            for j in range(4)
        ]
        for i in range(3)
    ]


# Class `Occurrences`:
@dataclass(slots=True)
class Occurrences:
    """SolidCraft's `occurrence` calls: each occurrence's matrix, and
    every move sent.

    Attributes:
    * `matrices` (`dict[int, Rows]`): Where each occurrence is.
    * `sent` (`list[int]`): The occurrence of each move, in order.
    """

    # Remaining attributes (alphabetized):
    matrices: dict[int, Rows] = field(default_factory=dict)
    sent: list[int] = field(default_factory=list)

    # Method `Occurrences.move()`:
    def move(self, *, occurrence: int, matrix: Rows) -> JSON:
        """Move an occurrence by a delta, as SolidCraft does.

        Arguments:
        * `occurrence` (`int`): Its id.
        * `matrix` (`Rows`): The delta.

        Returns:
        * (`JSON`): Its new transform, 4x4, row vectors.
        """
        self.sent.append(occurrence)
        rows: Rows = compose(matrix, self.matrices[occurrence])
        self.matrices[occurrence] = rows
        return {
            "transform": [
                [rows[0][j], rows[1][j], rows[2][j], 1.0 if j == 3 else 0.0]
                for j in range(4)
            ]
        }


# Class `Browser`:
# A stand-in for the one SolidCraft call the motion makes on it.
class Browser:  # pylint: disable=too-few-public-methods
    """SolidCraft's `browser` calls, ignored."""

    # Method `Browser.visibility()`:
    def visibility(self, **_arguments: object) -> JSON:
        """Show or hide items (nothing here).

        Arguments:
        * `_arguments` (`object`): The call's arguments.

        Returns:
        * (`JSON`): Nothing.
        """
        return {}


# Class `FakeSolidCraft`:
@dataclass(slots=True)
class FakeSolidCraft:
    """A stand-in for a SolidCraft connection.

    Attributes:
    * `occurrence` (`Occurrences`): Its occurrences.
    * `browser` (`Browser`): Its browser.
    """

    # Remaining attributes (alphabetized):
    browser: Browser = field(default_factory=Browser)
    occurrence: Occurrences = field(default_factory=Occurrences)


# Class `FakeCache`:
@dataclass(slots=True)
class FakeCache:
    """A model cache that inserts nothing but an occurrence.

    Attributes:
    * `solidcraft` (`FakeSolidCraft`): Where occurrences go.
    * `names` (`list[str]`): Each model inserted, in order.
    """

    # Constructor arguments:
    solidcraft: FakeSolidCraft = field()

    # Remaining attributes (alphabetized):
    names: list[str] = field(default_factory=list)

    # Method `FakeCache.insert()`:
    def insert(
        self, _solidcraft: object, model: Cacheable, matrix: Rows
    ) -> InsertedModel:
        """Insert a model where a matrix puts it.

        Arguments:
        * `_solidcraft` (`object`): The connection.
        * `model` (`Cacheable`): The model.
        * `matrix` (`Rows`): Where it goes.

        Returns:
        * (`InsertedModel`): Its occurrence, numbered from 1.
        """
        self.names.append(model.name)
        occurrence: int = len(self.names)
        self.solidcraft.occurrence.matrices[occurrence] = matrix
        return InsertedModel([model.name], occurrence, occurrence)


# Class `FakeViewer`:
@dataclass(slots=True)
class FakeViewer:
    """The SolidCraft window, faked.

    Attributes:
    * `solidcraft` (`FakeSolidCraft`): Its connection.
    * `cache` (`FakeCache`): Its cache.
    * `shown` (`dict[str, object]`): Nothing shown before.
    """

    # Remaining attributes (alphabetized):
    cache: FakeCache = field(init=False)
    shown: dict[str, object] = field(default_factory=dict)
    solidcraft: FakeSolidCraft = field(default_factory=FakeSolidCraft)

    # Method `FakeViewer.__post_init__()`:
    def __post_init__(self) -> None:
        """Make the cache, inserting into this connection."""
        self.cache = FakeCache(self.solidcraft)

    # Method `FakeViewer.forget()`:
    def forget(self) -> None:
        """Forget the connection (nothing here)."""

    # Method `FakeViewer.start()`:
    def start(self) -> FakeSolidCraft:
        """Return the connection.

        Returns:
        * (`FakeSolidCraft`): It.
        """
        return self.solidcraft


# Class `MotionTest`:
class MotionTest(unittest.TestCase):
    """The vise moved a part at a time."""

    def test_leaves(self) -> None:
        """The vise's three parts are its leaves, the moving jaw at the
        slot corner plus JT and OPEN."""
        assembly: Assembly = assembly_from_text(VISE.read_text())
        leaves: list[MovingLeaf] = moving_leaves(assembly, VISE.parent, {})
        self.assertEqual(
            [leaf.name for leaf in leaves],
            ["body", "fixed_jaw", "moving_jaw"],
        )
        self.assertAlmostEqual(
            leaves[2].placement.mm()[0], (1.25 + 0.75 + 2) * 25.4
        )

    def test_moves(self) -> None:
        """Each part is put in once, where it sits; a new opening moves
        only the moving jaw, and SolidCraft's matrix ends where ours
        is."""
        viewer: FakeViewer = FakeViewer()
        assembly: Assembly = assembly_from_text(VISE.read_text())
        motion: AssemblyMotion = AssemblyMotion(
            viewer,  # type: ignore[arg-type]  # A stand-in.
            assembly,
            VISE.parent,
            "vise",
        )
        motion.show()
        self.assertEqual(
            viewer.cache.names,
            ["vise_body", "vise_fixed_jaw", "vise_moving_jaw"],
        )
        self.assertEqual(motion.move(), 0)
        assembly.letters[-1].default = "1 in"
        self.assertEqual(motion.move(), 1)
        self.assertEqual(viewer.solidcraft.occurrence.sent, [3])
        self.assertAlmostEqual(
            viewer.solidcraft.occurrence.matrices[3][0][3],
            (1.25 + 0.75 + 1) * 25.4,
        )
        motion.show()
        self.assertEqual(len(viewer.cache.names), 3)

    def test_slider_moves_once(self) -> None:
        """Slider moves before Qt's events run are sent as one move."""
        viewer: FakeViewer = FakeViewer()
        view: AssemblyView = AssemblyView(VISE)
        assert view.assembly is not None
        view.motion = AssemblyMotion(
            viewer,  # type: ignore[arg-type]  # A stand-in.
            view.assembly,
            VISE.parent,
            "vise",
        )
        view.motion.show()
        view.moved = view.move_soon
        slider = view.sliders["OPEN"]
        step: int
        for step in (100, 200, 300):
            slider.setValue(step)
        self.assertEqual(viewer.solidcraft.occurrence.sent, [])
        qt_app.process_events()
        self.assertEqual(viewer.solidcraft.occurrence.sent, [3])
        self.assertAlmostEqual(
            viewer.solidcraft.occurrence.matrices[3][0][3],
            (1.25 + 0.75 + 0.6) * 25.4,
        )


if __name__ == "__main__":
    unittest.main()


# Class `GoneTest`:
class GoneTest(unittest.TestCase):
    """A SolidCraft that went away (`T.sa~6.11` #925)."""

    def test_viewer_starts_again(self) -> None:
        """[Solid] after SolidCraft went away forgets it and tries once
        more; failing twice is said, not raised as a crash."""
        viewer: SolidViewer = SolidViewer()
        tries: list[str] = []

        # Function `put_in()`:
        def put_in(_viewer: SolidViewer, model: Cacheable) -> None:
            """Fail the first time, as a closed SolidCraft does."""
            tries.append(model.name)
            if len(tries) == 1:
                raise ConnectionError("SolidCraft closed the port")

        model: Cacheable = cast(Cacheable, mock.Mock())
        cast(mock.Mock, model).configure_mock(name="block")
        with mock.patch.object(
            SolidViewer, "put_in", autospec=True, side_effect=put_in
        ):
            viewer.show(model)
        self.assertEqual(tries, ["block", "block"])
        with (
            mock.patch.object(
                SolidViewer,
                "put_in",
                autospec=True,
                side_effect=ConnectionError("gone"),
            ),
            self.assertRaisesRegex(ViewerError, "press \\[Solid\\]"),
        ):
            viewer.show(model)

    def test_motion_forgets(self) -> None:
        """A move into a SolidCraft that went away says so and forgets
        what was put in, so that [Solid] puts it in again."""
        viewer: FakeViewer = FakeViewer()
        assembly: Assembly = assembly_from_text(VISE.read_text())
        motion: AssemblyMotion = AssemblyMotion(
            viewer,  # type: ignore[arg-type]  # A stand-in.
            assembly,
            VISE.parent,
            "vise",
        )
        motion.show()
        assembly.letters[-1].default = "1 in"
        with (
            mock.patch.object(
                Occurrences, "move", side_effect=ConnectionError("gone")
            ),
            self.assertRaisesRegex(ViewerError, "stopped answering"),
        ):
            motion.move()
        self.assertEqual(motion.shown, {})
