"""The views' boxes under "Views" (`T.d~8` #S4, #j07-#j15; `T.g~6`
#S6).

Run alone with `python3 -m unittest tests.qt.test_filter_switches`.
"""

import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QTreeWidgetItem

from overlay_tree_gui import views
from overlay_tree_gui.exposed import exposed
from overlay_tree_gui.gui import gui_recorder, window, window_exposed
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.gui.page_find import descendants
from overlay_tree_gui.gui.tree import VIEWS_PATH, Node
from overlay_tree_gui.gui.views import UNDERLINE_ROLE
from overlay_tree_gui.overlay.checks import Issue, Severity
from overlay_tree_gui.overrides import override
from overlay_tree_gui.seen import Fresh
from overlay_tree_gui.views import read_views
from tests import qt_app

# The two filters ticked at the first start (#j11).
AT_FIRST: list[str] = [
    "Hide Bookkeeping",
    "Hide Pages",
    "New and Changed",
    "Show Important Issues",
]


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
            for each in window_exposed.view_switches()
            if each["on"]
        ]

    def shown(self, path: Path) -> bool:
        """Return whether the tree shows a path."""
        return str(path) in self.top.tree.nodes

    def test_at_first(self) -> None:
        """The package's filters, in order (`test_filters` names
        them); two ticked at first, "TREE (views on)" on the tree tab;
        what they hide not shown."""
        self.assertEqual(
            [str(each["name"]) for each in window_exposed.view_switches()],
            [each.name for each in read_views()],
        )
        self.assertEqual(self.ticked(), AT_FIRST)
        self.assertEqual(
            self.top.tree.nodes[str(VIEWS_PATH)].label(),
            "Views (4 of 8 on)",
        )
        self.assertEqual(self.top.tab_bar.names[0].text(), "TREE (views on)")
        self.assertFalse(self.shown(self.page))
        self.assertFalse(self.shown(self.order))
        self.assertEqual(self.top.hidden_by[self.page], "Hide Pages")

    def test_untick_and_tick(self) -> None:
        """Unticked, what a view hides shows again; none that hides on,
        the tree tab is "TREE" (`T.g~6` #S7); the node says how many
        are on (`T.d~8` #j66)."""
        shown: dict[str, object] = window_exposed.view_switch(
            "Hide Pages", False
        )
        self.assertEqual(
            shown["views"],
            {
                "Hide Bookkeeping": True,
                "Hide Designs": False,
                "Hide Instances": False,
                "Hide Pages": False,
                "Hide Templates": False,
                "New and Changed": True,
                "Show Important Issues": True,
                "Small End Mills": False,
            },
        )
        self.assertTrue(self.shown(self.page))
        self.assertFalse(self.shown(self.order))
        window_exposed.view_switch("Hide Bookkeeping", False)
        self.assertTrue(self.shown(self.order))
        self.assertEqual(self.top.tab_bar.names[0].text(), "TREE")
        self.assertEqual(
            self.top.tree.nodes[str(VIEWS_PATH)].label(),
            "Views (2 of 8 on)",
        )
        window_exposed.view_switch("Hide Pages", True)
        self.assertFalse(self.shown(self.page))
        with self.assertRaises(exposed.ExposedError):
            window_exposed.view_switch("Hide Nothing", True)

    def test_kept_with_the_layout(self) -> None:
        """A window's ticks are kept with its layout, and restored."""
        window_exposed.view_switch("Hide Pages", False)
        window_exposed.view_switch("Hide Instances", True)
        kept: dict[str, object] = self.top.snapshot()
        self.assertEqual(
            kept["views"],
            [
                "Hide Bookkeeping",
                "Hide Instances",
                "New and Changed",
                "Show Important Issues",
            ],
        )
        other: window.Window = window.Window(self.top.model)
        self.addCleanup(other.close)
        self.assertEqual(other.views_on, set(AT_FIRST))
        other.restore(kept)
        self.assertEqual(
            other.views_on,
            {
                "Hide Bookkeeping",
                "Hide Instances",
                "New and Changed",
                "Show Important Issues",
            },
        )
        self.assertTrue(str(self.page) in other.tree.nodes)

        # A layout saved before views (`T.g~6` #S5): its `filters`;
        # the views new since are on as at first (#S7).
        old: dict[str, object] = dict(kept)
        del old["views"], old["view_order"]
        old["filters"] = ["Hide Pages"]
        other.restore(old)
        self.assertEqual(
            other.views_on,
            {"Hide Pages", "New and Changed", "Show Important Issues"},
        )

    def test_search_hidden(self) -> None:
        """A hit in a hidden node is not stepped to; the search says
        which filter hides it, a link unticking it (#j13)."""
        tool: Path = self.place / "tools/drill/instances/t"
        tool.mkdir(parents=True)
        (tool / "t.toml").write_text('name = "T"\n', encoding="utf-8")
        (tool / "README.md").write_text("# T\n\nZebra.\n", encoding="utf-8")
        self.top.model.reload_tree()
        window_exposed.view_switch("Hide Instances", True)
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
        self.assertNotIn("Hide Instances", self.top.views_on)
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
        self.top.tree_views = None  # Filled again.
        self.top.redraw()
        self.assertIn(
            "(1 new)",
            self.top.tree.nodes[str(self.page.parent)].label(),
        )

    def test_recorded(self) -> None:
        """A box clicked is recorded as `view_switch` (#j15)."""
        path: Path = gui_recorder.begin(
            "",
            window.problems_now,
            shop=None,
            directory=self.place.parent,
        )
        window_exposed.view_switch("Hide Pages", False)
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual([step["call"] for step in recorded], ["view_switch"])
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
            window_exposed.view_switch("Hide Pages", False)
            self.assertEqual(
                self.top.issue_counts(),
                {
                    str(self.page): {"Important": 1, "Other": 1},
                    str(self.page.parent): {"Important": 1},
                },
            )


