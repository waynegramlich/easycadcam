"""Tests of `git_hooks/setup_clone.sh`, which sets up a clone for one
side (`T.g~6` #m24, `T.pr~6` #s99)."""

import json
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

from layeredtree.overrides import override

# The script under test, in the top's `git_hooks/`.
SCRIPT: Path = (
    Path(__file__).resolve().parents[2] / "git_hooks" / "setup_clone.sh"
)


@unittest.skipUnless(
    shutil.which("git") and shutil.which("hg"), "git and hg needed"
)
class SetupCloneTest(unittest.TestCase):
    """A scratch repository set up as each side."""

    @override
    def setUp(self) -> None:
        """A fresh `git` repository to set up."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)
        subprocess.run(
            ["git", "init", "-q"], cwd=self.top, check=True
        )  # fmt: skip

    def setup(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        """Run the script in the scratch repository.

        Arguments:
        * `arguments` (`str`): The side and the port.

        Returns:
        * (`subprocess.CompletedProcess[str]`): How it ended.
        """
        return subprocess.run(
            ["sh", str(SCRIPT), *arguments],
            cwd=self.top,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_side_and_port(self) -> None:
        """`.clone.toml` and `.mcp.json` name the side and its port."""
        done: subprocess.CompletedProcess[str] = self.setup(
            "easycadcam", "8767"
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        with (self.top / ".clone.toml").open("rb") as file:
            clone: dict[str, object] = tomllib.load(file)
        self.assertEqual(clone["side"], "easycadcam")
        self.assertEqual(clone["port"], 8767)
        servers: dict[str, object] = json.loads(
            (self.top / ".mcp.json").read_text(encoding="utf-8")
        )["mcpServers"]
        self.assertEqual(
            servers,
            {
                "easycadcam": {
                    "type": "http",
                    "url": "http://127.0.0.1:8767/mcp",
                }
            },
        )
        self.assertTrue((self.top / ".hg").is_dir())
        way: str
        for way in ("clean", "smudge"):
            self.assertIn(
                f"layeredtree.link_filter {way} %f",
                (self.top / ".git" / "config").read_text(encoding="utf-8"),
            )

    def test_refused(self) -> None:
        """An unknown side or a port not a number: nothing written."""
        arguments: tuple[str, str]
        for arguments in (("other", "8766"), ("layeredtree", "87a6")):
            with self.subTest(arguments=arguments):
                done: subprocess.CompletedProcess[str] = self.setup(*arguments)
                self.assertEqual(done.returncode, 2)
                self.assertFalse((self.top / ".mcp.json").exists())
                self.assertFalse((self.top / ".clone.toml").exists())


if __name__ == "__main__":
    unittest.main()
