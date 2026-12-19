"""Tests for `replays.py`: a replay compared with its recording."""

import unittest

from layeredtree.gui_states import Change, State
from layeredtree.replays import Checker, differing, merged, moved

PAGE: str = "window 0 > tab /old/shop/a.md"


# Function `recording()`:
def recording() -> dict[str, object]:
    """Return a recording of two steps, the first answered by a change
    of its own.

    Returns:
    * (`dict[str, object]`): As `gui_recorder.load()` reads it.
    """
    return {
        "roots": {"Shop": "/old/shop", "Gone": "/old/gone"},
        "start": {
            "gui": {"message": ""},
            "window 0": {"width": 900, "height": 400, "tabs": ["/old/shop"]},
        },
        "steps": [
            {
                "call": "select",
                "arguments": {"path": "/old/shop/a.md", "at": 1},
                "changes": [
                    {"area": "gui", "field": "message", "from": "", "to": "x"},
                    {"area": PAGE, "to": {"title": "A", "scroll": 3}},
                ],
            },
            {
                "call": "observed",
                "arguments": {"what": "between", "details": "{}"},
                "changes": [
                    {"area": "gui", "field": "message", "from": "x", "to": "y"}
                ],
            },
            {"call": "to_front", "arguments": {}, "no_change": True},
        ],
    }


# Function `shown()`:
def shown(message: str = "", width: int = 900) -> State:
    """Return what the GUI shows here.

    Arguments:
    * `message` (`str`): Its message.
    * `width` (`int`): Its window's width.

    Returns:
    * (`State`): The state.
    """
    return {
        "gui": {"message": message},
        "window 0": {"width": width, "height": 400, "tabs": ["/new"]},
    }


# Class `PartsTest`:
class PartsTest(unittest.TestCase):
    """The pieces a comparison is made of."""

    def test_moved(self) -> None:
        """A directory is put where it is here, in lists, keys and
        texts; only a whole name, the longest first."""
        roots: dict[str, str] = {"/a": "/x", "/a/b": "/y"}
        self.assertEqual(
            moved({"/a/b/c": ["saved /a/d.", "/ab", 3, True]}, roots),
            {"/y/c": ["saved /x/d.", "/ab", 3, True]},
        )
        self.assertEqual(moved("/a", {}), "/a")

    def test_merged(self) -> None:
        """Changes one after another are their net effect; one put
        back is none."""
        self.assertEqual(
            merged(
                [
                    Change("gui", "message", "", "x"),
                    Change("gui", "undo", "", "u"),
                    Change("gui", "message", "x", "y"),
                    Change("gui", "undo", "u", ""),
                ]
            ),
            [Change("gui", "message", "", "y")],
        )
        self.assertEqual(
            merged(
                [
                    Change("gui", "selection", ["a"], ["b", "c"]),
                    Change("gui", "selection", ["b", "d"], ["e", "a"]),
                ]
            ),
            [Change("gui", "selection", ["d"], ["c", "e"])],
        )

        # A list that was something else in between: taken whole.
        self.assertEqual(
            merged(
                [
                    Change("gui", "x", ["a"], 3),
                    Change("gui", "x", 3, ["a", "b"]),
                ]
            ),
            [Change("gui", "x", ["a"], ["a", "b"])],
        )

    def test_differing(self) -> None:
        """Only the lines that differ."""
        self.assertEqual(differing(["a", "b"], ["a", "c"]), ["-b", "+c"])
        self.assertEqual(differing(["a"], ["a"]), [])


