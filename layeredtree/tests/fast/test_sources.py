"""Tests for `layeredtree.sources`: followed shops, fetched locally."""

import shutil
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from layeredtree import sources
from layeredtree.overrides import override
from layeredtree.tests.pat import ONLY_PAT, make_tree


class SourcesTest(unittest.TestCase):
    """`sources.toml`, a `git` source, an archive source."""

    @override
    def setUp(self) -> None:
        """A scratch directory, with a cache inside it."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)
        self.cache: Path = self.top / "cache"

    def make_shop(self, place: Path, text: str) -> None:
        """Write a one-tool shop."""
        (place / "tools").mkdir(parents=True)
        (place / "shop.toml").write_text('name = "Theirs"\n')
        (place / "tools" / "a.toml").write_text(text)

    def test_sources_file(self) -> None:
        """Written, then read back in order."""
        shop: Path = self.top / "mine"
        shop.mkdir()
        listed: list[sources.Source] = [
            sources.Source("One", "https://example.com/one.git"),
            sources.Source("Two", "/tmp/two.zip"),
        ]
        (shop / sources.SOURCES_FILE).write_text(sources.sources_text(listed))
        self.assertEqual(sources.read_sources(shop), listed)
        self.assertEqual(sources.read_sources(self.top), [])

    def test_github_archive_url(self) -> None:
        """A GitHub repository is fetched as its archive; other URLs
        as they are."""
        for given in (
            "https://github.com/someone/shop",
            "https://github.com/someone/shop.git",
            "https://github.com/someone/shop/",
        ):
            self.assertEqual(
                sources.archive_url(given),
                "https://github.com/someone/shop/archive/HEAD.tar.gz",
            )
        self.assertEqual(
            sources.archive_url("https://example.com/a.zip"),
            "https://example.com/a.zip",
        )


class FetchTest(unittest.TestCase):
    """Fetching Pat's tree (`layeredtree.tests.pat`) into a cache."""

    @override
    def setUp(self) -> None:
        """Pat's tree in a scratch directory, and an empty cache."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)
        self.tree: Path = make_tree(self.top / "made" / "pat_tree")
        self.cache: Path = self.top / "cache"

    def test_directory(self) -> None:
        """A local directory holding a layer, fetched by copying."""
        fetched: Path = sources.fetch(str(self.tree), self.cache, "directory")
        self.assertTrue((fetched / "fruit" / f"{ONLY_PAT}.md").is_file())
        self.assertTrue(fetched.is_relative_to(self.cache))

    def test_archives(self) -> None:
        """A `.zip` and a `.tar.gz` with their own top directory are
        unpacked; a member that would leave it is refused."""
        zipped: Path = self.top / "pat.zip"
        with zipfile.ZipFile(zipped, "w") as packed:
            path: Path
            for path in self.tree.rglob("*"):
                packed.write(path, path.relative_to(self.tree.parent))
        fetched: Path = sources.fetch(str(zipped), self.cache)
        self.assertTrue((fetched / "fruit" / "apple.md").is_file())

        tarred: Path = self.top / "pat.tar.gz"
        with tarfile.open(tarred, "w:gz") as packed:
            packed.add(self.tree, arcname=self.tree.name)
        fetched = sources.fetch(str(tarred), self.top / "cache2")
        self.assertTrue((fetched / "fruit" / "apple.md").is_file())

        # A whole layer, but one member leaving it: refused for that.
        bad: Path = self.top / "bad.zip"
        shutil.copy(zipped, bad)
        with zipfile.ZipFile(bad, "a") as packed:
            packed.writestr("../escape.md", "# Out\n")
        with self.assertRaisesRegex(sources.SourcesError, "leaves it"):
            sources.fetch(str(bad), self.top / "cache3")

    def test_no_layer(self) -> None:
        """A directory holding no layer is refused."""
        empty: Path = self.top / "empty"
        empty.mkdir()
        with self.assertRaises(sources.SourcesError):
            sources.fetch(str(empty), self.cache, "directory")


if __name__ == "__main__":
    unittest.main()
