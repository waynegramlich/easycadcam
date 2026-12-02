"""Tests of how tabs and the tree's drag circles are drawn, from
offscreen pictures (`T.g~6` #b17, #b19)."""

import unittest
from unittest import mock

from PySide6.QtCore import QModelIndex, QRect
from PySide6.QtGui import QColor, QImage, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QStyle,
    QStyleOptionViewItem,
    QTabBar,
)

from scraftcam.gui import theme, window
from scraftcam.gui.app import App
from scraftcam.gui.tab_bar import DragCircle, EyeButton, TabFrame
from scraftcam.gui.theme import colors
from scraftcam.gui.views import ROW_ROOM, DragCircles
from tests import qt_app

# A picture's size for one tree row, in pixels.
ROW_WIDTH: int = 200
ROW_HEIGHT: int = 20


# Function `picture()`:
def picture(width: int, height: int) -> QImage:
    """Return a blank white picture.

    Arguments:
    * `width` (`int`): Its width.
    * `height` (`int`): Its height.

    Returns:
    * (`QImage`): The picture.
    """
    image: QImage = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(QColor("white"))
    return image


# Function `near()`:
def near(found: QColor, wanted: QColor, slack: int = 40) -> bool:
    """Tell whether two colours are about the same.

    Arguments:
    * `found` (`QColor`): One colour.
    * `wanted` (`QColor`): The other.
    * `slack` (`int`): How far each channel may differ.

    Returns:
    * (`bool`): True when every channel is within `slack`.
    """
    return (
        abs(found.red() - wanted.red()) <= slack
        and abs(found.green() - wanted.green()) <= slack
        and abs(found.blue() - wanted.blue()) <= slack
    )


# Function `has_colour()`:
def has_colour(image: QImage, wanted: QColor, area: QRect) -> bool:
    """Tell whether a colour appears in part of a picture.

    Arguments:
    * `image` (`QImage`): The picture.
    * `wanted` (`QColor`): The colour.
    * `area` (`QRect`): Where to look.

    Returns:
    * (`bool`): True when some pixel there is about that colour.
    """
    return any(
        near(image.pixelColor(x, y), wanted)
        for x in range(area.left(), area.right() + 1)
        for y in range(area.top(), area.bottom() + 1)
    )


# Function `inner_bar()`:
def inner_bar(sheet: str) -> tuple[QTabBar, QImage]:
    """Return an inner tab bar, "Fields" chosen, and its picture; the
    style sheet is set on the tabs alone, so the application is left as
    it was.

    Arguments:
    * `sheet` (`str`): The style sheet.

    Returns:
    * (`tuple[QTabBar, QImage]`): The tabs and its picture.
    """
    tabs: QTabBar = QTabBar()
    tabs.addTab("Fields")
    tabs.addTab("Outline")
    tabs.setStyleSheet(sheet)
    tabs.resize(tabs.sizeHint())
    return tabs, tabs.grab().toImage()


