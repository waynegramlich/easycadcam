"""Tests for `workspace.py`: the workspace and preferences files,
the old `settings.toml` converted, and where the shops are
(`T.was~7`)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import identity, sources
from layeredtree.overrides import override
from layeredtree.workspace import (
    CONVERTED,
    FIRST_HIDDEN,
    OLD_FOLLOWED_NOTES,
    OLD_SETTINGS,
    Preferences,
    Workspace,
    WorkspaceError,
    convert,
    make_shops_directory,
    preferences_file,
    program_directory,
    read_preferences,
    read_workspace,
    shops_directory,
    workspace_file,
    write_preferences,
    write_workspace,
)


class TestWorkspace(unittest.TestCase):
    """Reading and writing, in a scratch home."""

    @override
    def setUp(self) -> None:
        """Make a scratch home, never the user's (removed after)."""
        # `enterContext()` is the `with`: it cleans up after the test.
        folder: str = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.home: Path = Path(folder)
        self.file: Path = workspace_file(self.home)

    def test_places(self) -> None:
        """`HOME/.NAME/workspaces/default.toml`, the preferences
        beside `workspaces/` (#w34, #w56)."""
        directory: Path = self.home / f".{identity.current().name}"
        self.assertEqual(self.file, directory / "workspaces" / "default.toml")
        self.assertEqual(
            workspace_file(self.home, "client").name, "client.toml"
        )
        self.assertEqual(program_directory(self.file), directory)
        self.assertEqual(
            preferences_file(self.file), directory / "preferences.toml"
        )

    def test_round_trip(self) -> None:
        """What is written reads back the same, the notes followed
        included."""
        workspace: Workspace = Workspace(
            self.home / identity.current().name / "shops" / "mine",
            (self.home / 'odd "name"',),
            self.home / "notes",
            ("Pat",),
            (
                sources.Source("Pat", "https://example.com/pat.git"),
                sources.Source("Lee", "/tmp/lee.zip", ("a/b",), "archive"),
            ),
            ("https://example.com/shars",),
            ("/tmp/no.zip",),
        )
        write_workspace(workspace, self.file)
        self.assertEqual(read_workspace(self.file), workspace)
        self.assertIn("[[notes]]", self.file.read_text())

    def test_no_file(self) -> None:
        """No file is the empty workspace, the issues switched off
        (`T.d~8` #j49)."""
        self.assertEqual(read_workspace(self.file), Workspace())
        self.assertEqual(Workspace().hidden_layers, FIRST_HIDDEN)
        self.assertEqual(FIRST_HIDDEN, ("Important", "Other", "Internal"))
        self.assertFalse(self.file.exists())

    def test_switched_off(self) -> None:
        """Every source on is kept as an empty list."""
        write_workspace(Workspace(hidden_layers=()), self.file)
        self.assertIn("switched_off = []", self.file.read_text())
        self.assertEqual(read_workspace(self.file).hidden_layers, ())

    def test_bad(self) -> None:
        """A bad file is refused, naming it."""
        self.file.parent.mkdir(parents=True)
        text: str
        for text in (
            "last_shop = [",
            "last_shop = 3\n",
            'shops = "~/shops"\n',
            "own_notes = 3\n",
            "switched_off = [1]\n",
            'format = "9.0"\n',
            "[[notes]]\nname = 3\n",
            "follow = [3]\n",
        ):
            with self.subTest(text=text):
                self.file.write_text(text, encoding="utf-8", newline="\n")
                with self.assertRaises(WorkspaceError) as caught:
                    read_workspace(self.file)
                self.assertIn(str(self.file), str(caught.exception))

    def test_preferences(self) -> None:
        """The editor is the person's, in `preferences.toml` (#w31);
        a bad one is refused."""
        file: Path = preferences_file(self.file)
        self.assertEqual(read_preferences(file), Preferences())
        write_preferences(Preferences('code --wait "{file}"'), file)
        self.assertEqual(
            read_preferences(file), Preferences('code --wait "{file}"')
        )
        write_preferences(Preferences(), file)
        self.assertNotIn("editor", file.read_text())
        file.write_text("editor = 3\n", encoding="utf-8", newline="\n")
        with self.assertRaises(WorkspaceError):
            read_preferences(file)

    def test_shops_directory(self) -> None:
        """The user's shops are in `HOME/NAME/shops/`, made with a page
        of the user's that is never written again (#L5)."""
        place: Path = self.home / identity.current().name / "shops"
        self.assertEqual(shops_directory(self.file), place)
        self.assertEqual(make_shops_directory(self.file), place)
        page: Path = place / "README.md"
        self.assertTrue(page.read_text().startswith("# My Shops\n"))
        page.write_text("# Mine\n")
        make_shops_directory(self.file)
        self.assertEqual(page.read_text(), "# Mine\n")


