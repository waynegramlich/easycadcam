"""The layered tree GUI on its own example tree (`T.g~6` #S7, #j31).

The example is an application of its own (`identity.use()`), so it
runs in a process of its own, with a scratch home whose packages are
the example's own, already fetched by these tests.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# The project's top, where `python3 -m` runs.
TOP: Path = Path(__file__).resolve().parents[2]

# The packages already fetched, shared with the example.
PACKAGES: Path = Path.home() / ".tree_example" / "packages"


# Function `check_example()`:
def check_example(home: Path) -> dict[str, object]:
    """Run `python3 -m layeredtree.example --check` in `home`.

    Arguments:
    * `home` (`Path`): The scratch home.

    Returns:
    * (`dict[str, object]`): What it printed.
    """
    environment: dict[str, str] = {
        **os.environ,
        "HOME": str(home),
        "QT_QPA_PLATFORM": "offscreen",
    }
    done: subprocess.CompletedProcess[str] = subprocess.run(
        [sys.executable, "-m", "layeredtree.example", "--check"],
        cwd=TOP,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if done.returncode != 0:
        raise AssertionError(done.stderr)
    report: object = json.loads(done.stdout.splitlines()[-1])
    assert isinstance(report, dict)
    return report


@unittest.skipUnless(PACKAGES.is_dir(), "no packages fetched yet")
class ExampleTreeTest(unittest.TestCase):
    """The GUI shows the example with no `easycadcam` at all."""

    def test_runs_alone(self) -> None:
        """The tree, the Guide's pages, and no module of `easycadcam`."""
        with tempfile.TemporaryDirectory() as temporary:
            home: Path = Path(temporary)
            (home / ".tree_example").mkdir()
            (home / ".tree_example" / "packages").symlink_to(PACKAGES)
            report: dict[str, object] = check_example(home)
        self.assertEqual(report["easycadcam"], [])
        self.assertEqual(report["message"], "")
        self.assertEqual(report["launched"], [])  # #j94.
        # A first start: only `layeredtree`'s guide (`T.ge~4` #m92).
        self.assertEqual(report["view"], "Documentation")
        first: object = report["first"]
        assert isinstance(first, list)
        self.assertIn(
            "Example tree (source tree, all hidden by the view)", first
        )
        self.assertIn("gui_guide (source pages)", first)
        self.assertNotIn("apple (food)", first)

        # Everything.
        labels: object = report["labels"]
        assert isinstance(labels, list)
        label: str
        for label in (
            "Example tree (source tree)",
            "fruit (food group)",  # Its `SCHEMA.toml` (`T.g~6` #S4).
            "apple (food)",
            "carrot (food)",
            "guide (source pages)",
            "Using the Tree",
            "gui_guide (source pages)",
            "Trees: Hierarchical Data Collections",  # The frozen guide's.
        ):
            self.assertIn(label, labels)

        # No shop words in the GUI's own text (#j90).
        text: object = report["text"]
        assert isinstance(text, list)
        self.assertIn("Add Tree", text)
        shown: str
        for shown in [*labels, *text]:
            self.assertNotIn("shop", str(shown).lower(), shown)


if __name__ == "__main__":
    unittest.main()
