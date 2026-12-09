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

    def test_alone_says_how(self) -> None:
        """A command module run alone says how to run it."""
        done: subprocess.CompletedProcess[str] = run(
            "-m", "layeredtree.check_layers"
        )
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("python3 -m APPLICATION COMMAND", done.stderr)


if __name__ == "__main__":
    unittest.main()
