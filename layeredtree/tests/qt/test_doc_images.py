"""A page's images in the viewer (`T.ge~4` #o64): each shown once,
whatever its text.  Qt's Markdown reader put an image in once per
piece of its text (a line break, a code span, emphasis)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from PySide6.QtGui import QTextBlock, QTextDocument, QTextFragment

from layeredtree.gui.doc_viewer import DocBrowser
from layeredtree.overrides import override
from layeredtree.tests import qt_app

# A drawing of the guide's, shown by the pages below.
DRAWING: Path = (
    Path(__file__).resolve().parents[2]
    / "guide"
    / "using"
    / "diagrams"
    / "layers.svg"
)


# Function `image_count()`:
def image_count(document: QTextDocument) -> int:
    """Count the images a document holds.

    Arguments:
    * `document` (`QTextDocument`): The page as laid out.

    Returns:
    * (`int`): How many image characters it has.
    """
    # Each image is one character; Qt may join like ones into one
    # fragment.
    count: int = 0
    block: QTextBlock = document.begin()
    while block.isValid():
        fragments: QTextBlock.iterator = block.begin()
        while not fragments.atEnd():
            fragment: QTextFragment = fragments.fragment()
            if fragment.charFormat().isImageFormat():
                count += fragment.length()
            fragments += 1
        block = block.next()
    return count


class DocImagesTest(unittest.TestCase):
    """Pages whose image texts Qt split, in a browser."""

    @override
    def setUp(self) -> None:
        """A scratch directory holding the drawing, and a browser."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)
        shutil.copy(DRAWING, self.place / "layers.svg")
        self.browser: DocBrowser = DocBrowser()
        self.addCleanup(self.browser.deleteLater)
        self.browser.notes_shown = False

    def shown(self, text: str) -> int:
        """Show a page and count its images.

        Arguments:
        * `text` (`str`): The page's Markdown.

        Returns:
        * (`int`): The images shown.
        """
        page: Path = self.place / "page.md"
        page.write_text(text, encoding="utf-8")
        self.browser.show_file(page)
        qt_app.process_events()
        return image_count(self.browser.document())

    def test_one_line(self) -> None:
        """A plain one-line text: one image (as before)."""
        self.assertEqual(self.shown("# Page\n\n![Layers](layers.svg)\n"), 1)

    def test_two_lines(self) -> None:
        """A text broken over two lines (the guide's `trees.md`)."""
        self.assertEqual(
            self.shown("# Page\n\n![Layers, each\na top node](layers.svg)\n"),
            1,
        )

    def test_code_and_emphasis(self) -> None:
        """A text with a code span and emphasis."""
        self.assertEqual(
            self.shown("# Page\n\n![The `tree` is *one*](layers.svg)\n"), 1
        )

    def test_two_images(self) -> None:
        """Two images in one page, each once."""
        self.assertEqual(
            self.shown(
                "# Page\n\n![One\ntwo](layers.svg)\n\n"
                "Text.\n\n![Three `four`](layers.svg)\n"
            ),
            2,
        )


if __name__ == "__main__":
    unittest.main()
