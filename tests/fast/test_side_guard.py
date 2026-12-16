"""The commit guard: a clone changes only its own side (`T.g~6`
#m29, #m30), run on a scratch repository.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

# The guard, in the checkout's `git_hooks/`.
GUARD: Path = (
    Path(__file__).resolve().parents[2] / "git_hooks" / "side_guard.sh"
)


# Function `git()`:
def git(top: Path, *arguments: str) -> None:
    """Run git in a scratch repository, quietly.

    Arguments:
    * `top` (`Path`):
      The repository.
    * `arguments` (`str`):
      Git's arguments.
    """
    subprocess.run(
        ["git", "-C", str(top), *arguments], check=True, capture_output=True
    )


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class SideGuardTest(unittest.TestCase):
    """The guard refuses the other side's files, and says why."""

    def guard(self, side: str, paths: list[str], both: bool = False) -> str:
        """Stage files in a scratch clone of a side; run the guard.

        Arguments:
        * `side` (`str`):
          The clone's side ("" for no `.clone.toml`).
        * `paths` (`list[str]`):
          The files staged.
        * `both` (`bool`):
          Whether `BOTH=1` is set.

        Returns:
        * (`str`): "" when allowed, else what it said.
        """
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            git(top, "init", "-q")
            if side:
                (top / ".clone.toml").write_text(
                    f'side = "{side}"\nport = 1\n', encoding="utf-8"
                )
            path: str
            for path in paths:
                (top / path).parent.mkdir(parents=True, exist_ok=True)
                (top / path).write_text("x\n", encoding="utf-8")
                git(top, "add", path)
            environment: dict[str, str] = {
                key: value
                for key, value in os.environ.items()
                if key != "BOTH"
            }
            if both:
                environment["BOTH"] = "1"
            done: subprocess.CompletedProcess[str] = subprocess.run(
                ["sh", str(GUARD)],
                cwd=top,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            return "" if done.returncode == 0 else done.stderr

    def test_easycadcam_clone(self) -> None:
        """The application's clone: only its own directory (the
        top-level `README.md` is `layeredtree`'s, `T.pr~6` #s79b)."""
        self.assertEqual(
            self.guard("easycadcam", ["easycadcam/a.py", "easycadcam/b.md"]),
            "",
        )
        said: str = self.guard(
            "easycadcam",
            ["easycadcam/a.py", "layeredtree/b.py", "README.md", "TASKS/x"],
        )
        self.assertIn("layeredtree/b.py", said)
        self.assertIn("README.md", said)
        self.assertIn("TASKS/x", said)
        self.assertNotIn("easycadcam/a.py", said)

    def test_layeredtree_clone(self) -> None:
        """The base's clone: all but `easycadcam/`, unless `BOTH=1`."""
        self.assertEqual(
            self.guard(
                "layeredtree",
                ["layeredtree/a.py", "CLAUDE.md", "README.md", "TASKS/x"],
            ),
            "",
        )
        said: str = self.guard("layeredtree", ["easycadcam/a.py"])
        self.assertIn("easycadcam/a.py", said)
        self.assertIn("BOTH=1", said)
        self.assertEqual(
            self.guard("layeredtree", ["easycadcam/a.py"], both=True), ""
        )

    def test_no_clone_file(self) -> None:
        """No `.clone.toml`: nothing checked."""
        self.assertEqual(self.guard("", ["easycadcam/a.py", "x.py"]), "")


if __name__ == "__main__":
    unittest.main()
