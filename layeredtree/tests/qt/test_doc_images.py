"""A page's images in the viewer (`T.ge~4` #o64): each shown once,
whatever its text.  Qt's Markdown reader put an image in once per
piece of its text (a line break, a code span, emphasis)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QHelpEvent,
    QImage,
    QTextBlock,
    QTextDocument,
    QTextFragment,
)
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QToolTip, QWidget

from layeredtree import page_locks
from layeredtree.gui import doc_viewer
from layeredtree.gui.doc_viewer import DocBrowser
from layeredtree.gui.theme import colors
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


class ImageCirclesTest(unittest.TestCase):
    """Each image's yellow circle (`T.ge~4` #o65a, #o67): always shown,
    a click chooses it, another lets it go."""

    @override
    def setUp(self) -> None:
        """A page with two drawings, in a browser of some size."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)
        shutil.copy(DRAWING, self.place / "layers.svg")
        shutil.copy(DRAWING, self.place / "other.svg")
        self.page: Path = self.place / "page.md"
        self.page.write_text(
            "# Page\n\n![Layers](layers.svg)\n\nText.\n\n"
            "![Other](other.svg)\n",
            encoding="utf-8",
        )
        self.browser: DocBrowser = DocBrowser()
        self.addCleanup(self.browser.deleteLater)
        self.browser.notes_shown = False
        self.browser.resize(700, 1400)
        self.browser.show()
        self.browser.show_file(self.page)
        qt_app.process_events()
        self.sent: list[int] = []
        self.browser.image_chosen.connect(self.chosen)

    def chosen(self) -> None:
        """Count the browser's `image_chosen` signals."""
        self.sent.append(self.browser.chosen_at)

    def click(self, point: QPointF) -> None:
        """Click the viewport, as the mouse does.

        Arguments:
        * `point` (`QPointF`): Where.
        """
        QTest.mouseClick(
            self.browser.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            point.toPoint(),
        )
        qt_app.process_events()

    def pixel(self, point: QPointF) -> str:
        """Return the colour drawn at a point of the viewport.

        Arguments:
        * `point` (`QPointF`): Where.

        Returns:
        * (`str`): Its colour, `#rrggbb`.
        """
        picture: QImage = self.browser.viewport().grab().toImage()
        ratio: float = picture.devicePixelRatio()
        return picture.pixelColor(
            round(point.x() * ratio), round(point.y() * ratio)
        ).name()

    def test_circles(self) -> None:
        """One circle per image, at its top left corner, in order."""
        circles: list[tuple[int, str, QRectF]] = self.browser.image_circles()
        self.assertEqual(
            [name for _at, name, _box in circles],
            ["layers.svg", "other.svg"],
        )
        first: QRectF = circles[0][2]
        second: QRectF = circles[1][2]
        self.assertLess(first.bottom(), second.top())
        self.assertLess(first.left(), 40.0)

    def test_choose(self) -> None:
        """A click on a circle chooses its image and fills the circle;
        a click on it again lets it go; a click elsewhere does not."""
        circles: list[tuple[int, str, QRectF]] = self.browser.image_circles()
        middle: QPointF = circles[1][2].center()
        self.assertNotEqual(self.pixel(middle), colors().handle)
        self.click(middle)
        self.assertEqual(self.browser.chosen_at, circles[1][0])
        self.assertEqual(self.browser.chosen_image(), self.place / "other.svg")
        self.assertEqual(self.pixel(middle), colors().handle)
        self.click(circles[1][2].center() + QPointF(200.0, 100.0))
        self.assertEqual(self.browser.chosen_at, circles[1][0])
        self.click(middle)
        self.assertEqual(self.browser.chosen_at, -1)
        self.assertIsNone(self.browser.chosen_image())
        self.assertEqual(self.sent, [circles[1][0], -1])

    def test_hollow(self) -> None:
        """Not chosen, the circle is drawn hollow: its ring yellow, its
        middle not."""
        box: QRectF = self.browser.image_circles()[0][2]
        picture: QImage = self.browser.viewport().grab().toImage()
        ratio: float = picture.devicePixelRatio()
        yellow: int = 0
        x: int
        y: int
        for x in range(round(box.left() * ratio), round(box.right() * ratio)):
            for y in range(
                round(box.top() * ratio), round(box.bottom() * ratio)
            ):
                colour: QColor = picture.pixelColor(x, y)
                yellow += colour.red() > 200 and colour.blue() < 120
        self.assertGreater(yellow, 4)
        self.assertNotEqual(self.pixel(box.center()), colors().handle)

    def test_tooltip(self) -> None:
        """Resting on a circle says what a click does."""
        middle: QPoint = self.browser.image_circles()[0][2].center().toPoint()
        viewport: QWidget = self.browser.viewport()
        QApplication.sendEvent(
            viewport,
            QHelpEvent(
                QEvent.Type.ToolTip, middle, viewport.mapToGlobal(middle)
            ),
        )
        self.assertEqual(QToolTip.text(), doc_viewer.CHOOSE_IMAGE)
        self.click(QPointF(middle))
        QApplication.sendEvent(
            viewport,
            QHelpEvent(
                QEvent.Type.ToolTip, middle, viewport.mapToGlobal(middle)
            ),
        )
        self.assertEqual(QToolTip.text(), doc_viewer.CHOSEN_IMAGE)
        QToolTip.hideText()

    def test_new_page(self) -> None:
        """Another page lets the image go."""
        self.click(self.browser.image_circles()[0][2].center())
        other: Path = self.place / "other.md"
        other.write_text("# Other\n", encoding="utf-8")
        self.browser.show_file(other)
        self.assertEqual(self.browser.chosen_at, -1)
        self.assertEqual(self.sent[-1], -1)


