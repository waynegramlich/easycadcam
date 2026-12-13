"""Tests for `layeredtree.exposed.exposed`; the samples below are
registered for each test only, in a registry of their own (#529)."""


# Its set-up is also in `layeredtree`'s `test_exposed`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import unittest

from layeredtree.exposed import exposed
from layeredtree.overrides import override


def corner_count(outline: str) -> int:
    """Count the corners of {outline}."""
    return len(outline)


def drag(index: int, x: float, y: float, snap: bool = True) -> str:
    """Drag corner {index} to {x}, {y}."""
    return f"{index} {x} {y} {snap}"


def place(points: list[tuple[float, float]], name: str | None = None) -> int:
    """Place {name} at the points."""
    return len(points) if name is None else -len(points)


class TestExposed(unittest.TestCase):
    """The registry, `find()`, `describe()`, `call()`, `narration()`."""

    @override
    def setUp(self) -> None:
        """Register the samples in a registry of their own (#529)."""
        self.enterContext(exposed.isolated())
        exposed.reads(corner_count)
        exposed.changes(drag)
        exposed.changes(place)

    def test_find(self) -> None:
        """Names and narrations are searched in any case."""
        found: list[str] = exposed.find("DRAG")
        self.assertEqual(
            found,
            [
                (
                    "easycadcam.tests.fast.test_exposed.drag (changes): "
                    "Drag corner {index} to {x}, {y}."
                )
            ],
        )
        self.assertEqual(len(exposed.find("test_exposed")), 3)
        self.assertEqual(exposed.find("no such thing"), [])


if __name__ == "__main__":
    unittest.main()