class LooksTest(unittest.TestCase):
    """What the pictures show."""

    def setUp(self) -> None:
        """A window with a tab open.  The application's theme is left
        alone: applying it here slowed every later test by half."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.top: window.Window = window.Window(App(None, None))
        self.top.show()
        self.addCleanup(qt_app.close_every_window)
        qt_app.process_events()

    def row(self, *, hovered: bool) -> QImage:
        """Draw one tree row with the tree's delegate.

        Arguments:
        * `hovered` (`bool`): Whether the pointer is over it.

        Returns:
        * (`QImage`): The row's picture.
        """
        image: QImage = picture(ROW_WIDTH, ROW_HEIGHT)
        option: QStyleOptionViewItem = QStyleOptionViewItem()
        option.rect = QRect(0, 0, ROW_WIDTH, ROW_HEIGHT)
        if hovered:
            option.state = QStyle.StateFlag.State_MouseOver
        painter: QPainter = QPainter(image)
        DragCircles().paint(painter, option, QModelIndex())
        painter.end()
        return image

    def test_tree_circle_only_under_pointer(self) -> None:
        """The yellow circle in the space before a row's name, only while
        the pointer is over it (#a68, #b17, #b51)."""
        yellow: QColor = QColor(colors().handle)
        front: QRect = QRect(0, 0, ROW_ROOM, ROW_HEIGHT)
        end: QRect = QRect(ROW_WIDTH - 16, 0, 16, ROW_HEIGHT)
        self.assertTrue(has_colour(self.row(hovered=True), yellow, front))
        self.assertFalse(has_colour(self.row(hovered=False), yellow, front))
        self.assertFalse(has_colour(self.row(hovered=True), yellow, end))

    def test_tab_circle(self) -> None:
        """Each tab's circle is yellow (#a68): hollow, filled once its
        tab is selected (#c19)."""
        circle: DragCircle | None = self.top.tab_bar.frames[0].findChild(
            DragCircle
        )
        assert circle is not None
        image: QImage = circle.grab().toImage()
        middle: QRect = QRect(
            image.width() // 2 - 1, image.height() // 2 - 1, 3, 3
        )
        yellow: QColor = QColor(colors().handle)
        self.assertFalse(has_colour(image, yellow, middle))
        self.top.circle_clicked(0)
        qt_app.process_events()
        chosen: DragCircle | None = self.top.tab_bar.frames[0].findChild(
            DragCircle
        )
        assert chosen is not None
        self.assertTrue(has_colour(chosen.grab().toImage(), yellow, middle))

    def test_eye_open_and_closed(self) -> None:
        """An open eye has a pupil in its middle; a closed one has
        none (#b03, #b19)."""
        eye: EyeButton = self.top.tab_bar.eyes[0]
        ink: QColor = QColor(colors().ink)
        eye.opened = True
        opened: QImage = eye.grab().toImage()
        eye.opened = False
        closed: QImage = eye.grab().toImage()
        middle: QRect = QRect(
            opened.width() // 2 - 1, opened.height() // 2 - 1, 3, 3
        )
        self.assertTrue(has_colour(opened, ink, middle))
        self.assertFalse(has_colour(closed, ink, middle))

    def test_focused_tab_highlighted(self) -> None:
        """Only the focused tab is drawn in the highlight colour, as a
        browser's is (#b19); the tree tab is green, darker when focused
        (#b72)."""
        highlight: QColor = self.top.palette().color(
            QPalette.ColorRole.Highlight
        )
        tree_tab: QColor = QColor(colors().tree_tab)
        tree_focus: QColor = QColor(colors().tree_focus)
        for focused in (0, 1):
            self.top.tab_name(focused)
            frames: list[TabFrame] = self.top.tab_bar.frames
            for place, frame in enumerate(frames):
                image: QImage = frame.grab().toImage()
                corner: QColor = image.pixelColor(
                    image.width() - 3, image.height() // 2
                )
                if place == 0:
                    green: QColor = tree_focus if focused == 0 else tree_tab
                    self.assertTrue(near(corner, green, 10), place)
                else:
                    self.assertEqual(
                        near(corner, highlight, 10), place == focused, place
                    )

    def tab_shapes(self, sheet: str) -> bool:
        """Tell whether an inner tab bar draws tab shapes: an edge down
        the unchosen tab's left side, unlike the background beside it.

        Arguments:
        * `sheet` (`str`): The style sheet set on the tabs alone.

        Returns:
        * (`bool`): True when an edge is drawn.
        """
        tabs, image = inner_bar(sheet)
        second: QRect = tabs.tabRect(1)
        middle: int = second.center().y()
        background: QColor = image.pixelColor(second.left() + 4, middle)
        pixels: list[QColor] = [
            image.pixelColor(second.left() + dx, middle + dy)
            for dx in (0, 1)
            for dy in (-2, 0, 2)
        ]
        return any(not near(pixel, background, 8) for pixel in pixels)

    def test_inner_tab_pixels(self) -> None:
        """Inner tabs are plain words: no tab shapes with the style
        sheet, as there are without it; the chosen one underlined
        (#b15, #b23)."""
        # Plain tabs, whatever the application's own sheet holds.
        application: object = QApplication.instance()
        assert isinstance(application, QApplication)
        kept: str = application.styleSheet()
        application.setStyleSheet("")
        try:
            plain: bool = self.tab_shapes("")
        finally:
            application.setStyleSheet(kept)
        self.assertTrue(plain, "plain tabs have shapes")
        self.assertFalse(self.tab_shapes(theme.INNER_TABS))

        # The chosen tab's text is underlined: a row of ink under it.
        tabs, image = inner_bar(theme.INNER_TABS)
        first: QRect = tabs.tabRect(0)
        middle: int = first.center().y()
        background: QColor = image.pixelColor(first.left() + 1, middle)
        inked: list[int] = [
            sum(
                1
                for x in range(first.left() + 4, first.right() - 4)
                if not near(image.pixelColor(x, y), background, 60)
            )
            for y in range(middle, first.bottom())
        ]
        self.assertTrue(
            any(count > first.width() // 2 for count in inked),
            "an underline",
        )

    def test_inner_tabs_are_words(self) -> None:
        """The tabs inside a panel are flat words, the chosen one bold
        and underlined (#b15, #b19)."""
        # Applied to a stand in that only records what it is given.
        application: mock.Mock = mock.Mock(spec=QApplication)
        theme.apply(application)
        application.setStyleSheet.assert_called_once_with(theme.INNER_TABS)
        sheet: str = theme.INNER_TABS
        self.assertIn("QTabBar::tab", sheet)
        self.assertIn("border: none", sheet)
        self.assertIn("text-decoration: underline", sheet)
        self.assertIn("font-weight: bold", sheet)


# Function `lightness()`:
def lightness(colour: QColor) -> float:
    """Return a colour's lightness, 0 (black) to 1 (white).

    Arguments:
    * `colour` (`QColor`): The colour.

    Returns:
    * (`float`): Its lightness.
    """
    return (
        0.299 * colour.red() + 0.587 * colour.green() + 0.114 * colour.blue()
    ) / 255.0


class DarkLooksTest(unittest.TestCase):
    """The same pictures in the dark theme: what matters stands out
    from its background (#b35).  The dark colours and palette are set
    on the widgets drawn alone; the application is left as it was."""

    def setUp(self) -> None:
        """The dark scheme, as the desktop would ask for it."""
        self.enterContext(mock.patch.object(theme, "dark", return_value=True))
        self.palette: QPalette = theme.palette(theme.DARK)

    def test_dark_eye(self) -> None:
        """An open eye's pupil stands out from a dark background."""
        eye: EyeButton = EyeButton()
        eye.setPalette(self.palette)
        eye.setAutoFillBackground(True)
        eye.resize(eye.sizeHint())
        image: QImage = eye.grab().toImage()
        pupil: QColor = image.pixelColor(
            image.width() // 2, image.height() // 2
        )
        background: QColor = image.pixelColor(1, 1)
        self.assertGreater(lightness(pupil) - lightness(background), 0.4)

    def test_dark_circle(self) -> None:
        """The drag circle is the dark scheme's yellow."""
        circle: DragCircle = DragCircle(selected=True)
        circle.setPalette(self.palette)
        circle.setAutoFillBackground(True)
        image: QImage = circle.grab().toImage()
        middle: QColor = image.pixelColor(
            image.width() // 2, image.height() // 2
        )
        self.assertTrue(near(middle, QColor(theme.DARK.handle)))
        self.assertGreater(
            lightness(middle) - lightness(image.pixelColor(0, 0)), 0.3
        )

    def test_dark_highlight(self) -> None:
        """The focused tab's highlight differs from the other tabs'
        background in the dark palette too."""
        highlight: QColor = self.palette.color(QPalette.ColorRole.Highlight)
        button: QColor = self.palette.color(QPalette.ColorRole.Button)
        self.assertGreater(abs(lightness(highlight) - lightness(button)), 0.1)

    def test_dark_underline(self) -> None:
        """The chosen inner tab's underline shows on a dark background."""
        tabs: QTabBar = QTabBar()
        tabs.setPalette(self.palette)
        tabs.setAutoFillBackground(True)
        tabs.addTab("Fields")
        tabs.addTab("Outline")
        tabs.setStyleSheet(theme.INNER_TABS)
        tabs.resize(tabs.sizeHint())
        image: QImage = tabs.grab().toImage()
        first: QRect = tabs.tabRect(0)
        background: QColor = image.pixelColor(first.left() + 1, 1)
        light_rows: int = sum(
            1
            for y in range(first.center().y(), first.bottom())
            if sum(
                1
                for x in range(first.left() + 4, first.right() - 4)
                if lightness(image.pixelColor(x, y)) - lightness(background)
                > 0.4
            )
            > first.width() // 2
        )
        self.assertGreaterEqual(light_rows, 1)


if __name__ == "__main__":
    unittest.main()
