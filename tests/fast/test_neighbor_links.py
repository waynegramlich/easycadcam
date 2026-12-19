"""Tests of `layeredtree.neighbor_links` and `neighbor_pages`: links
from one source's pages to another's (`T.d~3` #S1, #S2)."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import (
    doc_check,
    docs_html,
    neighbor_links,
    neighbor_pages,
)
from layeredtree.overrides import override

URL: str = "https://example.com/lt/guide"
NEIGHBORS: dict[str, str] = {"LT": URL, "IN": f"{URL}/inner"}


class TargetTest(unittest.TestCase):
    """One link's target, short and long."""

    def test_both_ways(self) -> None:
        """Each short form, its long form, and back."""
        for short, long in (
            ("/LT/a/b.md", f"{URL}/a/b.md"),
            ("/LT/a.md#x-y", f"{URL}/a.md#x-y"),
            ("/LT", URL),
            ("/LT/", f"{URL}/"),
            ("/LT#top", f"{URL}#top"),
            ("/IN/c.md", f"{URL}/inner/c.md"),
        ):
            with self.subTest(short=short):
                self.assertEqual(
                    neighbor_links.long_target(short, NEIGHBORS), long
                )
                self.assertEqual(
                    neighbor_links.short_target(long, NEIGHBORS), short
                )

    def test_others_kept(self) -> None:
        """Other links, and unknown names, are left as written."""
        for target in (
            "a.md",
            "../LT/a.md",
            "#LT",
            "/XX/a.md",
            "/LTX/a.md",
            "https://example.com/lt/guidebook/a.md",
            "https://example.com/",
        ):
            with self.subTest(target=target):
                self.assertEqual(
                    neighbor_links.long_target(target, NEIGHBORS), target
                )
                self.assertEqual(
                    neighbor_links.short_target(target, NEIGHBORS), target
                )


class TextTest(unittest.TestCase):
    """A whole page's links."""

    def test_round_trip(self) -> None:
        """Links are changed where they are links, code is not, and
        the page comes back byte for byte."""
        page: str = (
            "See [a](/LT/a.md) and [b]( </LT/b.md> ) `[c](/LT/c.md)`\r\n"
            '[a link over\nlines](/LT/d.md#h "T")\n'
            "```` md\n[e](/LT/e.md)\n```\n[f](/LT/f.md)\n````\n"
            "[g](/LT/g.md)\n\n[ref]: /LT/r.md\nno end"
        )
        long: str = neighbor_links.lengthen(page, NEIGHBORS)
        for name in ("a", "b", "r", "g", "d"):
            self.assertIn(f"{URL}/{name}.md", long)
        for name in ("c", "e", "f"):
            self.assertIn(f"[{name}](/LT/{name}.md)", long)
        self.assertEqual(neighbor_links.shorten(long, NEIGHBORS), page)
        self.assertEqual(neighbor_links.lengthen(long, NEIGHBORS), long)

    def test_published_in(self) -> None:
        """What is wrong in a `SOURCE.toml` is said."""
        good: neighbor_links.Published = neighbor_links.published_in(
            {"url": f"{URL}/", "neighbors": {"LT": URL}}
        )
        self.assertEqual(good.url, URL)
        self.assertEqual(good.neighbors, {"LT": URL})
        wrong: tuple[dict[str, object], ...] = (
            {"url": "guide"},
            {"url": 3},
            {"neighbors": "LT"},
            {"neighbors": {"L T": URL}},
            {"neighbors": {"LT": "guide"}},
        )
        for bad in wrong:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                neighbor_links.published_in(bad)


