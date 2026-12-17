"""Tests for `layeredtree.schema`: what directories and files are
(`T.g~6` Details.md, "Schemas and Views", #k26, #k38)."""

import unittest
from pathlib import Path

from layeredtree import schema
from layeredtree.overrides import override
from layeredtree.schema import NO_FACTS, Facts
from tests.scratch_dir import ScratchDirTest

# A shop's tools, as the example shop lays them out.
TOOLS: str = """\
format = "1.0"
type = "families"
label = "tool families"
order = ["materials"]

[[child]]
glob = "*/"
type = "family"
label = "tool family"

[[child]]
glob = "*/*.mechdraw.toml"
role = "outline"

[[child]]
glob = "*/*.svg"
role = "drawing"

[[child]]
glob = "*/instances/"
type = "instances"
label = "instances"

[[child]]
glob = "*/instances/*/"
type = "instance"
label = "tool"

[[child]]
glob = "materials/"
type = "materials"
label = "tool materials"
"""


class FactsTest(ScratchDirTest):
    """`tools/` with its schema, a family and a tool."""

    @override
    def setUp(self) -> None:
        """The tree, in a scratch directory."""
        super().setUp()
        self.shop: Path = self.top / "shop"
        tools: Path = self.shop / "tools"
        tool: Path = tools / "end_mill" / "instances" / "quarter"
        tool.mkdir(parents=True)
        (tools / "materials").mkdir()
        (tools / schema.SCHEMA_FILE).write_text(TOOLS, encoding="utf-8")
        for name in (
            "end_mill/end_mill.mechdraw.toml",
            "end_mill/end_mill.mechdraw.svg",
            "end_mill/README.md",
            "end_mill/instances/quarter/quarter.toml",
            "end_mill/instances/quarter/quarter.svg",
            "notes.txt",
        ):
            (tools / name).write_text("", encoding="utf-8")

    def facts(self, relative: str) -> Facts:
        """Return a path's facts.

        Arguments:
        * `relative` (`str`): The path, below the shop.

        Returns:
        * (`Facts`): Its facts.
        """
        return schema.facts(self.shop / relative, self.shop)

    def test_table(self) -> None:
        """Each path's facts, from the one schema."""
        cases: dict[str, Facts] = {
            "tools": Facts("families", "tool families", ""),
            "tools/end_mill": Facts("family", "tool family", ""),
            "tools/end_mill/end_mill.mechdraw.toml": Facts("", "", "outline"),
            "tools/end_mill/end_mill.mechdraw.svg": Facts("", "", "drawing"),
            "tools/end_mill/README.md": NO_FACTS,
            "tools/end_mill/instances": Facts("instances", "instances", ""),
            "tools/end_mill/instances/quarter": Facts("instance", "tool", ""),
            "tools/end_mill/instances/quarter/quarter.svg": NO_FACTS,
            "tools/materials": Facts("materials", "tool materials", ""),
            "tools/notes.txt": NO_FACTS,
            "shop.toml": NO_FACTS,
        }
        relative: str
        expected: Facts
        for relative, expected in cases.items():
            with self.subTest(relative):
                self.assertEqual(self.facts(relative), expected)
        self.assertEqual(
            schema.schema_of(self.shop / "tools").order,  # type: ignore[union-attr]
            ("materials",),
        )
        self.assertEqual(schema.facts(Path("/elsewhere"), self.shop), NO_FACTS)

    def test_deeper_wins(self) -> None:
        """A deeper schema wins over a higher one, and a directory's
        own words over every rule naming it, key by key."""
        family: Path = self.shop / "tools" / "end_mill"
        (family / schema.SCHEMA_FILE).write_text(
            'format = "1.0"\nlabel = "end mills"\n\n'
            '[[child]]\nglob = "instances/*/"\nlabel = "end mill"\n',
            encoding="utf-8",
        )
        self.assertEqual(
            self.facts("tools/end_mill"), Facts("family", "end mills", "")
        )
        self.assertEqual(
            self.facts("tools/end_mill/instances/quarter"),
            Facts("instance", "end mill", ""),
        )

    def test_later_wins(self) -> None:
        """In one file, a later rule wins over an earlier one; a key
        given as "" clears it, one left out keeps it."""
        (self.shop / "tools" / schema.SCHEMA_FILE).write_text(
            TOOLS
            + '\n[[child]]\nglob = "end_mill/"\nlabel = "mills"\n'
            + '\n[[child]]\nglob = "materials/"\ntype = ""\n',
            encoding="utf-8",
        )
        self.assertEqual(
            self.facts("tools/end_mill"), Facts("family", "mills", "")
        )
        self.assertEqual(
            self.facts("tools/materials"), Facts("", "tool materials", "")
        )

    def test_attributes_add(self) -> None:
        """Attributes add up (#k63): every matching rule, a deeper
        schema and the directory's own schema add to them, each once,
        and a rule clearing the type takes none away."""
        tools: Path = self.shop / "tools"
        (tools / schema.SCHEMA_FILE).write_text(
            TOOLS
            + '\n[[child]]\nglob = "*/instances/*/"\n'
            + 'attributes = ["instance", "cutter"]\n'
            + '\n[[child]]\nglob = "end_mill/instances/*/"\n'
            + 'type = ""\nattributes = ["cutter", "round"]\n',
            encoding="utf-8",
        )
        (tools / "end_mill" / schema.SCHEMA_FILE).write_text(
            'format = "1.0"\nattributes = ["family"]\n\n'
            '[[child]]\nglob = "instances/*/"\nattributes = ["mill"]\n',
            encoding="utf-8",
        )
        quarter: Path = tools / "end_mill" / "instances" / "quarter"
        (quarter / schema.SCHEMA_FILE).write_text(
            'format = "1.0"\nattributes = ["own", "round"]\n',
            encoding="utf-8",
        )
        self.assertEqual(
            self.facts("tools/end_mill/instances/quarter"),
            Facts(
                "",
                "tool",
                "",
                ("instance", "cutter", "round", "mill", "own"),
            ),
        )
        self.assertEqual(
            self.facts("tools/end_mill"),
            Facts("family", "tool family", "", ("family",)),
        )

    def test_attributes_alone(self) -> None:
        """A path given only attributes has facts, not `NO_FACTS`."""
        (self.shop / "tools" / schema.SCHEMA_FILE).write_text(
            TOOLS + '\n[[child]]\nglob = "notes.txt"\nattributes = ["a"]\n',
            encoding="utf-8",
        )
        self.assertEqual(
            self.facts("tools/notes.txt"), Facts("", "", "", ("a",))
        )


