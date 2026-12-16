"""A page's images in the viewer (`T.ge~4` #o64): each shown once,
whatever its text.  Qt's Markdown reader put an image in once per
piece of its text (a line break, a code span, emphasis)."""

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
from PySide6.QtWidgets import (
    QApplication,
    QLayout,
    QPushButton,
    QToolTip,
    QWidget,
)

from layeredtree import page_locks
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import doc_viewer, tree_preview, window, window_exposed
from layeredtree.gui.doc_viewer import DocBrowser
from layeredtree.gui.theme import colors
from layeredtree.overrides import override
from layeredtree.pictures import picture_block
from tests import FROZEN_GUIDE, qt_app

# A drawing of the frozen guide's, shown by the pages below.
DRAWING: Path = FROZEN_GUIDE / "using" / "layers.svg"
# Its diagram, in `_diagrams/` beside it (`T.ge~4` #s45a).
SOURCE: Path = FROZEN_GUIDE / "using" / "_diagrams" / "layers.diagram.toml"


# Function `copy_source()`:
def copy_source(place: Path, name: str) -> Path:
    """Copy the diagram into a page directory's `_diagrams/`.

    Arguments:
    * `place` (`Path`): The page's directory.
    * `name` (`str`): The drawing's name, without `.svg`.

    Returns:
    * (`Path`): The copy.
    """
    folder: Path = place / "_diagrams"
    folder.mkdir(exist_ok=True)
    return Path(shutil.copy(SOURCE, folder / f"{name}.diagram.toml"))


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


# Function `image_names()`:
def image_names(document: QTextDocument) -> list[str]:
    """Return the names of a laid out page's images, in order.

    Arguments:
    * `document` (`QTextDocument`): The page.

    Returns:
    * (`list[str]`): Each image's name, as the page names it.
    """
    found: list[str] = []
    block: QTextBlock = document.begin()
    while block.isValid():
        fragments: QTextBlock.iterator = block.begin()
        while not fragments.atEnd():
            fragment: QTextFragment = fragments.fragment()
            if fragment.charFormat().isImageFormat():
                found.append(fragment.charFormat().toImageFormat().name())
            fragments += 1
        block = block.next()
    return found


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
        # Two diagrams with their sources, and a drawing made
        # elsewhere (no source: its circle grey, #o79).
        name: str
        for name in ("layers", "other"):
            shutil.copy(DRAWING, self.place / f"{name}.svg")
            copy_source(self.place, name)
        shutil.copy(DRAWING, self.place / "plain.svg")
        self.page: Path = self.place / "page.md"
        self.page.write_text(
            "# Page\n\n![Layers](layers.svg)\n\nText.\n\n"
            "![Other](other.svg)\n\n![Plain](plain.svg)\n",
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
            ["layers.svg", "other.svg", "plain.svg"],
        )
        first: QRectF = circles[0][2]
        second: QRectF = circles[1][2]
        self.assertLess(first.bottom(), second.top())
        self.assertLess(first.left(), 40.0)

    def test_choose(self) -> None:
        """A click on a circle chooses its image and fills the circle;
        a click on it again keeps it; a click anywhere else lets it go
        (`T.ge~4` #o80)."""
        circles: list[tuple[int, str, QRectF]] = self.browser.image_circles()
        middle: QPointF = circles[1][2].center()
        self.assertNotEqual(self.pixel(middle), colors().handle)
        self.click(middle)
        self.assertEqual(self.browser.chosen_at, circles[1][0])
        self.assertEqual(self.browser.chosen_image(), self.place / "other.svg")
        self.assertEqual(self.pixel(middle), colors().handle)
        self.click(middle)
        self.assertEqual(self.browser.chosen_at, circles[1][0])
        self.click(circles[1][2].center() + QPointF(200.0, 100.0))
        self.assertEqual(self.browser.chosen_at, -1)
        self.assertIsNone(self.browser.chosen_image())
        self.assertNotEqual(self.pixel(middle), colors().handle)
        self.assertEqual(self.sent, [circles[1][0], -1])

        # Another's circle chooses it instead.
        self.click(middle)
        self.click(circles[0][2].center())
        self.assertEqual(self.browser.chosen_at, circles[0][0])

    def test_no_source(self) -> None:
        """A drawing with no source (`T.ge~4` #o79): its circle grey,
        never chosen, saying why; a click on it lets another go."""
        circles: list[tuple[int, str, QRectF]] = self.browser.image_circles()
        grey: QRectF = circles[2][2]
        self.assertFalse(self.browser.has_source("plain.svg"))
        self.assertTrue(self.browser.has_source("layers.svg"))
        self.assertGreater(self.ring(grey, colors().quiet), 4)
        self.assertEqual(self.ring(grey, colors().handle), 0)
        self.click(circles[0][2].center())
        self.click(grey.center())
        self.assertEqual(self.browser.chosen_at, -1)
        self.assertEqual(self.sent, [circles[0][0], -1])
        middle: QPoint = grey.center().toPoint()
        viewport: QWidget = self.browser.viewport()
        QApplication.sendEvent(
            viewport,
            QHelpEvent(
                QEvent.Type.ToolTip, middle, viewport.mapToGlobal(middle)
            ),
        )
        self.assertEqual(
            QToolTip.text(), doc_viewer.NO_SOURCE.format(name="plain.svg")
        )
        QToolTip.hideText()

    def test_source_made(self) -> None:
        """A source made later counts once the page is shown again."""
        self.assertFalse(self.browser.has_source("plain.svg"))
        copy_source(self.place, "plain")
        other: Path = self.place / "other.md"
        other.write_text("# Other\n", encoding="utf-8")
        self.browser.show_file(other)
        self.browser.show_file(self.page)
        self.assertTrue(self.browser.has_source("plain.svg"))

    def ring(self, box: QRectF, colour: str) -> int:
        """Count the pixels of a colour drawn in a circle's box.

        Arguments:
        * `box` (`QRectF`): The circle's box.
        * `colour` (`str`): The colour, `#rrggbb`.

        Returns:
        * (`int`): How many pixels have it.
        """
        picture: QImage = self.browser.viewport().grab().toImage()
        ratio: float = picture.devicePixelRatio()
        count: int = 0
        x: int
        y: int
        for x in range(round(box.left() * ratio), round(box.right() * ratio)):
            for y in range(
                round(box.top() * ratio), round(box.bottom() * ratio)
            ):
                count += picture.pixelColor(x, y).name() == colour
        return count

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