class RankAndLookTest(unittest.TestCase):
    """Garage in a window with made-up views that disagree (`T.g~6`
    #S6, #k32-#k36)."""

    @override
    def setUp(self) -> None:
        """Garage with `machines/notes.txt` and `more.txt`; views
        "Mark" (red, "!", `machines` open), "Blue" (`notes.txt`
        blue) and "Hide" (`notes.txt` hidden), in that order."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.notes: Path = self.place / "machines" / "notes.txt"
        self.notes.parent.mkdir()
        self.notes.write_text("x\n", encoding="utf-8")
        (self.place / "machines" / "more.txt").write_text("y\n")
        Effect: type[views.Effect] = views.Effect
        self.top.views = [
            made(
                "Mark",
                views.Rule(
                    Effect.HIGHLIGHT, glob="*.txt", colour="red", mark="!"
                ),
                views.Rule(Effect.EXPAND, glob="machines"),
            ),
            made(
                "Blue",
                views.Rule(Effect.HIGHLIGHT, glob="notes.txt", colour="blue"),
            ),
            made("Hide", views.Rule(Effect.HIDE, glob="notes.txt")),
        ]
        self.top.views_on = {"Mark", "Blue", "Hide"}
        self.top.model.reload_tree()
        self.top.redraw()

    def item(self, path: Path) -> QTreeWidgetItem:
        """Return a path's item in the tree.

        Arguments:
        * `path` (`Path`): The path.

        Returns:
        * (`QTreeWidgetItem`): Its item.
        """
        found: QTreeWidgetItem | None = self.top.tree.nodes_item(str(path))
        assert found is not None
        return found

    def test_look(self) -> None:
        """A mark before the label, the colour behind it, the reasons
        in its tooltip; an expand shows the node open (closed by
        default); a hidden
        node is not there."""
        more: QTreeWidgetItem = self.item(self.place / "machines/more.txt")
        self.assertEqual(more.text(0), "! more.txt (other)")
        self.assertEqual(more.background(0).color(), QColor("red"))
        self.assertIn("coloured by Mark", more.toolTip(0))
        self.assertNotIn(str(self.notes), self.top.tree.nodes)
        self.assertTrue(self.item(self.place / "machines").isExpanded())

    def test_focused_tab_revealed(self) -> None:
        """A hidden node whose tab is focused is shown, saying why;
        focus another tab and it is hidden again (`T.g~6` #S7,
        #k35)."""
        window_exposed.view_switch("Hide", False)
        self.top.click_node(str(self.notes))
        qt_app.process_events()
        window_exposed.view_switch("Hide", True)
        notes: QTreeWidgetItem = self.item(self.notes)
        self.assertIn("shown: its tab is focused", notes.toolTip(0))
        self.top.click_node(str(self.place / "machines" / "more.txt"))
        qt_app.process_events()
        self.assertNotIn(str(self.notes), self.top.tree.nodes)

    def test_new_marked(self) -> None:
        """A New node gets its ● from the "New and Changed" view, and
        none with the view off (`T.g~6` #S7, #k28)."""
        root: Node | None = self.top.model.root
        assert root is not None
        more: Path = self.place / "machines" / "more.txt"
        node: Node = next(
            each for each in descendants(root) if each.path == more
        )
        node.fresh = Fresh.NEW
        self.top.views.append(
            next(
                each for each in read_views() if each.name == "New and Changed"
            )
        )
        self.top.views_on.add("New and Changed")
        self.top.tree_views = None
        self.top.redraw()
        self.assertEqual(self.item(more).text(0), "! ● more.txt (other)")
        window_exposed.view_switch("New and Changed", False)
        self.assertEqual(self.item(more).text(0), "! more.txt (other)")

    def test_rank(self) -> None:
        """The higher view's colour, the next one's as the underline;
        put "Blue" first and the colours swap; the order is kept with
        the layout (#k33)."""
        window_exposed.view_switch("Hide", False)
        notes: QTreeWidgetItem = self.item(self.notes)
        self.assertEqual(notes.background(0).color(), QColor("red"))
        self.assertEqual(notes.data(0, UNDERLINE_ROLE), "blue")
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.place.parent
        )
        window_exposed.view_rank("Blue", "Mark")
        gui_recorder.end()
        self.assertEqual(
            [step["arguments"] for step in gui_recorder.steps(path)],
            [{"name": "Blue", "before": "Mark", "window_number": 0}],
        )
        self.assertEqual(
            [each.name for each in self.top.views], ["Blue", "Mark", "Hide"]
        )
        notes = self.item(self.notes)
        self.assertEqual(notes.background(0).color(), QColor("blue"))
        self.assertEqual(notes.data(0, UNDERLINE_ROLE), "red")
        self.assertEqual(
            self.top.snapshot()["view_order"], ["Blue", "Mark", "Hide"]
        )
        with self.assertRaises(exposed.ExposedError):
            window_exposed.view_rank("Nothing", "Mark")


def made(name: str, *rules: views.Rule) -> views.View:
    """Return a made-up view, on at first.

    Arguments:
    * `name` (`str`): Its name.
    * `rules` (`views.Rule`): Its rules.

    Returns:
    * (`views.View`): The view.
    """
    return views.View(name, "", True, rules, Path(f"{name}.view.toml"))


if __name__ == "__main__":
    unittest.main()
