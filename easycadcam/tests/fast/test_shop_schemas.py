"""Tests for the example shop's `SCHEMA.toml` files: the types and
attributes they give (`T.g~6` #S2, Details.md "Schemas, Filters and
Views"), and the application's hooks reading them."""

import unittest
from pathlib import Path

from easycadcam.program.application import EasycadcamApplication
from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests.scratch_dir import ScratchDirTest
from layeredtree import schema

# Example shop paths, and the type and attributes each has.
EXPECTED: dict[str, tuple[str, tuple[str, ...]]] = {
    "tools": ("families", ()),
    "tools/end_mill": ("family", ()),
    "tools/end_mill/end_mill.mechdraw.toml": ("template", ("tool_kind",)),
    "tools/end_mill/end_mill.mechdraw.svg": ("template", ()),
    "tools/end_mill/end_mill.kind.toml": ("template", ()),
    "tools/end_mill/README.md": ("template", ()),
    "tools/end_mill/instances": ("template", ()),
    "tools/end_mill/instances/1_4_in_2_flute_carbide_end_mill": (
        "",
        ("tool", "cutter"),
    ),
    "tools/end_mill/instances/1_4_in_2_flute_carbide_end_mill/"
    "1_4_in_2_flute_carbide_end_mill.toml": (
        "instance",
        ("tool", "cutter"),
    ),
    "tools/materials": ("materials", ()),
    "tooling/vise/vise.assembly.toml": ("template", ("tooling_kind",)),
    "shop.toml": ("", ()),
}


class ShopSchemasTest(unittest.TestCase):
    """The example shop's schemas."""

    def test_facts(self) -> None:
        """Each path's type and attributes, as `EXPECTED` says."""
        relative: str
        expected: tuple[str, tuple[str, ...]]
        for relative, expected in EXPECTED.items():
            with self.subTest(relative):
                path: Path = EXAMPLE_SHOP / relative
                self.assertTrue(path.exists(), path)
                found: schema.Facts = schema.facts(path, EXAMPLE_SHOP)
                self.assertEqual((found.type, found.attributes), expected)

    def test_every_tool(self) -> None:
        """Every kind's outline is a `tool_kind` or `tooling_kind`, and
        every tool's own file a `tool` or `tooling` (the shipped
        filters' picks, `T.g~6` #m13-#m17)."""
        missing: list[str] = []
        path: Path
        for path in sorted(EXAMPLE_SHOP.glob("tool*/*/*/*/*.toml")):
            if path.parent.parent.name != "instances":
                continue
            found = schema.facts(path, EXAMPLE_SHOP).attributes
            if not {"tool", "tooling"} & set(found):
                missing.append(str(path.relative_to(EXAMPLE_SHOP)))
        for path in sorted(EXAMPLE_SHOP.glob("tool*/*/*.mechdraw.toml")):
            found = schema.facts(path, EXAMPLE_SHOP).attributes
            if not {"tool_kind", "tooling_kind"} & set(found):
                missing.append(str(path.relative_to(EXAMPLE_SHOP)))
        self.assertEqual(missing, [])

    def test_no_problems(self) -> None:
        """Every shipped schema reads cleanly."""
        found: dict[str, tuple[str, ...]] = {
            str(path.relative_to(EXAMPLE_SHOP)): schema.read_schema(
                path
            ).problems
            for path in EXAMPLE_SHOP.rglob(schema.SCHEMA_FILE)
        }
        self.assertTrue(found)
        self.assertEqual({key: () for key in found}, found)


class HooksTest(ScratchDirTest):
    """A shop whose schema says what the guess would not."""

    def test_schema_first(self) -> None:
        """`node_type()` gives the schema's type; with none, nothing is
        guessed (`T.g~6` #k62)."""
        shop: Path = self.top / "shop"
        (shop / "notes").mkdir(parents=True)
        (shop / "shop.toml").write_text('name = "S"\n', encoding="utf-8")
        plain: Path = shop / "notes" / "plain.toml"
        plain.write_text("", encoding="utf-8")
        hook: EasycadcamApplication = EasycadcamApplication()
        self.assertEqual(hook.node_type(plain, frozenset({plain.name})), "")
        (shop / "notes" / schema.SCHEMA_FILE).write_text(
            'format = "1.0"\n[[child]]\nglob = "plain.toml"\n'
            'type = "instance"\n',
            encoding="utf-8",
        )
        self.assertEqual(
            hook.node_type(plain, frozenset({plain.name})), "instance"
        )
        self.assertEqual(hook.root_of(Path("/")), None)

    def test_attributes(self) -> None:
        """`attributes()` gives the schemas' attributes, then those the
        item's own `.toml` adds, for its directory and its file alike
        (#k63, #k64)."""
        shop: Path = self.top / "shop"
        tool: Path = shop / "tools" / "quarter"
        tool.mkdir(parents=True)
        (shop / "shop.toml").write_text('name = "S"\n', encoding="utf-8")
        (shop / "tools" / schema.SCHEMA_FILE).write_text(
            'format = "1.0"\n[[child]]\nglob = "*/"\n'
            'attributes = ["instance", "cutter"]\n',
            encoding="utf-8",
        )
        own: Path = tool / "quarter.toml"
        own.write_text(
            'format = "1.1"\nattributes = ["favourite", "cutter"]\n',
            encoding="utf-8",
        )
        hook: EasycadcamApplication = EasycadcamApplication()
        self.assertEqual(
            hook.attributes(tool), ("instance", "cutter", "favourite")
        )
        self.assertEqual(hook.attributes(own), ("favourite", "cutter"))
        self.assertEqual(hook.attributes(Path("/")), ())


if __name__ == "__main__":
    unittest.main()