class EditDrawingTest(unittest.TestCase):
    """[Edit Drawing] (`T.ge~4` #o65a): the chosen image's source,
    greyed with why."""

    @override
    def setUp(self) -> None:
        """A page with a diagram (its source beside it) and a drawing
        with none, in a page tab whose links out are recorded."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)
        shutil.copy(DRAWING, self.place / "layers.svg")
        shutil.copy(
            DRAWING.with_name("layers.diagram.toml"),
            self.place / "layers.diagram.toml",
        )
        shutil.copy(DRAWING, self.place / "plain.svg")
        page: Path = self.place / "page.md"
        page.write_text(
            "# Page\n\n![Layers](layers.svg)\n\n![Plain](plain.svg)\n",
            encoding="utf-8",
        )
        self.view: doc_viewer.DocView = doc_viewer.DocView(page)
        self.addCleanup(self.view.deleteLater)
        self.view.resize(700, 1400)
        self.view.show()
        qt_app.process_events()
        self.opened: list[str] = []
        self.view.browser.leave = self.opened.append
        self.button: doc_viewer.DrawingButton = self.view.drawing_button
        self.places: list[int] = [
            at for at, _name, _box in self.view.browser.image_circles()
        ]

    def test_none_chosen(self) -> None:
        """No image chosen: greyed, saying how to choose one."""
        self.assertFalse(self.button.isEnabled())
        self.assertEqual(self.button.toolTip(), doc_viewer.NO_DRAWING_CHOSEN)

    def test_no_source(self) -> None:
        """A drawing made elsewhere: greyed, saying so."""
        self.view.browser.choose_image(self.places[1])
        self.assertFalse(self.button.isEnabled())
        self.assertIn("No source to edit: plain.svg", self.button.toolTip())

    def test_opens(self) -> None:
        """A diagram chosen: its source opened, as a link out is."""
        self.view.browser.choose_image(self.places[0])
        self.assertTrue(self.button.isEnabled())
        self.assertIn("layers.diagram.toml", self.button.toolTip())
        self.button.click()
        self.assertEqual(
            self.opened, [str(self.place / "layers.diagram.toml")]
        )

    def test_read_only(self) -> None:
        """A source that may not be changed: greyed, saying why."""
        page_locks.LOCKED_TREES[self.place] = "Read only: test"
        self.addCleanup(page_locks.LOCKED_TREES.pop, self.place)
        self.view.browser.choose_image(self.places[0])
        self.assertFalse(self.button.isEnabled())
        self.assertEqual(self.button.toolTip(), "Read only: test")
        self.button.click()
        self.button.ask()  # Even asked, it opens nothing.
        self.assertEqual(self.opened, [])

    def test_let_go(self) -> None:
        """Letting the image go greys it again."""
        self.view.browser.choose_image(self.places[0])
        self.view.browser.choose_image(self.places[0])
        self.assertFalse(self.button.isEnabled())


if __name__ == "__main__":
    unittest.main()