class EditButtonTest(unittest.TestCase):
    """The one [Edit]: WHAT (`T.ge~4` #o75-#o80): the page's Markdown,
    or the chosen image's source, saying which; greyed with why."""

    @override
    def setUp(self) -> None:
        """A page with a diagram (its source in `_diagrams/`) and a drawing
        with none, in a page tab whose edits and links out are
        recorded."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)
        shutil.copy(DRAWING, self.place / "layers.svg")
        copy_source(self.place, "layers")
        shutil.copy(DRAWING, self.place / "plain.svg")
        self.page: Path = self.place / "page.md"
        self.page.write_text(
            "# Page\n\n![Layers](layers.svg)\n\n![Plain](plain.svg)\n",
            encoding="utf-8",
        )
        self.view: doc_viewer.DocView = doc_viewer.DocView(self.page)
        self.addCleanup(self.view.deleteLater)
        self.view.resize(700, 1400)
        self.view.show()
        qt_app.process_events()
        self.opened: list[str] = []
        self.edited: list[str] = []
        self.view.browser.leave = self.opened.append
        self.view.edit.connect(self.edited.append)
        self.button: doc_viewer.EditButton = self.view.edit_button
        self.places: list[int] = [
            at for at, _name, _box in self.view.browser.image_circles()
        ]

    def test_markdown(self) -> None:
        """No image chosen: [Edit]: Markdown, the page."""
        self.assertEqual(self.button.what.text(), ": Markdown")
        self.assertTrue(self.button.isEnabled())
        self.assertIn("page.md", self.button.toolTip())
        self.button.click()
        self.assertEqual(self.edited, [str(self.page.resolve())])
        self.assertEqual(self.opened, [])

    def test_no_drawing_button(self) -> None:
        """[Edit Drawing] is gone: one [Edit] on the bar."""
        labels: list[str] = [
            button.text()
            for button in self.view.findChildren(QPushButton)
            if button.text().startswith("Edit")
        ]
        self.assertEqual(labels, ["Edit"])

    def test_no_source(self) -> None:
        """A drawing made elsewhere is never chosen: still Markdown."""
        self.view.browser.choose_image(self.places[1])
        self.assertEqual(self.view.browser.chosen_at, -1)
        self.assertEqual(self.button.what.text(), ": Markdown")

    def test_opens(self) -> None:
        """A diagram chosen: [Edit]: Diagram, its source opened as a
        link out is."""
        self.view.browser.choose_image(self.places[0])
        self.assertEqual(self.button.what.text(), ": Diagram")
        self.assertTrue(self.button.isEnabled())
        self.assertIn("layers.diagram.toml", self.button.toolTip())
        self.button.click()
        self.assertEqual(
            self.opened,
            [str(self.place / "_diagrams" / "layers.diagram.toml")],
        )
        self.assertEqual(self.edited, [])

    def test_read_only(self) -> None:
        """A source that may not be changed: still saying what,
        greyed, saying why."""
        page_locks.LOCKED_TREES[self.place] = "Read only: test"
        self.addCleanup(page_locks.LOCKED_TREES.pop, self.place)
        self.view.browser.choose_image(self.places[0])
        self.assertEqual(self.button.what.text(), ": Diagram")
        self.assertFalse(self.button.isEnabled())
        self.assertEqual(self.button.toolTip(), "Read only: test")
        self.button.click()
        self.button.ask()  # Even asked, it opens nothing.
        self.assertEqual(self.opened, [])

    def test_no_page(self) -> None:
        """No page shown: nothing to edit, an image chosen or not."""
        self.view.browser.choose_image(self.places[0])
        why: str = "No page here"

        def no_page() -> tuple[Path | None, str]:
            """Show no page."""
            return None, why

        button: doc_viewer.EditButton = doc_viewer.EditButton(
            self.view.browser, no_page
        )
        self.addCleanup(button.deleteLater)
        self.assertEqual(button.what.text(), ": Markdown")
        self.assertFalse(button.isEnabled())
        self.assertEqual(button.toolTip(), why)

    def test_let_go(self) -> None:
        """Letting the image go is Markdown again."""
        self.view.browser.choose_image(self.places[0])
        self.view.browser.let_go()
        self.assertEqual(self.button.what.text(), ": Markdown")

    def test_label_fixed(self) -> None:
        """The label never changes (`T.ge~4` #u19): what it opens is
        the text after it, last on the bar, so nothing moves."""
        self.view.browser.choose_image(self.places[0])
        qt_app.process_events()
        self.assertEqual(self.button.text(), "Edit")
        self.assertEqual(self.button.what.text(), ": Diagram")
        row: QWidget | None = self.button.parentWidget()
        assert row is not None
        layout: QLayout | None = row.layout()
        assert layout is not None
        count: int = layout.count()
        last: list[QWidget | None] = [
            item.widget()
            for item in (layout.itemAt(count - 2), layout.itemAt(count - 1))
            if item is not None
        ]
        self.assertEqual(last, [self.button, self.button.what])


class SchemeTest(unittest.TestCase):
    """The Preview shows a `<picture>` block's drawing of the desktop's
    scheme, and the other once it switches (`T.ge~4` #s38)."""

    def test_switch(self) -> None:
        """Light: `layers.svg`; dark: `layers.dark.svg`; a switch of
        the desktop reads every page again."""
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        place: Path = Path(scratch)
        shutil.copy(DRAWING, place / "layers.svg")
        shutil.copy(DRAWING, place / "layers.dark.svg")
        page: Path = place / "page.md"
        page.write_text(
            "# Page\n\n" + picture_block("Layers", "layers") + "\n",
            encoding="utf-8",
        )
        browser: DocBrowser = DocBrowser()
        self.addCleanup(browser.deleteLater)
        browser.notes_shown = False
        with mock.patch.object(doc_viewer, "dark", return_value=False):
            browser.show_file(page)
            qt_app.process_events()
        self.assertEqual(image_names(browser.document()), ["layers.svg"])
        with mock.patch.object(doc_viewer, "dark", return_value=True):
            browser.read_again()
            qt_app.process_events()
        self.assertEqual(image_names(browser.document()), ["layers.dark.svg"])

    def test_windows_read_again(self) -> None:
        """A switch of the desktop reads each window's shown page
        again, and no other."""
        top: window.Window = qt_app.example_window(self)[1]
        with mock.patch.object(DocBrowser, "read_again") as again:
            window.redraw_windows()
        self.assertEqual(
            again.call_count,
            sum(
                1
                for each in top.findChildren(DocBrowser)
                if each.source().isLocalFile()
            ),
        )


class MissingDiagramTest(unittest.TestCase):
    """An image with no diagram: red "No diagram NAME" and [New
    Diagram] in the Preview (`T.ge~4` #s45c, #u24)."""

    @override
    def setUp(self) -> None:
        """A page showing `layers.svg` (there) and `plan.svg` (not), in
        a Preview with its page bar."""
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)
        shutil.copy(DRAWING, self.place / "layers.svg")
        self.page: Path = self.place / "page.md"
        self.page.write_text(
            "# Page\n\n![L](layers.svg)\n\n![Plan](plan.svg)\n",
            encoding="utf-8",
        )
        self.view: tree_preview.TreePreview = tree_preview.TreePreview()
        self.view.page_of = Path
        self.view.file_of = Path
        self.pane: tree_preview.PreviewPane = tree_preview.PreviewPane(
            self.view
        )
        self.addCleanup(self.pane.deleteLater)
        self.opened: list[str] = []
        self.pane.drawing.connect(self.opened.append)
        self.view.show_node(str(self.page))
        qt_app.process_events()

    def test_said_and_made(self) -> None:
        """Said in red; [New Diagram] makes `_diagrams/plan.diagram.toml`
        and `plan.svg`, opens it, and the line goes."""
        self.assertTrue(self.pane.missing.isVisibleTo(self.pane))
        self.assertEqual(self.pane.missing_line.text(), "No diagram plan")
        self.assertEqual(self.pane.new_button.text(), "New Diagram")
        self.pane.new_button.click()
        made: Path = self.place / "_diagrams" / "plan.diagram.toml"
        self.assertTrue(made.is_file())
        self.assertTrue((self.place / "plan.svg").is_file())
        self.assertEqual(self.opened, [str(made)])
        self.assertFalse(self.pane.missing.isVisibleTo(self.pane))

    def test_read_only(self) -> None:
        """A page that may not change: [New Diagram] greyed, saying
        why; a press makes nothing."""
        page_locks.LOCKED_TREES[self.place] = "Read only: test"
        self.addCleanup(page_locks.LOCKED_TREES.pop, self.place)
        self.pane.show_state()
        self.assertFalse(self.pane.new_button.isEnabled())
        self.assertEqual(self.pane.new_button.toolTip(), "Read only: test")
        self.pane.make_missing()
        self.assertFalse((self.place / "_diagrams").exists())

    def test_none_missing(self) -> None:
        """Every image there: nothing said."""
        self.page.write_text("# Page\n\n![L](layers.svg)\n", "utf-8")
        self.pane.show_state()
        self.assertFalse(self.pane.missing.isVisibleTo(self.pane))
        self.assertEqual(self.pane.missing_name, "")


class NewDiagramCallTest(unittest.TestCase):
    """`window_exposed.preview_new_diagram()` (`T.ge~4` #s45c)."""

    def test_call(self) -> None:
        """Pressed over MCP in a window: the diagram is made; pressed
        again, refused, every image having its diagram."""
        place: Path
        top: window.Window
        place, top = qt_app.example_window(self)
        page: Path = place / "plan.md"
        page.write_text("# Plan\n\n![Plan](plan.svg)\n", encoding="utf-8")
        top.model.reload_tree()
        if not top.preview_box.isChecked():
            top.preview_box.click()
        top.preview_click(str(page))
        qt_app.process_events()
        page_locks.LOCKED_TREES[place] = "Read only: test"
        with self.assertRaisesRegex(ExposedError, "Read only: test"):
            top.preview_pane.show_state()
            window_exposed.preview_new_diagram()
        page_locks.LOCKED_TREES.pop(place)
        top.preview_pane.show_state()
        self.assertEqual(
            window_exposed.preview_new_diagram(), {"name": "plan"}
        )
        self.assertTrue((place / "_diagrams" / "plan.diagram.toml").is_file())
        with self.assertRaisesRegex(ExposedError, "has its diagram"):
            window_exposed.preview_new_diagram()


if __name__ == "__main__":
    unittest.main()
