"""Tests for `settings.py` (where the shops are) and read only shops."""


# Its set-up is also in `layeredtree`'s `test_settings`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import tempfile
import unittest
from pathlib import Path

from layeredtree.overrides import override
from layeredtree.settings import (
    Settings,
    read_settings,
    settings_file,
    start_shop,
)

from easycadcam.program.shops import (
    ALLOW_EDITS,
    EXAMPLE_SHOP_FILE,
    is_read_only,
)


class TestSettings(unittest.TestCase):
    """Reading, writing and searching, in a scratch home."""

    @override
    def setUp(self) -> None:
        """Make a scratch home, never the user's (removed after)."""
        # `enterContext()` is the `with`: it cleans up after the test.
        folder: str = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.home: Path = Path(folder)
        self.file: Path = settings_file(self.home)

    def shop(self, directory: Path) -> Path:
        """Make a shop (just its `shop.toml`) and return its directory."""
        directory.mkdir(parents=True)
        (directory / "shop.toml").write_text(
            'name = "x"\n', encoding="utf-8", newline="\n"
        )
        return directory

    def test_no_file(self) -> None:
        """With no file, only the example shop, which is shown (#682)."""
        settings: Settings = read_settings(self.file)
        self.assertEqual(settings, Settings())
        self.assertEqual(start_shop(settings), EXAMPLE_SHOP_FILE)
        self.assertFalse(self.file.exists())

    def test_start(self) -> None:
        """The last shop shown, while it is there."""
        other: Path = self.shop(self.home / "b" / "other")
        self.assertEqual(start_shop(Settings(other)), other / "shop.toml")
        gone: Settings = Settings(self.home / "gone")
        self.assertEqual(start_shop(gone), EXAMPLE_SHOP_FILE)


class TestReadOnly(unittest.TestCase):
    """A shop in the package is read only, but for `.allow_edits`."""

    def test_read_only(self) -> None:
        """In a scratch package: locked, then unlocked by the marker."""
        with tempfile.TemporaryDirectory() as folder:
            top: Path = Path(folder)
            package: Path = top / "easycadcam"
            shop: Path = package / "example_shop"
            (shop / "tools").mkdir(parents=True)
            (shop / "shop.toml").write_text("", encoding="utf-8", newline="\n")
            tool: Path = shop / "tools" / "drill.toml"
            outside: Path = top / "shops" / "mine" / "shop.toml"

            # Locked, with everything else in the package.
            self.assertTrue(is_read_only(shop, package=package))
            self.assertTrue(is_read_only(tool, package=package))
            self.assertTrue(
                is_read_only(package / "solid.py", package=package)
            )
            self.assertFalse(is_read_only(outside, package=package))

            # The marker unlocks the shop, and only the shop.
            (shop / ALLOW_EDITS).touch()
            self.assertFalse(is_read_only(tool, package=package))
            self.assertTrue(
                is_read_only(package / "solid.py", package=package)
            )


if __name__ == "__main__":
    unittest.main()
