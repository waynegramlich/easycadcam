"""Tests for `scraftcam.program.tabs`: the windows' tabs and their rules."""

import unittest

from scraftcam.program.tabs import (
    ALREADY_OPEN,
    LAST_EYE,
    PREVIEW,
    TREE,
    Closed,
    Tab,
    Tabs,
    TabsError,
    bar_places,
    closed_runs,
    overhangs,
)


# One test per rule of `scraftcam.program.tabs`: they outnumber pylint's 20.
class TabsTest(unittest.TestCase):  # pylint: disable=too-many-public-methods
    """The rules of `T.g~6` #b08-#b12, without widgets."""

    def setUp(self) -> None:
        """Make one window, its tree showing, with tabs `a` and `b`."""
        self.tabs: Tabs = Tabs()
        self.tabs.new_window()
        self.tabs.open_at(0, "a", at=1)
        self.tabs.open_at(0, "b", at=2)

    def names(self, window: int = 0) -> list[str]:
        """Return a window's tabs as `state()` names them.

        Arguments:
        * `window` (`int`):
          The window's place.

        Returns:
        * (`list[str]`): Its tabs, left to right.
        """
        names: object = self.tabs.state()[window]["tabs"]
        assert isinstance(names, list)
        return [str(name) for name in names]

    def focus(self, window: int = 0) -> str:
        """Return a window's focused node.

        Arguments:
        * `window` (`int`):
          The window's place.

        Returns:
        * (`str`): The node.
        """
        return str(self.tabs.state()[window]["focus"])

    def test_click_opens_right_of_tree(self) -> None:
        """A new node's tab goes right of the tree tab, wherever the
        focus is (#g88q)."""
        self.tabs.click_tab(0, 2)
        self.tabs.click(0, "c")
        self.assertEqual(self.names(), [TREE, "c", "a", "b"])
        self.assertEqual(self.focus(), "c")

    def test_tree_glued_left(self) -> None:
        """The tree tab can not be moved, and nothing lands left of
        it (#g88t)."""
        with self.assertRaises(TabsError):
            self.tabs.move(0, 0, to=0, at=2)
        self.tabs.move(0, 2, to=0, at=0)
        self.assertEqual(self.names(), [TREE, "b", "a"])
        self.tabs.open_at(0, "c", at=0)
        self.assertEqual(self.names(), [TREE, "c", "b", "a"])

    def test_one_tab_per_node(self) -> None:
        """A shown node's tab shows and takes the focus (#b08a)."""
        self.tabs.toggle_eye(0, 1)
        self.tabs.new_window()
        self.assertEqual(self.tabs.click(1, "a"), 0)
        self.assertEqual(self.names(), [TREE, "a", "b"])
        self.assertEqual(self.focus(), "a")
        self.assertEqual(self.names(1), [TREE])

    def test_click_tab_shows_it(self) -> None:
        """A hidden tab's name clicked shows and focuses it (#b09)."""
        self.tabs.toggle_eye(0, 1)
        self.assertEqual(self.focus(), "b")
        self.tabs.click_tab(0, 1)
        self.assertEqual(self.names(), [TREE, "a", "b"])
        self.assertEqual(self.focus(), "a")

    def test_always_one_shown(self) -> None:
        """The tree's eye opens when the last view goes (#b08i)."""
        self.tabs.toggle_eye(0, 0)
        self.tabs.toggle_eye(0, 1)
        self.assertEqual(self.names(), [f"{TREE} (hidden)", "a (hidden)", "b"])
        self.tabs.toggle_eye(0, 2)
        self.assertEqual(self.names(), [TREE, "a (hidden)", "b (hidden)"])
        self.assertEqual(self.tabs.eye_problem(0, 0), LAST_EYE)
        with self.assertRaises(TabsError):
            self.tabs.toggle_eye(0, 0)

    def test_close(self) -> None:
        """An X closes its tab; the tree tab has none (#b05)."""
        self.tabs.toggle_eye(0, 0)
        self.tabs.toggle_eye(0, 1)
        self.assertEqual(self.tabs.close(0, 2), "b")
        self.assertEqual(self.names(), [TREE, "a (hidden)"])
        self.assertEqual(self.focus(), "a")
        with self.assertRaises(TabsError):
            self.tabs.close(0, 0)

    def test_reorder(self) -> None:
        """A tab dragged along its bar keeps its eye and the focus."""
        self.tabs.toggle_eye(0, 1)
        self.tabs.move(0, 1, to=0, at=3)
        self.assertEqual(self.names(), [TREE, "b", "a (hidden)"])
        self.assertEqual(self.focus(), "b")
        with self.assertRaises(TabsError):
            self.tabs.move(0, 0, to=0, at=3)

    def test_to_another_window(self) -> None:
        """A moved tab keeps its eye, closed here, as copied, and is
        focused there (#b08f, #c33, #c34)."""
        self.tabs.new_window()
        self.tabs.toggle_eye(0, 1)
        self.tabs.move(0, 1, to=1, at=0)
        self.assertEqual(self.names(1), [TREE, "a (hidden)"])
        self.assertEqual(self.focus(1), "a")
        self.assertEqual(self.names(), [TREE, "b"])
        self.assertEqual(self.focus(), "b")
        with self.assertRaises(TabsError):
            self.tabs.move(0, 0, to=1, at=0)

    def test_to_desktop(self) -> None:
        """The desktop makes a new window (#b08d)."""
        self.tabs.toggle_eye(0, 0)
        self.assertEqual(self.tabs.to_desktop(0, 2), 1)
        self.assertEqual(self.names(1), [f"{TREE} (hidden)", "b"])
        self.assertEqual(self.focus(1), "b")
        self.assertEqual(self.names(), [f"{TREE} (hidden)", "a"])
        self.assertEqual(self.tabs.to_desktop(0, 0), 2)
        self.assertEqual(self.names(2), [TREE])
        self.assertEqual(self.names(), [f"{TREE} (hidden)", "a"])

    def test_closed_to_desktop(self) -> None:
        """A closed tab dropped on the desktop arrives closed; its new
        window's tree shows, so the window shows a view (#b08i, #c34)."""
        self.tabs.toggle_eye(0, 2)
        number: int = self.tabs.to_desktop(0, 2)
        self.assertEqual(self.names(number), [TREE, "b (hidden)"])

    def test_last_moved_away(self) -> None:
        """A window left with no view shows its tree (#b08i)."""
        self.tabs.toggle_eye(0, 0)
        self.tabs.close(0, 1)
        self.tabs.to_desktop(0, 1)
        self.assertEqual(self.names(), [TREE])

    def test_open_at(self) -> None:
        """A node dropped on a tab bar opens, or moves, there (#a98)."""
        self.tabs.open_at(0, "c", at=1)
        self.assertEqual(self.names(), [TREE, "c", "a", "b"])
        self.assertEqual(self.focus(), "c")
        self.tabs.toggle_eye(0, 3)
        self.tabs.new_window()
        self.tabs.open_at(1, "b", at=0)
        self.assertEqual(self.names(1), [TREE, "b"])
        self.assertEqual(self.names(), [TREE, "c", "a"])
        self.tabs.toggle_eye(1, 1)
        self.tabs.open_at(1, "b", at=2)
        self.assertEqual(self.names(1), [TREE, "b"])
        self.assertEqual(self.focus(1), "b")

    def test_node_to_desktop(self) -> None:
        """A node dropped on the desktop: a new window with its tab."""
        self.assertEqual(self.tabs.node_to_desktop("c"), 1)
        self.assertEqual(self.names(1), [f"{TREE} (hidden)", "c"])
        self.assertEqual(self.tabs.node_to_desktop("a"), 2)
        self.assertEqual(self.names(2), [f"{TREE} (hidden)", "a"])
        self.assertEqual(self.names(), [TREE, "b"])

    def test_node_gone_and_back(self) -> None:
        """[Undo] puts back a tab its node's removal closed (#b12)."""
        closed: Closed | None = self.tabs.node_gone("a")
        assert closed is not None
        self.assertIs(closed.window, self.tabs.windows[0])
        self.assertEqual(
            (closed.node, closed.place, closed.eye, closed.focused),
            ("a", 1, True, False),
        )
        self.assertIsNone(self.tabs.node_gone("a"))
        assert closed is not None
        self.tabs.node_back(closed, fallback=0)
        self.assertEqual(self.names(), [TREE, "a", "b"])
        self.assertEqual(self.focus(), "b")
        with self.assertRaises(TabsError):
            self.tabs.node_back(closed, fallback=0)

    def test_back_to_fallback(self) -> None:
        """A tab whose window went comes back where [Undo] was."""
        self.tabs.to_desktop(0, 2)
        closed: Closed | None = self.tabs.node_gone("b")
        assert closed is not None
        self.tabs.close_window(1)
        self.assertEqual(self.tabs.node_back(closed, fallback=0), 0)
        self.assertEqual(self.names(), [TREE, "a", "b"])
        self.assertEqual(self.focus(), "b")

    def test_back_to_its_window_after_another_closes(self) -> None:
        """A tab comes back to its own window though an earlier window
        closed meanwhile and the places moved (#b31)."""
        self.tabs.new_window()
        self.tabs.new_window()
        self.tabs.click(2, "x")
        closed: Closed | None = self.tabs.node_gone("x")
        assert closed is not None
        self.tabs.close_window(1)
        self.assertEqual(self.tabs.node_back(closed, fallback=0), 1)
        self.assertEqual(self.names(1), [TREE, "x"])
        self.assertEqual(self.names(), [TREE, "a", "b"])

    def test_renamed(self) -> None:
        """A renamed node keeps its tab (#b12)."""
        self.tabs.node_renamed("a", "c")
        self.assertEqual(self.names(), [TREE, "c", "b"])

    def test_close_window(self) -> None:
        """A window's X closes all its tabs (#b08e)."""
        self.assertEqual(self.tabs.close_window(0), ["a", "b"])
        self.assertEqual(self.tabs.state(), [])
        with self.assertRaises(TabsError):
            self.tabs.click(0, "a")


