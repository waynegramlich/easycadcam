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


class OneLineImagesTest(unittest.TestCase):
    """Each image's text one plain line (`T.ge~4` #o64)."""

    def test_flattened(self) -> None:
        """Broken lines, code spans and emphasis go; the rest stays."""
        self.assertEqual(
            doc_links.one_line_images(
                "Text *kept*.\n\n![Layers, each\na `top` _node_ **here**]"
                "(diagrams/layers.svg)\n"
            ),
            "Text *kept*.\n\n![Layers, each a top node here]"
            "(diagrams/layers.svg)\n",
        )

    def test_words_kept(self) -> None:
        """An underscore inside a word is no emphasis."""
        self.assertEqual(
            doc_links.one_line_images("![my_shop.svg](my_shop.svg)"),
            "![my_shop.svg](my_shop.svg)",
        )

    def test_fenced_code(self) -> None:
        """An image written inside fenced code is left as written."""
        page: str = "```\n![a\n`b`](x.svg)\n```\n\n![c\nd](y.svg)\n"
        self.assertEqual(
            doc_links.one_line_images(page),
            "```\n![a\n`b`](x.svg)\n```\n\n![c d](y.svg)\n",
        )

    def test_plain_page(self) -> None:
        """A page with nothing to change comes back the same."""
        page: str = "# Title\n\n![One line](a.svg) and [a link](b.md).\n"
        self.assertEqual(doc_links.one_line_images(page), page)


if __name__ == "__main__":
    unittest.main()
