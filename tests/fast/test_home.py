"""Tests of `layeredtree.home`."""

import contextlib
import io
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import home
from layeredtree.overrides import override


class MakeDirectoryTest(unittest.TestCase):
    """Tests of `make_directory()`."""

    @override
    def setUp(self) -> None:
        """Keep every test away from the real old directories."""
        for name in ("OLD_HOME_DIRECTORY", "OLD_USER_DIRECTORY"):
            patcher = mock.patch.object(home, name, Path("/nonexistent/old"))
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_creates_home_with_message(self) -> None:
        """A new home directory is announced once, and hidden on Windows."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary) / ".easycadcam"
            inside: Path = top / "packages" / "x"
            with mock.patch.object(home, "HOME_DIRECTORY", top):
                # The first call creates it, with the message.
                errors: io.StringIO = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    self.assertEqual(home.make_directory(inside), inside)
                self.assertTrue(inside.is_dir())
                self.assertIn("Created ~/.easycadcam/", errors.getvalue())

                # Hidden on Windows (GitHub Actions runs this there).
                if sys.platform == "win32":
                    attributes: int = os.stat(top).st_file_attributes
                    self.assertTrue(attributes & stat.FILE_ATTRIBUTE_HIDDEN)

                # The second call says nothing.
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    home.make_directory(top / "other")
                self.assertEqual(errors.getvalue(), "")

    def test_outside_home_is_quiet(self) -> None:
        """A directory outside the home directory gets no message."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary) / ".easycadcam"
            outside: Path = Path(temporary) / "elsewhere"
            with mock.patch.object(home, "HOME_DIRECTORY", top):
                errors: io.StringIO = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    home.make_directory(outside)
                self.assertTrue(outside.is_dir())
                self.assertFalse(top.exists())
                self.assertEqual(errors.getvalue(), "")


class MoveOldDirectoriesTest(unittest.TestCase):
    """Tests of `move_old_directories()` (#l09)."""

    def patched(self, top: Path) -> contextlib.ExitStack:
        """Point the four directories into `top`.

        Arguments:
        * `top` (`Path`):
          A scratch home directory.

        Returns:
        * (`contextlib.ExitStack`): The patches, undone on exit.
        """
        stack: contextlib.ExitStack = contextlib.ExitStack()
        names: dict[str, str] = {
            "OLD_HOME_DIRECTORY": ".old",
            "HOME_DIRECTORY": ".new",
            "OLD_USER_DIRECTORY": "old",
            "USER_DIRECTORY": "new",
        }
        for name, directory in names.items():
            stack.enter_context(mock.patch.object(home, name, top / directory))
        return stack

    def test_moves_both_and_rewrites(self) -> None:
        """Both directories move; the cache's paths follow them."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / ".old" / "layouts").mkdir(parents=True)
            (top / "old" / "shops" / "test").mkdir(parents=True)
            settings: str = (
                f'last_shop = "{top}/old/shops/test"\n'
                f'other = "{top}/old2/x"\n'
                f'cache = "{top}/.old/packages"\n'
            )
            (top / ".old" / "settings.toml").write_text(settings)
            (top / ".old" / "layouts" / "a.json").write_text(
                f'["{top}/old/shops/test/tools"]'
            )
            with self.patched(top):
                errors: io.StringIO = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    messages: list[str] = home.move_old_directories()

            # Both moved, each said once.
            self.assertEqual(len(messages), 2)
            self.assertIn("Moved ~/.old/ to ~/.new/", errors.getvalue())
            self.assertIn("Moved ~/old/ to ~/new/", errors.getvalue())
            self.assertFalse((top / ".old").exists())
            self.assertTrue((top / "new" / "shops" / "test").is_dir())

            # The paths into them rewritten, a look-alike left alone.
            text: str = (top / ".new" / "settings.toml").read_text()
            self.assertIn(f'"{top}/new/shops/test"', text)
            self.assertIn(f'"{top}/old2/x"', text)
            self.assertIn(f'"{top}/.new/packages"', text)
            self.assertEqual(
                (top / ".new" / "layouts" / "a.json").read_text(),
                f'["{top}/new/shops/test/tools"]',
            )

    def test_new_name_taken(self) -> None:
        """Nothing moves when the new directories are already there."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            for directory in (".old", ".new", "old", "new"):
                (top / directory).mkdir()
            (top / ".new" / "settings.toml").write_text(
                f'last_shop = "{top}/old/shops/test"\n'
            )
            with (
                self.patched(top),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(home.move_old_directories(), [])

            # The old ones stay, and so do the paths into them.
            self.assertTrue((top / ".old").is_dir())
            self.assertTrue((top / "old").is_dir())
            self.assertIn(
                f'"{top}/old/shops/test"',
                (top / ".new" / "settings.toml").read_text(),
            )

    def test_no_old_name(self) -> None:
        """An application with no old name moves nothing."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / ".new").mkdir()
            with (
                mock.patch.object(home, "OLD_HOME_DIRECTORY", Path()),
                mock.patch.object(home, "OLD_USER_DIRECTORY", Path()),
                mock.patch.object(home, "HOME_DIRECTORY", top / ".new"),
                mock.patch.object(home, "USER_DIRECTORY", top / "new"),
            ):
                self.assertEqual(home.move_old_directories(), [])
            self.assertFalse((top / "new").exists())


if __name__ == "__main__":
    unittest.main()
