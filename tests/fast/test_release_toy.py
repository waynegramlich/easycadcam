"""The release's dry run on a toy package (`layeredtree.release`,
`T.t~5` #q20): before, only `easycadcam`'s release group, on its own
checkout, reached it.  The toy is a scratch git repository; its
documents are not remade (`stale_documents()` runs the application's
`docs_html`, which writes the application's own pages)."""

import dataclasses
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

from layeredtree import release
from layeredtree.overrides import override
from tests.scratch_dir import ScratchDirTest

# The toy's `pyproject.toml`.
PYPROJECT: str = """\
[build-system]
requires = ["setuptools"]
build-backend = "setuptools.build_meta"

[project]
name = "toy"
dynamic = ["version"]
readme = "README.md"

[project.urls]
Homepage = "https://example.invalid/toy"

[tool.setuptools]
packages = ["toy"]

[tool.setuptools.dynamic]
version = { attr = "toy.__version__" }
"""

# The toy's front page: a page link and an image link.
README: str = """\
# Toy

See [the guide](docs/guide.md) and ![a picture](docs/picture.svg).
"""


class ToyReleaseTest(ScratchDirTest):
    """A toy package released in a scratch clone."""

    @override
    def setUp(self) -> None:
        """The toy, committed."""
        super().setUp()
        self.toy: Path = self.top / "toy"
        self.write("toy/pyproject.toml", PYPROJECT)
        self.write("toy/README.md", README)
        self.write("toy/docs/guide.md", "# Guide\n")
        self.write("toy/docs/picture.svg", "<svg/>\n")
        self.write("toy/toy/__init__.py", '__version__: str = "0.0.0"\n')
        release.git(self.toy, "init", "--quiet")
        release.git(self.toy, "add", "-A")
        release.git(
            self.toy, *release.GIT_USER, "commit", "--quiet", "-m", "Toy"
        )
        self.into: Path = self.top / "into"
        self.into.mkdir()

    def dry_run(self, *, worktree: bool) -> list[str]:
        """Return the toy's dry run's problems.

        Arguments:
        * `worktree` (`bool`): True to release its working tree.

        Returns:
        * (`list[str]`): The problems.
        """
        toy: object = dataclasses.replace(release.APP, project=self.toy)
        with (
            mock.patch.object(release, "APP", toy),
            mock.patch.object(release, "stale_documents", return_value=[]),
        ):
            return release.dry_run("1.2.3", self.into, worktree=worktree)

    def test_releases(self) -> None:
        """Released from `HEAD`: no problems; the version set; the
        PyPI copy's links complete, pages `blob/`, images `raw/`."""
        self.assertEqual(self.dry_run(worktree=False), [])
        repository: Path = self.into / "repository"
        self.assertIn(
            '"1.2.3"', (repository / "toy" / "__init__.py").read_text()
        )
        copy: str = (repository / release.PYPI_COPY).read_text()
        self.assertIn(
            "https://example.invalid/toy/blob/v1.2.3/docs/guide.md", copy
        )
        self.assertIn(
            "https://example.invalid/toy/raw/v1.2.3/docs/picture.svg", copy
        )
        log: str = release.git(repository, "log", "--format=%s")
        self.assertEqual(log.split("\n")[0], "Release 1.2.3")

    def test_worktree_and_broken_link(self) -> None:
        """The working tree is released as `git add -A` would commit
        it: a page linked but removed is a problem."""
        (self.toy / "docs" / "guide.md").unlink()
        self.write("toy/new.txt", "new\n")
        problems: list[str] = self.dry_run(worktree=True)
        self.assertIn(
            "`README.md` links to `docs/guide.md`, not in the release",
            problems,
        )
        self.assertTrue((self.into / "repository" / "new.txt").is_file())

    def test_wheel_checked(self) -> None:
        """A wheel holding a file the commit lacks is a problem."""
        real: Callable[[Path], tuple[dict[str, bytes], str]] = (
            release.wheel_files
        )

        # Function `padded()`:
        def padded(wheel: Path) -> tuple[dict[str, bytes], str]:
            """Return the wheel's files with one added."""
            files: dict[str, bytes]
            metadata: str
            files, metadata = real(wheel)
            return {**files, "toy/extra.py": b"x"}, metadata

        with mock.patch.object(release, "wheel_files", padded):
            problems: list[str] = self.dry_run(worktree=False)
        self.assertEqual(problems, ["the wheel adds `toy/extra.py`"])

    def test_version_module(self) -> None:
        """The version only from a `__version__` line."""
        # Read TOML, as `set_version()` takes it.
        project: dict[str, Any] = {
            "tool": {
                "setuptools": {"dynamic": {"version": {"attr": "toy.VERSION"}}}
            }
        }
        with self.assertRaises(ValueError):
            release.set_version(self.toy, project, "1.0")
        self.write("toy/toy/__init__.py", "VERSION = 1\n")
        project["tool"]["setuptools"]["dynamic"]["version"]["attr"] = (
            "toy.__version__"
        )
        with self.assertRaises(ValueError):
            release.set_version(self.toy, project, "1.0")

    def test_differences_found(self) -> None:
        """A package file added or changed by the build is named; the
        build's own files are not; a description that is not the PyPI
        copy, nor Markdown, is refused."""
        self.write("toy/same.txt", "same\n")
        found: list[str] = release.different_files(
            self.toy,
            {
                "same.txt": b"same\n",
                "added.txt": b"x",
                "README.md": b"changed",
                "toy.egg-info/PKG-INFO": b"x",
            },
            "wheel",
        )
        self.assertEqual(
            found,
            ["the wheel changes `README.md`", "the wheel adds `added.txt`"],
        )
        self.write(f"toy/{release.PYPI_COPY}", "# Toy\n")
        metadata: str = "Metadata-Version: 2.1\nName: toy\n\n# Other\n"
        self.assertEqual(
            release.description_problems(self.toy, metadata),
            [
                f"the description is not `{release.PYPI_COPY}`",
                "the description is not `text/markdown`",
            ],
        )

    def test_failed_git(self) -> None:
        """A git command that fails raises, saying what it said."""
        with self.assertRaises(subprocess.CalledProcessError):
            release.git(self.toy, "no-such-command")