class OwnAttributesTest(unittest.TestCase):
    """An item's own attributes, from its `.toml` (#k64)."""

    def test_table(self) -> None:
        """Each item's attributes and problem."""
        cases: list[tuple[dict[str, object], tuple[str, ...], str]] = [
            ({}, (), ""),
            ({"format": "1.1", "attributes": ["a", "b"]}, ("a", "b"), ""),
            ({"format": "1.2", "attributes": ["a", "a"]}, ("a",), "twice"),
            ({"format": "1.0", "attributes": ["a"]}, ("a",), '"1.1"'),
            ({"attributes": ["a"]}, ("a",), '"1.1"'),
            ({"format": "1.1", "attributes": "a"}, (), "list of names"),
            ({"format": "1.1", "attributes": [""]}, (), "list of names"),
        ]
        data: dict[str, object]
        names: tuple[str, ...]
        problem: str
        for data, names, problem in cases:
            with self.subTest(data):
                found: tuple[tuple[str, ...], str] = schema.own_attributes(
                    data
                )
                self.assertEqual(found[0], names)
                if problem:
                    self.assertIn(problem, found[1])
                else:
                    self.assertEqual(found[1], "")


class ReadTest(ScratchDirTest):
    """Bad schemas: problems named, the rest kept."""

    def read(self, text: str) -> schema.Schema:
        """Return a schema read from text.

        Arguments:
        * `text` (`str`): The file's text.

        Returns:
        * (`schema.Schema`): It, as read.
        """
        path: Path = self.top / schema.SCHEMA_FILE
        path.write_text(text, encoding="utf-8")
        return schema.read_schema(path)

    def test_problems(self) -> None:
        """Each problem named, with its entry; good rules kept."""
        cases: dict[str, str] = {
            'format = "1.0"\nkind = "x"\n': "unknown key `kind`",
            'format = "1.0"\ntype = 3\n': "the file: `type` is not text",
            'format = "1.0"\norder = "a"\n': "`order` is not a list of names",
            'format = "1.0"\norder = ["a", "a"]\n': "`a` listed twice",
            'format = "1.0"\nchild = 1\n': "`child` is not a list",
            'format = "1.0"\nattributes = [1]\n': "`attributes` is not a",
            'format = "1.0"\n[[child]]\nglob = "*"\nattributes = "a"\n': (
                "1: `attributes` is not a list of names"
            ),
            'format = "1.0"\n[[child]]\ntype = "x"\n': "1: no `glob`",
            'format = "1.0"\n[[child]]\nglob = "../x"\n': "leaves its",
            'format = "1.0"\n[[child]]\nglob = "/x"\n': "leaves its",
            'format = "1.0"\n[[child]]\nglob = "*"\nrole = "x"\n': "no role",
            'format = "1.0"\n[[child]]\nglob = "*"\nsize = 1\n': "key `size`",
            'format = "9.0"\n': "newer",
            "format = \n": "unreadable",
        }
        text: str
        expected: str
        for text, expected in cases.items():
            with self.subTest(text):
                problems: tuple[str, ...] = self.read(text).problems
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(expected, problems[0])
        kept: schema.Schema = self.read(
            'format = "1.0"\n[[child]]\nglob = "*"\nrole = "x"\n'
            '[[child]]\nglob = "a/"\ntype = "t"\n'
        )
        self.assertEqual(
            kept.rules,
            (
                schema.Rule("*", False, "", "", "", frozenset({"role"})),
                schema.Rule("a", True, "t", "", "", frozenset({"type"})),
            ),
        )


