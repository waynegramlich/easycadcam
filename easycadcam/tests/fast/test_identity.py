"""Tests of `layeredtree.identity`: the application's name (#S4)."""

import unittest
from pathlib import Path
from unittest import mock

from layeredtree import identity, layers, workspace


class IdentityTest(unittest.TestCase):
    """easycadcam's identity, and one set only once."""

    def test_easycadcam(self) -> None:
        """Importing `easycadcam` made it the application."""
        app: identity.Identity = identity.current()
        self.assertEqual(app.name, "easycadcam")
        self.assertEqual(app.cache_directory(), Path.home() / ".easycadcam")
        self.assertEqual(app.user_directory(), Path.home() / "easycadcam")
        self.assertEqual(
            [layer.name for layer in layers.package_layers()],
            ["guide", "gui_guide", "example_shop", "example_notes"],
        )
        self.assertEqual(
            [layer.flavor for layer in layers.package_layers()],
            ["guide", "guide", "easycadcam", "notes"],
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
                workspace.shops_directory(
                    home / ".recipes" / "workspaces" / "x.toml"
                ),
                home / "recipes" / "shops",
            )
            self.assertEqual(
                workspace.copies_home(
                    home / ".recipes" / "workspaces" / "x.toml"
                ),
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
