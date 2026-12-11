"""Tests for `layeredtree.filters`: filters and views of the tree
(`T.g~6` Details.md, "Schemas, Filters and Views", #k51-#k64), as
tables of cases over a made up tree, with no Qt (#k37)."""

import unittest
from dataclasses import dataclass, field
from pathlib import Path
from unittest import mock

from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests.scratch_dir import ScratchDirTest
from layeredtree import filters
from layeredtree.filters import (
    Fate,
    Filter,
    Filtered,
    FilterError,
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

    def test_revealed(self) -> None:
        """A node revealed is shown, with its framework, whatever the
        filters say (#k35)."""
        mill: Path = TOP / "machines/mill/mill.toml"
        filtered: Filtered[Node] = apply(
            [SHOW_TOOLS], {mill: "its tab is focused"}
        )
        self.assertEqual(
            shown(filtered),
            [
                "tools",
                "tools/drill",
                "tools/drill/drill.mechdraw.toml",
                "machines",
                "machines/mill.toml",
            ],
        )
        self.assertEqual(filtered.reasons[mill], "shown: its tab is focused")
        self.assertEqual(filtered.revealed_only, {mill})
        outline: Path = TOP / "tools/drill/drill.mechdraw.toml"
        self.assertEqual(
            apply([SHOW_TOOLS], {outline: "focused"}).revealed_only, set()
        )


class ReasonsTest(unittest.TestCase):
    """Why each node is shown or hidden, and where its marks go."""

    def test_reasons(self) -> None:
        """Each node's fate and reason, in words."""
        filtered: Filtered[Node] = apply(
            [SHOW_TOOLS, SHOW_INSTANCES, KEEP_NEW, HIDE_PAGES]
        )
        drill: Path = TOP / "tools/drill"
        cases: dict[Path, tuple[Fate, str]] = {
            drill / "instances/b/b.toml": (
                Fate.SHOWN,
                "kept by Keep New and Changed",
            ),
            drill / "instances/a/a.toml": (
                Fate.HIDDEN,
                "hidden by Keep New and Changed: it does not pick it",
            ),
            drill / "instances": (
                Fate.LIFTED,
                "lifted by Show instances: only framework",
            ),
            drill: (
                Fate.FRAMEWORK,
                (
                    "shown as the way to what is shown; hidden: no "
                    "filter shows it"
                ),
            ),
            drill / "README.md": (Fate.HIDDEN, "hidden by Hide Pages"),
            drill / "drill.kind.toml": (
                Fate.HIDDEN,
                "hidden: no filter shows it",
            ),
            TOP / "README.md": (Fate.HIDDEN, "hidden by Hide Pages"),
        }
        path: Path
        expected: tuple[Fate, str]
        for path, expected in cases.items():
            with self.subTest(str(path)):
                self.assertEqual(
                    (filtered.fates[path], filtered.reasons[path]), expected
                )

    def test_emptied(self) -> None:
        """A directory emptied says which filter emptied it."""
        filtered: Filtered[Node] = apply([HIDE_MILL, HIDE_PAGES])
        self.assertEqual(
            filtered.reasons[TOP / "machines"],
            "hidden: everything in it is filtered out (by Hide mill)",
        )
        self.assertEqual(filtered.hidden_by[TOP / "machines"], "Hide mill")
        self.assertEqual(filtered.fates[TOP / "empty"], Fate.SHOWN)

    def test_hidden_by_and_marks(self) -> None:
        """A hidden node names its own filter, or else the one hiding
        what holds it; its marks go to its nearest shown ancestor."""
        filtered: Filtered[Node] = apply(
            [SHOW_ALL, HIDE_TOOLS_DIR, HIDE_PAGES]
        )
        page: Path = TOP / "tools/drill/README.md"
        self.assertEqual(filtered.hidden_by[page], "Hide Pages")
        outline: Path = TOP / "tools/drill/drill.mechdraw.toml"
        self.assertEqual(filtered.hidden_by[outline], "Hide tools")
        self.assertEqual(filtered.marks_to[outline], TOP)
        filtered = apply([SHOW_INSTANCES])
        svg: Path = TOP / "tools/drill/instances/a/a.svg"
        self.assertNotIn(svg, filtered.hidden_by)
        self.assertEqual(
            filtered.marks_to[TOP / "tools/drill/README.md"],
            TOP / "tools/drill",
        )
        self.assertEqual(
            filtered.marks_to[TOP / "tools/drill/instances"],
            TOP / "tools/drill",
        )
        self.assertEqual(
            filtered.marks_to[TOP / "tools/drill/instances/README.md"],
            TOP / "tools/drill",
        )

    def test_used(self) -> None:
        """The filters that picked a node (#k50)."""
        nothing: Filter = Filter("Nothing", "", Verb.HIDE, glob=("*.xyz",))
        self.assertEqual(
            apply([SHOW_TOOLS, nothing, HIDE_DESIGNS]).used, {"Show tools"}
        )


class IdleTest(unittest.TestCase):
    """Filters picking nothing (#k50)."""

    def test_idle(self) -> None:
        """Only the filters picking none of the paths, sections left
        out; the paths' own picks, not those under them."""
        paths: list[Path] = [node.path for node in [tree(), *tree().children]]
        nothing: Filter = Filter("Nothing", "", Verb.HIDE, glob=("*.xyz",))
        self.assertEqual(
            filters.idle_filters(
                [SHOW_ALL, nothing, HIDE_DESIGNS, SHOW_TOOLS, HIDE_TOOLS_DIR],
                paths,
                describe=described,
            ),
            ["Nothing", "Show tools"],
        )


class SectionsTest(unittest.TestCase):
    """Top sections hidden whole (#j57)."""

    def test_table(self) -> None:
        """Each list of filters, and the sections it hides."""
        show: Filter = Filter("S", "", Verb.SHOW, section=(Section.DESIGNS,))
        keep: Filter = Filter("K", "", Verb.KEEP, section=())
        cases: list[tuple[list[Filter], set[Section]]] = [
            ([], set()),
            ([HIDE_DESIGNS], {Section.DESIGNS}),
            ([HIDE_DESIGNS, show], set()),
            ([show, HIDE_DESIGNS], {Section.DESIGNS}),
            ([keep, SHOW_TOOLS], set()),
        ]
        chosen: list[Filter]
        expected: set[Section]
        for chosen, expected in cases:
            with self.subTest([each.name for each in chosen]):
                self.assertEqual(filters.hidden_sections(chosen), expected)


class ReadTest(ScratchDirTest):
    """Filter and view files: read, or refused naming why."""

    def test_filter(self) -> None:
        """Every key read; one name or a list of them."""
        path: Path = self.write(
            "show_instances/show_instances.filter.toml",
            'format = "1.0"\nname = "Show instances"\n'
            'description = "The tools."\nverb = "show"\n'
            'attribute = "instance"\ntype = ["a", "b"]\nrole = "data"\n'
            'glob = "*.toml"\nstate = ["new", "changed"]\n'
            'where = "D < \'1/4 in\'"\nlift = ["instances"]\n',
        )
        self.assertEqual(
            filters.read_filter(path),
            Filter(
                "Show instances",
                "The tools.",
                Verb.SHOW,
                attribute=("instance",),
                type=("a", "b"),
                role=("data",),
                glob=("*.toml",),
                state=(State.NEW, State.CHANGED),
                where="D < '1/4 in'",
                lift=("instances",),
                path=path,
            ),
        )

    def test_refused(self) -> None:
        """Each bad filter refused, naming why."""
        good: str = 'format = "1.0"\nname = "x"\nverb = "show"\n'
        cases: dict[str, str] = {
            'format = "1.0"\nverb = "show"\n': "no name",
            'format = "1.0"\nname = "x"\n': "verb '' is not one of",
            good.replace("show", "shew"): "verb 'shew'",
            good + 'atribute = "x"\n': "unknown key `atribute`",
            good + "attribute = 3\n": "`attribute` is not a name",
            good + 'attribute = [""]\n': "`attribute` is not a name",
            good + 'role = "x"\n': "role 'x'",
            good + 'state = "old"\n': "state 'old'",
            good + 'section = "x"\n': "section 'x'",
            good + 'where = "f()"\n': "where:",
            good.replace('"1.0"', '"2.0"'): "format 2.0",
            "name = \n": "",
        }
        text: str
        expected: str
        for text, expected in cases.items():
            with self.subTest(text):
                path: Path = self.write("x.filter.toml", text)
                with self.assertRaisesRegex(FilterError, str(path)) as caught:
                    filters.read_filter(path)
                self.assertIn(expected, str(caught.exception))

    def test_newer_minor(self) -> None:
        """A newer minor format's keys are ignored."""
        path: Path = self.write(
            "x.filter.toml",
            'format = "1.9"\nname = "x"\nverb = "hide"\nlater = 1\n',
        )
        self.assertEqual(filters.read_filter(path).verb, Verb.HIDE)

    def test_views(self) -> None:
        """Views read, their filters resolved; a later directory's
        file of the same name wins."""
        self.write(
            "shipped/tidy/tidy.view.toml",
            'format = "1.0"\nname = "Tidy"\nfilters = ["Show all", '
            '"Hide Pages"]\n',
        )
        self.write(
            "shipped/shopping.view.toml",
            'format = "1.0"\nname = "Shopping"\nfilters = ["Gone"]\n',
        )
        self.write(
            "mine/tidy.view.toml",
            'format = "1.0"\nname = "Tidy"\ndescription = "Mine."\n'
            'filters = ["Hide Pages"]\n',
        )
        views: list[View] = filters.read_views(
            [self.top / "shipped", self.top / "mine", Path()]
        )
        self.assertEqual(
            [(view.name, view.description) for view in views],
            [("Shopping", ""), ("Tidy", "Mine.")],
        )
        self.assertEqual(
            filters.resolve(views[1], [SHOW_ALL, HIDE_PAGES]), (HIDE_PAGES,)
        )
        with self.assertRaisesRegex(FilterError, "names no filter 'Gone'"):
            filters.resolve(views[0], [SHOW_ALL])
        bad: Path = self.write(
            "bad.view.toml", 'format = "1.0"\nname = "B"\nfilters = "x"\n'
        )
        with self.assertRaisesRegex(FilterError, "not a list of names"):
            filters.read_view(bad)

    def test_read_filters(self) -> None:
        """Filters loose and one level down, from several directories."""
        self.write(
            "a/show_all/show_all.filter.toml",
            'format = "1.0"\nname = "Show all"\nverb = "show"\n',
        )
        self.write(
            "b/hide.filter.toml",
            'format = "1.0"\nname = "Hide"\nverb = "hide"\nglob = "x"\n',
        )
        self.assertEqual(
            [
                each.name
                for each in filters.read_filters(
                    [self.top / "a", self.top / "b", self.top / "none"]
                )
            ],
            ["Show all", "Hide"],
        )


class MarksTest(ScratchDirTest):
    """Marks: read, and drawn on the nodes they pick (#k59)."""

    def test_looks(self) -> None:
        """Each node's signs and colours; a hidden node's on its
        nearest shown ancestor, said so."""
        new: filters.Mark = filters.Mark(
            Filter("New", "", Verb.SHOW, state=(State.NEW,)), "●", "", True
        )
        small_mark: filters.Mark = filters.Mark(
            Filter("Small", "", Verb.SHOW, where="D < 5"), "◆", "yellow", False
        )
        tools: filters.Mark = filters.Mark(
            Filter("Cutters", "", Verb.SHOW, attribute=("cutter",)),
            "",
            "red",
            False,
        )
        whole: Node = tree()
        hidden: Filtered[Node] = filters.apply(
            whole, [SHOW_TOOLS], describe=described, states=states
        )
        found: dict[Path, filters.Look] = filters.looks(
            whole,
            [new, small_mark, tools],
            hidden.marks_to,
            describe=described,
            states=states,
        )
        drill: Path = TOP / "tools/drill"
        self.assertEqual(set(found), {drill})
        look: filters.Look = found[drill]
        self.assertEqual(
            (look.marks, look.colour, look.underline),
            (["●", "◆"], "yellow", "red"),
        )
        self.assertIn("●: New picks under it, hidden", look.reasons)
        plain: dict[Path, filters.Look] = filters.looks(
            whole, [new], {}, describe=described, states=states
        )
        self.assertEqual(
            plain[drill / "instances/b/b.toml"].reasons, ["●: New picks it"]
        )
        self.assertEqual(filters.looks(whole, [], {}), {})

    def test_read(self) -> None:
        """A mark file; one with neither sign nor colour refused."""
        path: Path = self.write(
            "new.mark.toml",
            'format = "1.0"\nname = "New"\non_at_first = true\n'
            'mark = "●"\nstate = "new"\n',
        )
        mark: filters.Mark = filters.read_mark(path)
        self.assertEqual(
            (mark.name, mark.mark, mark.on_at_first, mark.picks.state),
            ("New", "●", True, (State.NEW,)),
        )
        bad: Path = self.write(
            "bad.mark.toml", 'format = "1.0"\nname = "B"\nverb = "show"\n'
        )
        with self.assertRaisesRegex(FilterError, "unknown key `verb`"):
            filters.read_mark(bad)
        bad.write_text('format = "1.0"\nname = "B"\n', encoding="utf-8")
        with self.assertRaisesRegex(FilterError, "neither"):
            filters.read_mark(bad)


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

    def test_each_has_a_page(self) -> None:
        """Each shipped file sits in a directory of its own, with its
        page beside it."""
        kind: filters.Kind
        for kind in filters.Kind:
            top: Path
            for top in filters.shipped_places(kind):
                self.assertTrue((top / "README.md").is_file(), top)
                path: Path
                for path in top.glob("*/*.toml"):
                    with self.subTest(str(path)):
                        self.assertTrue((path.parent / "README.md").is_file())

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
