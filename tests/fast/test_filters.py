"""Tests of `overlay_tree_gui.filters` (`T.d~8` #i99-#j15)."""

import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path

from overlay_tree_gui import filters
from overlay_tree_gui.filters import Children, Filter, Hide, Section
from scraftcam.program.application import NodeType
from scraftcam.program.gui import tree
from scraftcam.program.shops import EXAMPLE_SHOP

# A shop's top, for the made up trees.
TOP: Path = Path("/shop")


@dataclass(slots=True)
class Leaf:
    """A made up tree node.

    Attributes:
    * `path` (`Path`): Its path.
    * `kind` (`str`): `"directory"` or `"file"`.
    * `children` (`list[Leaf]`): Under it.

    Constructor:
    * `Leaf(path, kind, children)`
    """

    # Constructor arguments:
    path: Path = field(init=True)
    kind: str = field(init=True)
    children: list["Leaf"] = field(init=True)


def made(relative: str, *children: Leaf) -> Leaf:
    """Return a made up node: a directory when `relative` ends `/`.

    Arguments:
    * `relative` (`str`): Its path under `TOP`.
    * `children` (`Leaf`): Under it.

    Returns:
    * (`Leaf`): The node.
    """
    kind: str = "directory" if relative.endswith("/") else "file"
    return Leaf(TOP / relative.rstrip("/"), kind, list(children))


def names(node: Leaf | tree.Node) -> list[object]:
    """Return a tree's file names, nested as the tree is.

    Arguments:
    * `node` (`Leaf | tree.Node`): The tree.

    Returns:
    * (`list[object]`): Its name, then a list per child.
    """
    return [node.path.name, *[names(child) for child in node.children]]


def drill_tree() -> Leaf:
    """Return a shop with a drill template, two drills and a page.

    Returns:
    * (`Leaf`): The shop's root.
    """
    instances: str = "tools/drill/instances"
    return made(
        "",
        made(
            "tools/",
            made(
                "tools/drill/",
                made(
                    f"{instances}/",
                    made(
                        f"{instances}/a/a.toml",
                        made(f"{instances}/a/a.svg"),
                        made(f"{instances}/a/README.md"),
                    ),
                    made(f"{instances}/b/b.toml"),
                ),
                made("tools/drill/drill.outline.toml"),
                made("tools/drill/drill.outline.svg"),
                made("tools/drill/drill.kind.toml"),
                made("tools/drill/README.md"),
                made("tools/drill/notes.txt"),
            ),
            made("tools/empty/"),
        ),
        made("_order.toml"),
        made("README.md"),
    )


def one(name: str, *hides: Hide) -> Filter:
    """Return a filter.

    Arguments:
    * `name` (`str`): Its name.
    * `hides` (`Hide`): What it hides.

    Returns:
    * (`Filter`): The filter.
    """
    return Filter(name, "", False, tuple(hides), Path(f"{name}.toml"))


