"""The filters' boxes under "Filters" (`T.d~8` #S4, #j07-#j15).

Run alone with `python3 -m unittest tests.qt.test_filter_switches`.
"""

import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

from overlay_tree_gui.exposed import exposed
from overlay_tree_gui.gui import gui_recorder, window, window_exposed
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.gui.page_find import descendants
from overlay_tree_gui.gui.tree import FILTERS_PATH
from overlay_tree_gui.overlay.checks import Issue, Severity
from overlay_tree_gui.overrides import override
from overlay_tree_gui.seen import Fresh
from overlay_tree_gui.views import read_views
from tests import qt_app

# The two filters ticked at the first start (#j11).
AT_FIRST: list[str] = ["Hide Bookkeeping", "Hide Pages"]


class FilterSwitchesTest(unittest.TestCase):
    """Garage in a window, with the four shipped filters."""

    @override
    def setUp(self) -> None:
        """Garage, a page and a `_` file in it."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.page: Path = self.place / "machines" / "README.md"
        self.page.parent.mkdir(exist_ok=True)
        self.page.write_text("# Machines\n", encoding="utf-8")
        # Something else in it, so that it is not emptied (#j06).
        (self.page.parent / "notes.txt").write_text("x\n", encoding="utf-8")
        self.order: Path = self.place / "_order.toml"
        self.order.write_text("first = []\n", encoding="utf-8")
        self.top.model.reload_tree()
        self.top.redraw()

    def ticked(self) -> list[str]:
        """Return the names of the filters ticked in window 0."""
        return [
            str(each["name"])
            for each in window_exposed.filter_switches()
            if each["on"]
        ]

    def shown(self, path: Path) -> bool:
        """Return whether the tree shows a path."""
        return str(path) in self.top.tree.nodes

    def test_at_first(self) -> None:
        """The package's filters, in order (`test_filters` names
        them); two ticked at first, "TREE (filtered)" on the tree tab;
        what they hide not shown."""
        self.assertEqual(
            [str(each["name"]) for each in window_exposed.filter_switches()],
            [each.name for each in read_views()],
        )
        self.assertEqual(self.ticked(), AT_FIRST)
        self.assertEqual(
            self.top.tree.nodes[str(FILTERS_PATH)].label(),
            "Filters (2 of 5 on)",
        )
        self.assertEqual(self.top.tab_bar.names[0].text(), "TREE (filtered)")
        self.assertFalse(self.shown(self.page))
        self.assertFalse(self.shown(self.order))
        self.assertEqual(self.top.hidden_by[self.page], "Hide Pages")

    def test_untick_and_tick(self) -> None:
        """Unticked, what a filter hides shows again; none ticked, the
        tree tab is "TREE"; the node says how many are on (`T.d~8`
        #j66)."""
        shown: dict[str, object] = window_exposed.filter_switch(
            "Hide Pages", False
        )
        self.assertEqual(
            shown["filters"],
            {
                "Hide Bookkeeping": True,
                "Hide Designs": False,
                "Hide Instances": False,
                "Hide Pages": False,
                "Hide Templates": False,
            },
        )
        self.assertTrue(self.shown(self.page))
        self.assertFalse(self.shown(self.order))
        window_exposed.filter_switch("Hide Bookkeeping", False)
        self.assertTrue(self.shown(self.order))
        self.assertEqual(self.top.tab_bar.names[0].text(), "TREE")
        self.assertEqual(
            self.top.tree.nodes[str(FILTERS_PATH)].label(),
            "Filters (0 of 5 on)",
        )
        window_exposed.filter_switch("Hide Pages", True)
        self.assertFalse(self.shown(self.page))
        with self.assertRaises(exposed.ExposedError):
            window_exposed.filter_switch("Hide Nothing", True)

    def test_kept_with_the_layout(self) -> None:
        """A window's ticks are kept with its layout, and restored."""
        window_exposed.filter_switch("Hide Pages", False)
        window_exposed.filter_switch("Hide Instances", True)
        kept: dict[str, object] = self.top.snapshot()
        self.assertEqual(kept["views"], ["Hide Bookkeeping", "Hide Instances"])
        other: window.Window = window.Window(self.top.model)
        self.addCleanup(other.close)
        self.assertEqual(other.filters_on, set(AT_FIRST))
        other.restore(kept)
        self.assertEqual(
            other.filters_on, {"Hide Bookkeeping", "Hide Instances"}
        )
        self.assertTrue(str(self.page) in other.tree.nodes)

        # A layout saved before views (`T.g~6` #S5): its `filters`.
        old: dict[str, object] = dict(kept)
        del old["views"]
        old["filters"] = ["Hide Pages"]
        other.restore(old)
        self.assertEqual(other.filters_on, {"Hide Pages"})

    def test_search_hidden(self) -> None:
        """A hit in a hidden node is not stepped to; the search says
        which filter hides it, a link unticking it (#j13)."""
        tool: Path = self.place / "tools/drill/instances/t"
        tool.mkdir(parents=True)
        (tool / "t.toml").write_text('name = "T"\n', encoding="utf-8")
        (tool / "README.md").write_text("# T\n\nZebra.\n", encoding="utf-8")
        self.top.model.reload_tree()
        window_exposed.filter_switch("Hide Instances", True)
        self.top.search.field.setText("zebra")
        self.top.run_search()
        found = self.top.search.found
        assert found is not None
        self.assertEqual(found.order, [])
        label: str = self.top.search.hidden.text()
        self.assertIn('1 hidden by <a href="Hide Instances">', label)
        self.assertFalse(self.top.search.hidden.isHidden())

        # A filter the line does not name is refused (`T.g~6` #j40).
        with self.assertRaisesRegex(exposed.ExposedError, "no link"):
            exposed.call("search_untick", {"name": "Hide Pages"})

        # The link, clicked over MCP, unticks it: the hit is a shown
        # node's now, and the line is gone.
        after: object = exposed.call(
            "search_untick", {"name": "Hide Instances"}
        )
        assert isinstance(after, dict)
        self.assertEqual(after["hidden"], "")
        self.assertNotIn("Hide Instances", after["on"])
        self.assertNotIn("Hide Instances", self.top.filters_on)
        found = self.top.search.found
        assert found is not None
        self.assertEqual(found.order, [str(tool / "t.toml")])
        self.assertTrue(self.top.search.hidden.isHidden())
        with self.assertRaisesRegex(exposed.ExposedError, "none shown"):
            exposed.call("search_untick", {"name": "Hide Instances"})

    def test_fresh_moves_up(self) -> None:
        """A hidden page that is New is counted on its directory
        (#j18)."""
        root = self.top.model.root
        assert root is not None
        node = next(
            each for each in descendants(root) if each.path == self.page
        )
        node.fresh = Fresh.NEW
        self.top.tree_filters = None  # Filled again.
        self.top.redraw()
        self.assertIn(
            "(1 new)",
            self.top.tree.nodes[str(self.page.parent)].label(),
        )

    def test_recorded(self) -> None:
        """A box clicked is recorded as `filter_switch` (#j15)."""
        path: Path = gui_recorder.begin(
            "",
            window.problems_now,
            shop=None,
            directory=self.place.parent,
        )
        window_exposed.filter_switch("Hide Pages", False)
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [step["call"] for step in recorded], ["filter_switch"]
        )
        self.assertEqual(
            recorded[0]["arguments"],
            {"name": "Hide Pages", "on": False, "window_number": 0},
        )

    def test_issue_marks_move_up(self) -> None:
        """A hidden node's issues are counted on its nearest shown
        ancestor (#j14)."""
        relative: PurePosixPath = PurePosixPath("machines/README.md")
        found: dict[str, list[Issue]] = {
            str(self.page): [
                Issue("mine", relative, Severity.IMPORTANT, "a"),
                Issue("mine", relative, Severity.OTHER, "b"),
            ],
            str(self.page.parent): [
                Issue("mine", relative, Severity.IMPORTANT, "c"),
            ],
        }
        with mock.patch.object(App, "node_issues", return_value=found):
            self.assertEqual(
                self.top.issue_counts(),
                {str(self.page.parent): {"Important": 2, "Other": 1}},
            )
            window_exposed.filter_switch("Hide Pages", False)
            self.assertEqual(
                self.top.issue_counts(),
                {
                    str(self.page): {"Important": 1, "Other": 1},
                    str(self.page.parent): {"Important": 1},
                },
            )


if __name__ == "__main__":
    unittest.main()
