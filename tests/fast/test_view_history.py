"""Tests of the Preview's Back and Forward history
(`layeredtree.view_history`, `T.ge~4` #o29-#o38)."""

import unittest

from layeredtree import view_history
from layeredtree.view_history import ViewHistory, ViewStep


def walked(*nodes: str) -> ViewHistory:
    """Return a history that went through these nodes.

    Arguments:
    * `nodes` (`str`): The nodes, in order.

    Returns:
    * (`ViewHistory`): The history, at the last.
    """
    history: ViewHistory = ViewHistory()
    node: str
    for node in nodes:
        history.went(ViewStep(node))
    return history


class ViewHistoryTest(unittest.TestCase):
    """Back and Forward, as a browser's."""

    def test_back_and_forward(self) -> None:
        """Back, Back, Forward; none past either end."""
        history: ViewHistory = walked("a", "b", "c")
        self.assertFalse(history.can_go(1))
        self.assertEqual(history.go(-1), ViewStep("b"))
        self.assertEqual(history.go(-1), ViewStep("a"))
        self.assertIsNone(history.go(-1))
        self.assertEqual(history.go(1), ViewStep("b"))
        self.assertTrue(history.can_go(1))

    def test_new_step_drops_forward(self) -> None:
        """A step after going back drops the steps forward of it."""
        history: ViewHistory = walked("a", "b", "c")
        history.go(-1)
        history.went(ViewStep("d"))
        self.assertEqual(
            [step.node for step in history.steps], ["a", "b", "d"]
        )
        self.assertFalse(history.can_go(1))

    def test_view_kept(self) -> None:
        """The view left is kept as it was: back finds its scroll spot
        and branches (#o36)."""
        history: ViewHistory = walked("a")
        history.went(ViewStep("b"), ViewStep("a", ("x",), 40))
        self.assertEqual(
            history.go(-1, ViewStep("b", (), 7)), ViewStep("a", ("x",), 40)
        )
        self.assertEqual(history.go(1), ViewStep("b", (), 7))

    def test_same_node(self) -> None:
        """The node shown again is no new step."""
        history: ViewHistory = walked("a", "a")
        self.assertEqual(len(history.steps), 1)

    def test_limit(self) -> None:
        """At most `LIMIT` steps, the oldest dropped (#o38)."""
        history: ViewHistory = walked(
            *[str(each) for each in range(view_history.LIMIT + 5)]
        )
        self.assertEqual(len(history.steps), view_history.LIMIT)
        self.assertEqual(history.steps[0].node, "5")
        self.assertEqual(history.place, view_history.LIMIT - 1)

    def test_drop(self) -> None:
        """A step whose node is gone is dropped, going on the same way."""
        history: ViewHistory = walked("a", "b", "c", "d")
        self.assertEqual(history.go(-1), ViewStep("c"))
        self.assertEqual(history.drop(-1), ViewStep("b"))
        self.assertEqual(
            [step.node for step in history.steps], ["a", "b", "d"]
        )
        self.assertEqual(history.go(1), ViewStep("d"))
        history.go(-1)
        self.assertEqual(history.go(-1), ViewStep("a"))
        self.assertIsNone(history.drop(-1))
        self.assertEqual(history.place, 0)
        self.assertEqual(history.steps[0], ViewStep("b"))


if __name__ == "__main__":
    unittest.main()
