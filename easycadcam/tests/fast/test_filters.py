"""Tests for `layeredtree.filters`: filters and views of the tree
(`T.g~6` Details.md, "Schemas, Filters and Views", #k51-#k64), as
tables of cases over a made up tree, with no Qt (#k37)."""


# Its set-up is also in `layeredtree`'s `test_filters`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import unittest
from dataclasses import dataclass, field
from pathlib import Path
from unittest import mock

from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests.scratch_dir import ScratchDirTest
from layeredtree import filters
from layeredtree.filters import (
    Filter,
    Filtered,
    NodeFacts,
    Section,
    State,
    Verb,
    View,
)

# The tree's root.
TOP: Path = Path("/shop")


@dataclass(slots=True)
class Node:
    """A tree's node, as `filters.FilterNode` asks.

    Attributes:
    * `path` (`Path`): Its file or directory.
    * `kind` (`str`): `"directory"` or `"file"`.
    * `children` (`list[Node]`): The nodes under it.

    Constructor:
    * `Node(path, kind, children)`
    """

    # Constructor arguments:
    path: Path = field(init=True)
    kind: str = field(init=True, default="file")
    children: list["Node"] = field(init=True, default_factory=list)


def tree() -> Node:
    """Return the tree: a shop with a drill template, two drills (one
    of them new), a machine and an empty directory.

    Returns:
    * (`Node`): Its root.
    """

    def file(relative: str, *children: Node) -> Node:
        """Return a file's node."""
        return Node(TOP / relative, "file", list(children))

    def directory(relative: str, *children: Node) -> Node:
        """Return a directory's node."""
        return Node(TOP / relative, "directory", list(children))

    drill: str = "tools/drill"
    return directory(
        "",
        directory(
            "tools",
            directory(
                drill,
                file(f"{drill}/drill.mechdraw.toml"),
                file(f"{drill}/drill.kind.toml"),
                file(f"{drill}/README.md"),
                directory(
                    f"{drill}/instances",
                    file(
                        f"{drill}/instances/a/a.toml",
                        file(f"{drill}/instances/a/a.svg"),
                        file(f"{drill}/instances/a/README.md"),
                    ),
                    file(f"{drill}/instances/b/b.toml"),
                    file(f"{drill}/instances/README.md"),
                ),
            ),
        ),
        directory(
            "machines",
            file("machines/mill/mill.toml"),
            file("machines/README.md"),
        ),
        directory("empty"),
        file("README.md"),
    )


def small() -> dict[str, object]:
    """Return the values of the small drill, `a`."""
    return {"D": 3}


def large() -> dict[str, object]:
    """Return the values of the large drill, `b`."""
    return {"D": 9}


# The facts of the tree's nodes (the rest have none).
FACTS: dict[str, NodeFacts] = {
    "tools/drill/drill.mechdraw.toml": NodeFacts(
        "template", "outline", ("tool",)
    ),
    "tools/drill/drill.kind.toml": NodeFacts("template", "declaration"),
    "tools/drill/instances/a/a.toml": NodeFacts(
        "instance", "data", ("instance", "cutter"), small
    ),
    "tools/drill/instances/b/b.toml": NodeFacts(
        "instance", "data", ("instance", "cutter"), large
    ),
}


def described(path: Path) -> NodeFacts:
    """Return a node's facts, from `FACTS`.

    Arguments:
    * `path` (`Path`): The node's path.

    Returns:
    * (`NodeFacts`): Its facts.
    """
    return FACTS.get(path.relative_to(TOP).as_posix(), NodeFacts())


def states(path: Path) -> frozenset[State]:
    """Return a node's states: the drill `b` is new.

    Arguments:
    * `path` (`Path`): The node's path.

    Returns:
    * (`frozenset[State]`): Its states.
    """
    return frozenset({State.NEW} if path.name == "b.toml" else ())


# The shipped filters, as tests know them.
SHOW_ALL: Filter = Filter("Show all", "", Verb.SHOW)
SHOW_TOOLS: Filter = Filter("Show tools", "", Verb.SHOW, attribute=("tool",))
SHOW_INSTANCES: Filter = Filter(
    "Show instances",
    "",
    Verb.SHOW,
    attribute=("instance",),
    lift=("instances",),
)
KEEP_NEW: Filter = Filter(
    "Keep New and Changed", "", Verb.KEEP, state=(State.NEW, State.CHANGED)
)
HIDE_PAGES: Filter = Filter("Hide Pages", "", Verb.HIDE, glob=("README.*",))
HIDE_BOOKKEEPING: Filter = Filter(
    "Hide Bookkeeping", "", Verb.HIDE, glob=("*.kind.toml", "_*.toml")
)
HIDE_TOOLS_DIR: Filter = Filter("Hide tools", "", Verb.HIDE, glob=("tools",))
HIDE_MILL: Filter = Filter("Hide mill", "", Verb.HIDE, glob=("mill.toml",))
HIDE_DESIGNS: Filter = Filter(
    "Hide Designs", "", Verb.HIDE, section=(Section.DESIGNS,)
)
SMALL: Filter = Filter(
    "Small", "", Verb.KEEP, type=("instance",), where="D < 5"
)


