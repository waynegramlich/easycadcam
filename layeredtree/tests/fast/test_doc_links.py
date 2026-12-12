"""Tests of a page's links rewritten (`layeredtree.doc_links`) and
the PyPI copy of a front page (`layeredtree.release.pypi_copy()`,
`T.ge~4` #o25)."""

import unittest

from layeredtree import doc_links, release

# A front page in `easycadcam/`, its links relative.
FRONT: str = """# Front

[Brief](../layeredtree/guide/README.md#start), [here](notes.md "t"),
![drawing](diagrams/a.svg), [site](https://example.com/x.md),
[anchor](#front), `[code](x.md)`
"""


class DocLinksTest(unittest.TestCase):
    """The links of a page."""

    def test_from_top(self) -> None:
        """A relative target becomes a path from the top."""
        self.assertEqual(
            doc_links.from_top("easycadcam", "../layeredtree/a.md#b"),
            "layeredtree/a.md#b",
        )
        self.assertEqual(doc_links.from_top("", "a/./b.md"), "a/b.md")

    def test_above_the_top(self) -> None:
        """A link above the repository's top is refused (#o09a)."""
        with self.assertRaises(ValueError):
            doc_links.from_top("easycadcam", "../../outside.md")

    def test_rewrite(self) -> None:
        """Only relative links are rewritten, the rest kept."""

        # Each target marked as a link's or an image's.
        def mark(target: str, image: bool) -> str:
            return ("I:" if image else "L:") + target

        text: str
        found: list[str]
        text, found = doc_links.rewrite(FRONT, mark)
        self.assertEqual(
            found,
            [
                "../layeredtree/guide/README.md#start",
                "notes.md",
                "diagrams/a.svg",
                "x.md",
            ],
        )
        self.assertIn('[here](L:notes.md "t")', text)
        self.assertIn("![drawing](I:diagrams/a.svg)", text)
        self.assertIn("(https://example.com/x.md)", text)
        self.assertIn("[anchor](#front)", text)


class PypiCopyTest(unittest.TestCase):
    """The PyPI copy: complete URLs to the release's tag."""

    def test_links(self) -> None:
        """Pages by `blob/`, images by `raw/`, fragments kept."""
        copy: str
        paths: list[str]
        copy, paths = release.pypi_copy(
            FRONT, "easycadcam", "https://example.org/r/", "1.2.3"
        )
        self.assertIn(
            "(https://example.org/r/blob/v1.2.3/"
            "layeredtree/guide/README.md#start)",
            copy,
        )
        self.assertIn(
            "(https://example.org/r/raw/v1.2.3/easycadcam/diagrams/a.svg)",
            copy,
        )
        self.assertIn("layeredtree/guide/README.md", paths)
        self.assertNotIn("](../", copy)


if __name__ == "__main__":
    unittest.main()