class ContentsTest(ScratchDirTest):
    """A collection's `[contents]` (`T.d~3` #u97, #u98)."""

    def test_read(self) -> None:
        """A key left out is false; none at all, or not enabled,
        turns everything off."""
        self.assertEqual(schema.contents_of(self.top), schema.NO_CONTENTS)
        self.write("SCHEMA.toml", 'label = "x"\n')
        self.assertEqual(schema.contents_of(self.top), schema.NO_CONTENTS)
        self.write("SCHEMA.toml", "[contents]\nenable=true\nnag_stub=true\n")
        self.assertEqual(
            schema.contents_of(self.top),
            schema.Contents(enable=True, nag_stub=True),
        )
        self.write("SCHEMA.toml", "[contents]\nenable = false\nnag_stub=true")
        self.assertEqual(schema.contents_of(self.top), schema.NO_CONTENTS)

    def test_problems(self) -> None:
        """An unknown key or a value not true or false is said, the
        rest kept; so is a `contents` that is no table."""
        path: Path = self.write(
            "SCHEMA.toml",
            '[contents]\nenable = true\nstab = true\nnag_stub = "yes"\n',
        )
        found: schema.Schema = schema.read_schema(path)
        self.assertEqual(found.contents, schema.Contents(enable=True))
        self.assertEqual(
            found.problems,
            (
                "[contents]: unknown key `stab`",
                "[contents]: `nag_stub` is not true or false",
            ),
        )
        self.write("SCHEMA.toml", "contents = 1\n")
        found = schema.read_schema(path)
        self.assertIsNone(found.contents)
        self.assertEqual(found.problems, ("`contents` is not a table",))


if __name__ == "__main__":
    unittest.main()
