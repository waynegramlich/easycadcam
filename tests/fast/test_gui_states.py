"""The GUI's state as plain data, and what changed (`T.mi~2` #S2).

Run alone with `python3 -m unittest tests.fast.test_gui_states`.
"""

import unittest

from layeredtree.gui_states import (
    Change,
    State,
    StateError,
    change_tables,
    changes,
    pick,
    state_lines,
    window_area,
)


def example() -> State:
    """Return a small state: the GUI, a window and its workspace."""
    return {
        "gui": {"message": "", "undo": ""},
        "window 0": {"tabs": ["(workspace)", "/a"], "focus": "/a"},
        "window 0 > workspace": {"open": "Tree", "scroll": 0},
        "window 01": {"tabs": []},
    }


class GuiStatesTest(unittest.TestCase):
    """Areas, changes and lines."""

    def test_window_area(self) -> None:
        """A window's area, and a part's."""
        self.assertEqual(window_area(2), "window 2")
        self.assertEqual(window_area(0, "tab /a"), "window 0 > tab /a")

    def test_pick(self) -> None:
        """An area comes with its parts, never with a namesake's."""
        state: State = example()
        self.assertEqual(pick(state, ""), state)
        self.assertEqual(
            list(pick(state, "window 0")), ["window 0", "window 0 > workspace"]
        )
        self.assertEqual(
            list(pick(state, "window 0 > workspace")), ["window 0 > workspace"]
        )
        with self.assertRaisesRegex(StateError, "no area `x`; there are: gui"):
            pick(state, "x")

    def test_no_change(self) -> None:
        """Two equal states differ in nothing."""
        self.assertEqual(changes(example(), example()), [])

    def test_changed_fields(self) -> None:
        """A field changed, one new, one gone."""
        after: State = example()
        after["gui"] = {"message": "Saved", "redo": "x"}
        self.assertEqual(
            changes(example(), after),
            [
                Change("gui", "message", "", "Saved"),
                Change("gui", "undo", "", None),
                Change("gui", "redo", None, "x"),
            ],
        )

    def test_changed_lists(self) -> None:
        """Of a list, the items gone and new; whole when only moved, or
        when only a repeat went."""
        cases: list[tuple[list[object], object, object]] = [
            (["/b", "(workspace)"], ["/a"], ["/b"]),
            (["/a", "(workspace)"], ["(workspace)", "/a"], None),
            (["(workspace)", "/a", "/a"], ["(workspace)", "/a"], None),
            (["(workspace)"], ["/a"], []),
        ]
        tabs: list[object]
        before: object
        after: object
        for tabs, before, after in cases:
            with self.subTest(tabs=tabs):
                state: State = example()
                state["window 0"]["tabs"] = tabs
                self.assertEqual(
                    changes(example(), state),
                    [
                        Change(
                            "window 0",
                            "tabs",
                            before,
                            tabs if after is None else after,
                        )
                    ],
                )

    def test_list_became_else(self) -> None:
        """A list that is none any more is shown whole, both ways."""
        state: State = example()
        state["window 0"]["tabs"] = 3
        tabs: list[str] = ["(workspace)", "/a"]
        self.assertEqual(
            changes(example(), state), [Change("window 0", "tabs", tabs, 3)]
        )
        self.assertEqual(
            changes(state, example()), [Change("window 0", "tabs", 3, tabs)]
        )

    def test_changed_areas(self) -> None:
        """An area come or gone is one change, with its fields."""
        after: State = example()
        del after["window 01"]
        after["window 0 > form"] = {"title": "Follow"}
        found: list[Change] = changes(example(), after)
        self.assertEqual(
            found,
            [
                Change("window 01", "", {"tabs": []}, None),
                Change("window 0 > form", "", None, {"title": "Follow"}),
            ],
        )
        self.assertEqual(
            [each.text() for each in found],
            ["window 01: gone", "window 0 > form: new"],
        )

    def test_tables(self) -> None:
        """Changes as tables leave out what was not there."""
        self.assertEqual(
            change_tables(
                [
                    Change("gui", "undo", "", None),
                    Change("gui", "redo", None, 0),
                    Change("window 1", "", None, {}),
                ]
            ),
            [
                {"area": "gui", "field": "undo", "from": ""},
                {"area": "gui", "field": "redo", "to": 0},
                {"area": "window 1", "to": {}},
            ],
        )
        self.assertEqual(
            Change("gui", "redo", None, 0).text(), "gui: redo: None -> 0"
        )

    def test_lines(self) -> None:
        """Lines for a person: empty fields left out, False and 0 kept,
        a long list an item to a line."""
        self.assertEqual(
            state_lines(
                {
                    "gui": {"undo": "", "problem": False, "n": 0},
                    "window 0": {
                        "tabs": ["a" * 40, "b" * 40],
                        "open": ["a"],
                        "edge": ["c" * 56],
                    },
                }
            ),
            [
                "gui",
                "  problem: False",
                "  n: 0",
                "window 0",
                "  tabs:",
                "    " + "a" * 40,
                "    " + "b" * 40,
                "  open: ['a']",
                "  edge: ['" + "c" * 56 + "']",
            ],
        )


if __name__ == "__main__":
    unittest.main()
