"""The GUI's own commands run through `easycadcam` (#k79).

`python3 -m easycadcam COMMAND ...` runs `layeredtree`'s command
modules with `easycadcam` named; run alone, they say how to run them.
"""

import subprocess
import sys
import unittest
from pathlib import Path

# The checkout, where `python3 -m` finds both packages.
TOP: Path = Path(__file__).resolve().parents[3]

# A small tree to check.
EXAMPLE_TREE: Path = TOP / "layeredtree" / "example" / "tree"


# Function `run()`:
def run(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Run `python3 ARGUMENTS...` at the checkout's top.

    Arguments:
    * `arguments` (`str`):
      The interpreter's arguments.

    Returns:
    * (`subprocess.CompletedProcess[str]`): What it did.
    """
    return subprocess.run(
        [sys.executable, *arguments],
        capture_output=True,
        text=True,
        check=False,
        cwd=TOP,
        timeout=120,
    )


class CommandsTest(unittest.TestCase):
    """`easycadcam` runs the GUI's commands."""

    def test_check_layers(self) -> None:
        """`check_layers` checks the directory it is given."""
        done: subprocess.CompletedProcess[str] = run(
            "-m", "easycadcam", "check_layers", str(EXAMPLE_TREE)
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_drive_usage(self) -> None:
        """`drive` reaches the MCP client, which shows its usage."""
        done: subprocess.CompletedProcess[str] = run(
            "-m", "easycadcam", "drive", "--help"
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("MCP server", done.stdout)

    def test_diagram_usage(self) -> None:
        """`diagram` reaches the diagram editor, which refuses a file
        not named `NAME.diagram.toml` with its usage (`T.ge~4` #S4)."""
        done: subprocess.CompletedProcess[str] = run(
            "-m", "easycadcam", "diagram", "notes.txt"
        )
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("NAME.diagram.toml", done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_launchers(self) -> None:
        """`easycadcam.py` and `layeredtree.py`, run as files from
        anywhere, start `easycadcam` (`T.g~6` #m27, #m28)."""
        name: str
        for name in ("easycadcam.py", "layeredtree.py"):
            with self.subTest(name=name):
                launcher: Path = TOP / name
                self.assertTrue(launcher.stat().st_mode & 0o100)
                self.assertTrue(
                    launcher.read_text(encoding="utf-8").startswith(
                        "#!/usr/bin/env python3\n"
                    )
                )
                done: subprocess.CompletedProcess[str] = subprocess.run(
                    [sys.executable, str(launcher), "--help"],
                    capture_output=True,
                    text=True,
                    check=False,
                    cwd=TOP.parent,
                    timeout=120,
                )
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("usage: easycadcam", done.stdout)

    def test_alone_says_how(self) -> None:
        """A command module run alone says how to run it."""
        done: subprocess.CompletedProcess[str] = run(
            "-m", "layeredtree.check_layers"
        )
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("python3 -m APPLICATION COMMAND", done.stderr)


if __name__ == "__main__":
    unittest.main()
