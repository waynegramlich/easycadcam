"""A page's diagrams as `<picture>` blocks
(`T.ge~4` #s36, #s37)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import doc_check, docs_html, pictures
from layeredtree.drawing import diagram_file
from layeredtree.drawing.diagram_file import Diagram, diagram_text

# A page with one image alone, one in a sentence, one in code.
PAGE: str = (
    "# Page\n\n"
    "![A tree,\nand its layers](trees.svg)\n\n"
    "See ![inline](trees.svg) here.\n\n"
    "```\n![code](trees.svg)\n```\n"
)

# The same, the image alone as a block.
BLOCK: str = (
    "# Page\n\n"
    "<picture>\n"
    '<!-- Written from ![LABEL](trees.svg): edit only alt="..." -->\n'
    '<source media="(prefers-color-scheme: dark)"'
    ' srcset="trees.dark.svg">\n'
    '<img alt="A tree, and its layers" src="trees.svg">\n'
    "</picture>\n\n"
    "See ![inline](trees.svg) here.\n\n"
    "```\n![code](trees.svg)\n```\n"
)


class WithPicturesTest(unittest.TestCase):
    """`with_pictures()`: there and back."""

    def test_there_and_back(self) -> None:
        """A dark drawing: the lone image a block, the others kept;
        none: the block an image again (its label on one line)."""
        self.assertEqual(pictures.with_pictures(PAGE, lambda _: True), BLOCK)
        self.assertEqual(
            pictures.with_pictures(BLOCK, lambda _: False),
            PAGE.replace("A tree,\nand", "A tree, and"),
        )

    def test_unchanged(self) -> None:
        """No dark drawing, or a block whose drawing has one: kept."""
        self.assertEqual(pictures.with_pictures(PAGE, lambda _: False), PAGE)
        self.assertEqual(pictures.with_pictures(BLOCK, lambda _: True), BLOCK)

    def test_label_escaped(self) -> None:
        """A label's quotes and `&` survive the trip."""
        page: str = '![Say "hi" & go](a.svg)\n'
        block: str = pictures.with_pictures(page, lambda _: True)
        self.assertIn('alt="Say &quot;hi&quot; &amp; go"', block)
        self.assertEqual(pictures.with_pictures(block, lambda _: False), page)

    def test_other_name(self) -> None:
        """Only the drawing asked about: another's name untouched."""
        asked: list[str] = []

        def has_dark(name: str) -> bool:
            """Note the name asked about."""
            asked.append(name)
            return True

        pictures.with_pictures(PAGE, has_dark)
        self.assertEqual(asked, ["trees"])


