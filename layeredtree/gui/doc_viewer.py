"""The documents' viewer (`T.d~8` #S8): Markdown pages in the GUI.

A `DocBrowser` is Qt's `QTextBrowser` (#927) with three additions:

* Our `.svg` drawings are drawn by `QSvgRenderer`, sharp at any
  size: each at its own size, shrunk only to fit the width down to
  `MIN_SCALE` (then the page scrolls), never enlarged; Ctrl+wheel
  zooms the text and drawings together (#939-#941; [A−] [A+] went,
  `T.d~8` #d58).
* Every heading is a link target, named by GitHub's rule
  (`doc_check.anchors()`, #942), since Qt names none.
* Links to other pages, and `#anchor`s, keep Qt's history.

A `DocView` puts [Back], [Forward], [Home] and [Edit] above one.
"""

# `require()` must run between `layeredtree.packages` and its
# Qt modules, which splits the package's imports (C0412).
# pylint: disable=ungrouped-imports
import functools
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from ..overrides import override
from ..packages import require

# `PySide6` lives in `~/.easycadcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable-next=wrong-import-position,wrong-import-order
import shiboken6  # noqa: E402

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QFileSystemWatcher,
    QObject,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (  # noqa: E402
    QAbstractTextDocumentLayout,
    QAction,
    QColor,
    QDesktopServices,
    QImage,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QResizeEvent,
    QTextBlock,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFragment,
    QWheelEvent,
)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollBar,
    QSizePolicy,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .. import (  # noqa: E402
    application,
    doc_server,
    launches,
    neighbor_pages,
)
from ..books import Place, place  # noqa: E402
from ..doc_check import anchors, broken  # noqa: E402
from ..doc_links import one_line_images  # noqa: E402
from ..doc_tutorials import is_tutorial  # noqa: E402
from ..gui.flow_layout import FlowLayout  # noqa: E402
from ..gui.theme import colors, dark  # noqa: E402
from ..md_comments import no_comments  # noqa: E402
from ..neighbor_links import change_targets  # noqa: E402
from ..notes import (  # noqa: E402
    Note,
    notes_on,
    shown_followed,
    with_notes,
)
from ..overlay.switches import MINE  # noqa: E402
from ..overlay.switches import shown as layer_shown  # noqa: E402
from ..page_locks import page_lock  # noqa: E402
from ..pictures import scheme_images  # noqa: E402
from .note_bar import NoteBar  # noqa: E402
from .tab_bar import CIRCLE, paint_circle  # noqa: E402

# Put after a broken link (#957).
BROKEN: str = " (broken link)"

# The smallest a drawing is shrunk to fit (its letters stay readable).
MIN_SCALE: float = 0.6

# How much one wheel step zooms, and the limits.
ZOOM_STEP: float = 1.1
ZOOM_LIMITS: tuple[float, float] = (0.3, 5.0)

# How long a resize must settle before the drawings are redrawn.
SETTLE_MS: int = 150

# Each image's circle (`T.ge~4` #o65a, #o67): always shown, the
# tabs' size, this far in from the image's top left corner, and a
# little easier to hit than to see.
IMAGE_INSET: float = 6.0
IMAGE_REACH: float = 4.0
CHOOSE_IMAGE: str = "Choose this drawing: [Edit] then opens its source"
CHOSEN_IMAGE: str = (
    "Chosen: [Edit] opens its source; a click anywhere else lets it go"
)

# A drawing with no source has a grey circle, never chosen, saying
# why (`T.ge~4` #o79).
NO_SOURCE: str = "No source to edit: {name} was not made by a drawing editor"

# How often the watched pages' modification times are looked at, so
# that a save an editor made by renaming is still shown (`T.ge~4`
# #m89): inotify alone may lose the file then.
POLL_MS: int = 1000


# Function `here()`:
def here(target: str, page: Path) -> str:
    """Return a link between sources as one to the page on this
    machine (`T.d~3` #S5).

    Arguments:
    * `target` (`str`): The link's target, as written, short or long.
    * `page` (`Path`): The page it is on.

    Returns:
    * (`str`): The page's `file:` URL; its web address when its source
      is not here; any other link, or a broken one, as written.
    """
    place_there: neighbor_pages.Place | None = neighbor_pages.find(
        target, page
    )
    if place_there is None or place_there.problem:
        return target
    file: Path | None = place_there.file
    if file is None:
        return place_there.url
    if not file.exists():
        return target
    url: QUrl = QUrl.fromLocalFile(str(file))
    if place_there.anchor:
        url.setFragment(place_there.anchor)
    return url.toString(QUrl.ComponentFormattingOption.FullyEncoded)


