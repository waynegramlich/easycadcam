"""`--generate-zipapp`: the application as one file (`T.pr~6` #S6,
#s89e)."""

import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import layeredtree
from layeredtree import commands, zipapps


# Function `write()`:
def write(path: Path, text: str) -> None:
    """Write a file, its directories first.

    Arguments:
    * `path` (`Path`): The file.
    * `text` (`str`): What it holds.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class ZipappTest(unittest.TestCase):
    """A toy package written as a zipapp, and run from it."""

    @staticmethod
    def make_package(top: Path) -> None:
        """Make the package `toyzip`, which prints its data file.

        Arguments:
        * `top` (`Path`): Where it is made.
        """
        package: Path = top / "toyzip"
        write(package / "__init__.py", "")
        write(
            package / "__main__.py",
            "import sys\n"
            "from pathlib import Path\n"
            "here = Path(__file__).parent\n"
            "print((here / 'data' / 'x.txt').read_text(), sys.argv[1:])\n",
        )
        write(package / "data" / "x.txt", "shipped")
        write(package / ".allow_edits", "")
        write(package / "data" / "x.txt~", "")
        write(package / "__pycache__" / "a.cpython-313.pyc", "")
        write(package / "__pycache__" / "stray.txt", "")
        write(package / "old.pyc", "")

    def test_shipped_files(self) -> None:
        """Hidden, compiled and editor files are left out."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            self.make_package(top)
            self.assertEqual(
                [
                    path.relative_to(top).as_posix()
                    for path in zipapps.shipped_files(top / "toyzip")
                ],
                [
                    "toyzip/__init__.py",
                    "toyzip/__main__.py",
                    "toyzip/data/x.txt",
                ],
            )

    def test_runs_from_its_copy(self) -> None:
        """The zipapp copies its package out once, into the home, and
        runs it from there with its arguments."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            self.make_package(top / "source")
            sys.path.insert(0, str(top / "source"))
            try:
                written: Path = zipapps.generate(
                    "toyzip", ".toyzip", top / "out" / "toyzip.pyz"
                )
            finally:
                sys.path.remove(str(top / "source"))
                sys.modules.pop("toyzip", None)
            self.assertTrue(written.stat().st_mode & 0o100)
            with zipfile.ZipFile(written) as archive:
                self.assertNotIn("toyzip/.allow_edits", archive.namelist())

            # Run from elsewhere, with a home of its own.
            settings: dict[str, str] = dict(os.environ, HOME=str(top))
            done: subprocess.CompletedProcess[str] = subprocess.run(
                [sys.executable, str(written), "--zipapp-path"],
                cwd=top,
                env=settings,
                capture_output=True,
                text=True,
                check=True,
            )
            place: Path = Path(done.stdout.strip())
            self.assertEqual(place.parent, top / ".toyzip" / "zipapp")
            self.assertEqual(len(place.name), 16)
            self.assertTrue((place / "toyzip" / "data" / "x.txt").is_file())
            self.assertFalse((place / "__main__.py").exists())

            # Copied out once: a file changed there is what runs.
            write(place / "toyzip" / "data" / "x.txt", "copied")
            done = subprocess.run(
                [sys.executable, str(written), "a", "b"],
                cwd=top,
                env=settings,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(done.stdout, "copied ['a', 'b']\n")

    def test_half_copied(self) -> None:
        """A copy left without its marker is made again."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            self.make_package(top / "source")
            sys.path.insert(0, str(top / "source"))
            try:
                written: Path = zipapps.generate(
                    "toyzip", ".toyzip", top / "toyzip.pyz"
                )
            finally:
                sys.path.remove(str(top / "source"))
                sys.modules.pop("toyzip", None)
            settings: dict[str, str] = dict(os.environ, HOME=str(top))
            place: Path = Path(
                subprocess.run(
                    [sys.executable, str(written), "--zipapp-path"],
                    env=settings,
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.strip()
            )
            (place / ".unpacked").unlink()
            write(place / "toyzip" / "data" / "x.txt", "half")
            done: subprocess.CompletedProcess[str] = subprocess.run(
                [sys.executable, str(written)],
                env=settings,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(done.stdout, "shipped []\n")

    def test_command(self) -> None:
        """`--generate-zipapp=FILE` is one of the GUI's commands, the
        file always named (`T.pr~6` #u08)."""
        self.assertTrue(commands.is_command(["--generate-zipapp=x.pyz"]))
        self.assertFalse(commands.is_command(["--generate"]))
        with tempfile.TemporaryDirectory() as scratch:
            written: Path = Path(scratch) / "out" / "tree.pyz"
            settings: dict[str, str] = dict(
                os.environ,
                PYTHONPATH=str(Path(layeredtree.__file__).parents[1]),
            )
            done: subprocess.CompletedProcess[str] = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "layeredtree.example",
                    f"--generate-zipapp={written}",
                ],
                cwd=scratch,
                env=settings,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("tree.pyz", done.stdout)
            self.assertEqual(
                sorted(path.name for path in Path(scratch).iterdir()),
                ["out"],
            )
            with zipfile.ZipFile(written) as made:
                main: str = made.read("__main__.py").decode("utf-8")
            self.assertIn('MODULE: str = "layeredtree.example"', main)
            self.assertIn('Path.home() / ".tree_example"', main)

            # Without a file: refused, nothing written.
            refused: subprocess.CompletedProcess[str] = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "layeredtree.example",
                    "--generate-zipapp",
                ],
                cwd=scratch,
                env=settings,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(refused.returncode, 2, refused.stderr)
            self.assertIn("FILE", refused.stderr)


if __name__ == "__main__":
    unittest.main()
