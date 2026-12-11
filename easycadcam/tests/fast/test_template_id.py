"""Tests of templates' identity, and of tools naming a renamed
template (`T.d~8` #D18, #d88, #d89)."""

import shutil
import unittest
from pathlib import Path

from easycadcam.program import shops, template_id
from easycadcam.program.shop_writer import item_file_text
from easycadcam.program.shops import EXAMPLE_SHOP, ShopError
from easycadcam.tests.scratch_dir import ScratchDirTest
from layeredtree.overrides import override


# Function `kinds_found()`:
def kinds_found(value: object) -> list[str]:
    """Return every `kind` in a read shop, all the way down.

    Arguments:
    * `value` (`object`): The shop, or a part of it.

    Returns:
    * (`list[str]`): The kinds, in order met.
    """
    found: list[str] = []
    if isinstance(value, dict):
        kind: object = value.get("kind")
        if isinstance(kind, str):
            found.append(kind)
        for each in value.values():
            found.extend(kinds_found(each))
    elif isinstance(value, list):
        for each in value:
            found.extend(kinds_found(each))
    return found


class TemplateIdTest(ScratchDirTest):
    """A shop whose drill template is a renamed copy of ours."""

    @override
    def setUp(self) -> None:
        """Copy the example shop, its drill template renamed
        `drill_2`, its drills naming it."""
        super().setUp()
        self.shop: Path = self.top / "shop"
        shutil.copytree(
            EXAMPLE_SHOP,
            self.shop,
            ignore=shutil.ignore_patterns("*.html", "__pycache__"),
        )
        old: Path = self.shop / "tools" / "drill"
        self.template: Path = old.with_name("drill_2")
        old.rename(self.template)
        path: Path
        for path in list(self.template.glob("drill.*")):
            path.rename(path.with_name("drill_2" + path.name[len("drill") :]))
        self.drills: list[Path] = sorted(
            (self.template / "instances").glob("*/*.toml")
        )
        for path in self.drills:
            path.write_text(
                template_id.with_kind(
                    path.read_text(encoding="utf-8"), "drill_2"
                ),
                encoding="utf-8",
                newline="\n",
            )

    def test_kind_by_hash(self) -> None:
        """The renamed copy is our drill by hash; one edited is known
        by its declaration; outside a template, a file has none."""
        self.assertEqual(template_id.template_kind(self.template), "drill")
        self.assertEqual(
            template_id.template_hash(self.template),
            template_id.template_hash(EXAMPLE_SHOP / "tools" / "drill"),
        )
        outline: Path = self.template / "drill_2.mechdraw.toml"
        outline.write_text(
            outline.read_text(encoding="utf-8") + "\n[extra]\nx = 1\n",
            encoding="utf-8",
            newline="\n",
        )
        self.assertNotIn(
            template_id.template_hash(self.template),
            template_id.our_templates(),
        )
        self.assertEqual(template_id.template_kind(self.template), "drill")
        self.assertEqual(
            template_id.template_dir(self.drills[0]), self.template
        )
        self.assertIsNone(template_id.template_dir(self.shop / "shop.toml"))

    def test_read(self) -> None:
        """The shop reads, its drills of our `drill` kind; a tool
        naming no template there is refused."""
        read: dict[str, object] = shops.read(self.shop)
        self.assertIn("drill", kinds_found(read))
        self.assertNotIn("drill_2", kinds_found(read))
        self.drills[0].write_text(
            template_id.with_kind(
                self.drills[0].read_text(encoding="utf-8"), "drill_9"
            ),
            encoding="utf-8",
            newline="\n",
        )
        with self.assertRaises(ShopError):
            shops.read(self.shop)

    def test_write(self) -> None:
        """A drill written back names its template, renamed or not."""
        read: dict[str, object] = shops.read(self.shop)
        drill: dict[str, object] = next(
            each
            for each in walk(read)
            if each.get("kind") == "drill" and "name" in each
        )
        self.assertIn(
            'kind = "drill_2"', item_file_text(drill, self.drills[0])
        )
        self.assertIn(
            'kind = "drill"',
            item_file_text(
                drill,
                EXAMPLE_SHOP / "tools/drill/instances/x/x.toml",
            ),
        )


# Function `walk()`:
def walk(value: object) -> list[dict[str, object]]:
    """Return every table in a read shop, all the way down.

    Arguments:
    * `value` (`object`): The shop, or a part of it.

    Returns:
    * (`list[dict[str, object]]`): The tables.
    """
    found: list[dict[str, object]] = []
    if isinstance(value, dict):
        found.append(value)
        for each in value.values():
            found.extend(walk(each))
    elif isinstance(value, list):
        for each in value:
            found.extend(walk(each))
    return found


if __name__ == "__main__":
    unittest.main()