class ManyTest(unittest.TestCase):
    """Several tabs dragged together (#c20, #c21)."""

    def setUp(self) -> None:
        """One window: the tree, then a, b, c, d."""
        self.tabs: Tabs = Tabs()
        self.tabs.new_window()
        node: str
        for at, node in enumerate(("a", "b", "c", "d"), start=1):
            self.tabs.open_at(0, node, at=at)

    def nodes(self, window: int) -> list[str]:
        """Return a window's tabs.

        Arguments:
        * `window` (`int`): The window.

        Returns:
        * (`list[str]`): Its nodes.
        """
        return [tab.node for tab in self.tabs.windows[window].tabs]

    def test_reorder_together(self) -> None:
        """Within the window, the tabs land together at the place."""
        self.tabs.move_many(0, ["a", "c"], to=0, at=5)
        self.assertEqual(self.nodes(0), [TREE, "b", "d", "a", "c"])

    def test_to_desktop(self) -> None:
        """One new window holds them all; the tree tab stays."""
        number: int = self.tabs.to_desktop_many(0, [TREE, "b", "d"])
        self.assertEqual(self.nodes(number), [TREE, "b", "d"])
        self.assertEqual(self.nodes(0), [TREE, "a", "c"])


class HangingTest(unittest.TestCase):
    """Closed tabs own nothing below the bar; they hang over the open
    views beside them (`T.g~6` #g42)."""

    def test_closed_runs(self) -> None:
        """Runs of closed tabs, with the open tab either side."""
        self.assertEqual(closed_runs([True, False, True]), [([1], 0, 2)])
        self.assertEqual(
            closed_runs([False, False, True, False]),
            [([0, 1], -1, 2), ([3], 2, -1)],
        )
        self.assertEqual(closed_runs([True, True]), [])

    def test_overhangs(self) -> None:
        """A run between two open views half over each, the left one
        the odd pixel; at an end, all over its one neighbour."""
        self.assertEqual(
            overhangs([True, False, False, True], [0, 21, 30, 0]),
            {0: 26, 3: 25},
        )
        self.assertEqual(overhangs([False, True, False], [10, 0, 20]), {1: 30})

    def test_bar_places(self) -> None:
        """Open tabs over their views; a run centred over the border
        between two, or at the bar's end; the tabs fill the bar."""
        # Views 0-100 and 102-200, a closed tab 40 wide between.
        self.assertEqual(
            bar_places(
                [True, False, True],
                [30, 40, 30],
                [(0, 100), None, (102, 98)],
                200,
            ),
            [(0, 81), (81, 40), (121, 79)],
        )
        # A closed tab at each end of one view across the bar.
        self.assertEqual(
            bar_places(
                [False, True, False], [20, 30, 25], [None, (0, 200), None], 200
            ),
            [(0, 20), (20, 155), (175, 25)],
        )