class ReadTest(unittest.TestCase):
    """Reading filter files."""

    def test_package_filters(self) -> None:
        """The five shipped filters read, two ticked at first (#j11);
        Hide Designs hides a section (#j57)."""
        read: dict[str, Filter] = {
            each.name: each for each in filters.read_filters()
        }
        self.assertEqual(
            sorted(read),
            [
                "Hide Bookkeeping",
                "Hide Designs",
                "Hide Instances",
                "Hide Pages",
                "Hide Templates",
            ],
        )
        self.assertEqual(
            read["Hide Designs"].hides,
            (Hide(None, "", Children.PRUNE, Section.DESIGNS),),
        )
        self.assertEqual(
            filters.hidden_sections([read["Hide Designs"]]), {Section.DESIGNS}
        )
        self.assertEqual(filters.hidden_sections([read["Hide Pages"]]), set())
        self.assertEqual(
            sorted(
                name for name, each in read.items() if each.ticked_at_first
            ),
            ["Hide Bookkeeping", "Hide Pages"],
        )
        self.assertEqual(
            read["Hide Templates"].hides,
            (Hide(NodeType.TEMPLATE, "", Children.LIFT),),
        )
        self.assertIn(
            Hide(None, "*.kind.toml", Children.PRUNE),
            read["Hide Bookkeeping"].hides,
        )

    def test_directories(self) -> None:
        """Each shipped filter is in a directory of its own, the
        Filters page beside them; a loose filter reads too (`T.d~8`
        #j60)."""
        each: Filter
        for each in filters.read_filters():
            self.assertEqual(
                each.path.name, each.path.parent.name + filters.FILTER_SUFFIX
            )
        self.assertTrue((filters.PACKAGE_FILTERS / "README.md").is_file())
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            text: str = (
                'name = "{}"\n[[hide]]\nglob = "a"\nchildren = "lift"\n'
            )
            (top / "b").mkdir()
            (top / "b/b.filter.toml").write_text(text.format("B"))
            (top / "a.filter.toml").write_text(text.format("A"))
            self.assertEqual(
                [each.name for each in filters.read_filters(top)], ["A", "B"]
            )

    def test_refused(self) -> None:
        """A bad file is refused, naming the file and what is wrong;
        unknown keys are ignored (#f73a)."""
        cases: dict[str, str] = {
            'format = "2.0"\nname = "x"\n': "newer",
            'name = ""\n': "no name",
            'name = "x"\n': "no [[hide]]",
            'name = "x"\n[[hide]]\nglob = "a"\nchildren = "drop"\n': (
                "children 'drop'"
            ),
            'name = "x"\n[[hide]]\nnode_type = "tool"\nchildren = "lift"\n': (
                "node_type 'tool'"
            ),
            'name = "x"\n[[hide]]\nchildren = "lift"\n': "one of",
            'name = "x"\n[[hide]]\nglob = 3\nchildren = "lift"\n': (
                "glob is not"
            ),
            'name = "x"\nticked_at_first = 1\n': "ticked_at_first",
            'name = "x"\n[[hide]]\nsection = "tools"\n': "section 'tools'",
            'name = "x"\n[[hide]]\nsection = "designs"\nglob = "a"\n': (
                "one of"
            ),
            "name = \n": "x.filter.toml",
        }
        with tempfile.TemporaryDirectory() as temporary:
            path: Path = Path(temporary) / "x.filter.toml"
            text: str
            expected: str
            for text, expected in cases.items():
                path.write_text(text, encoding="utf-8")
                with (
                    self.subTest(text=text),
                    self.assertRaises(filters.FilterError) as raised,
                ):
                    filters.read_filter(path)
                self.assertIn(expected, str(raised.exception))
                self.assertIn(str(path), str(raised.exception))
            path.write_text(
                'format = "1.3"\nname = "x"\nlater = 1\n'
                '[[hide]]\nglob = "a"\nchildren = "lift"\nkind = "drill"\n',
                encoding="utf-8",
            )
            self.assertEqual(filters.read_filter(path).name, "x")