def shown(filtered: Filtered[Node]) -> list[str]:
    """Return the filtered tree as the names on the way to each node,
    so a lifted directory is missing from its children's lines.

    Arguments:
    * `filtered` (`Filtered[Node]`): The filtered tree.

    Returns:
    * (`list[str]`): One line per node shown, in order.
    """
    lines: list[str] = []

    def walk(node: Node, above: str) -> None:
        """Add a node's children's lines."""
        child: Node
        for child in node.children:
            line: str = f"{above}{child.path.name}"
            lines.append(line)
            walk(child, line + "/")

    walk(filtered.root, "")
    return lines


# Everything in the tree, as `shown()` gives it.
EVERYTHING: list[str] = [
    "tools",
    "tools/drill",
    "tools/drill/drill.mechdraw.toml",
    "tools/drill/drill.kind.toml",
    "tools/drill/README.md",
    "tools/drill/instances",
    "tools/drill/instances/a.toml",
    "tools/drill/instances/a.toml/a.svg",
    "tools/drill/instances/a.toml/README.md",
    "tools/drill/instances/b.toml",
    "tools/drill/instances/README.md",
    "machines",
    "machines/mill.toml",
    "machines/README.md",
    "empty",
    "README.md",
]


def apply(
    chosen: list[Filter], revealed: dict[Path, str] | None = None
) -> Filtered[Node]:
    """Apply filters to the tree.

    Arguments:
    * `chosen` (`list[Filter]`): The filters, in order.
    * `revealed` (`dict[Path, str] | None`): Nodes shown whatever.

    Returns:
    * (`Filtered[Node]`): The filtered tree.
    """
    return filters.apply(
        tree(), chosen, describe=described, states=states, revealed=revealed
    )


class ApplyTest(unittest.TestCase):
    """What each list of filters shows."""

    def test_table(self) -> None:
        """Each list of filters, and the tree it leaves."""
        drill: str = "tools/drill"
        instances: list[str] = [
            f"{drill}/a.toml",
            f"{drill}/a.toml/a.svg",
            f"{drill}/a.toml/README.md",
            f"{drill}/b.toml",
        ]
        no_pages: list[str] = [
            line for line in EVERYTHING if "README" not in line
        ]
        cases: list[tuple[str, list[Filter], list[str]]] = [
            ("no filters: everything", [], EVERYTHING),
            ("Show all", [SHOW_ALL], EVERYTHING),
            (
                "Show tools: the templates, with their framework",
                [SHOW_TOOLS],
                ["tools", drill, f"{drill}/drill.mechdraw.toml"],
            ),
            (
                "Show instances: `instances/` lifted",
                [SHOW_INSTANCES],
                ["tools", drill, *instances],
            ),
            (
                "Show tools and instances",
                [SHOW_TOOLS, SHOW_INSTANCES],
                ["tools", drill, f"{drill}/drill.mechdraw.toml", *instances],
            ),
            ("Hide alone starts from Show all", [HIDE_PAGES], no_pages),
            ("Show all, Hide Pages", [SHOW_ALL, HIDE_PAGES], no_pages),
            (
                "a directory emptied goes; one already empty stays",
                [HIDE_MILL, HIDE_PAGES],
                [line for line in no_pages if not line.startswith("mach")],
            ),
            (
                "Keep: only what is new, with its framework",
                [SHOW_TOOLS, SHOW_INSTANCES, KEEP_NEW],
                ["tools", drill, f"{drill}/b.toml"],
            ),
            (
                "Keep alone starts from Show all",
                [KEEP_NEW],
                [
                    "tools",
                    drill,
                    f"{drill}/instances",
                    f"{drill}/instances/b.toml",
                ],
            ),
            (
                "the last to speak decides: Show after Hide",
                [HIDE_PAGES, SHOW_ALL],
                EVERYTHING,
            ),
            (
                "a Show under a hidden directory: the way kept",
                [SHOW_ALL, HIDE_TOOLS_DIR, SHOW_INSTANCES],
                [
                    "tools",
                    drill,
                    *instances,
                    *[line for line in EVERYTHING if "tools" not in line],
                ],
            ),
            (
                "a Hide picks everything under what it picks",
                [SHOW_ALL, HIDE_TOOLS_DIR],
                [line for line in EVERYTHING if "tools" not in line],
            ),
            (
                "where: only the small drills kept",
                [SHOW_INSTANCES, SMALL],
                ["tools", drill, *instances[:3]],
            ),
            (
                "a section's filter picks no node",
                [SHOW_TOOLS, HIDE_DESIGNS],
                ["tools", drill, f"{drill}/drill.mechdraw.toml"],
            ),
            (
                "a directory a Show picks stays, though emptied",
                [
                    Filter("M", "", Verb.SHOW, glob=("machines",)),
                    HIDE_MILL,
                    HIDE_PAGES,
                ],
                ["machines"],
            ),
            (
                "by role",
                [Filter("D", "", Verb.HIDE, role=("declaration",))],
                [line for line in EVERYTHING if "kind" not in line],
            ),
            (
                "several globs, any of them",
                [HIDE_BOOKKEEPING],
                [line for line in EVERYTHING if "kind" not in line],
            ),
        ]
        name: str
        chosen: list[Filter]
        expected: list[str]
        for name, chosen, expected in cases:
            with self.subTest(name):
                self.assertEqual(shown(apply(chosen)), expected)


