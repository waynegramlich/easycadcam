"""Tests of `overlay_tree_gui.identity`: the application's name (#S4)."""

import unittest
from pathlib import Path
from unittest import mock

from overlay_tree_gui import identity, layers, settings
from scraftcam.program import page_copies


class IdentityTest(unittest.TestCase):
    """scraftcam's identity, and one set only once."""

    def test_scraftcam(self) -> None:
        """Importing `scraftcam` made it the application."""
        app: identity.Identity = identity.current()
        self.assertEqual(app.name, "scraftcam")
        self.assertEqual(app.cache_directory(), Path.home() / ".scraftcam")
        self.assertEqual(app.user_directory(), Path.home() / "scraftcam")
        self.assertEqual(
            [layer.name for layer in layers.package_layers()],
            ["guide", "example_shop", "example_notes"],
        )
        self.assertEqual(
            [layer.kind.name for layer in layers.package_layers()],
            ["SHOP", "SHOP", "NOTES"],
        )

    def test_once(self) -> None:
        """The same identity again is fine; another is refused."""
        app: identity.Identity = identity.current()
        identity.use(app)
        other: identity.Identity = identity.Identity(
            "recipes", Path("g"), Path("p"), Path("pins.toml")
        )
        with self.assertRaises(RuntimeError):
            identity.use(other)
        self.assertEqual(identity.current(), app)

    def test_unset(self) -> None:
        """Before any `use()`, `current()` says what is missing."""
        with (
            mock.patch.object(identity, "_IDENTITY", []),
            self.assertRaisesRegex(RuntimeError, "identity.use"),
        ):
            identity.current()

    def test_other_name(self) -> None:
        """Another application's name gives its own user directories."""
        other: identity.Identity = identity.Identity(
            "recipes", Path("g"), Path("p"), Path("pins.toml")
        )
        home: Path = Path("/home/pat")
        with mock.patch.object(identity, "_IDENTITY", [other]):
            self.assertEqual(
                settings.shops_directory(home / ".recipes" / "x.toml"),
                home / "recipes" / "shops",
            )
            self.assertEqual(
                page_copies.copies_home(home / ".recipes" / "x.toml"),
                home / "recipes",
            )
            self.assertEqual(other.user_directory(), Path.home() / "recipes")

    def test_bad_name(self) -> None:
        """A name that can not name a directory is refused."""
        name: str
        for name in ("", "a/b", "../x", "two words"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                identity.Identity(name, Path(), Path(), Path())


if __name__ == "__main__":
    unittest.main()
