"""A clone's `.clone.toml` and where its state goes (`T.g~6` #m25)."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import clone, home, workspace


class CloneTest(unittest.TestCase):
    """`clone.read()` and `clone.state_directory()`."""

    def test_no_file(self) -> None:
        """No file: no clone, the state in the cache."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            self.assertIsNone(clone.read(top))
            cache: Path = top / ".cache"
            self.assertEqual(clone.state_directory(top, cache), cache)

    def test_file(self) -> None:
        """A file: its side and port; the state in the clone."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / clone.CLONE_FILE).write_text(
                'side = "easycadcam"\nport = 8767\nstate = ".state"\n',
                encoding="utf-8",
            )
            self.assertEqual(
                clone.read(top), clone.Clone("easycadcam", 8767, ".state")
            )
            self.assertEqual(
                clone.state_directory(top, top / ".cache"), top / ".state"
            )

    def test_bad(self) -> None:
        """A bad file says what is wrong."""
        cases: dict[str, type[Exception]] = {
            "side = 3\nport = 1\n": TypeError,
            'side = "a"\nport = "x"\n': TypeError,
            'side = "a b"\nport = 1\n': ValueError,
            'side = "a"\nport = 70000\n': ValueError,
            'side = "a"\nport = 1\nstate = "/abs"\n': ValueError,
            "side = [\n": ValueError,
        }
        text: str
        error: type[Exception]
        for text, error in cases.items():
            with self.subTest(text=text), tempfile.TemporaryDirectory() as t:
                (Path(t) / clone.CLONE_FILE).write_text(text, encoding="utf-8")
                with self.assertRaises(error):
                    clone.read(Path(t))


class CopiesHomeTest(unittest.TestCase):
    """The user's trees stay `~/NAME/` in a clone (`T.g~6` #m25): a
    clone's settings in its `.state/` once made `copies_home()` give
    the clone's own package directory, and the checker wrote the
    issue trees there."""

    def test_clone_state(self) -> None:
        """Workspace in a clone's state: the user's trees, not the
        checkout's."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            state: Path = top / ".state"
            user: Path = top / "home" / "name"
            with (
                mock.patch.object(
                    home, "CLONE", clone.Clone("side", 1, ".state")
                ),
                mock.patch.object(home, "STATE_DIRECTORY", state),
                mock.patch.object(home, "USER_DIRECTORY", user),
            ):
                self.assertEqual(
                    workspace.copies_home(
                        state / "workspaces" / "default.toml"
                    ),
                    user,
                )
                self.assertEqual(
                    workspace.shops_directory(
                        state / "workspaces" / "default.toml"
                    ),
                    user / "shops",
                )

    def test_scratch_home(self) -> None:
        """A test's settings in a scratch home: that home's trees."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            found: Path = workspace.copies_home(
                top / ".name" / "workspaces" / "default.toml"
            )
            self.assertEqual(found.parent, top)


if __name__ == "__main__":
    unittest.main()