# Class `CheckerTest`:
class CheckerTest(unittest.TestCase):
    """A recording made in another directory, replayed here."""

    def checker(self, width: int = 900) -> Checker:
        """Return a checker.

        Arguments:
        * `width` (`int`): The window's width here.

        Returns:
        * (`Checker`): It.
        """
        return Checker(recording(), {"Shop": "/new"}, shown(width=width))

    def test_start(self) -> None:
        """The same start, but for where it is; a smaller window is no
        difference, another message is."""
        self.assertEqual(self.checker().start_differs(), [])
        self.assertTrue(self.checker().sized)
        small: Checker = self.checker(width=500)
        self.assertFalse(small.sized)
        self.assertEqual(small.start_differs(), [])
        other: Checker = Checker(recording(), {"Shop": "/new"}, shown("hello"))
        self.assertEqual(
            other.start_differs(), ["  gui", "    +message: '' -> 'hello'"]
        )

    def test_step(self) -> None:
        """A step agrees with what it and the answer after it changed;
        what it scrolled, only when the windows are as large."""
        area: str = "window 0 > tab /new/a.md"
        after: State = {**shown("y"), area: {"title": "A", "scroll": 3}}
        checker: Checker = self.checker()
        self.assertEqual(checker.arguments(0), {"path": "/new/a.md", "at": 1})
        self.assertEqual(checker.differs(0, shown(), after), [])
        after[area] = {"title": "A", "scroll": 9}
        self.assertEqual(
            checker.differs(0, shown(), after),
            [
                f"  {area}",
                "    -new: {'title': 'A', 'scroll': 3}",
                "    +new: {'title': 'A', 'scroll': 9}",
            ],
        )
        small: Checker = self.checker(width=500)
        self.assertEqual(small.differs(0, shown(), after), [])
        self.assertEqual(small.differs(0, shown(), shown("y"))[0], f"  {area}")

    def test_no_change(self) -> None:
        """A step that changed nothing must change nothing."""
        checker: Checker = self.checker()
        self.assertEqual(checker.differs(2, shown(), shown()), [])
        self.assertEqual(
            checker.differs(2, shown(), shown("oh")),
            ["  gui", "    +message: '' -> 'oh'"],
        )

    def test_next_step_apart(self) -> None:
        """What the next step changed is not this one's."""
        made: dict[str, object] = recording()
        made["steps"] = [
            {"call": "to_front"},
            {
                "call": "select",
                "changes": [
                    {"area": "gui", "field": "message", "from": "", "to": "x"}
                ],
            },
        ]
        checker: Checker = Checker(made, {}, shown())
        self.assertEqual(checker.expected(0), [])
        self.assertEqual(
            checker.expected(1), [Change("gui", "message", "", "x")]
        )

    def test_area_gone(self) -> None:
        """An area gone is said so, with what it showed."""
        before: State = {**shown(), "window 0 > form": {"title": "Follow"}}
        self.assertEqual(
            self.checker().differs(2, before, shown()),
            ["  window 0 > form", "    +gone: {'title': 'Follow'}"],
        )

    def test_not_tables(self) -> None:
        """A recording whose parts are not the tables they should be is
        read as if they were missing."""
        broken: Checker = Checker(
            {"roots": 3, "start": 3, "steps": 3}, {}, shown()
        )
        self.assertEqual((broken.roots, broken.steps), ({}, []))
        self.assertFalse(broken.checked)
        made: dict[str, object] = recording()
        made["steps"] = [
            {"call": "a", "arguments": 3, "changes": 3},
            {"call": "b", "changes": [{"area": "gui", "to": 3}]},
        ]
        checker: Checker = Checker(made, {}, shown())
        self.assertEqual(checker.arguments(0), {})
        self.assertEqual(checker.expected(0), [])
        self.assertEqual(
            checker.compared(checker.expected(1)), {"gui": ["new"]}
        )

    def test_nothing_said(self) -> None:
        """A recording that does not say what it showed is not
        compared."""
        checker: Checker = Checker({"steps": [{}]}, {}, shown())
        self.assertEqual(checker.start_differs(), [])
        self.assertEqual(checker.differs(0, shown(), shown("oh")), [])
        self.assertEqual(checker.arguments(0), {})


if __name__ == "__main__":
    unittest.main()
