"""Tests for `settings.py` (where the shops are) and read only shops."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import identity
from layeredtree.overrides import override
from layeredtree.settings import (
    FIRST_HIDDEN,
    Settings,
    SettingsError,
    make_shops_directory,
    read_settings,
    settings_file,
    shops_directory,
    write_settings,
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

    def test_round_trip(self) -> None:
        """What is written reads back the same."""
        settings: Settings = Settings(
            self.home / identity.current().name / "shops" / "mine",
            (self.home / 'odd "name"',),
        )
        write_settings(settings, self.file)
        self.assertEqual(read_settings(self.file), settings)

        # The editor too (`T.d~8` #c63), and a bad one refused.
        edited: Settings = Settings(editor='code --wait "{file}"')
        write_settings(edited, self.file)
        self.assertEqual(read_settings(self.file), edited)
        self.file.write_text("editor = 3\n", encoding="utf-8", newline="\n")
        with self.assertRaises(SettingsError):
            read_settings(self.file)

    def test_older_file(self) -> None:
        """An older file's `shop_directories` is read past, and
        dropped when the file is written (`T.d~8` #L5); `~` is the
        user's home."""
        self.file.parent.mkdir(parents=True)
        self.file.write_text(
            'shop_directories = ["~/shops"]\nlast_shop = "~/shops/a"\n',
            encoding="utf-8",
            newline="\n",
        )
        settings: Settings = read_settings(self.file)
        self.assertEqual(settings.last_shop, Path.home() / "shops" / "a")
        write_settings(settings, self.file)
        self.assertNotIn("shop_directories", self.file.read_text())

    def test_shops_directory(self) -> None:
        """The user's shops are in `HOME/easycadcam/shops/`, made with
        a page of the user's that is never written again (#L5)."""
        place: Path = self.home / identity.current().name / "shops"
        self.assertEqual(shops_directory(self.file), place)
        self.assertEqual(make_shops_directory(self.file), place)
        page: Path = place / "README.md"
        self.assertTrue(page.read_text().startswith("# My Shops\n"))
        page.write_text("# Mine\n")
        make_shops_directory(self.file)
        self.assertEqual(page.read_text(), "# Mine\n")

    def test_bad(self) -> None:
        """A bad file is refused, naming it."""
        self.file.parent.mkdir(parents=True)
        text: str
        for text in (
            "last_shop = [",
            "last_shop = 3\n",
            'shops = "~/shops"\n',
        ):
            self.file.write_text(text, encoding="utf-8", newline="\n")
            with self.assertRaises(SettingsError) as caught:
                read_settings(self.file)
            self.assertIn(str(self.file), str(caught.exception))

    def test_hidden_layers(self) -> None:
        """The layers switched off are kept as `hidden_layers`; an
        older file's `hidden_notes` is read as it (`T.d~8` #S4)."""
        self.file.parent.mkdir(parents=True)
        self.file.write_text('hidden_notes = ["Pat"]\n', encoding="utf-8")
        self.assertEqual(read_settings(self.file).hidden_layers, ("Pat",))
        write_settings(Settings(hidden_layers=("mine", "Pat")), self.file)
        self.assertIn("hidden_layers = [", self.file.read_text())
        self.assertEqual(
            read_settings(self.file).hidden_layers, ("mine", "Pat")
        )

    def test_first_hidden(self) -> None:
        """No file, or one without `hidden_layers`: the issues and
        Internal off; every layer on, kept as an empty list (`T.d~8`
        #j49)."""
        self.assertEqual(read_settings(self.file).hidden_layers, FIRST_HIDDEN)
        self.assertEqual(FIRST_HIDDEN, ("Important", "Other", "Internal"))
        self.file.parent.mkdir(parents=True)
        self.file.write_text('editor = "vi"\n', encoding="utf-8")
        self.assertEqual(read_settings(self.file).hidden_layers, FIRST_HIDDEN)
        write_settings(Settings(hidden_layers=()), self.file)
        self.assertIn("hidden_layers = []", self.file.read_text())
        self.assertEqual(read_settings(self.file).hidden_layers, ())


if __name__ == "__main__":
    unittest.main()