# Each attribute and method serves one of a browser's jobs: drawings,
# rereading, watching, zoom, links out, the images' circles.
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class DocBrowser(QTextBrowser):
    """A Markdown page, its `.svg` drawings and its headings' anchors.

    Attributes:
    * `chosen_at` (`int`):
      The place in the page of the image whose circle is filled
      (`T.ge~4` #o65a), -1 for none.
    * `drawings` (`dict[str, Path]`):
      The `.svg` drawings shown, by the URL the page names them by.
    * `notes_shown` (`bool`):
      False keeps the private notes out (the [Edit] tab, `T.d~8`
      #f21).
    * `page` (`QUrl`):
      The page shown, absolute (Qt's `source()` is the link as
      written, perhaps relative), with its `#anchor`, if any.
    * `rereading` (`bool`):
      True while the page is read again after a save.
    * `reread` (`QTimer`):
      Reads the page again once a burst of saves has settled.
    * `settle` (`QTimer`):
      Redraws the drawings once a resize has settled.
    * `watched` (`str`):
      The page's file, watched by the shared watcher (`shared()`), so
      that each save is shown (#956); "" for none.
    * `zoom` (`float`):
      The Ctrl+wheel zoom (1: as drawn).
    * `leave` (`Callable[[str], None] | None`):
      Called with a linked file that is not a page (a tool, an
      outline), which opens in its own tab as a tree click would
      (`T.g~6` #b08c); `None` to show it here.
    """

    # Sent when an image is chosen, or let go.
    image_chosen: Signal = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Make an empty browser.

        Arguments:
        * `parent` (`QWidget | None`):
          Its parent widget.
        """
        # Web links open in the user's browser; ours stay here.
        super().__init__(parent)
        self.setOpenExternalLinks(True)
        self.leave: Callable[[str], None] | None = None
        self.chosen_at: int = -1
        self.drawings: dict[str, Path] = {}
        self.sources: dict[str, bool] = {}
        self.notes_shown: bool = True
        self.page: QUrl = QUrl()
        self.rereading: bool = False
        self.zoom: float = 1.0
        self.settle: QTimer = QTimer(self)
        self.settle.setSingleShot(True)
        self.settle.setInterval(SETTLE_MS)
        self.settle.timeout.connect(self.redraw)
        self.reread: QTimer = QTimer(self)
        self.reread.setSingleShot(True)
        self.reread.setInterval(SETTLE_MS)
        self.reread.timeout.connect(self.read_again)
        self.watched: str = ""

    def show_file(self, path: Path) -> None:
        """Show a document, starting a new history.

        Arguments:
        * `path` (`Path`):
          The `.md` file.
        """
        # `clearHistory()` after, so that [Home] is this page.
        self.setSource(QUrl.fromLocalFile(str(path.resolve())))
        self.clearHistory()

    @override
    def doSetSource(  # pylint: disable=invalid-name
        self,
        name: QUrl | str,
        kind: QTextDocument.ResourceType = (
            QTextDocument.ResourceType.UnknownResource
        ),
    ) -> None:
        """Load a page (Qt's override), then name its headings and go
        to the anchor asked for, which Qt looks for too early.

        Arguments:
        * `name` (`QUrl | str`):
          The page, perhaps with a `#anchor`.
        * `kind` (`QTextDocument.ResourceType`):
          What it is (Qt's `type`; `.md` files are Markdown).
        """
        # Qt is given absolute URLs, so that its history holds them.
        # A new page, or one read again, has new drawings.  Naming and
        # marking may be done again (a link within the page only
        # scrolls).
        url: QUrl = self.page.resolved(QUrl(name))

        # A linked file that is not a page opens in its own tab.
        target: str = url.toLocalFile()
        out: Callable[[str], None] | None = self.leave
        if (
            out is not None
            and target
            and Path(target).suffix != ".md"
            and Path(target).is_file()
        ):
            # Narrowed above; pylint infers only the `None` it starts as.
            out(str(Path(target).resolve()))  # pylint: disable=not-callable
            return
        if self.rereading or url.path() != self.page.path():
            self.drawings = {}
            self.sources = {}
        if url.path() != self.page.path() and self.chosen_at >= 0:
            self.chosen_at = -1
            self.image_chosen.emit()
        # Another page: the old one's images are never asked for again
        # at the new page's place (`T.ge~4` #u54).
        if url.path() != self.page.path():
            self.document().clear()
        self.page = url
        self.watch()
        super().doSetSource(url, kind)
        self.name_anchors()
        self.mark_broken()
        if url.fragment():
            self.scrollToAnchor(url.fragment())

    def watch(self) -> None:
        """Watch the page's file, and only it (#956), with the one
        watcher every viewer shares (`T.d~8` #g45)."""
        path: str = self.page.toLocalFile()
        shared().watch(self, path if path and Path(path).is_file() else "")

    def read_again(self) -> None:
        """Show the page's file again after a save, at the same place
        (#956)."""
        # Qt's `reload()` comes back through `doSetSource()`; the
        # scroll bar's range is set once the page is laid out; the
        # timer goes with the browser, should it be deleted first.
        spot: int = self.verticalScrollBar().value()
        self.rereading = True
        try:
            self.reload()
        finally:
            self.rereading = False
        QTimer.singleShot(0, self, functools.partial(self.scroll_to, spot))

    def scroll_to(self, spot: int) -> None:
        """Scroll to a place on the page.

        Arguments:
        * `spot` (`int`):
          The vertical scroll bar's value.
        """
        self.verticalScrollBar().setValue(spot)

    def mark_broken(self) -> None:
        """Show each broken local link in the problem colour, with
        " (broken link)" after it and why in its tooltip (#957).
        """
        # From the end, so that the inserted notes move nothing still
        # to be marked; a link already marked keeps its one note.
        document: QTextDocument = self.document()
        cursor: QTextCursor = QTextCursor(document)
        text: str = document.toPlainText()
        start: int
        end: int
        reason: str
        for start, end, reason in reversed(self.broken_links()):
            red: QTextCharFormat = QTextCharFormat()
            red.setForeground(QColor(colors().problem))
            red.setToolTip(reason)
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cursor.mergeCharFormat(red)
            if text[end : end + len(BROKEN)] != BROKEN:
                cursor.setPosition(end)
                cursor.insertText(BROKEN, red)
        document.setModified(False)

    def broken_links(self) -> list[tuple[int, int, str]]:
        """Return the page's broken local links (#957).

        Returns:
        * (`list[tuple[int, int, str]]`): each link's start and end in
          the document, and why it is broken, in order.
        """
        # By `doc_check`'s rule; a link's fragments (its code, its
        # emphasis) are joined.
        found: list[tuple[int, int, str]] = []
        if not self.page.isLocalFile():
            return found
        page: Path = Path(self.page.toLocalFile())
        cache: dict[Path, list[str]] = {}
        block: QTextBlock = self.document().begin()
        while block.isValid():
            fragments: QTextBlock.iterator = block.begin()
            while not fragments.atEnd():
                fragment: QTextFragment = fragments.fragment()
                fragments += 1
                href: str = fragment.charFormat().anchorHref()
                if not href:
                    continue
                why: str = broken(page, href, cache)
                start: int = fragment.position()
                end: int = start + fragment.length()
                if not why:
                    continue
                reason: str = f"`{href}`: {why}"
                if found and found[-1][1:] == (start, reason):
                    found[-1] = (found[-1][0], end, reason)
                else:
                    found.append((start, end, reason))
            block = block.next()
        return found

    def name_anchors(self) -> None:
        """Make each heading a link target, by GitHub's rule."""
        # The headings of the Markdown and of Qt's document are the
        # same, in the same order.
        path: str = self.page.toLocalFile()
        if not path.endswith(".md"):
            return
        try:
            names: list[str] = anchors(Path(path).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            return
        document: QTextDocument = self.document()
        block: QTextBlock = document.begin()
        cursor: QTextCursor = QTextCursor(document)
        while block.isValid() and names:
            if block.blockFormat().headingLevel() > 0:
                cursor.setPosition(block.position())
                cursor.setPosition(
                    block.position() + block.length() - 1,
                    QTextCursor.MoveMode.KeepAnchor,
                )
                anchor: QTextCharFormat = QTextCharFormat()
                anchor.setAnchor(True)
                anchor.setAnchorNames([names.pop(0)])
                cursor.mergeCharFormat(anchor)
            block = block.next()
        document.setModified(False)

    @override
    def loadResource(  # pylint: disable=invalid-name
        self,
        kind: int,
        name: QUrl | str,
    ) -> object:
        """Load a page's resource (Qt's override): our own drawing for
        an `.svg`, else what Qt loads.

        Arguments:
        * `kind` (`int`):
          The resource's kind (Qt's `type`, a
          `QTextDocument.ResourceType`).
        * `name` (`QUrl | str`):
          Its URL, relative to the page.

        Returns:
        * (`object`): a page with its notes (`notes.with_notes()`), a
          `QImage`, or what Qt gives.
        """
        # A page shows its notes, never written into it (#e55), and
        # each image once (`T.ge~4` #o64).
        wanted: QUrl = QUrl(name)
        if kind == QTextDocument.ResourceType.MarkdownResource.value:
            page: Path = Path(self.page.resolved(wanted).toLocalFile())
            try:
                text: str = page.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                return super().loadResource(kind, wanted)
            if self.notes_shown:
                found: list[Note] = notes_on(page) if layer_shown(MINE) else []
                followed: list[tuple[str, Note]] = shown_followed(page)
                if found or followed:
                    text = with_notes(text, found, followed)
            # A link to another source's page leads to it (`T.d~3`
            # #S5); a `<picture>` block is the desktop's scheme's image
            # (`T.ge~4` #s38).
            text = change_targets(text, functools.partial(here, page=page))
            return one_line_images(no_comments(scheme_images(text, dark())))

        # Relative URLs are taken from the page's own directory.
        if kind != QTextDocument.ResourceType.ImageResource.value or not (
            wanted.path().lower().endswith(".svg")
        ):
            return super().loadResource(kind, wanted)
        url: QUrl = self.page.resolved(wanted)
        path: Path = Path(url.toLocalFile())
        self.drawings[wanted.toString()] = path
        return self.drawing(path)

    def drawing(self, path: Path) -> QImage:
        """Draw an `.svg` at its size, shrunk to fit and zoomed, on
        white.

        Arguments:
        * `path` (`Path`):
          The drawing.

        Returns:
        * (`QImage`): it, at the screen's pixel ratio (a blank one if
          it can not be read).
        """
        # Shrunk to fit the width, but no further than `MIN_SCALE`.
        renderer: QSvgRenderer = QSvgRenderer(str(path))
        size: QSize = renderer.defaultSize()
        if not renderer.isValid() or size.isEmpty():
            return QImage()
        room: float = (
            self.viewport().width() - 2 * self.document().documentMargin()
        )
        scale: float = max(MIN_SCALE, min(1.0, room / size.width()))
        scale *= self.zoom

        # Drawn at the screen's pixel ratio, so that it stays sharp.
        ratio: float = self.devicePixelRatioF()
        image: QImage = QImage(
            max(1, round(size.width() * scale * ratio)),
            max(1, round(size.height() * scale * ratio)),
            QImage.Format.Format_ARGB32_Premultiplied,
        )
        # On white paper, so that black lines show in the dark theme
        # too (#945).
        image.fill(Qt.GlobalColor.white)
        painter: QPainter = QPainter(image)
        renderer.render(
            painter, QRectF(0.0, 0.0, image.width(), image.height())
        )
        painter.end()
        image.setDevicePixelRatio(ratio)
        return image

    def redraw(self) -> None:
        """Draw the page's drawings again (a new width or zoom)."""
        # Replacing the document's copies, then laying it out again.
        document: QTextDocument = self.document()
        name: str
        path: Path
        for name, path in self.drawings.items():
            document.addResource(
                QTextDocument.ResourceType.ImageResource.value,
                QUrl(name),
                self.drawing(path),
            )
        document.markContentsDirty(0, document.characterCount())

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        """Redraw the drawings once a resize settles (Qt's override).

        Arguments:
        * `event` (`QResizeEvent`):
          The resize.
        """
        super().resizeEvent(event)
        if self.drawings:
            self.settle.start()

    @override
    def wheelEvent(self, event: QWheelEvent) -> None:
        """Zoom the drawings with the text on Ctrl+wheel (Qt's
        override); scroll otherwise.

        Arguments:
        * `event` (`QWheelEvent`):
          The wheel's turn.
        """
        # Qt zooms the text itself; the drawings follow.
        super().wheelEvent(event)
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.zoom_drawings(event.angleDelta().y() / 120.0)

    def zoom_drawings(self, steps: float) -> None:
        """Zoom the drawings by some wheel steps, within `ZOOM_LIMITS`.

        Arguments:
        * `steps` (`float`):
          Wheel steps, positive to enlarge.
        """
        # Each step is `ZOOM_STEP`; the drawings are drawn again.
        low: float
        high: float
        low, high = ZOOM_LIMITS
        self.zoom = min(high, max(low, self.zoom * ZOOM_STEP**steps))
        self.redraw()

    def larger(self) -> None:
        """Enlarge the text and drawings one step, as Ctrl+wheel."""
        # Qt's Ctrl+wheel zooms the text a point a step, as `zoomIn(1)`.
        self.zoomIn(1)
        self.zoom_drawings(1.0)

    def smaller(self) -> None:
        """Shrink the text and drawings one step, as Ctrl+wheel."""
        # The reverse of `larger()`.
        self.zoomOut(1)
        self.zoom_drawings(-1.0)

    def show_image(self, names: Sequence[str]) -> bool:
        """Scroll so that the first image named one of `names` is
        wholly in view, else its top at the top (`T.ge~4` #u16e).

        Arguments:
        * `names` (`Sequence[str]`): The image's URLs, as the page may
          name it (its light and dark drawing).

        Returns:
        * (`bool`): False when the page shows none of them.
        """
        at: int = next(
            (
                place
                for place, name, _box in self.image_circles()
                if name in names
            ),
            -1,
        )
        if at < 0:
            return False

        # Its line's box in the document; scrolled only when not all
        # of it shows.
        block: QTextBlock = self.document().findBlock(at)
        line: QRectF = (
            self.document().documentLayout().blockBoundingRect(block)
        )
        scroll: QScrollBar = self.verticalScrollBar()
        room: int = self.viewport().height()
        top: int = round(line.top())
        bottom: int = round(line.bottom())
        if top < scroll.value() or bottom > scroll.value() + room:
            scroll.setValue(top if bottom - top > room else bottom - room)
        return True

    def image_circles(self) -> list[tuple[int, str, QRectF]]:
        """Return each image's circle, where it is drawn now.

        Returns:
        * (`list[tuple[int, str, QRectF]]`): For each image, in page
          order: its place in the page, its URL as the page names it,
          and its circle's box in the viewport.
        """
        # Each image is one character; its line's box gives its left
        # and top (an image alone in its paragraph fills the line).
        circles: list[tuple[int, str, QRectF]] = []
        block: QTextBlock = self.document().begin()
        while block.isValid():
            fragments: QTextBlock.iterator = block.begin()
            while not fragments.atEnd():
                fragment: QTextFragment = fragments.fragment()
                found: QTextCharFormat = fragment.charFormat()
                if found.isImageFormat():
                    at: int
                    for at in range(
                        fragment.position(),
                        fragment.position() + fragment.length(),
                    ):
                        cursor: QTextCursor = QTextCursor(self.document())
                        cursor.setPosition(at)
                        box: QRectF = QRectF(self.cursorRect(cursor))
                        circles.append(
                            (
                                at,
                                found.toImageFormat().name(),
                                QRectF(
                                    box.left() + IMAGE_INSET,
                                    box.top() + IMAGE_INSET,
                                    CIRCLE,
                                    CIRCLE,
                                ),
                            )
                        )
                fragments += 1
            block = block.next()
        return circles

    def circle_at(self, point: QPointF) -> int:
        """Return the place of the image whose circle is at a point.

        Arguments:
        * `point` (`QPointF`): A point in the viewport.

        Returns:
        * (`int`): The image's place in the page, -1 for none.
        """
        at: int
        box: QRectF
        for at, _name, box in self.image_circles():
            if box.adjusted(
                -IMAGE_REACH, -IMAGE_REACH, IMAGE_REACH, IMAGE_REACH
            ).contains(point):
                return at
        return -1

    def chosen_image(self) -> Path | None:
        """Return the file of the image chosen.

        Returns:
        * (`Path | None`): It, `None` when none is chosen (or it is
          not a local file).
        """
        at: int
        name: str
        for at, name, _box in self.image_circles():
            if at == self.chosen_at:
                local: str = self.page.resolved(QUrl(name)).toLocalFile()
                return Path(local) if local else None
        return None

    def has_source(self, name: str) -> bool:
        """Tell whether an image has a source its editor opens
        (`T.ge~4` #o79), as the application says.

        Arguments:
        * `name` (`str`): Its URL, as the page names it.

        Returns:
        * (`bool`): Whether it has one; else its circle is grey.
        """
        known: bool | None = self.sources.get(name)
        if known is None:
            local: str = self.page.resolved(QUrl(name)).toLocalFile()
            known = bool(local) and (
                application.current().drawing_source(Path(local)) is not None
            )
            self.sources[name] = known
        return known

    def choose_image(self, at: int) -> None:
        """Choose an image, by a click on its circle (`T.ge~4` #o65a,
        #o80): one at a time, never one with no source (#o79).

        Arguments:
        * `at` (`int`): The image's place in the page.
        """
        at_name: str
        spot: int
        for spot, at_name, _box in self.image_circles():
            if spot == at and self.has_source(at_name):
                if at != self.chosen_at:
                    self.chosen_at = at
                    self.viewport().update()
                    self.image_chosen.emit()
                return

    def let_go(self) -> None:
        """Let the chosen image go (`T.ge~4` #o80): a click anywhere
        but on its circle."""
        if self.chosen_at >= 0:
            self.chosen_at = -1
            self.viewport().update()
            self.image_chosen.emit()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the page, then each image's circle on it (Qt's
        override): hollow, filled when chosen (`T.ge~4` #o67: always
        shown).

        Arguments:
        * `event` (`QPaintEvent`):
          What to draw.
        """
        super().paintEvent(event)
        painter: QPainter = QPainter(self.viewport())
        at: int
        box: QRectF
        name: str
        for at, name, box in self.image_circles():
            paint_circle(
                painter,
                box,
                filled=at == self.chosen_at,
                colour=(
                    colors().handle
                    if self.has_source(name)
                    else colors().quiet
                ),
            )
        painter.end()

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Choose an image by a click on its circle (Qt's override);
        anywhere else, the image chosen is let go (`T.ge~4` #o80), then
        Qt's own handling (a link, text).

        Arguments:
        * `event` (`QMouseEvent`):
          The press.
        """
        at: int = (
            self.circle_at(event.position())
            if event.button() == Qt.MouseButton.LeftButton
            else -1
        )
        if at >= 0:
            self.choose_image(at)
        if self.chosen_at < 0 or at != self.chosen_at:
            self.let_go()
            super().mousePressEvent(event)
            return
        event.accept()

    def hover_text(self, at: QPoint) -> str:
        """Return what an image's circle does, or a link's own hover
        text (`hover_text.py` shows it on the message line).

        Arguments:
        * `at` (`QPoint`):
          The point, in the viewport.

        Returns:
        * (`str`): The text; "" for none.
        """
        circle: int = self.circle_at(QPointF(at))
        spot: int
        name: str
        for spot, name, _box in self.image_circles():
            if spot == circle:
                if circle == self.chosen_at:
                    return CHOSEN_IMAGE
                if self.has_source(name):
                    return CHOOSE_IMAGE
                return NO_SOURCE.format(name=Path(name).name)
        where: QPoint = at + QPoint(
            self.horizontalScrollBar().value(),
            self.verticalScrollBar().value(),
        )
        layout: QAbstractTextDocumentLayout = self.document().documentLayout()
        return layout.formatAt(QPointF(where)).toCharFormat().toolTip()


class SharedWatcher(QObject):
    """The one file watcher every page viewer shares, so that a GUI
    with many pages open uses one inotify instance, not one each
    (`T.d~8` #g45): each change is passed to the viewers showing that
    file, which read it again (#956).

    Each file's modification time is also looked at every `POLL_MS`
    (`T.ge~4` #m89), which catches what inotify misses.

    Attributes:
    * `poll` (`QTimer`): Looks at the modification times, running
      while any file is watched.
    * `stamps` (`dict[str, int]`): Each file's modification time when
      last seen, in nanoseconds (-1: missing).
    * `watcher` (`QFileSystemWatcher`): Qt's watcher.
    * `viewers` (`dict[str, dict[int, DocBrowser]]`): The viewers
      showing each file, by their `id()`.
    """

    def __init__(self) -> None:
        """Make the watcher; call it once a `QApplication` exists."""
        super().__init__()
        self.watcher: QFileSystemWatcher = QFileSystemWatcher(self)
        self.watcher.fileChanged.connect(self.changed)
        self.viewers: dict[str, dict[int, DocBrowser]] = {}
        self.stamps: dict[str, int] = {}
        self.poll: QTimer = QTimer(self)
        self.poll.setInterval(POLL_MS)
        self.poll.timeout.connect(self.look)

    def watch(self, viewer: DocBrowser, path: str) -> None:
        """Watch a file for a viewer, instead of the one it watched.

        Arguments:
        * `viewer` (`DocBrowser`): The viewer.
        * `path` (`str`): Its page's file; "" for none.
        """
        if viewer.watched and viewer.watched != path:
            self.forget(viewer.watched, id(viewer))
        if not viewer.watched:
            viewer.destroyed.connect(functools.partial(self.drop, id(viewer)))
        viewer.watched = path
        if not path:
            return
        self.viewers.setdefault(path, {})[id(viewer)] = viewer
        self.stamps.setdefault(path, stamp(path))
        if not self.poll.isActive():
            self.poll.start()
        if path not in self.watcher.files():
            self.watcher.addPath(path)

    def forget(self, path: str, key: int) -> None:
        """Stop watching a file for one viewer; for its last, at all.

        Arguments:
        * `path` (`str`): The file.
        * `key` (`int`): The viewer's `id()`.
        """
        showing: dict[int, DocBrowser] = self.viewers.get(path, {})
        showing.pop(key, None)
        if not showing:
            self.viewers.pop(path, None)
            self.stamps.pop(path, None)
            if not self.alive():
                return
            if path in self.watcher.files():
                self.watcher.removePath(path)
            if not self.viewers:
                self.poll.stop()

    def alive(self) -> bool:
        """Tell whether Qt's watcher is still there: at quit it may be
        deleted before the viewers, whose going still calls `drop()`
        (#g67).

        Returns:
        * (`bool`): True while it may be used.
        """
        # (`shiboken6` is compiled: pylint cannot see its members.)
        return bool(shiboken6.isValid(self.watcher))  # pylint: disable=no-member

    def look(self) -> None:
        """Pass on a change to every file whose modification time is
        not the one last seen (`T.ge~4` #m89)."""
        path: str
        for path in list(self.viewers):
            if stamp(path) != self.stamps.get(path):
                self.changed(path)

    def drop(self, key: int) -> None:
        """Forget a viewer that is gone, wherever it was watching.

        Arguments:
        * `key` (`int`): Its `id()`.
        """
        path: str
        for path in [
            path for path, showing in self.viewers.items() if key in showing
        ]:
            self.forget(path, key)

    def changed(self, path: str) -> None:
        """Pass a change on to the viewers showing the file; watch it
        again when an editor that saves by renaming ended the watch.

        Arguments:
        * `path` (`str`): The file.
        """
        # Seen now, so that the poll does not pass it on again.
        if path in self.viewers:
            self.stamps[path] = stamp(path)
        viewer: DocBrowser
        for viewer in list(self.viewers.get(path, {}).values()):
            viewer.reread.start()
        if not self.alive():
            return
        if Path(path).is_file() and path not in self.watcher.files():
            self.watcher.addPath(path)


# Function `stamp()`:
def stamp(path: str) -> int:
    """Return a file's modification time, in nanoseconds.

    Arguments:
    * `path` (`str`): The file.

    Returns:
    * (`int`): Its `st_mtime_ns`; -1 when it can not be read.
    """
    try:
        return Path(path).stat().st_mtime_ns
    except OSError:
        return -1


# The one shared watcher, made on first use (`shared()`).
WATCHER: list[SharedWatcher] = []


def shared() -> SharedWatcher:
    """Return the one file watcher, made the first time (#g45).

    Returns:
    * (`SharedWatcher`): It.
    """
    if not WATCHER:
        WATCHER.append(SharedWatcher())
    return WATCHER[0]


class BookButtons(QWidget):
    """A book's [Prev Page], [Up] and [Next Page] buttons, shown only while the
    page is in a book (`T.d~8` #S9).

    Attributes:
    * `book` (`Place | None`):
      Where the page is in its book, or `None`.
    * `browser` (`DocBrowser`):
      The page they move.
    * `following` (`QPushButton`):
      Goes to the book's next page.
    * `previous` (`QPushButton`):
      Goes to the book's page before.
    * `up` (`QPushButton`):
      Goes to the chapter the page is nested under, or the book's
      contents.
    """

    def __init__(self, browser: DocBrowser) -> None:
        """Make the buttons, hidden.

        Arguments:
        * `browser` (`DocBrowser`):
          The page they move.
        """
        # In a row, no margins, so that they sit among the others.
        super().__init__()
        self.browser: DocBrowser = browser
        self.book: Place | None = None
        # Named for what they step through (`T.ge~4` #o45).
        self.previous: QPushButton = QPushButton("Prev Page")
        self.up: QPushButton = QPushButton("Up")
        self.following: QPushButton = QPushButton("Next Page")
        self.previous.clicked.connect(self.go_previous)
        self.up.clicked.connect(self.go_up)
        self.following.clicked.connect(self.go_following)
        row: QHBoxLayout = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        button: QPushButton
        for button in (self.previous, self.up, self.following):
            row.addWidget(button)
        self.hide()

    def show_book(self, path: Path) -> None:
        """Show the buttons when the page is in a book.

        Arguments:
        * `path` (`Path`):
          The page.
        """
        # Each enabled only when it goes somewhere.
        self.book = place(path) if path.suffix == ".md" else None
        self.setVisible(self.book is not None)
        if self.book is not None:
            self.previous.setEnabled(self.book.previous is not None)
            self.up.setEnabled(self.book.up is not None)
            self.following.setEnabled(self.book.following is not None)

    def go(self, path: Path | None) -> None:
        """Show a page of the book.

        Arguments:
        * `path` (`Path | None`):
          The page, or `None` (nothing is done).
        """
        if path is not None:
            self.browser.setSource(QUrl.fromLocalFile(str(path)))

    def go_previous(self) -> None:
        """Show the book's page before this one ([Prev Page])."""
        self.go(None if self.book is None else self.book.previous)

    def go_up(self) -> None:
        """Show the page this one is nested under ([Up])."""
        self.go(None if self.book is None else self.book.up)

    def go_following(self) -> None:
        """Show the book's next page ([Next Page])."""
        self.go(None if self.book is None else self.book.following)


# Function `button_row()`:
def button_row(widgets: Sequence[QWidget]) -> QWidget:
    """Return a page bar's row of buttons, wrapping onto more lines
    when the view is narrow, so that the page reflows at any width
    (`T.d~8` #e48): a page tab's and the Preview's (`T.ge~4` #o43a).

    Arguments:
    * `widgets` (`Sequence[QWidget]`): The buttons, in order.

    Returns:
    * (`QWidget`): The row.
    """
    row: QWidget = QWidget()
    buttons: FlowLayout = FlowLayout(row)
    buttons.setContentsMargins(0, 0, 0, 0)
    widget: QWidget
    for widget in widgets:
        buttons.addWidget(widget)
    return row


# Function `home_shown()`:
def home_shown(path: Path) -> str:
    """Return a path as shown, the home directory as `~`, so that it
    pastes into a shell (#970).

    Arguments:
    * `path` (`Path`): The path.

    Returns:
    * (`str`): It as shown.
    """
    if path.is_relative_to(Path.home()):
        return str(Path("~") / path.relative_to(Path.home()))
    return str(path)


class PathLabel(QLabel):
    """A path that never sets how wide its panel is (`T.d~8` #970):
    shortened in the middle with "…" to the room it is given, the
    file's name kept; the full path in its tooltip, and right-click
    [Copy Path].

    Attributes:
    * `full` (`str`): The path shown, before it is shortened.
    * `copied` (`str`): The path [Copy Path] copies (`~` expanded).
    """

    def __init__(self) -> None:
        """Make an empty label."""
        # Any width, from nothing up: the user sizes the window.
        super().__init__()
        self.full: str = ""
        self.copied: str = ""
        self.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.setMinimumWidth(0)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        copy: QAction = QAction("Copy Path", self)
        copy.triggered.connect(self.copy_path)
        self.addAction(copy)

    def set_path(self, shown: str, copied: str) -> None:
        """Show a path.

        Arguments:
        * `shown` (`str`): It as shown (`~` for the home directory).
        * `copied` (`str`): It in full, for the tooltip and copying.
        """
        self.full = shown
        self.copied = copied
        self.setToolTip(copied)
        self.fit()

    def fit(self) -> None:
        """Shorten the path to the label's width."""
        self.setText(
            self.fontMetrics().elidedText(
                self.full, Qt.TextElideMode.ElideMiddle, self.width()
            )
        )

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        """Shorten the path again (Qt's override).

        Arguments:
        * `event` (`QResizeEvent`): The resize.
        """
        super().resizeEvent(event)
        self.fit()

    def copy_path(self) -> None:
        """Put the full path on the clipboard ([Copy Path])."""
        QApplication.clipboard().setText(self.copied)


class BrowseButton(QPushButton):
    """[Open in Browser]: a page in the user's own browser, served by
    the GUI (`doc_server`, `T.d~3` #S4), its links to every source's
    pages working there; greyed with why when its source is not
    served.

    Attributes:
    * `view` (`DocView`):
      The view whose page it opens; its `problem` says what fails.
    """

    def __init__(self, view: "DocView") -> None:
        """Make the button for a view's pages.

        Arguments:
        * `view` (`DocView`):
          The view.
        """
        super().__init__("Open in Browser")
        self.view: DocView = view
        self.clicked.connect(self.open_page)
        view.browser.sourceChanged.connect(self.show_state)

    def page(self) -> Path:
        """Return the page the view shows.

        Returns:
        * (`Path`): its `.md` file.
        """
        return Path(self.view.browser.page.toLocalFile())

    def show_state(self) -> None:
        """Grey the button, saying why, when the page is not served."""
        problem: str = doc_server.page_problem(self.page())
        self.setEnabled(not problem)
        self.setToolTip(
            problem
            or "Open this page in your own browser; it is served while "
            "this program runs"
        )

    def open_page(self) -> None:
        """Open the page at its address on the GUI's port."""
        try:
            address: str = doc_server.running().page_url(self.page())
        except OSError as error:
            self.view.problem.emit(f"Not opened: {error}")
            return
        if not address:
            self.view.problem.emit(doc_server.page_problem(self.page()))
            return
        if not launches.blocked(
            ("open", address)
        ) and not QDesktopServices.openUrl(QUrl(address)):
            self.view.problem.emit(f"No browser opened {address}.")
            return
        self.view.told.emit(f"Opened {address} in your browser.")


class PlayButton(QPushButton):
    """[▶ Play], on a tutorial's page: plays it in a new tab beside
    the page (`T.d~8` #D12, #c94a).

    Attributes:
    * `view` (`DocView`):
      The view whose page it plays, through its `play` signal.
    """

    def __init__(self, view: "DocView") -> None:
        """Make the button for a view's pages, shown on tutorials.

        Arguments:
        * `view` (`DocView`):
          The view.
        """
        super().__init__("▶ Play")
        self.view: DocView = view
        self.setToolTip("Play this tutorial step by step, in a new tab")
        self.clicked.connect(self.play_page)
        view.browser.sourceChanged.connect(self.show_state)
        self.hide()

    def page(self) -> Path:
        """Return the page the view shows.

        Returns:
        * (`Path`): its `.md` file.
        """
        return Path(self.view.browser.page.toLocalFile())

    def show_state(self) -> None:
        """Show the button only on a tutorial's page."""
        self.setVisible(is_tutorial(self.page()))

    def play_page(self) -> None:
        """Ask for the page to be played."""
        self.view.play.emit(str(self.page()))


# What [Edit] opens when no drawing is chosen (`T.ge~4` #o78).
MARKDOWN: str = "Markdown"


# Class `EditTarget`:
@dataclass(frozen=True, slots=True)
class EditTarget:
    """What [Edit]: WHAT opens now (`T.ge~4` #o75-#o80).

    Attributes:
    * `what` (`str`): The word on the button: `MARKDOWN`, or the
      drawing's kind.
    * `file` (`Path | None`): The file opened; `None` for none.
    * `why` (`str`): Why it may not be opened ("" when it may).
    * `drawing` (`bool`): Whether it is a drawing's source (opened in
      its editor's tab), not the page (opened in the editor chosen).

    Constructor:
    * `EditTarget(what, file, why, drawing)`
    """

    # Constructor arguments:
    what: str = field(init=True)
    file: Path | None = field(init=True)
    why: str = field(init=True)
    drawing: bool = field(init=True)


# The page bar's [Edit], whatever it opens (`T.ge~4` #u19).
EDIT_LABEL: str = "Edit"


# Class `EditButton`:
class EditButton(QPushButton):
    """The one [Edit] on a page's bar (`T.ge~4` #o75-#o80), last on
    its row, the text after it saying what a press opens: ": Markdown",
    the page, in the editor chosen; with an image chosen, ": KIND",
    its source, in its editor's tab.  Greyed, saying why, when it may
    not be changed.  Its label never changes (`R.ldr` Buttons,
    `T.ge~4` #u18, #u19).

    Attributes:
    * `browser` (`DocBrowser`): The page.
    * `page_file` (`Callable[[], tuple[Path | None, str]]`): The page
      shown, and why it may not be edited ("" when it may).
    * `what` (`QLabel`): The text after it, ": WHAT"; its row puts it
      last, after the button.
    * `page` (`Signal`): Asks for the page to be edited (`str`).
    * `drawing` (`Signal`): Asks for a drawing's source to be opened
      in its tab (`str`).
    """

    # The page to edit, and a drawing's source to open.
    page: Signal = Signal(str)
    drawing: Signal = Signal(str)

    def __init__(
        self,
        browser: DocBrowser,
        page_file: Callable[[], tuple[Path | None, str]],
    ) -> None:
        """Make the button, following the page and its chosen image.

        Arguments:
        * `browser` (`DocBrowser`): The page.
        * `page_file` (`Callable[[], tuple[Path | None, str]]`): The
          page shown, and why it may not be edited.
        """
        # One label for ever; what it opens said after it.
        super().__init__(EDIT_LABEL)
        self.browser: DocBrowser = browser
        self.page_file: Callable[[], tuple[Path | None, str]] = page_file
        self.what: QLabel = QLabel()
        browser.image_chosen.connect(self.show_state)
        self.clicked.connect(self.ask)
        self.show_state()

    def target(self) -> EditTarget:
        """Return what a press opens now.

        Returns:
        * (`EditTarget`): The chosen image's source, else the page.
        """
        # No page shown: nothing, whatever was chosen.
        file: Path | None
        why: str
        file, why = self.page_file()
        if file is not None:
            image: Path | None = self.browser.chosen_image()
            source: Path | None = (
                None
                if image is None
                else application.current().drawing_source(image)
            )
            if source is not None:
                return EditTarget(
                    application.current().drawing_kind(source),
                    source,
                    page_lock(source),
                    True,
                )
        return EditTarget(MARKDOWN, file, why, False)

    def show_state(self) -> None:
        """Say what a press opens, greyed with why when it may not."""
        target: EditTarget = self.target()
        self.what.setText(f": {target.what}")
        self.setEnabled(target.file is not None and not target.why)
        self.what.setEnabled(self.isEnabled())
        name: str = "" if target.file is None else target.file.name
        self.setToolTip(
            target.why
            or (
                f"Open {name} in its editor, in a tab"
                if target.drawing
                else f"Edit {name} in the editor chosen"
            )
        )

    def ask(self) -> None:
        """Ask for what the button says to be opened."""
        target: EditTarget = self.target()
        if target.file is None or target.why:
            return
        if target.drawing:
            self.drawing.emit(str(target.file))
        else:
            self.page.emit(str(target.file))


class DocView(QWidget):  # pylint: disable=too-many-instance-attributes
    """A document, its [Back], [Forward] and [Home] buttons, in a
    book its [Prev Page], [Up] and [Next Page] buttons too (#S9), and where its
    file is.

    Attributes:
    * `back` (`QPushButton`):
      Goes back a page.
    * `edit_button` (`EditButton`):
      [Edit]: WHAT, the page or the image chosen's source, greyed
      with why where the GUI does not change it (`T.d~8` #L7, #j46;
      `T.ge~4` #o75-#o80).
    * `notes` (`NoteBar`):
      The page's notes: [Note], and the box a note is written in
      (`T.d~8` #S6, #e55).
    * `book` (`BookButtons`):
      [Prev Page], [Up] and [Next Page], shown in a book.
    * `browser` (`DocBrowser`):
      The page.
    * `forward` (`QPushButton`):
      Goes forward again.
    * `home` (`QPushButton`):
      Goes to the first page shown.
    * `edit` (`Signal`):
      Asks for the page shown to be edited (`str`, its path), in the
      editor chosen.
    * `play` (`Signal`):
      Asks for a tutorial's page to be played (`str`, its path).
    * `problem` (`Signal`):
      Says what went wrong, for the top line (`str`).
    * `told` (`Signal`):
      Says what was done, for the top line (`str`).
    * `where` (`PathLabel`):
      The page's file, its full path (the home directory as `~`,
      so that it pastes into a shell), shortened to fit (#970).
    """

    # What went wrong, for the top line.
    problem: Signal = Signal(str)

    # What was done, for the top line (#d06).
    told: Signal = Signal(str)

    # A tutorial's page to play ([▶ Play]).
    play: Signal = Signal(str)

    # A page to edit ([Edit], `T.d~8` #L7).
    edit: Signal = Signal(str)

    def __init__(self, path: Path, parent: QWidget | None = None) -> None:
        """Show a document.

        Arguments:
        * `path` (`Path`):
          The `.md` file.
        * `parent` (`QWidget | None`):
          Its parent widget.
        """
        # The buttons are enabled only when they would go somewhere.
        super().__init__(parent)
        self.browser: DocBrowser = DocBrowser(self)
        self.back: QPushButton = QPushButton("Back")
        self.forward: QPushButton = QPushButton("Forward")
        self.home: QPushButton = QPushButton("Home")
        self.back.clicked.connect(self.browser.backward)
        self.forward.clicked.connect(self.browser.forward)
        self.home.clicked.connect(self.browser.home)
        self.browser.backwardAvailable.connect(self.back.setEnabled)
        self.browser.forwardAvailable.connect(self.forward.setEnabled)
        self.back.setEnabled(False)
        self.forward.setEnabled(False)
        self.book: BookButtons = BookButtons(self.browser)
        self.where: PathLabel = PathLabel()
        browse: BrowseButton = BrowseButton(self)
        player: PlayButton = PlayButton(self)
        self.edit_button: EditButton = EditButton(self.browser, self.page_file)
        self.edit_button.page.connect(self.edit)
        self.edit_button.drawing.connect(self._open_drawing)
        self.browser.sourceChanged.connect(self.show_where)

        # The page's notes (`T.d~8` #S6).
        self.notes: NoteBar = NoteBar(self.browser)
        self.notes.problem.connect(self.problem)
        self.browser.sourceChanged.connect(self._page_noted)

        # The buttons above the page, wrapping onto more lines when the
        # view is narrow, so that the page reflows at any width
        # (`T.d~8` #e48); the file's path on its own line, shortened.
        row: QWidget = button_row(
            (
                self.back,
                self.forward,
                self.home,
                self.book,
                player,
                self.notes.note_button,
                browse,
                self.edit_button,
                self.edit_button.what,
            )
        )
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(row)
        layout.addWidget(self.notes.guide_row)  # Under its button.
        layout.addWidget(self.where)
        layout.addWidget(self.browser, 1)
        layout.addWidget(self.notes)
        self.browser.show_file(path)
        self.notes.page_changed()

    def show_where(self) -> None:
        """Show where the page's file is, and its book's buttons."""
        path: Path = Path(self.browser.page.toLocalFile())
        self.where.set_path(home_shown(path), str(path))
        self.book.show_book(path)

        # [Edit] greyed, saying why, on a read only page (#j46).
        self.edit_button.show_state()

    def page_file(self) -> tuple[Path, str]:
        """Return the page shown, for [Edit]: Markdown.

        Returns:
        * (`tuple[Path, str]`): Its file, and why it may not be edited
          ("" when it may, #j46).
        """
        path: Path = Path(self.browser.page.toLocalFile())
        return path, page_lock(path)

    def _page_noted(self, _source: QUrl) -> None:
        """Show the notes of the page moved to (`T.d~8` #S6)."""
        self.notes.page_changed()

    def _open_drawing(self, source: str) -> None:
        """Open a drawing's source in its tab, as a link to it does
        ([Edit]: KIND).

        Arguments:
        * `source` (`str`): Its path.
        """
        out: Callable[[str], None] | None = self.browser.leave
        if out is not None:
            out(source)
