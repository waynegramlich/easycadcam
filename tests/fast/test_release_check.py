"""The daily release check's pieces (`T.pr~6` #S6); the whole check
runs every day (`python3 -m layeredtree.example release_check`)."""

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import layeredtree
from layeredtree import release_check


# Function `write()`:
def write(path: Path, text: str = "") -> None:
    """Write a file, its directories first.

    Arguments:
    * `path` (`Path`): The file.
    * `text` (`str`): What it holds.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# Function `git()`:
def git(where: Path, *words: str) -> None:
    """Run `git` quietly in a directory.

    Arguments:
    * `where` (`Path`): The directory.
    * `words` (`str`): The command's words.
    """
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@localhost",
            *words,
        ],
        cwd=where,
        check=True,
        capture_output=True,
    )


class PiecesTest(unittest.TestCase):
    """The copies the check runs its tests from."""

    def test_tests_only(self) -> None:
        """The part without its package, launcher, `.git` or build
        leftovers; a directory of the package's name below the top
        stays."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch) / "repository"
            for name in (
                "toy/__init__.py",
                "toy.py",
                ".git/HEAD",
                "build/lib/x.py",
                "toy.egg-info/PKG-INFO",
                "tests/fast/test_a.py",
                "tests/toy/keep.txt",
                "tests/build/keep.txt",
                "README.md",
            ):
                write(top / name)
            copy: Path = release_check.tests_only(
                top, "toy", Path(scratch) / "bare"
            )
            self.assertEqual(
                sorted(
                    path.relative_to(copy).as_posix()
                    for path in copy.rglob("*")
                    if path.is_file()
                ),
                [
                    "README.md",
                    "tests/build/keep.txt",
                    "tests/fast/test_a.py",
                    "tests/toy/keep.txt",
                ],
            )

    def test_unzipped(self) -> None:
        """GitHub's `.zip`: everything inside `NAME-main/`, the
        launcher still executable."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch) / "repository"
            write(top / "toy.py", "#!/usr/bin/env python3\n")
            write(top / "README.md")
            (top / "toy.py").chmod(0o755)
            git(top, "init", "--quiet")
            git(top, "add", "-A")
            git(top, "commit", "--quiet", "-m", "x")
            log: Path = Path(scratch) / "log"
            unpacked: Path = release_check.unzipped(
                top, "toy", Path(scratch) / "zip", log
            )
            self.assertEqual(unpacked, Path(scratch) / "zip" / "toy-main")
            self.assertTrue((unpacked / "toy.py").stat().st_mode & 0o100)
            self.assertFalse((unpacked / "README.md").stat().st_mode & 0o100)
            self.assertIn("git archive", log.read_text(encoding="utf-8"))

    def test_run_fails(self) -> None:
        """A failing step raises, its output in the log."""
        with tempfile.TemporaryDirectory() as scratch:
            log: Path = Path(scratch) / "log"
            with self.assertRaises(subprocess.CalledProcessError):
                release_check.run(
                    ["git", "no-such-command"], Path(scratch), log
                )
            self.assertIn("no-such-command", log.read_text(encoding="utf-8"))

    def test_base_checkout(self) -> None:
        """`layeredtree`'s checkout, or why there is none."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            write(top / "layeredtree" / "__init__.py")
            fake: str = str(top / "layeredtree" / "__init__.py")
            with mock.patch.object(layeredtree, "__file__", fake):
                with self.assertRaisesRegex(
                    OSError, "not run from a checkout"
                ):
                    release_check.base_checkout()
                write(
                    top / "pyproject.toml", '[project]\nname = "easycadcam"\n'
                )
                with self.assertRaisesRegex(
                    OSError, "not run from a checkout"
                ):
                    release_check.base_checkout()
                write(
                    top / "pyproject.toml", '[project]\nname = "layeredtree"\n'
                )
                self.assertEqual(release_check.base_checkout(), top)


class MainTest(unittest.TestCase):
    """What the command says and returns."""

    def outcome(self, lines: list[str]) -> tuple[int, str]:
        """Run the command with the check's lines given.

        Arguments:
        * `lines` (`list[str]`): What the check returns.

        Returns:
        * (`tuple[int, str]`): Its exit status and what it printed.
        """
        printed: io.StringIO = io.StringIO()
        with (
            tempfile.TemporaryDirectory() as scratch,
            mock.patch.object(release_check, "check", return_value=lines),
            contextlib.redirect_stdout(printed),
        ):
            code: int = release_check.main(["--out", scratch])
            report: str = (
                Path(scratch) / "layeredtree" / "report.txt"
            ).read_text(encoding="utf-8")
        self.assertEqual(report, "\n".join(lines) + "\n")
        return code, printed.getvalue()

    def test_passed(self) -> None:
        """Every step passed, or skipped what can not run here: 0."""
        code: int
        printed: str
        code, printed = self.outcome(
            [
                "build: 5 s, OK (uv build)",
                "venv fast: 9 s, OK (skipped=1); skipped: why (1)",
                "zip lcnc: 1 s, not run: no LinuxCNC (3)",
            ]
        )
        self.assertEqual(code, 0)
        self.assertIn("venv fast", printed)

    def test_failed(self) -> None:
        """A failed group, or a failed build: 1."""
        self.assertEqual(
            self.outcome(["build: 5 s, OK", "pyz qt: 9 s, FAILED (errors=1)"])[
                0
            ],
            1,
        )
        self.assertEqual(self.outcome(["build: failed, why"])[0], 1)

    def test_default_groups(self) -> None:
        """`fast` and `qt` unless others are named."""
        with (
            tempfile.TemporaryDirectory() as scratch,
            mock.patch.object(
                release_check, "check", return_value=[]
            ) as check,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            release_check.main(["--out", scratch])
            self.assertEqual(check.call_args.args[1], ["fast", "qt"])
            self.assertFalse(check.call_args.kwargs["worktree"])
            release_check.main(
                ["--out", scratch, "--groups", "qt", "--worktree"]
            )
            self.assertEqual(check.call_args.args[1], ["qt"])
            self.assertTrue(check.call_args.kwargs["worktree"])

    def test_home(self) -> None:
        """Without `--out`, the files go to the part's home, outside
        any repository (#s85)."""
        with (
            tempfile.TemporaryDirectory() as scratch,
            mock.patch.object(Path, "home", return_value=Path(scratch)),
            mock.patch.object(release_check, "check", return_value=[]),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            release_check.main([])
            self.assertTrue(
                (
                    Path(scratch)
                    / ".tree_example"
                    / "release_check"
                    / "report.txt"
                ).is_file()
            )


if __name__ == "__main__":
    unittest.main()
