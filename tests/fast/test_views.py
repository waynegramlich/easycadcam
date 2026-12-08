"""Tests of `overlay_tree_gui.views` (`T.d~8` #i99-#j15, `T.g~6`
#k26-#k37)."""

import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path

from overlay_tree_gui import views
from overlay_tree_gui.gui import tree
from overlay_tree_gui.views import Effect, Rule, Section, View
from scraftcam.program.application import NodeType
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


def one(name: str, *rules: Rule) -> View:
    """Return a view.

    Arguments:
    * `name` (`str`): Its name.
    * `rules` (`Rule`): Its rules.

    Returns:
    * (`View`): The view.
    """
    return View(name, "", False, tuple(rules), Path(f"{name}.toml"))


class ReadTest(unittest.TestCase):
    """Reading view files."""

    def test_package_views(self) -> None:
        """The eight shipped views read, four on at first (#j11, #S7);
        Hide Designs hides a section (#j57)."""
        read: dict[str, View] = {
            each.name: each for each in views.read_views()
        }
        self.assertEqual(
            sorted(read),
            [
                "Hide Bookkeeping",
                "Hide Designs",
                "Hide Instances",
                "Hide Pages",
                "Hide Templates",
                "New and Changed",
                "Show Important Issues",
                "Small End Mills",
            ],
        )
        self.assertEqual(
            read["Hide Designs"].rules,
            (Rule(Effect.HIDE, section=Section.DESIGNS),),
        )
        self.assertEqual(
            views.hidden_sections([read["Hide Designs"]]), {Section.DESIGNS}
        )
        self.assertEqual(views.hidden_sections([read["Hide Pages"]]), set())
        self.assertEqual(
            sorted(name for name, each in read.items() if each.on_at_first),
            [
                "Hide Bookkeeping",
                "Hide Pages",
                "New and Changed",
                "Show Important Issues",
            ],
        )
        self.assertEqual(
            read["Hide Templates"].rules,
            (Rule(Effect.LIFT, type=NodeType.TEMPLATE),),
        )
        self.assertIn(
            Rule(Effect.HIDE, glob="*.kind.toml"),
            read["Hide Bookkeeping"].rules,
        )

    def test_directories(self) -> None:
        """Each shipped view is in a directory of its own, the Views
        page beside them; a loose view reads too (`T.d~8` #j60)."""
        each: View
        for each in views.read_views():
            self.assertEqual(
                each.path.name, each.path.parent.name + views.VIEW_SUFFIX
            )
        self.assertTrue((views.PACKAGE_VIEWS / "README.md").is_file())
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            text: str = 'name = "{}"\n[[rule]]\nglob = "a"\neffect = "lift"\n'
            (top / "b").mkdir()
            (top / "b/b.view.toml").write_text(text.format("B"))
            (top / "a.view.toml").write_text(text.format("A"))
            self.assertEqual(
                [each.name for each in views.read_views(top)], ["A", "B"]
            )

    def test_refused(self) -> None:
        """A bad file is refused, naming the file and what is wrong;
        unknown keys are ignored (#f73a)."""
        rule: str = 'name = "x"\n[[rule]]\n'
        cases: dict[str, str] = {
            'format = "2.0"\nname = "x"\n': "newer",
            'name = ""\n': "no name",
            'name = "x"\n': "no [[rule]]",
            rule + 'glob = "a"\neffect = "drop"\n': "effect 'drop'",
            rule + 'type = "tool"\neffect = "lift"\n': "type 'tool'",
            rule + 'role = "x"\neffect = "lift"\n': "role 'x'",
            rule + 'effect = "lift"\n': "one of",
            rule + 'glob = 3\neffect = "lift"\n': "glob is not",
            'name = "x"\non_at_first = 1\n': "on_at_first",
            rule + 'section = "tools"\neffect = "hide"\n': "section 'tools'",
            rule + 'section = "designs"\nglob = "a"\neffect = "hide"\n': (
                "alone"
            ),
            rule + 'section = "designs"\neffect = "lift"\n': "alone",
            rule + 'glob = "a"\neffect = "highlight"\n': "colour or a mark",
            "name = \n": "x.view.toml",
        }
        with tempfile.TemporaryDirectory() as temporary:
            path: Path = Path(temporary) / "x.view.toml"
            text: str
            expected: str
            for text, expected in cases.items():
                path.write_text(text, encoding="utf-8")
                with (
                    self.subTest(text=text),
                    self.assertRaises(views.ViewError) as raised,
                ):
                    views.read_view(path)
                self.assertIn(expected, str(raised.exception))
                self.assertIn(str(path), str(raised.exception))
            path.write_text(
                'format = "1.3"\nname = "x"\nlater = 1\n'
                '[[rule]]\nglob = "a"\neffect = "lift"\nkind = "drill"\n',
                encoding="utf-8",
            )
            self.assertEqual(views.read_view(path).name, "x")


