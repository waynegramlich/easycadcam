"""Tests for `layeredtree.sources`: followed shops, fetched locally."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import sources
from layeredtree.overrides import override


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


if __name__ == "__main__":
    unittest.main()
