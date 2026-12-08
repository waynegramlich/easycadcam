"""Tests for `item_dirs`: every object in a shop is a directory, a
tool in its template's `instances/` (`T.d~8` #L1, #L2)."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui import copies
from overlay_tree_gui.overrides import override
from scraftcam.program import item_dirs, shops
from scraftcam.program.item_dirs import tool_at
from scraftcam.program.shops import EXAMPLE_SHOP


def flatten(shop: Path) -> None:
    """Put a shop back in the oldest layout: each item a loose
    `.toml` with its companions beside it; a template's tools and
    files in a directory named for its kind in the plural, or loose
    in `tools/` when it has no outline."""
    # The oldest layout had no pages beside the objects (#L3).
    page: Path
    for page in sorted(shop.rglob("README.*")):
        page.unlink()

    # Under `tools/` and `tooling/`: templates to plural directories.
    top: str
    for top in item_dirs.TEMPLATED:
        where: Path = shop / top
        template: Path
        for template in sorted(where.iterdir()):
            if not template.is_dir() or template.name == "materials":
                continue
            own: list[Path] = sorted(
                path for path in template.iterdir() if path.is_file()
            )
            old: Path = where / f"{template.name}s" if own else where
            old.mkdir(exist_ok=True)
            path: Path
            for path in own:
                path.rename(old / path.name)
            instances: Path = template / item_dirs.INSTANCES
            if instances.is_dir():
                for path in sorted(instances.glob("*/*")):
                    path.rename(old / path.name)
                for path in sorted(instances.iterdir()):
                    path.rmdir()
                instances.rmdir()
            template.rmdir()

    # Every other item: its directory's files beside it.
    file: Path
    for file in sorted(shop.rglob("*.toml")):
        if item_dirs.is_item_file(file) and "catalogs" not in file.parts:
            home: Path = file.parent
            part: Path
            for part in sorted(home.iterdir()):
                part.rename(home.parent / part.name)
            home.rmdir()


def files(shop: Path) -> set[str]:
    """Return a shop's files, relative to it, but its pages."""
    return {
        path.relative_to(shop).as_posix()
        for path in shop.rglob("*")
        if path.is_file() and not path.name.startswith("README.")
    }


class ItemDirsTest(unittest.TestCase):
    """A shop's items are directories; an older shop is converted."""

    @override
    def setUp(self) -> None:
        """A copy of the example shop."""
        # `enterContext()` closes it: pylint does not know that.
        # pylint: disable-next=consider-using-with
        made: str = self.enterContext(tempfile.TemporaryDirectory())
        self.shop: Path = Path(made) / "shop"
        shutil.copytree(
            EXAMPLE_SHOP,
            self.shop,
            ignore=shutil.ignore_patterns("catalogs", "__pycache__"),
        )

    def test_names(self) -> None:
        """An item's file is named as its directory; others are not."""
        drill: Path = self.shop / item_dirs.tool_at(
            "tools", "drill", "15_64_in_hss_jobber_drill"
        )
        self.assertTrue(item_dirs.is_item_file(drill))
        self.assertEqual(item_dirs.item_file(drill.parent), drill)
        self.assertEqual(item_dirs.item_home(drill), drill.parent)
        outline: Path = self.shop / "tools/drill/drill.outline.toml"
        self.assertFalse(item_dirs.is_item_file(outline))
        self.assertEqual(item_dirs.item_home(outline), outline)
        self.assertIsNone(item_dirs.item_file(self.shop / "tools/drill"))
        self.assertFalse(item_dirs.is_item_file(self.shop / "shop.toml"))
        self.assertEqual(
            item_dirs.new_item_file(self.shop / "machines", "big_mill.toml"),
            self.shop / "machines/big_mill/big_mill.toml",
        )

    def test_example_is_converted(self) -> None:
        """The example shop has no item left in the older layout."""
        self.assertEqual(item_dirs.loose_items(EXAMPLE_SHOP), [])

    def test_convert(self) -> None:
        """Flattened and converted again, the shop is as it was, and
        reads; a second conversion moves nothing."""
        before: set[str] = files(self.shop)
        flatten(self.shop)
        self.assertNotEqual(files(self.shop), before)
        self.assertEqual(len(item_dirs.loose_items(self.shop)), 62)
        moved: list[tuple[Path, Path]] = item_dirs.convert(self.shop)
        self.assertEqual(len(moved), 118)  # Into directories, then templates.
        self.assertEqual(files(self.shop), before)
        shops.read(self.shop / "shop.toml")
        self.assertEqual(item_dirs.convert(self.shop), [])

    def test_copies_follow(self) -> None:
        """The record of copies follows the files moved."""
        flatten(self.shop)
        old: str = "tools/drills/15_64_in_hss_jobber_drill.toml"
        origin: copies.Origin = copies.Origin(
            old, "Library", "", old, "0" * 64, "2026-12-02"
        )
        (self.shop / copies.COPIES).write_text(
            copies.copies_text({old: origin}),
            encoding="utf-8",
            newline="\n",
        )
        item_dirs.convert(self.shop)
        new: str = tool_at("tools", "drill", "15_64_in_hss_jobber_drill")
        found: dict[str, copies.Origin] = copies.origins(self.shop)
        self.assertEqual(list(found), [new])
        self.assertEqual(found[new].from_path, new)
        self.assertEqual(found[new].from_shop, "Library")

    def test_item_pages(self) -> None:
        """An item's own page, `NAME.md` beside it in the oldest
        layout, becomes its directory's `README.md` (#L3)."""
        flatten(self.shop)
        (self.shop / "machines/shop_mill.md").write_text("# Mill\n")
        item_dirs.convert(self.shop)
        page: Path = self.shop / "machines/shop_mill/README.md"
        self.assertEqual(page.read_text(encoding="utf-8"), "# Mill\n")
        self.assertEqual(item_dirs.loose_items(self.shop), [])

        # Its page in the layout of #L1 and #L2 is named too.
        page.rename(page.with_name("shop_mill.md"))
        self.assertEqual(
            item_dirs.loose_items(self.shop),
            [page.with_name("shop_mill.md")],
        )
        item_dirs.convert(self.shop)
        self.assertTrue(page.is_file())

    def test_older_layout(self) -> None:
        """A shop still in the older layout is refused, each item
        named with the cure."""
        flatten(self.shop)
        with self.assertRaises(shops.ShopError) as caught:
            shops.read(self.shop / "shop.toml")
        problems: list[str] = caught.exception.problems
        self.assertTrue(
            any(
                problem.startswith(
                    "machines/shop_mill.toml: in the older layout"
                )
                for problem in problems
            ),
            problems,
        )
        self.assertTrue(
            all(
                "scraftcam.program.item_dirs" in problem
                for problem in problems
            )
        )

    def test_command(self) -> None:
        """The command converts a shop, and refuses what is not one."""
        flatten(self.shop)
        said: io.StringIO = io.StringIO()
        with contextlib.redirect_stdout(said):
            self.assertEqual(item_dirs.main([str(self.shop)]), 0)
            self.assertEqual(item_dirs.loose_items(self.shop), [])
            self.assertEqual(item_dirs.main([str(self.shop / "tools")]), 1)
            self.assertEqual(item_dirs.main([]), 1)
        self.assertIn("118 files moved", said.getvalue())
        self.assertIn("no shop.toml, not a shop", said.getvalue())


if __name__ == "__main__":
    unittest.main()