class ReadTest(ScratchDirTest):
    """Filter and view files: read, or refused naming why."""


class ShippedTest(unittest.TestCase):
    """The views, filters and marks easycadcam ships (#k57)."""

    def test_catalog(self) -> None:
        """Every one reads, each view's filters are known, and the
        first view is among them."""
        catalog: filters.Catalog = filters.read_catalog()
        self.assertEqual(
            sorted(view.name for view in catalog.views),
            sorted(
                [
                    "Documentation",
                    "Everything",
                    "Tidy",
                    "Tool Kinds and Tools",
                    "Tools",
                    "Tool Kinds",
                    "Shopping",
                ]
            ),
        )
        self.assertIsNotNone(catalog.view(filters.FIRST_VIEW))
        self.assertEqual(
            {mark.name: mark.on_at_first for mark in catalog.marks},
            {"New and Changed": True, "Small End Mills": False},
        )
        self.assertIn("Hide Designs", [each.name for each in catalog.filters])

    def test_application_wins(self) -> None:
        """`easycadcam`'s Hide Bookkeeping, hiding `.kind.toml` too,
        takes the place of `layeredtree`'s (`T.ge~4` #m97); the views
        `layeredtree` ships come first."""
        catalog: filters.Catalog = filters.read_catalog()
        hide: list[filters.Filter] = [
            each for each in catalog.filters if each.name == "Hide Bookkeeping"
        ]
        self.assertEqual(len(hide), 1)
        self.assertIn("*.kind.toml", hide[0].glob)
        self.assertTrue(
            hide[0].path.is_relative_to(
                filters.places(filters.Kind.FILTERS)[1]
            )
        )
        self.assertEqual(
            [view.name for view in catalog.views][:3],
            ["Documentation", "Everything", "Tidy"],
        )


class CopyToMineTest(ScratchDirTest):
    """[Copy to Mine]: a shipped view, filter or mark copied to the
    user's own, under a new name (#k58)."""

    def test_copy(self) -> None:
        """Refused without a name, under a name taken, or for any other
        file; copied with its page; read back as the user's own, with
        the shipped one still there."""
        tidy: Path = filters.places(filters.Kind.VIEWS)[0] / "tidy"
        shipped: Path = tidy / "tidy.view.toml"
        with mock.patch.object(Path, "home", return_value=self.top):
            catalog: filters.Catalog = filters.read_catalog()
            self.assertEqual(filters.shipped_kind(shipped), filters.Kind.VIEWS)
            self.assertIsNone(filters.shipped_kind(self.top / "x.view.toml"))
            cases: dict[tuple[Path, str], str] = {
                (shipped, ""): "Give the copy a name",
                (shipped, "Tidy"): "already one named 'Tidy'",
                (self.top / "x.toml", "Mine"): "Only a shipped",
                (shipped, "My Tidy"): "",
            }
            where: tuple[Path, str]
            expected: str
            for where, expected in cases.items():
                with self.subTest(where[1]):
                    found: str = filters.copy_problem(*where, catalog)
                    if expected:
                        self.assertIn(expected, found)
                    else:
                        self.assertEqual(found, "")
            copied: Path = filters.copy_to_mine(shipped, 'My "Tidy"')
            self.assertEqual(
                copied,
                self.top / "easycadcam/views/my_tidy/my_tidy.view.toml",
            )
            self.assertIn(
                "yours to change",
                (copied.parent / "README.md").read_text(encoding="utf-8"),
            )
            again: filters.Catalog = filters.read_catalog()
            mine: View | None = again.view('My "Tidy"')
            assert mine is not None
            self.assertEqual(mine.filters, catalog.view("Tidy").filters)  # type: ignore[union-attr]
            self.assertIsNone(filters.shipped_kind(copied))
            self.assertIsNotNone(again.view("Tidy"))
            self.assertIn(
                "already there",
                filters.copy_problem(shipped, "my tidy", again),
            )


class DescribedTest(unittest.TestCase):
    """A node's facts, from the application and its schemas."""

    def test_example_shop(self) -> None:
        """An example shop tool's type, role, attributes and values."""
        tool: Path = (
            EXAMPLE_SHOP
            / "tools/end_mill/instances/1_4_in_2_flute_carbide_end_mill"
            / "1_4_in_2_flute_carbide_end_mill.toml"
        )
        found: NodeFacts = filters.described(tool)
        self.assertEqual(
            (found.type, found.role, found.attributes),
            ("instance", "data", ("tool", "cutter")),
        )
        self.assertEqual(found.data()["kind"], "end_mill")
        self.assertEqual(filters.described(Path("/")).attributes, ())


if __name__ == "__main__":
    unittest.main()
