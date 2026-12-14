"""Tests of `layeredtree/tab_policy.py`: rows of tabs and their
policies, as tables of cases (`T.ge~4` #q62)."""

import unittest

from layeredtree.tab_policy import (
    ALWAYS_ONE,
    OneOpen,
    TabPolicy,
    TabPolicyError,
    TabStrip,
)

# The editors' first tabs, for the cases.
NAMES: list[str] = ["Choose", "Draw", "Arrows", "Text"]


def started(policy: TabPolicy) -> TabStrip:
    """Return a row of `NAMES` started by a policy."""
    strip: TabStrip = TabStrip(list(NAMES))
    policy.start(strip)
    return strip


class StripTest(unittest.TestCase):
    """A row's own state."""

    def test_names_checked(self) -> None:
        """No names, or a name twice, is refused."""
        with self.assertRaises(ValueError):
            TabStrip([])
        with self.assertRaises(ValueError):
            TabStrip(["Draw", "Text", "Draw"])

    def test_new_row(self) -> None:
        """A new row is all closed, unchosen, unfocused."""
        strip: TabStrip = TabStrip(list(NAMES))
        self.assertEqual(strip.opened, [False] * 4)
        self.assertEqual(strip.chosen, [False] * 4)
        self.assertEqual(strip.focused(), "")

    def test_place(self) -> None:
        """A tab is found by its name; an unknown one is an error."""
        strip: TabStrip = TabStrip(list(NAMES))
        self.assertEqual(strip.place("Arrows"), 2)
        with self.assertRaises(TabPolicyError):
            strip.place("Looks")

    def test_reorder_keeps_state(self) -> None:
        """Each tab keeps its open, chosen and focus as it moves."""
        strip: TabStrip = started(OneOpen())
        strip.chosen[2] = True
        strip.reorder(["Text", "Arrows", "Choose", "Draw"])
        self.assertEqual(strip.opened, [False, False, True, False])
        self.assertEqual(strip.chosen, [False, True, False, False])
        self.assertEqual(strip.focused(), "Choose")


class OneOpenTest(unittest.TestCase):
    """The drawing editors' policy: exactly one open (#q58)."""

    def test_start(self) -> None:
        """The first tab starts open and focused."""
        strip: TabStrip = started(OneOpen())
        self.assertEqual(strip.opened, [True, False, False, False])
        self.assertEqual(strip.focused(), "Choose")

    def test_clicks(self) -> None:
        """Each click, from a fresh row: what is open after, or the
        refusal."""
        cases: list[tuple[list[int], list[bool], str, str]] = [
            # (clicks, opened after, focused, refusal of the last)
            ([1], [False, True, False, False], "Draw", ""),
            ([3], [False, False, False, True], "Text", ""),
            ([1, 2], [False, False, True, False], "Arrows", ""),
            ([1, 0], [True, False, False, False], "Choose", ""),
            ([0], [True, False, False, False], "Choose", ALWAYS_ONE),
            ([2, 2], [False, False, True, False], "Arrows", ALWAYS_ONE),
        ]
        policy: OneOpen = OneOpen()
        clicks: list[int]
        opened: list[bool]
        focused: str
        refusal: str
        for clicks, opened, focused, refusal in cases:
            with self.subTest(clicks=clicks):
                strip: TabStrip = started(policy)
                said: str = ""
                for place in clicks:
                    self.assertEqual(
                        policy.click_problem(strip, place),
                        ALWAYS_ONE if strip.opened[place] else "",
                    )
                    try:
                        policy.click(strip, place)
                    except TabPolicyError as error:
                        said = str(error)
                self.assertEqual(strip.opened, opened)
                self.assertEqual(strip.focused(), focused)
                self.assertEqual(said, refusal)
                self.assertEqual(sum(strip.opened), 1)

    def test_base_click_never_refused(self) -> None:
        """The base policy opens whatever is clicked, closing none."""
        policy: TabPolicy = TabPolicy()
        strip: TabStrip = started(policy)
        policy.click(strip, 2)
        policy.click(strip, 2)
        self.assertEqual(strip.opened, [True, False, True, False])
        self.assertEqual(strip.focused(), "Arrows")