class PartCopyTest(ScratchDirTest):
    """A part below its checkout's top, copied as a repository of its
    own, as the split will make it (`T.pr~6` #s93, #s97)."""

    @override
    def setUp(self) -> None:
        """A checkout `outer` holding the part `toy`, committed, then
        a file added to the part and one changed outside it."""
        super().setUp()
        self.outer: Path = self.top / "outer"
        self.write("outer/toy/a.txt", "a\n")
        self.write("outer/other.txt", "other\n")
        release.git(self.outer, "init", "--quiet")
        release.git(self.outer, "add", "-A")
        release.git(
            self.outer, *release.GIT_USER, "commit", "--quiet", "-m", "Toy"
        )
        self.write("outer/toy/new.txt", "new\n")
        self.into: Path = self.top / "into"
        self.into.mkdir()

    def files(self, repository: Path) -> list[str]:
        """Return the files committed in a scratch repository.

        Arguments:
        * `repository` (`Path`): The repository.

        Returns:
        * (`list[str]`): Its `HEAD`'s files, sorted.
        """
        return sorted(release.git(repository, "ls-files").split())

    def test_head(self) -> None:
        """`HEAD`'s files of the part, at the top: not the file added
        since, nor the checkout's other files."""
        repository: Path = release.scratch_copy(
            self.outer, self.into, worktree=False, part=Path("toy")
        )
        self.assertEqual(self.files(repository), ["a.txt"])

    def test_worktree(self) -> None:
        """The working tree's files of the part, at the top."""
        repository: Path = release.scratch_copy(
            self.outer, self.into, worktree=True, part=Path("toy")
        )
        self.assertEqual(self.files(repository), ["a.txt", "new.txt"])

    def test_whole(self) -> None:
        """No part: the whole checkout, in place."""
        repository: Path = release.scratch_copy(
            self.outer, self.into, worktree=True
        )
        self.assertEqual(
            self.files(repository), ["other.txt", "toy/a.txt", "toy/new.txt"]
        )

    def guest(self) -> None:
        """Make `toy` a guest, committed: a part that will split off,
        with a `pyproject.toml` of its own."""
        self.write("outer/toy/pyproject.toml", "")
        release.git(self.outer, "add", "-A")
        release.git(
            self.outer, *release.GIT_USER, "commit", "--quiet", "-m", "Guest"
        )

    def test_guest_left_out_of_head(self) -> None:
        """A guest is left out of the whole checkout's `HEAD` (`T.pr~6`
        #u15)."""
        self.guest()
        repository: Path = release.scratch_copy(
            self.outer, self.into, worktree=False
        )
        self.assertEqual(self.files(repository), ["other.txt"])
        self.assertFalse((repository / "toy").exists())

    def test_guest_left_out_of_worktree(self) -> None:
        """A guest is left out of the whole working tree (#u15)."""
        self.guest()
        repository: Path = release.scratch_copy(
            self.outer, self.into, worktree=True
        )
        self.assertEqual(self.files(repository), ["other.txt"])

    def test_guest_itself(self) -> None:
        """A guest copied as a part keeps everything, its own
        `pyproject.toml` included, its host having one too (#u15)."""
        self.write("outer/pyproject.toml", "")
        self.guest()
        repository: Path = release.scratch_copy(
            self.outer, self.into, worktree=True, part=Path("toy")
        )
        self.assertEqual(
            self.files(repository), ["a.txt", "new.txt", "pyproject.toml"]
        )

    def test_part_copy(self) -> None:
        """The application's part is found below its checkout."""
        toy: object = dataclasses.replace(
            release.APP, project=self.outer / "toy"
        )
        with mock.patch.object(release, "APP", toy):
            repository: Path = release.part_copy(self.into, worktree=True)
        self.assertEqual(self.files(repository), ["a.txt", "new.txt"])

    def test_checkout(self) -> None:
        """A part's checkout is the nearest of it and the directories
        above it with a `.git`; with none, the part itself."""
        part: Path = self.outer / "toy"
        self.assertEqual(
            dataclasses.replace(release.APP, project=part).checkout(),
            self.outer,
        )
        (part / ".git").mkdir()
        self.assertEqual(
            dataclasses.replace(release.APP, project=part).checkout(), part
        )
        alone: Path = self.top / "alone"
        alone.mkdir()
        if any((place / ".git").exists() for place in alone.parents):
            self.skipTest("the scratch directory is inside a checkout")
        self.assertEqual(
            dataclasses.replace(release.APP, project=alone).checkout(),
            alone,
        )