class ApplyTest(unittest.TestCase):
    """Showing with `apply()`."""

    def test_nothing_ticked(self) -> None:
        """No view: the same tree, as a copy."""
        root: Leaf = drill_tree()
        shown: views.Viewed[Leaf] = views.apply(root, [])
        self.assertEqual(names(shown.root), names(root))
        self.assertIsNot(shown.root, root)
        self.assertEqual(shown.hidden_by, {})

    def test_templates(self) -> None:
        """Its own files and `instances/` go; the tools are lifted into
        the template's directory, which stays (#j05)."""
        root: Leaf = drill_tree()
        before: list[object] = names(root)
        hide: View = one("T", Rule(Effect.LIFT, type=NodeType.TEMPLATE))
        shown: views.Viewed[Leaf] = views.apply(root, [hide])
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
        hide: View = one("I", Rule(Effect.HIDE, type=NodeType.INSTANCE))
        shown: views.Viewed[Leaf] = views.apply(drill_tree(), [hide])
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
        """Globs ignore case; the highest view hiding a node names it."""
        first: View = one("P", Rule(Effect.HIDE, glob="readme.MD"))
        second: View = one(
            "B",
            Rule(Effect.HIDE, glob="_*.toml"),
            Rule(Effect.HIDE, glob="README.md"),
        )
        shown: views.Viewed[Leaf] = views.apply(drill_tree(), [first, second])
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
        """The shipped views on the example shop's drills: the
        tools under `drill`, nothing of the template's or bookkeeping."""
        root: tree.Node = tree.shop_tree(EXAMPLE_SHOP / "shop.toml")
        every: list[View] = views.read_views()
        templates: list[View] = [
            each for each in every if each.name != "Hide Instances"
        ]
        shown: views.Viewed[tree.Node] = views.apply(root, templates)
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

        # Every view: the template directory, emptied of its tools
        # and its own files, goes too.
        shown = views.apply(root, every)
        tools = next(
            child for child in shown.root.children if child.name == "tools"
        )
        self.assertNotIn("drill", [child.name for child in tools.children])


