"""Tests of `layeredtree.link_filter`: links between sources, short in
one's files and long in git (`T.d~3` #S6)."""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import layeredtree
from layeredtree import link_filter
from layeredtree.overrides import override

URL: str = "https://example.com/lt"
SHORT: str = "# Page\n\n[v](/LT/v.md#far) `[c](/LT/c.md)`\n"
LONG: str = f"# Page\n\n[v]({URL}/v.md#far) `[c](/LT/c.md)`\n"


@unittest.skipUnless(shutil.which("git"), "git needed")
class LinkFilterTest(unittest.TestCase):
    """A scratch repository whose guide has a neighbor."""

    @override
    def setUp(self) -> None:
        """The repository, its filter not turned on."""
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch).resolve() / "one"
        (self.top / "guide").mkdir(parents=True)
        (self.top / "guide" / "SOURCE.toml").write_text(
            f'[neighbors]\nLT = "{URL}"\n'
        )
        (self.top / ".gitattributes").write_text("*.md filter=links\n")
        self.page: Path = self.top / "guide" / "page.md"
        self.page.write_text(SHORT)
        (self.top / "other.md").write_text(SHORT)  # In no source.
        self.git("init", "-q")

    def git(self, *arguments: str, top: Path | None = None) -> str:
        """Run git, as someone, finding this package."""
        package: Path = Path(str(layeredtree.__file__)).resolve().parents[1]
        return subprocess.run(
            [
                "git",
                *("-c", "user.name=t", "-c", "user.email=t@localhost"),
                *("-c", "commit.gpgsign=false"),
                *arguments,
            ],
            cwd=top or self.top,
            env={**os.environ, "PYTHONPATH": str(package)},
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    def turn_on(self) -> None:
        """Turn the filter on, as `setup_clone.sh` does."""
        for way in ("clean", "smudge"):
            self.git(
                "config",
                f"filter.links.{way}",
                f'"{sys.executable}" -m layeredtree.link_filter {way} %f',
            )

    def test_commit_and_checkout(self) -> None:
        """Long in the commit, short in the file before and after, and
        nothing to commit; a clone without the filter has it long."""
        self.turn_on()
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.assertEqual(self.git("show", "HEAD:guide/page.md"), LONG)
        self.assertEqual(self.git("show", "HEAD:other.md"), SHORT)
        self.assertEqual(self.page.read_text(), SHORT)
        self.page.unlink()
        self.git("checkout", "-q", "--", "guide/page.md")
        self.assertEqual(self.page.read_text(), SHORT)
        self.assertEqual(self.git("status", "--short"), "")
        self.assertEqual(link_filter.short_in_git(self.top, "HEAD"), [])
        other: Path = self.top.parent / "two"
        self.git("clone", "-q", str(self.top), str(other))
        self.assertEqual((other / "guide" / "page.md").read_text(), LONG)

    def test_check(self) -> None:
        """Short links staged without the filter are found."""
        self.git("add", "-A")
        self.assertEqual(link_filter.short_in_git(self.top), ["guide/page.md"])
        self.turn_on()
        self.git("add", "--renormalize", "-A")
        self.assertEqual(link_filter.short_in_git(self.top), [])

    def run_here(self, *arguments: str) -> tuple[int, str, str]:
        """Run the command at the repository's top; its status and
        what it printed."""
        out: io.StringIO = io.StringIO()
        err: io.StringIO = io.StringIO()
        with (
            contextlib.chdir(self.top),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            return link_filter.main(arguments), out.getvalue(), err.getvalue()

    def test_commands(self) -> None:
        """`check` names the pages and what to do; `shorten` changes
        only the pages with long links; anything else: the usage."""
        self.git("add", "-A")
        self.assertEqual(
            self.run_here("check"),
            (
                1,
                "guide/page.md: short links, broken on GitHub\n",
                link_filter.TURN_ON + "\n",
            ),
        )
        self.page.write_text(LONG)
        self.git("add", "-A")
        self.assertEqual(self.run_here("check"), (0, "", ""))
        (self.top / "other.md").write_text(LONG)  # In no source.
        self.assertEqual(self.run_here("shorten"), (0, "", ""))
        self.assertEqual(self.page.read_text(), SHORT)
        self.assertEqual((self.top / "other.md").read_text(), LONG)
        status: int
        err: str
        status, _out, err = self.run_here("nothing")
        self.assertEqual(status, 2)
        self.assertIn("clean|smudge", err)

    def test_gone_and_new(self) -> None:
        """A page deleted but still staged, and one not in the commit
        asked about, are passed over."""
        self.page.write_text(LONG)
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        (self.top / "guide" / "new.md").write_text(SHORT)
        self.git("add", "-A")
        self.assertEqual(link_filter.short_in_git(self.top, "HEAD"), [])
        self.assertEqual(link_filter.short_in_git(self.top), ["guide/new.md"])
        (self.top / "guide" / "new.md").unlink()
        self.assertEqual(link_filter.short_in_git(self.top), [])

    def test_bytes_kept(self) -> None:
        """Line ends are kept, and what is not UTF-8 is not touched."""
        page: Path = self.page
        crlf: bytes = SHORT.replace("\n", "\r\n").encode()
        long: bytes = link_filter.converted("clean", page, crlf)
        self.assertEqual(long, LONG.replace("\n", "\r\n").encode())
        self.assertEqual(link_filter.converted("smudge", page, long), crlf)
        self.assertEqual(
            link_filter.converted("clean", page, b"\xff(/LT/"), b"\xff(/LT/"
        )


if __name__ == "__main__":
    unittest.main()