class MoveTest(unittest.TestCase):
    """Choosing tabs by their circles and dragging them."""

    def test_choose_toggles(self) -> None:
        """A click on a circle chooses it; a second lets it go."""
        policy: OneOpen = OneOpen()
        strip: TabStrip = started(policy)
        self.assertTrue(policy.choose(strip, 1))
        self.assertEqual(strip.chosen, [False, True, False, False])
        self.assertFalse(policy.choose(strip, 1))
        self.assertEqual(strip.chosen, [False] * 4)

    def test_dragged(self) -> None:
        """A drag takes every chosen tab from a chosen one, else the
        one dragged alone."""
        policy: OneOpen = OneOpen()
        strip: TabStrip = started(policy)
        policy.choose(strip, 3)
        policy.choose(strip, 1)
        self.assertEqual(policy.dragged(strip, 3), ["Draw", "Text"])
        self.assertEqual(policy.dragged(strip, 0), ["Choose"])

    def test_moves(self) -> None:
        """Tabs dropped together land side by side in their order."""
        cases: list[tuple[list[str], int, list[str]]] = [
            # (moved, at, order after)
            (["Text"], 0, ["Text", "Choose", "Draw", "Arrows"]),
            (["Choose"], 4, ["Draw", "Arrows", "Text", "Choose"]),
            (["Choose"], 2, ["Draw", "Choose", "Arrows", "Text"]),
            (["Draw"], 1, ["Choose", "Draw", "Arrows", "Text"]),
            (["Draw"], 2, ["Choose", "Draw", "Arrows", "Text"]),
            (["Text", "Draw"], 0, ["Draw", "Text", "Choose", "Arrows"]),
            (["Choose", "Arrows"], 4, ["Draw", "Text", "Choose", "Arrows"]),
            (["Choose", "Text"], 2, ["Draw", "Choose", "Text", "Arrows"]),
            (["Draw"], 99, ["Choose", "Arrows", "Text", "Draw"]),
            (["Draw"], -5, ["Draw", "Choose", "Arrows", "Text"]),
        ]
        policy: OneOpen = OneOpen()
        moved: list[str]
        at: int
        after: list[str]
        for moved, at, after in cases:
            with self.subTest(moved=moved, at=at):
                strip: TabStrip = started(policy)
                policy.click(strip, 1)
                policy.move(strip, moved, at=at)
                self.assertEqual(strip.names, after)
                self.assertEqual(strip.focused(), "Draw")
                self.assertTrue(strip.opened[strip.place("Draw")])


class KeptTest(unittest.TestCase):
    """The order and focus kept between runs (#q63)."""

    def test_round_trip(self) -> None:
        """What is kept puts the same row back."""
        policy: OneOpen = OneOpen()
        strip: TabStrip = started(policy)
        policy.move(strip, ["Text"], at=0)
        policy.click(strip, strip.place("Arrows"))
        order: list[str]
        focus: str
        order, focus = policy.kept(strip)
        again: TabStrip = started(policy)
        policy.restore(again, order, focus)
        self.assertEqual(again.names, strip.names)
        self.assertEqual(again.opened, strip.opened)
        self.assertEqual(again.focused(), "Arrows")

    def test_restore(self) -> None:
        """Kept names first; new ones after in the shipped order; gone
        ones, repeats and a gone focus ignored."""
        cases: list[tuple[list[str], str, list[str], str]] = [
            # (kept order, kept focus, order after, focused after)
            (
                ["Text", "Draw"],
                "Draw",
                ["Text", "Draw", "Choose", "Arrows"],
                "Draw",
            ),
            (
                ["Looks", "Arrows"],
                "Looks",
                ["Arrows", "Choose", "Draw", "Text"],
                "Choose",
            ),
            (
                ["Text", "Text", "Choose"],
                "",
                ["Text", "Choose", "Draw", "Arrows"],
                "Choose",
            ),
            ([], "Text", NAMES, "Text"),
            ([], "Choose", NAMES, "Choose"),  # Already open.
        ]
        policy: OneOpen = OneOpen()
        order: list[str]
        focus: str
        after: list[str]
        focused: str
        for order, focus, after, focused in cases:
            with self.subTest(order=order, focus=focus):
                strip: TabStrip = started(policy)
                policy.restore(strip, order, focus)
                self.assertEqual(strip.names, after)
                self.assertEqual(strip.focused(), focused)
                self.assertEqual(sum(strip.opened), 1)


if __name__ == "__main__":
    unittest.main()