class ConflictTest(unittest.TestCase):
    """Views disagreeing: channels, rank, reveal, reasons (#k32-#k36)."""

    def test_visibility(self) -> None:
        """The highest view speaking wins; a reveal from any view beats
        hide and lift; the losers are named."""
        readme: Path = TOP / "README.md"
        hide: View = one("H", Rule(Effect.HIDE, glob="README.md"))
        lift: View = one("L", Rule(Effect.LIFT, glob="README.md"))
        reveal: View = one("R", Rule(Effect.REVEAL, glob="readme.md"))
        cases: list[tuple[list[View], str, list[str]]] = [
            (
                [hide, lift],
                "H",
                ["hidden by H", "L would lift it, but ranks lower"],
            ),
            (
                [lift, hide],
                "L",
                ["lifted by L", "H would hide it, but ranks lower"],
            ),
            (
                [hide, reveal],
                "",
                ["shown by R", "H would hide it, but R reveals it"],
            ),
            (
                [reveal, hide],
                "",
                ["shown by R", "H would hide it, but R reveals it"],
            ),
        ]
        ranked: list[View]
        hider: str
        reasons: list[str]
        for ranked, hider, reasons in cases:
            with self.subTest([each.name for each in ranked]):
                shown: views.Viewed[Leaf] = views.apply(drill_tree(), ranked)
                self.assertEqual(shown.hidden_by.get(readme, ""), hider)
                self.assertEqual(shown.looks[readme].reasons, reasons)

    def test_highlights(self) -> None:
        """The highest colour wins, the next is its underline; marks
        add up, once each; expansion goes to the highest view."""
        readme: Path = TOP / "README.md"
        red: View = one(
            "Red",
            Rule(Effect.HIGHLIGHT, glob="*.md", colour="red", mark="!"),
            Rule(Effect.COLLAPSE, glob="*.md"),
        )
        blue: View = one(
            "Blue",
            Rule(Effect.HIGHLIGHT, glob="README.md", colour="blue", mark="●"),
            Rule(Effect.HIGHLIGHT, glob="README.md", colour="green", mark="x"),
            Rule(Effect.EXPAND, glob="README.md"),
        )
        again: View = one(
            "Again", Rule(Effect.HIGHLIGHT, glob="README.md", mark="!")
        )
        shown: views.Viewed[Leaf] = views.apply(
            drill_tree(), [red, blue, again]
        )
        look: views.Look = shown.looks[readme]
        self.assertEqual(
            (look.colour, look.underline, look.marks, look.expanded),
            ("red", "blue", ["!", "●"], False),
        )
        self.assertEqual(
            look.reasons,
            [
                "coloured by Red",
                "underlined by Blue",
                "marked ! by Red",
                "marked ● by Blue",
                "closed by Red",
            ],
        )
        self.assertEqual(shown.hidden_by, {})
        self.assertNotIn(TOP / "_order.toml", shown.looks)

    def test_selectors(self) -> None:
        """Every selector given must match: a glob and a type."""
        both: View = one(
            "B",
            Rule(Effect.HIDE, type=NodeType.INSTANCE, glob="a.*"),
        )
        shown: views.Viewed[Leaf] = views.apply(drill_tree(), [both])
        instances: Path = TOP / "tools/drill/instances"
        self.assertIn(instances / "a/a.toml", shown.hidden_by)
        self.assertNotIn(instances / "b/b.toml", shown.hidden_by)

    def test_roles(self) -> None:
        """A role picks the files the schema gives it: the example
        shop's drawings, not an instance's `.svg` (`T.g~6` #S5)."""
        root: tree.Node = tree.shop_tree(EXAMPLE_SHOP / "shop.toml")
        drawings: View = one(
            "D", Rule(Effect.HIGHLIGHT, role="drawing", mark="✎")
        )
        shown: views.Viewed[tree.Node] = views.apply(root, [drawings])
        marked: list[str] = sorted(
            path.name for path, look in shown.looks.items() if look.marks
        )
        self.assertIn("drill.outline.svg", marked)
        self.assertIn("vise_jaw.outline.svg", marked)
        self.assertFalse([name for name in marked if "jobber" in name])