class GenerateTest(unittest.TestCase):
    """The pass after a save writes the page and its `.html`."""

    def test_generated(self) -> None:
        """A diagram: the page rewritten, its `.html` holding the
        block, both drawings made (`T.ge~4` #u35); the diagram gone:
        the page back as written."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            (top / "_diagrams").mkdir()
            source: Path = top / "_diagrams" / "trees.diagram.toml"
            source.write_text(diagram_text(Diagram()), encoding="utf-8")
            page: Path = top / "README.md"
            page.write_text(PAGE, encoding="utf-8")
            other: Path = top / "other.md"
            other.write_text(PAGE, encoding="utf-8")
            plain: Path = top / "plain.md"
            plain.write_text("# Plain\n", encoding="utf-8")
            files: dict[Path, str] = docs_html.generate(top).files
            self.assertIn(BLOCK.split("\n\n", 1)[1], files[page])
            self.assertEqual(files[other], BLOCK)
            self.assertNotIn(plain, files)
            self.assertIn(
                'srcset="trees.dark.svg"', files[page.with_suffix(".html")]
            )
            self.assertIn(top / "trees.dark.svg", files)
            self.assertIn(top / "trees.svg", files)

            # The diagram gone: the page as it was.
            page.write_text(BLOCK, encoding="utf-8")
            source.unlink()
            files = docs_html.generate(top).files
            self.assertIn("![A tree, and its layers](trees.svg)", files[page])
            self.assertNotIn(top / "trees.dark.svg", files)

    def test_unreadable_diagram(self) -> None:
        """A diagram that can not be read: no dark drawing assumed."""
        with tempfile.TemporaryDirectory() as scratch:
            place: Path = Path(scratch)
            (place / "_diagrams").mkdir()
            (place / "_diagrams" / "trees.diagram.toml").write_text(
                "not = [toml", encoding="utf-8"
            )
            self.assertFalse(pictures.dark_images(place)("trees"))
            self.assertFalse(pictures.dark_images(place)("missing"))


class SchemeImagesTest(unittest.TestCase):
    """`scheme_images()`: a block as one scheme's image, for the
    Preview (`T.ge~4` #s38)."""

    def test_both(self) -> None:
        """Light: `NAME.svg`; dark: `NAME.dark.svg`; the rest kept."""
        light: str = pictures.scheme_images(BLOCK, dark=False)
        dark: str = pictures.scheme_images(BLOCK, dark=True)
        self.assertIn("![A tree, and its layers](trees.svg)\n", light)
        self.assertIn("![A tree, and its layers](trees.dark.svg)\n", dark)
        self.assertNotIn("<picture>", light + dark)
        self.assertIn("See ![inline](trees.svg) here.", dark)

    def test_dark_source(self) -> None:
        """The dark drawing's source is the diagram's, as the light's."""
        self.assertEqual(
            diagram_file.source_path(Path("/n/a.dark.svg")),
            Path("/n/_diagrams/a.diagram.toml"),
        )


class MissingTest(unittest.TestCase):
    """`missing_diagrams()` (`T.ge~4` #s45c)."""

    def test_missing(self) -> None:
        """Only an image neither there nor drawn by a diagram, once."""
        with tempfile.TemporaryDirectory() as scratch:
            place: Path = Path(scratch)
            (place / "there.svg").write_text("", encoding="utf-8")
            (place / "_diagrams").mkdir()
            (place / "_diagrams" / "drawn.diagram.toml").write_text(
                "", encoding="utf-8"
            )
            text: str = (
                "![a](there.svg) ![b](drawn.svg) ![c](gone.svg)"
                " ![d](gone.dark.svg) ![e](other/x.svg)"
            )
            self.assertEqual(
                pictures.missing_diagrams(place / "page.md", text), ["gone"]
            )


class OwningPageTest(unittest.TestCase):
    """`owning_page()` (`T.ge~4` #u16b)."""

    def test_owner(self) -> None:
        """The page showing it (`README.md` first, then by name), else
        the `README.md`; none outside `_diagrams/` or with no page."""
        with tempfile.TemporaryDirectory() as scratch:
            place: Path = Path(scratch)
            (place / "_diagrams").mkdir()
            diagram: Path = place / "_diagrams" / "plan.diagram.toml"
            self.assertIsNone(pictures.owning_page(diagram))
            readme: Path = place / "README.md"
            readme.write_text("# Top\n", encoding="utf-8")
            (place / "other").mkdir()
            self.assertIsNone(
                pictures.owning_page(place / "other" / "x.diagram.toml")
            )
            self.assertEqual(pictures.owning_page(diagram), readme)
            (place / "b.md").write_text("![P](plan.svg)\n", "utf-8")
            (place / "a.md").write_text("![P](plan.dark.svg)\n", "utf-8")
            (place / "c.md").write_text("![P](planned.svg)\n", "utf-8")
            self.assertEqual(pictures.owning_page(diagram), place / "a.md")
            (place / "A.md").write_text("![P](plan.svg)\n", "utf-8")
            self.assertEqual(pictures.owning_page(diagram), place / "A.md")
            readme.write_text('<img alt="P" src="plan.svg">\n', "utf-8")
            self.assertEqual(pictures.owning_page(diagram), readme)


class CheckedTest(unittest.TestCase):
    """The page checker allows the block, and only it (#s37)."""

    def test_allowed(self) -> None:
        """The block: no problem; other HTML still one."""
        path: Path = Path("page.md")
        self.assertEqual(doc_check.syntax_problems(path, BLOCK), [])
        other: str = BLOCK.replace("<picture>", "<div>", 1)
        self.assertTrue(doc_check.syntax_problems(path, other))


if __name__ == "__main__":
    unittest.main()