class ApplyTest(unittest.TestCase):
    """Hiding with `apply()`."""

    def test_nothing_ticked(self) -> None:
        """No filter: the same tree, as a copy."""
        root: Leaf = drill_tree()
        shown: filters.Filtered[Leaf] = filters.apply(root, [])
        self.assertEqual(names(shown.root), names(root))
        self.assertIsNot(shown.root, root)
        self.assertEqual(shown.hidden_by, {})

    def test_templates(self) -> None:
        """Its own files and `instances/` go; the tools are lifted into
        the template's directory, which stays (#j05)."""
        root: Leaf = drill_tree()
        before: list[object] = names(root)
        hide: Filter = one("T", Hide(NodeType.TEMPLATE, "", Children.LIFT))
        shown: filters.Filtered[Leaf] = filters.apply(root, [hide])
        self.assertEqual(
            names(shown.root),
            [
                "shop",
                [
                    "tools",
                    [
                        "drill",
                        ["a.toml", ["a.svg"], ["README.md"]],
                        ["b.toml"],
                        ["notes.txt"],
                    ],
                    ["empty"],
                ],
                ["_order.toml"],
                ["README.md"],
            ],
        )
        self.assertEqual(names(root), before)  # Not changed.
        drill: Path = TOP / "tools/drill"
        self.assertEqual(shown.hidden_by[drill / "instances"], "T")
        self.assertEqual(shown.marks_to[drill / "drill.kind.toml"], drill)

    def test_instances(self) -> None:
        """The tools and their files go, then `instances/`, emptied;
        an empty directory stays (#j06); marks go up (#j14)."""
        hide: Filter = one("I", Hide(NodeType.INSTANCE, "", Children.PRUNE))
        shown: filters.Filtered[Leaf] = filters.apply(drill_tree(), [hide])
        self.assertEqual(
            names(shown.root)[1],
            [
                "tools",
                [
                    "drill",
                    ["drill.outline.toml"],
                    ["drill.outline.svg"],
                    ["drill.kind.toml"],
                    ["README.md"],
                    ["notes.txt"],
                ],
                ["empty"],
            ],
        )
        drill: Path = TOP / "tools/drill"
        svg: Path = drill / "instances/a/a.svg"
        self.assertEqual(shown.hidden_by[svg], "I")
        self.assertEqual(shown.hidden_by[drill / "instances"], "I")
        self.assertEqual(shown.marks_to[svg], drill)
        self.assertEqual(shown.marks_to[drill / "instances/b/b.toml"], drill)

    def test_globs(self) -> None:
        """Globs ignore case; the first filter hiding a node names it."""
        first: Filter = one("P", Hide(None, "readme.MD", Children.PRUNE))
        second: Filter = one(
            "B",
            Hide(None, "_*.toml", Children.PRUNE),
            Hide(None, "README.md", Children.PRUNE),
        )
        shown: filters.Filtered[Leaf] = filters.apply(
            drill_tree(), [first, second]
        )
        flat: str = repr(names(shown.root))
        self.assertNotIn("README.md", flat)
        self.assertNotIn("_order.toml", flat)
        self.assertEqual(shown.hidden_by[TOP / "README.md"], "P")
        self.assertEqual(shown.hidden_by[TOP / "_order.toml"], "B")
        self.assertEqual(
            shown.marks_to[TOP / "tools/drill/instances/a/README.md"],
            TOP / "tools/drill/instances/a/a.toml",
        )

    def test_example_shop(self) -> None:
        """The four shipped filters on the example shop's drills: the
        tools under `drill`, nothing of the template's or bookkeeping."""
        root: tree.Node = tree.shop_tree(EXAMPLE_SHOP / "shop.toml")
        every: list[Filter] = filters.read_filters()
        templates: list[Filter] = [
            each for each in every if each.name != "Hide Instances"
        ]
        shown: filters.Filtered[tree.Node] = filters.apply(root, templates)
        tools: tree.Node = next(
            child for child in shown.root.children if child.name == "tools"
        )
        drill: tree.Node = next(
            child for child in tools.children if child.name == "drill"
        )
        self.assertEqual(
            [child.label() for child in drill.children],
            ["Drill (1/8in cobalt)", "Drill (15/64in HSS)"],
        )
        self.assertEqual(
            [child.label() for child in drill.children[0].children],
            ["1_8_in_cobalt_jobber_drill.svg (other)"],
        )

        # Every filter: the template directory, emptied of its tools
        # and its own files, goes too.
        shown = filters.apply(root, every)
        tools = next(
            child for child in shown.root.children if child.name == "tools"
        )
        self.assertNotIn("drill", [child.name for child in tools.children])


if __name__ == "__main__":
    unittest.main()
