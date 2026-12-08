"""Tests for the example shop's `SCHEMA.toml` files: the types they
give are those `is_node_type()` worked out, path by path, so the
filters behave the same (`T.g~6` #S3, Details.md "Schemas and
Views")."""

import unittest
from pathlib import Path

from overlay_tree_gui import schema
from scraftcam.program.application import (
    NodeType,
    ScraftcamApplication,
    guessed_type,
)
from scraftcam.program.shops import EXAMPLE_SHOP
from tests.scratch_dir import ScratchDirTest


def guessed(path: Path) -> str:
    """Return the type worked out for a path, with no schema.

    Arguments:
    * `path` (`Path`): A file or directory.

    Returns:
    * (`str`): A `NodeType`, or "" for none.
    """
    return guessed_type(
        path, frozenset(each.name for each in path.parent.iterdir())
    )


class ShopSchemasTest(unittest.TestCase):
    """The example shop, every path in it."""

    def test_types_as_guessed(self) -> None:
        """Every path's type from the schemas, of those filters name,
        is the one guessed."""
        wrong: list[str] = []
        path: Path
        for path in sorted(EXAMPLE_SHOP.rglob("*")):
            if path.name == schema.SCHEMA_FILE:
                continue
            # Only the types filters name: the others are new.
            found: str = schema.facts(path, EXAMPLE_SHOP).type
            found = found if found in tuple(NodeType) else ""
            expected: str = guessed(path)
            if found != expected:
                relative: Path = path.relative_to(EXAMPLE_SHOP)
                wrong.append(f"{relative}: {found!r}, guessed {expected!r}")
        self.assertEqual(wrong, [])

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


class NodeTypeTest(ScratchDirTest):
    """A shop whose schema says what the guess would not."""

    def test_schema_first(self) -> None:
        """`node_type()` gives the schema's type; without a schema,
        the guess (`T.g~6` #S3)."""
        shop: Path = self.top / "shop"
        (shop / "notes").mkdir(parents=True)
        (shop / "shop.toml").write_text('name = "S"\n', encoding="utf-8")
        plain: Path = shop / "notes" / "plain.toml"
        plain.write_text("", encoding="utf-8")
        hook: ScraftcamApplication = ScraftcamApplication()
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


if __name__ == "__main__":
    unittest.main()
