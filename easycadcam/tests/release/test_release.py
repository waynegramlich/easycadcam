"""Tests of the release's dry run (`layeredtree.release`, `T.ge~4`
#o25): the working tree would release, and each check finds what it
is for."""

import tempfile
import unittest
from pathlib import Path

# Imported first, to name the application.
import easycadcam  # noqa: F401  # pylint: disable=unused-import
from layeredtree import release


class DryRunTest(unittest.TestCase):
    """A release made in a scratch clone, never published."""

    def test_working_tree_releases(self) -> None:
        """The working tree, as `git add -A` would commit it, releases
        with no problem."""
        with tempfile.TemporaryDirectory() as into:
            self.assertEqual(
                release.dry_run("0.0.1", Path(into), worktree=True), []
            )

    def test_missing_link(self) -> None:
        """A link to a file not in the release is a problem."""
        with tempfile.TemporaryDirectory() as into:
            repository: Path = release.scratch_copy(
                release.APP.project, Path(into), worktree=True
            )
            readme: Path = repository / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8") + "\n[gone](gone.md)\n",
                encoding="utf-8",
            )
            problems: list[str] = release.release_commit(repository, "0.0.1")
            self.assertEqual(
                problems,
                ["`README.md` links to `gone.md`, not in the release"],
            )

    def test_changed_file(self) -> None:
        """A packaged file that is not the commit's is a problem."""
        with tempfile.TemporaryDirectory() as into:
            top: Path = Path(into)
            (top / "a.txt").write_bytes(b"one")
            self.assertEqual(
                release.different_files(
                    top,
                    {"a.txt": b"two", "b.txt": b"", "x.dist-info/RECORD": b""},
                    "wheel",
                ),
                ["the wheel changes `a.txt`", "the wheel adds `b.txt`"],
            )

    def test_description(self) -> None:
        """A description that is not the PyPI copy is a problem."""
        with tempfile.TemporaryDirectory() as into:
            top: Path = Path(into)
            (top / release.PYPI_COPY).write_text("# Copy\n", encoding="utf-8")
            metadata: str = (
                "Metadata-Version: 2.4\nName: x\n"
                "Description-Content-Type: text/markdown\n\n# Other\n"
            )
            self.assertEqual(
                release.description_problems(top, metadata),
                [f"the description is not `{release.PYPI_COPY}`"],
            )


if __name__ == "__main__":
    unittest.main()
