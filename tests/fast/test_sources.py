"""Tests for `overlay_tree_gui.sources`: followed shops, fetched locally."""

import tempfile
import unittest
import zipfile
from pathlib import Path

from overlay_tree_gui import sources
from overlay_tree_gui.overrides import override
from scraftcam.program.shops import is_read_only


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

    def test_directory(self) -> None:
        """A directory is copied, and copied afresh on [Update]."""
        origin: Path = self.top / "origin"
        self.make_shop(origin, "x = 1\n")
        shop: Path = sources.fetch(str(origin), self.cache)
        self.assertEqual((shop / "tools" / "a.toml").read_text(), "x = 1\n")
        (origin / "tools" / "a.toml").write_text("x = 2\n")
        sources.fetch(str(origin), self.cache)
        self.assertEqual((shop / "tools" / "a.toml").read_text(), "x = 2\n")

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

    def test_archive(self) -> None:
        """A `.zip` with its own top directory is unpacked; a member
        that leaves it is refused."""
        made: Path = self.top / "made" / "theirs"
        self.make_shop(made, "x = 1\n")
        archive: Path = self.top / "theirs.zip"
        with zipfile.ZipFile(archive, "w") as packed:
            for path in made.rglob("*"):
                packed.write(path, path.relative_to(made.parent))
        shop: Path = sources.fetch(str(archive), self.cache)
        self.assertEqual(shop.name, "theirs")
        self.assertTrue((shop / "tools" / "a.toml").is_file())

        bad: Path = self.top / "bad.zip"
        with zipfile.ZipFile(bad, "w") as packed:
            packed.writestr("../escape.toml", "x = 1\n")
        with self.assertRaises(sources.SourcesError):
            sources.fetch(str(bad), self.cache)

    def test_cache_is_read_only(self) -> None:
        """A fetched shop may not be changed."""
        self.assertTrue(is_read_only(sources.cache_of("x") / "shop.toml"))


if __name__ == "__main__":
    unittest.main()