class RevealTest(unittest.TestCase):
    """States and reveals (`T.g~6` #S7, #k28, #k35)."""

    def test_states(self) -> None:
        """A rule picks by a node's state, as the caller gives it."""
        svg: Path = TOP / "tools/drill/instances/a/a.svg"

        def states(path: Path) -> frozenset[views.State]:
            """`a.svg` is new; nothing else has a state."""
            return frozenset({views.State.NEW}) if path == svg else frozenset()

        fresh: View = one(
            "F", Rule(Effect.HIGHLIGHT, state="new", glob="*", mark="●")
        )
        shown: views.Viewed[Leaf] = views.apply(drill_tree(), [fresh], states)
        marked: list[Path] = [
            path for path, look in shown.looks.items() if look.marks
        ]
        self.assertEqual(marked, [svg])

    def test_reveal_through(self) -> None:
        """A node revealed shows the nodes above it, though a higher
        view hides one; a node revealed from outside likewise."""
        svg: Path = TOP / "tools/drill/instances/a/a.svg"
        hide: View = one("I", Rule(Effect.HIDE, type=NodeType.INSTANCE))
        reveal: View = one("R", Rule(Effect.REVEAL, glob="a.svg"))
        shown: views.Viewed[Leaf] = views.apply(drill_tree(), [hide, reveal])
        flat: str = repr(names(shown.root))
        self.assertIn("a.svg", flat)
        self.assertIn("a.toml", flat)
        self.assertNotIn("b.toml", flat)  # Still hidden.
        self.assertEqual(
            shown.looks[TOP / "tools/drill/instances/a/a.toml"].reasons,
            ["shown: it holds a node: R reveals it", "I would hide it"],
        )
        outside: views.Viewed[Leaf] = views.apply(
            drill_tree(), [hide], revealed=frozenset({svg})
        )
        self.assertIn("a.svg", repr(names(outside.root)))
        self.assertEqual(
            outside.looks[svg].reasons, ["shown: its tab is focused"]
        )

    def test_refused_state(self) -> None:
        """An unknown state is refused."""
        with self.assertRaises(ValueError):
            views.read_rule({"effect": "hide", "state": "old"})


class WhereTest(unittest.TestCase):
    """A rule's `where` over the example shop (`T.g~6` #S8)."""

    def test_small_end_mills(self) -> None:
        """The shipped sample marks the one end mill under 1/4 in."""
        root: tree.Node = tree.shop_tree(EXAMPLE_SHOP / "shop.toml")
        small: View = next(
            each
            for each in views.read_views()
            if each.name == "Small End Mills"
        )
        shown: views.Viewed[tree.Node] = views.apply(root, [small])
        marked: list[str] = sorted(
            path.name for path, look in shown.looks.items() if look.marks
        )
        self.assertEqual(marked, ["1_8_in_2_flute_hss_ball_end_mill.toml"])

    def test_idle_rules(self) -> None:
        """Every shipped rule takes effect in the example shop, but the
        states' (nothing there is new or has an issue) and Hide
        Bookkeeping's for files only a user's shop has (`_` files,
        editors' backups): idle is a hint, not a fault; a rule picking
        nothing is named (#k36)."""
        root: tree.Node = tree.shop_tree(EXAMPLE_SHOP / "shop.toml")
        every: list[View] = views.read_views()
        shown: views.Viewed[tree.Node] = views.apply(root, every)
        self.assertEqual(
            views.idle_rules(every, [shown]),
            [
                "Hide Bookkeeping: rule 2",
                "Hide Bookkeeping: rule 5",
                "Hide Bookkeeping: rule 6",
                "New and Changed: rule 1",
                "New and Changed: rule 2",
                "Show Important Issues: rule 1",
            ],
        )
        typo: View = one("T", Rule(Effect.HIDE, glob="*.kind.tml"))
        self.assertEqual(
            views.idle_rules([typo], [views.apply(root, [typo])]),
            ["T: rule 1"],
        )

    def test_refused_where(self) -> None:
        """A `where` that does more than read is refused with its file."""
        with tempfile.TemporaryDirectory() as temporary:
            path: Path = Path(temporary) / "x.view.toml"
            path.write_text(
                'name = "x"\n[[rule]]\nwhere = "open(1)"\neffect = "hide"\n',
                encoding="utf-8",
            )
            with self.assertRaises(views.ViewError) as raised:
                views.read_view(path)
            self.assertIn("Call is not allowed", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