class PagesTest(unittest.TestCase):
    """Two sources on disk, one linking to the other."""

    @override
    def setUp(self) -> None:
        """`mine`, whose front page is above it, and `theirs`."""
        # pylint: disable-next=consider-using-with
        top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.top: Path = top.resolve()
        self.mine: Path = self.top / "mine" / "guide"
        self.theirs: Path = self.top / "far" / "theirs"
        (self.mine / "deep").mkdir(parents=True)
        self.theirs.mkdir(parents=True)
        (self.mine / "SOURCE.toml").write_text(
            'format = "1.2"\nflavor = "guide"\n'
            f'[neighbors]\nLT = "{URL}"\nGONE = "https://example.com/gone"\n'
        )
        (self.mine / "SCHEMA.toml").write_text(
            '[sections]\ntree = "../README.md"\n'
        )
        (self.theirs / "SOURCE.toml").write_text(
            f'format = "1.2"\nflavor = "guide"\nurl = "{URL}"\n'
        )
        (self.theirs / "a b.md").write_text("# A\n\n## Far Away\n")
        self.front: Path = self.top / "mine" / "README.md"
        self.page: Path = self.mine / "deep" / "page.md"
        for page in (self.front, self.page, self.mine / "README.md"):
            page.write_text("# Page\n\n[a](/LT/a%20b.md)\n")
        self.addCleanup(neighbor_pages.show_sources, [])
        neighbor_pages.show_sources([self.theirs])

    def test_source_of(self) -> None:
        """A page's source, its front page's, and none."""
        self.assertEqual(neighbor_links.source_of(self.page), self.mine)
        self.assertEqual(neighbor_links.source_of(self.front), self.mine)
        other: Path = self.top / "mine" / "OTHER.md"
        self.assertIsNone(neighbor_links.source_of(other))
        self.assertEqual(neighbor_links.neighbors_of(other), {})

    def test_published(self) -> None:
        """A source with no `SOURCE.toml`, or a bad one, says nothing;
        a schema that is bad names no front page."""
        nothing: neighbor_links.Published = neighbor_links.Published()
        self.assertEqual(neighbor_links.published(self.top), nothing)
        (self.theirs / "SOURCE.toml").write_text("url = ")
        self.assertEqual(neighbor_links.published(self.theirs), nothing)
        self.assertIsNone(neighbor_links.front_page(self.theirs))
        (self.theirs / "SCHEMA.toml").write_text("sections = 3\n")
        self.assertIsNone(neighbor_links.front_page(self.theirs))

    def test_find(self) -> None:
        """A link's place, in both forms, and why it has none."""
        for target in ("/LT/a%20b.md#far-away", f"{URL}/a%20b.md#far-away"):
            with self.subTest(target=target):
                place: neighbor_pages.Place | None = neighbor_pages.find(
                    target, self.page
                )
                assert place is not None
                self.assertEqual(place.file, self.theirs / "a b.md")
                self.assertEqual(place.top, self.theirs)
                self.assertEqual(place.anchor, "far-away")
                self.assertEqual(place.url, f"{URL}/a%20b.md#far-away")
        self.assertIsNone(neighbor_pages.find("a.md", self.page))
        self.assertIsNone(
            neighbor_pages.find("https://example.com/x", self.page)
        )
        gone: neighbor_pages.Place | None = neighbor_pages.find(
            "/GONE/x.md", self.page
        )
        self.assertEqual(
            gone, neighbor_pages.Place("https://example.com/gone/x.md")
        )
        above: neighbor_pages.Place | None = neighbor_pages.find(
            "/LT/../secret.md", self.page
        )
        assert above is not None
        self.assertIsNone(above.file)
        self.assertIn("above", above.problem)

    def test_checked(self) -> None:
        """`doc_check` reports a page, a heading or a name that is
        missing; not a source that is not here, nor other addresses."""
        self.page.write_text(
            "# P\n\n[a](/LT/a%20b.md#far-away)\n[b](/LT/b.md)\n"
            f"[c](/LT/a%20b.md#no)\n[d](/XX/a.md)\n[e]({URL}/e.md)\n"
            "[f](/GONE/x.md)\n[g](https://example.com/g)\n"
        )
        self.assertEqual(
            [
                (problem.line, problem.message)
                for problem in doc_check.check([self.page])
            ],
            [
                (4, "`/LT/b.md`: no such file"),
                (5, "`/LT/a%20b.md#no`: no such heading"),
                (
                    6,
                    "`/XX/a.md`: no neighbor `XX` in its `SOURCE.toml`",
                ),
                (7, f"`{URL}/e.md`: no such file"),
            ],
        )

    def test_html(self) -> None:
        """The HTML made beside a page holds the long address; a link
        inside the source is made `.html` as before."""
        self.page.write_text("# P\n\n[a](/LT/a.md) [b](../README.md)\n")
        with mock.patch.object(docs_html, "TOPS", (self.mine,)):
            files: dict[Path, str] = docs_html.shop_html(self.mine)
        page: str = files[self.page.with_suffix(".html")]
        self.assertIn(f'href="{URL}/a.md"', page)
        self.assertIn('href="../README.html"', page)


if __name__ == "__main__":
    unittest.main()
