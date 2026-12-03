"""Tests for `item_dirs`: every object in a shop is a directory
(`T.d~8` #L1)."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from scraftcam import item_dirs, shops
from scraftcam.shops import EXAMPLE_SHOP


def flatten(shop: Path) -> None:
    """Put a shop's items back in the older layout, each a loose
    `.toml` with its companions beside it."""
    file: Path
    for file in sorted(shop.rglob("*.toml")):
        if item_dirs.is_item_file(file) and "catalogs" not in file.parts:
            home: Path = file.parent
            part: Path
            for part in sorted(home.iterdir()):
                part.rename(home.parent / part.name)
            home.rmdir()


def files(shop: Path) -> set[str]:
    """Return a shop's files, relative to it."""
    return {
        path.relative_to(shop).as_posix()
        for path in shop.rglob("*")
        if path.is_file()
    }


class ItemDirsTest(unittest.TestCase):
    """A shop's items are directories; an older shop is converted."""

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
        drill: Path = self.shop / item_dirs.item_at(
            "tools/drills", "15_64_in_hss_jobber_drill"
        )
        self.assertTrue(item_dirs.is_item_file(drill))
        self.assertEqual(item_dirs.item_file(drill.parent), drill)
        self.assertEqual(item_dirs.item_home(drill), drill.parent)
        outline: Path = self.shop / "tools/drills/drill.outline.toml"
        self.assertFalse(item_dirs.is_item_file(outline))
        self.assertEqual(item_dirs.item_home(outline), outline)
        self.assertIsNone(item_dirs.item_file(self.shop / "tools/drills"))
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
        self.assertEqual(len(item_dirs.loose_items(self.shop)), 41)
        moved: list[tuple[Path, Path]] = item_dirs.convert(self.shop)
        self.assertEqual(len(moved), 51)  # 41 items, 10 with an `.svg`.
        self.assertEqual(files(self.shop), before)
        shops.read(self.shop / "shop.toml")
        self.assertEqual(item_dirs.convert(self.shop), [])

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
                    "machines/shop_mill.toml: an item in the older layout"
                )
                for problem in problems
            ),
            problems,
        )
        self.assertTrue(
            all("scraftcam.item_dirs" in problem for problem in problems)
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
        self.assertIn("51 files moved", said.getvalue())
        self.assertIn("no shop.toml, not a shop", said.getvalue())


if __name__ == "__main__":
    unittest.main()