class PreviewTabTest(unittest.TestCase):
    """The preview tab, glued right of the tree tab (`T.d~8` #i42)."""

    def setUp(self) -> None:
        """One window: the tree tab and `a`, Preview ticked."""
        self.tabs: Tabs = Tabs()
        self.tabs.new_window()
        self.tabs.click(0, "a")
        self.tabs.set_preview(0, shown=True)

    def nodes(self) -> list[str]:
        """Return window 0's tabs' nodes.

        Returns:
        * (`list[str]`): The nodes, left to right.
        """
        return [tab.node for tab in self.tabs.windows[0].tabs]

    def test_glued(self) -> None:
        """It sits right of the tree tab, keeps the focus where it was,
        can not move, and nothing lands left of it."""
        self.assertEqual(self.nodes(), [TREE, PREVIEW, "a"])
        self.assertEqual(self.tabs.windows[0].focus, 2)
        with self.assertRaises(TabsError):
            self.tabs.move(0, 1, to=0, at=3)
        with self.assertRaises(TabsError):
            self.tabs.to_desktop(0, 1)
        self.tabs.move(0, 2, to=0, at=0)
        self.tabs.click(0, "b")
        self.tabs.open_at(0, "c", at=0)
        self.assertEqual(self.nodes(), [TREE, PREVIEW, "c", "b", "a"])
        self.assertIsNone(self.tabs.find(PREVIEW))

    def test_keep(self) -> None:
        """Keep gives the node its own tab beside the preview, refused
        when it has one (#i61, #i62)."""
        self.assertEqual(self.tabs.keep_problem("a"), ALREADY_OPEN)
        with self.assertRaises(TabsError):
            self.tabs.keep(0, "a")
        self.tabs.keep(0, "b")
        self.assertEqual(self.nodes(), [TREE, PREVIEW, "b", "a"])
        self.assertEqual(self.tabs.windows[0].focus, 2)

    def test_untick_and_restore(self) -> None:
        """Unticking removes it; a restored layout puts it beside the
        tree tab, once."""
        self.tabs.set_preview(0, shown=False)
        self.assertEqual(self.nodes(), [TREE, "a"])
        self.tabs.restore_window(
            0,
            [Tab("a", True), Tab(PREVIEW, True), Tab(TREE, True)],
            0,
        )
        self.assertEqual(self.nodes(), [TREE, PREVIEW, "a"])


if __name__ == "__main__":
    unittest.main()