class TestConvert(unittest.TestCase):
    """The old `settings.toml` and `_followed_notes.toml` converted
    once (#w57)."""

    @override
    def setUp(self) -> None:
        """A scratch home with an old settings file."""
        folder: str = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.home: Path = Path(folder)
        self.file: Path = workspace_file(self.home)
        self.old: Path = program_directory(self.file) / OLD_SETTINGS
        self.old.parent.mkdir(parents=True)

    def test_nothing(self) -> None:
        """No old file: nothing done."""
        self.assertFalse(convert(self.file))
        self.assertFalse(self.file.exists())

    def test_converted(self) -> None:
        """The editor to the preferences, the rest and the notes
        followed to the workspace; the old files kept renamed."""
        notes: Path = self.home / "my_notes"
        notes.mkdir()
        self.old.write_text(
            'last_shop = "/shops/a"\nshops = ["/shops/a", "/shops/b"]\n'
            f'editor = "vi {{file}}"\nnotes = "{notes}"\n'
            'hidden_layers = ["Pat"]\n',
            encoding="utf-8",
        )
        # The shop's listed sources were followed: they stay (#w69).
        shop: Path = Path("/shops/a")
        listing: Path = self.home / "shop_a"
        listing.mkdir()
        (listing / sources.SOURCES_FILE).write_text(
            sources.sources_text(
                [sources.Source("S", "https://example.com/s")]
            ),
            encoding="utf-8",
        )
        self.old.write_text(
            self.old.read_text(encoding="utf-8").replace(
                str(shop), str(listing)
            ),
            encoding="utf-8",
        )
        followed: Path = notes / OLD_FOLLOWED_NOTES
        followed.write_text(
            sources.sources_text(
                [sources.Source("Pat", "https://example.com/pat")], "notes"
            ),
            encoding="utf-8",
        )
        self.assertTrue(convert(self.file))
        self.assertEqual(
            read_workspace(self.file),
            Workspace(
                listing,
                (listing, Path("/shops/b")),
                notes,
                ("Pat",),
                (sources.Source("Pat", "https://example.com/pat"),),
                ("https://example.com/s",),
            ),
        )
        self.assertEqual(
            read_preferences(preferences_file(self.file)).editor, "vi {file}"
        )
        self.assertFalse(self.old.exists())
        self.assertTrue(self.old.with_name(OLD_SETTINGS + CONVERTED).is_file())
        self.assertFalse(followed.exists())

        # Once only: the workspace there, nothing more is done.
        self.old.write_text('shops = ["/other"]\n', encoding="utf-8")
        self.assertFalse(convert(self.file))
        self.assertEqual(
            read_workspace(self.file).shops, (listing, Path("/shops/b"))
        )

    def test_older_keys(self) -> None:
        """An older file's `hidden_notes` is read as `hidden_layers`;
        neither gives the first start's; no editor, no preferences."""
        self.old.write_text('hidden_notes = ["Lee"]\n', encoding="utf-8")
        convert(self.file)
        self.assertEqual(read_workspace(self.file).hidden_layers, ("Lee",))
        self.assertFalse(preferences_file(self.file).exists())
        self.file.unlink()
        self.old.with_name(OLD_SETTINGS + CONVERTED).rename(self.old)
        self.old.write_text("shops = []\n", encoding="utf-8")
        convert(self.file)
        self.assertEqual(read_workspace(self.file).hidden_layers, FIRST_HIDDEN)

    def test_bad(self) -> None:
        """A bad old file is refused, nothing written."""
        for text in ("editor = 3\n", "shops = 3\n", "last_shop = ["):
            with self.subTest(text=text):
                self.old.write_text(text, encoding="utf-8")
                with self.assertRaises(WorkspaceError):
                    convert(self.file)
                self.assertFalse(self.file.exists())


if __name__ == "__main__":
    unittest.main()
