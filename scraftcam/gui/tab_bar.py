"""A window's row of tabs, drawn from `scraftcam.tabs` (`T.g~6` #G12).

Each tab is, left to right: a yellow circle saying it can be dragged
(#a68), its eye, which shows or hides its view (#b03), its name, and
an X that closes it (#b05; none on the tree tab).  The focused tab is
highlighted, as a browser's is.  The bar only draws and reports
clicks; the window changes the model and redraws it.
"""

import functools
import itertools
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import assert_never

from scraftcam.doc_pages import PageState, icon_svg
from scraftcam.gui.theme import colors
from scraftcam.gui.views import DROP_TAKEN, NODE_MIME
from scraftcam.packages import require
from scraftcam.tabs import Shape, TabWindow

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QByteArray,
    QEvent,
    QMimeData,
    QObject,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import (  # noqa: E402
    QBrush,
    QColor,
    QDrag,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QFontMetrics,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPalette,
    QPen,
    QPixmap,
    QResizeEvent,
)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QToolButton,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The drag circle's diameter and the eye's size, in pixels: the eye
# and the page icon as high as the circle (the user, `T.d~8` #g26).
CIRCLE: int = 9
EYE_WIDTH: int = 12
EYE_HEIGHT: int = CIRCLE

# The eye's colours (the user, #g26): a 75% green iris, brown lashes;
# its lids and pupil in the theme's ink.
IRIS: str = "#00bf00"
LASHES: str = "#8b5a2b"

# The page icon's size on a tab, in pixels: as high as the circle
# (#g26; the tree's is `views.DOC_ICON`).
PAGE_ICON: int = CIRCLE

# A running machine's tab (#b07): its mark, and why its X and open eye
# are greyed (#b07a: shown while running, unless its controller says
# otherwise, not yet read).
RUNNING_MARK: str = "▶"
RUNNING_CLOSE: str = "Running: stop the machine before closing its tab"
KEPT_SHOWN: str = "A running machine stays in view"

# A dragged tab's data: its bar's number in `BARS`, then its place.
TAB_MIME: str = "application/x-scraftcam-tab"

# What a tab's circle says (#c19, #c28).
SELECT: str = (
    "Click to select this tab (filled) or not (hollow); dragging a "
    "selected tab takes every selected tab"
)
RUNNING_SELECT: str = "Operating machines can not be selected."

# Every bar made, by number, so a drop finds the bar dragged from;
# the numbers given out.
BARS: dict[int, "TabBar"] = {}
BAR_NUMBERS: Iterator[int] = itertools.count(1)

# Whether a drag's pointer was last over one of our windows: a drag
# refused there springs back, one dropped elsewhere (the desktop)
# makes a new window (#b08d, #b08g).  Kept by `DragWatcher`.
DRAG_INSIDE: list[bool] = [False]

# The cursor shown where letting go makes a new window (#b53).
CURSOR_SIZE: int = 24
NEW_WINDOW_GREEN: str = "#2e9d3a"

# Our own drop feedback, since KWin on Wayland ignores Qt's drag
# cursor (#b56): the insertion marker's width; the new window
# strips' width, words and wait after a drag leaves our windows (a
# move between two of our widgets leaves one before entering the
# next).
MARK_WIDTH: int = 4
EDGE: int = 6
LET_GO: str = "Let go: new window"
OUTSIDE_MS: int = 60

# The drag under way and its two pictures: over our windows, and
# outside them with what letting go does (#c25).
DRAGGING: list[QDrag] = []
DRAG_PICTURES: list[QPixmap] = []

# The new window strips shown, by window (#b56).
STRIPS: dict[int, list[QWidget]] = {}

# A tab's name keeps at least its first letters, then "..." (#b64).
KEPT_LETTERS: int = 3
ELLIPSIS: str = "\u2026"

# What the eye and the X say under the pointer.
SHOW: str = "Show this tab's view"
PAGE_WRITTEN: str = "Show this tab's page"
PAGE_MISSING: str = "This page is not written yet: make it"
HIDE: str = "Hide this tab's view"
CLOSE: str = "Close this tab (Ctrl+W)"
DRAG: str = (
    "Drag this tab along the bar to move it, onto another window's "
    "tabs, or onto the desktop for a new window; Ctrl+Tab and "
    "Ctrl+Shift+Tab step through the tabs"
)


# Class `DragCircle`:
class DragCircle(QWidget):
    """The yellow circle that says a tab can be dragged (#a68): hollow
    when the tab is not selected, filled when it is (#c19); red for a
    running machine's tab, which can be neither selected nor dragged
    (#c28).  A click toggles the selection; a press and move drags.

    Attributes:
    * `owner` (`TabBar | None`): Its bar, `None` for one drawn alone.
    * `place` (`int`): Its tab's place.
    * `selected` (`bool`): Whether its tab is selected.
    * `running` (`bool`): Whether its tab's machine runs.
    * `pressed` (`QPoint | None`): Where the left button went down,
      until it is released or a drag starts.
    """

    def __init__(
        self,
        owner: "TabBar | None" = None,
        place: int = -1,
        *,
        selected: bool = False,
        running: bool = False,
    ) -> None:
        """Make the circle, its size fixed.

        Arguments:
        * `owner` (`TabBar | None`): Its bar.
        * `place` (`int`): Its tab's place.
        * `selected` (`bool`): Whether its tab is selected.
        * `running` (`bool`): Whether its tab's machine runs.
        """
        super().__init__()
        self.owner: TabBar | None = owner
        self.place: int = place
        self.selected: bool = selected
        self.running: bool = running
        self.pressed: QPoint | None = None
        self.setFixedSize(CIRCLE + 2, CIRCLE + 2)
        self.setToolTip(RUNNING_SELECT if running else SELECT)

    def paintEvent(self, _event: QPaintEvent) -> None:
        """Draw the circle: in the outline editor's handle colour,
        filled when selected, hollow when not; red when running.

        Arguments:
        * `_event` (`QPaintEvent`): Unused.
        """
        painter: QPainter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colour: QColor = QColor(
            colors().problem if self.running else colors().handle
        )
        filled: bool = self.selected or self.running
        painter.setPen(QPen(QColor(colors().ink) if filled else colour, 1.5))
        painter.setBrush(QBrush(colour) if filled else Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QRectF(1.0, 1.0, CIRCLE, CIRCLE))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Note where the left button went down (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The press.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.pressed = event.position().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Drag the tab once the pointer has moved far enough (Qt's
        override).

        Arguments:
        * `event` (`QMouseEvent`): The move.
        """
        if self.pressed is None or self.owner is None:
            return
        moved: QPoint = event.position().toPoint() - self.pressed
        if moved.manhattanLength() >= QApplication.startDragDistance():
            self.pressed = None
            self.owner.drag_tab(self.place)

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
        """A press and release with no drag toggles the selection (Qt's
        override).

        Arguments:
        * `_event` (`QMouseEvent`): Unused.
        """
        if self.pressed is not None and self.owner is not None:
            self.pressed = None
            self.owner.on_circle(self.place)


# Class `DragWatcher`:
class DragWatcher(QObject):
    """Keeps `DRAG_INSIDE` as drags enter and leave our widgets, and
    shows the new window strips while a drag is outside them (#b56).

    Attributes:
    * `outside` (`QTimer`): Started when a drag leaves a widget; when
      it fires with the drag still outside, the strips show.
    """

    def __init__(self) -> None:
        """Make the watcher and its timer."""
        super().__init__()
        self.outside: QTimer = QTimer(self)
        self.outside.setSingleShot(True)
        self.outside.setInterval(OUTSIDE_MS)
        self.outside.timeout.connect(self.check_outside)

    def check_outside(self) -> None:
        """Show the strips if the drag is still outside our windows."""
        if not DRAG_INSIDE[0]:
            show_strips(True)

    def eventFilter(self, _watched: QObject, event: QEvent) -> bool:
        """Note a drag entering or leaving any of our widgets (Qt's
        override).

        Arguments:
        * `_watched` (`QObject`): Unused.
        * `event` (`QEvent`): The event.

        Returns:
        * (`bool`): False: the event goes on.
        """
        kind: QEvent.Type = event.type()
        if kind in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            DRAG_INSIDE[0] = True
            self.outside.stop()
            if STRIPS:
                show_strips(False)
        elif kind == QEvent.Type.DragLeave:
            DRAG_INSIDE[0] = False
            self.outside.start()
        return False


# Function `show_strips()`:
def show_strips(shown: bool) -> None:
    """Show or take away the new window strips: green along each of
    our windows' edges, "Let go: new window" along the bottom, while a
    drag is outside them (#b56); they never take the mouse.

    Arguments:
    * `shown` (`bool`): True to show them, False to take them away.
    """
    # The drag's picture says what letting go does (#c25).
    if DRAGGING and len(DRAG_PICTURES) == 2:
        DRAGGING[0].setPixmap(DRAG_PICTURES[1 if shown else 0])

    # Away.
    strip: QWidget
    for strips in STRIPS.values():
        for strip in strips:
            strip.hide()
            strip.deleteLater()
    STRIPS.clear()
    if not shown:
        return

    # Along each window holding a bar.
    tops: dict[int, QWidget] = {
        id(owner.window()): owner.window()
        for owner in BARS.values()
        if not owner.window().isHidden()
    }
    top: QWidget
    for key, top in tops.items():
        style: str = (
            f"background: {NEW_WINDOW_GREEN}; color: white; font-weight: bold"
        )
        words: QLabel = QLabel(LET_GO, top)
        words.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tall: int = words.sizeHint().height() + 4
        width: int = top.width()
        height: int = top.height()
        made: list[QWidget] = [words]
        words.setGeometry(0, height - tall, width, tall)
        place: tuple[int, int, int, int]
        for place in (
            (0, 0, width, EDGE),
            (0, 0, EDGE, height),
            (width - EDGE, 0, EDGE, height),
        ):
            made.append(QLabel(top))
            made[-1].setGeometry(*place)
        for strip in made:
            strip.setStyleSheet(style)
            strip.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            strip.show()
            strip.raise_()
        STRIPS[key] = made


# Function `watching()`:
@contextmanager
def watching() -> Iterator[None]:
    """Keep `DRAG_INSIDE` while a drag runs: the watcher is on the
    application only then, since a Python filter on every event would
    slow the whole GUI.

    Yields:
    * (`None`): Nothing; the drag runs.
    """
    application: QApplication | None = _application()
    watcher: DragWatcher = DragWatcher()
    if application is not None:
        application.installEventFilter(watcher)
    try:
        yield
    finally:
        if application is not None:
            application.removeEventFilter(watcher)
        watcher.outside.stop()
        show_strips(False)
        owner: TabBar
        for owner in BARS.values():
            owner.mark.hide()


# Class `ShortenedName`:
class ShortenedName(QLabel):
    """A tab's name, shortened with "..." to the room it has, never to
    fewer than its first `keep` characters (#b64).  `text()` stays
    the whole name.

    Attributes:
    * `keep` (`int`): How many leading characters always show.
    """

    def __init__(self, text: str, keep: int) -> None:
        """Make the name.

        Arguments:
        * `text` (`str`): The whole name.
        * `keep` (`int`): How many leading characters always show.
        """
        super().__init__(text)
        self.keep: int = keep

    def minimumSizeHint(self) -> QSize:
        """Return its least size: the kept characters and "..." (Qt's
        override).

        Returns:
        * (`QSize`): The size.
        """
        whole: QSize = super().minimumSizeHint()
        text: str = self.text()
        least: str = (
            text if len(text) <= self.keep else text[: self.keep] + ELLIPSIS
        )
        return QSize(
            self.fontMetrics().horizontalAdvance(least), whole.height()
        )

    def shown(self) -> str:
        """Return the name as it fits its width now.

        Returns:
        * (`str`): The whole name, or its start and "...".
        """
        text: str = self.text()
        metrics: QFontMetrics = self.fontMetrics()
        if metrics.horizontalAdvance(text) <= self.width():
            return text
        fitted: str = metrics.elidedText(
            text, Qt.TextElideMode.ElideRight, self.width()
        )
        least: str = text[: self.keep] + ELLIPSIS
        return fitted if len(fitted) > len(least) else least

    def paintEvent(self, _event: QPaintEvent) -> None:
        """Draw the name as it fits (Qt's override).

        Arguments:
        * `_event` (`QPaintEvent`): Unused.
        """
        painter: QPainter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.drawText(
            self.rect(),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            self.shown(),
        )


# Class `TabFrame`:
class TabFrame(QFrame):
    """One tab: a press and a move drag it; a press and a release on
    its name or circle click its name.

    Attributes:
    * `owner` (`TabBar`): Its bar.
    * `place` (`int`): Its place on the bar.
    * `pressed` (`QPoint | None`): Where the left button went down,
      until it is released or a drag starts.
    """

    def __init__(self, owner: "TabBar", place: int) -> None:
        """Make the tab's frame.

        Arguments:
        * `owner` (`TabBar`): Its bar.
        * `place` (`int`): Its place on the bar.
        """
        super().__init__()
        self.owner: TabBar = owner
        self.place: int = place
        self.pressed: QPoint | None = None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Note where the left button went down (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The press.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.pressed = event.position().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Start dragging once the pointer has moved far enough (Qt's
        override).

        Arguments:
        * `event` (`QMouseEvent`): The move.
        """
        if self.pressed is None:
            return
        moved: QPoint = event.position().toPoint() - self.pressed
        if moved.manhattanLength() >= QApplication.startDragDistance():
            self.pressed = None
            self.owner.drag_tab(self.place)

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
        """A press and release with no drag clicks its name (Qt's
        override).

        Arguments:
        * `_event` (`QMouseEvent`): Unused.
        """
        if self.pressed is not None:
            self.pressed = None
            self.owner.on_name(self.place)


# Class `EyeButton`:
class EyeButton(QToolButton):
    """A tab's eye: open when its view shows, closed when not (#b03).

    Attributes:
    * `opened` (`bool`): Whether the eye is drawn open.
    """

    def __init__(self) -> None:
        """Make the eye, open, its size fixed."""
        super().__init__()
        self.opened: bool = True
        self.setFixedSize(EYE_WIDTH + 2, EYE_HEIGHT + 2)
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def sizeHint(self) -> QSize:
        """Return the eye's fixed size.

        Returns:
        * (`QSize`): Its size.
        """
        return QSize(EYE_WIDTH + 2, EYE_HEIGHT + 2)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw an open eye (lids and pupil) or a closed one (a lid
        and lashes), greyed when the eye can not be clicked.

        Arguments:
        * `event` (`QPaintEvent`): Passed on for the button's own
          frame.
        """
        # The button's frame under the pointer; then the eye.
        super().paintEvent(event)
        painter: QPainter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink: QColor = QColor(colors().ink if self.isEnabled() else "gray")
        painter.setPen(QPen(ink, 1.0))
        left: float = 1.0
        right: float = 1.0 + EYE_WIDTH
        middle: float = 1.0 + EYE_HEIGHT / 2.0
        spread: float = EYE_HEIGHT / 2.0 - 1.0

        # The lower lid, always; an open eye has its upper lid and
        # pupil, a closed one its lashes.
        lower: QPainterPath = QPainterPath(QPointF(left, middle))
        lower.quadTo(
            QPointF((left + right) / 2.0, middle + 2.0 * spread),
            QPointF(right, middle),
        )
        painter.drawPath(lower)
        if self.opened:
            upper: QPainterPath = QPainterPath(QPointF(left, middle))
            upper.quadTo(
                QPointF((left + right) / 2.0, middle - 2.0 * spread),
                QPointF(right, middle),
            )
            painter.drawPath(upper)

            # The iris, light blue (grey when greyed), then the pupil.
            centre: QPointF = QPointF((left + right) / 2.0, middle)
            iris: QColor = QColor(IRIS if self.isEnabled() else "gray")
            painter.setBrush(QBrush(iris))
            painter.drawEllipse(centre, EYE_HEIGHT / 4.0, EYE_HEIGHT / 4.0)
            painter.setBrush(QBrush(ink))
            painter.drawEllipse(centre, EYE_HEIGHT / 9.0, EYE_HEIGHT / 9.0)
            return

        # The lashes, brown (grey when greyed).
        painter.setPen(
            QPen(QColor(LASHES if self.isEnabled() else "gray"), 1.0)
        )
        step: float
        for step in (-0.6, 0.0, 0.6):
            x: float = (left + right) / 2.0 + step * spread * 1.4
            y: float = middle + spread * (1.0 - step * step * 0.5)
            painter.drawLine(
                QPointF(x, y), QPointF(x, y + EYE_HEIGHT * 3.0 / 16.0)
            )


# Function `paint_tree_tab()`:
def paint_tree_tab(frame: QFrame, *, focused: bool) -> None:
    """Colour the tree tab green, darker with a bold edge when focused
    (#b72).

    Arguments:
    * `frame` (`QFrame`): The tab.
    * `focused` (`bool`): True when it is the window's focused tab.
    """
    green: QPalette = frame.palette()
    green.setColor(
        frame.backgroundRole(),
        QColor(colors().tree_focus if focused else colors().tree_tab),
    )
    frame.setPalette(green)
    if focused:
        frame.setLineWidth(2)


# Class `PageButton`:
class PageButton(QToolButton):
    """A tab's page icon, as the tree's (`T.d~8` #c61, #g26): three
    lines when its page is written, else a red "?"; a shut lock for
    ours, an open one for the user's.

    Attributes:
    * `renderer` (`QSvgRenderer`): Draws the icon.
    """

    def __init__(self, state: PageState) -> None:
        """Make the icon, its size fixed.

        Arguments:
        * `state` (`PageState`): What it shows.
        """
        super().__init__()
        self.renderer: QSvgRenderer = QSvgRenderer(
            QByteArray(icon_svg(state, small=True).encode("utf-8"))
        )
        self.setFixedSize(PAGE_ICON + 2, PAGE_ICON + 2)
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(PAGE_WRITTEN if state.written else PAGE_MISSING)

    def sizeHint(self) -> QSize:
        """Return the icon's fixed size.

        Returns:
        * (`QSize`): Its size.
        """
        return QSize(PAGE_ICON + 2, PAGE_ICON + 2)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the icon over the button's own frame.

        Arguments:
        * `event` (`QPaintEvent`): Passed on for the button's frame.
        """
        super().paintEvent(event)
        painter: QPainter = QPainter(self)
        self.renderer.render(painter, QRectF(1, 1, PAGE_ICON, PAGE_ICON))


# The room between tabs, when they sit at their own widths.
TAB_GAP: int = 2


# Function `_left_edge()`:
def _left_edge(item: tuple[int, QWidget]) -> int:
    """Return a numbered tab's left edge, to sort tabs by place.

    Arguments:
    * `item` (`tuple[int, QWidget]`): A tab's place and frame.

    Returns:
    * (`int`): Its frame's left edge in the bar.
    """
    return item[1].geometry().left()


# Class `TabBar`:
# Each tab's widgets are kept in parallel lists, one per kind.
class TabBar(QWidget):  # pylint: disable=too-many-instance-attributes
    """A window's tabs, left to right (#G12).

    Attributes:
    * `on_name` (`Callable[[int], None]`): Called with a tab's place
      when its name is clicked.
    * `on_eye` (`Callable[[int], None]`): Called when its eye is.
    * `on_close` (`Callable[[int], None]`): Called when its X is.
    * `on_tab_drop` (`Callable[[TabBar, int, int], None]`): Called
      with the bar a tab was dragged from, its place there, and where
      it lands here (#G13).
    * `on_node_drop` (`Callable[[str, int], None]`): Called with a
      tree node dropped here and where it lands (#a98).
    * `on_desktop` (`Callable[[int], None]`): Called with a tab's
      place when it is dropped on the desktop (#b08d).
    * `frames` (`list[TabFrame]`): The tabs drawn, left to right.
    * `eyes` (`list[EyeButton]`): Their eyes.
    * `pages` (`list[PageButton | None]`): Their page icons (`None`
      for a tab with no page, and the tree tab's, `T.d~8` #g26).
    * `on_page` (`Callable[[int], None]`): Called with a tab's place
      when its page icon is.
    * `names` (`list[ShortenedName]`): Their names.
    * `closers` (`list[QToolButton | None]`): Their Xs (`None` for
      the tree tab).
    * `number` (`int`): Its key in `BARS`, carried by its dragged
      tabs.
    * `tree_place` (`int`): The tree tab's place, -1 for none.
    * `mark` (`QWidget`): The insertion marker, shown where a drag
      over the bar would land (#b56).
    * `spans` (`list[tuple[int, int] | None]`): Each tab's region's
      left edge and width in the bar (`set_spans()`, #b58), `None`
      for one not yet placed; empty until the window gives them.
    * `shapes` (`list[Shape]`): What sits under each tab (#c06),
      given with the spans.
    * `preview` (`str`): The node of the preview tab, its name in
      italics: opened by a tree click or a search, replaced by the
      next unless gone into (`T.d~8` #e49); "" for none.
    """

    def __init__(
        self,
        on_name: Callable[[int], None],
        on_eye: Callable[[int], None],
        on_close: Callable[[int], None],
    ) -> None:
        """Make an empty bar.

        Arguments:
        * `on_name` (`Callable[[int], None]`):
          Called with a tab's place when its name is clicked.
        * `on_eye` (`Callable[[int], None]`):
          Called when its eye is.
        * `on_close` (`Callable[[int], None]`):
          Called when its X is.
        """
        super().__init__()
        self.on_name: Callable[[int], None] = on_name
        self.on_eye: Callable[[int], None] = on_eye
        self.on_close: Callable[[int], None] = on_close
        self.on_tab_drop: Callable[[TabBar, int, int], None] = _nothing3
        self.on_node_drop: Callable[[str, int], None] = _nothing2
        self.on_desktop: Callable[[int], None] = _nothing1
        self.on_circle: Callable[[int], None] = _nothing1
        self.on_page: Callable[[int], None] = _nothing1
        self.pages: list[PageButton | None] = []
        self.selected: list[bool] = []
        self.running: list[bool] = []
        self.frames: list[TabFrame] = []
        self.eyes: list[EyeButton] = []
        self.names: list[ShortenedName] = []
        self.closers: list[QToolButton | None] = []
        self.spans: list[tuple[int, int] | None] = []
        self.shapes: list[Shape] = []
        self.tree_place: int = -1
        self.preview: str = ""
        self.mark: QWidget = QWidget(self)
        self.mark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.mark.hide()
        self.setAcceptDrops(True)
        # Numbered, never by `id()`: a closed bar's late `destroyed`
        # could otherwise drop a newer bar given the same `id()`.
        self.number: int = next(BAR_NUMBERS)
        BARS[self.number] = self
        self.destroyed.connect(functools.partial(BARS.pop, self.number, None))

    def show_tabs(  # pylint: disable=too-many-arguments
        self,
        holder: TabWindow,
        titles: list[str],
        eye_problems: list[str],
        *,
        running: list[bool] | None = None,
        selected: list[bool] | None = None,
        pages: list[PageState | None] | None = None,
    ) -> None:
        """Draw a window's tabs afresh.

        Arguments:
        * `holder` (`TabWindow`):
          The window's tabs.
        * `titles` (`list[str]`):
          Each tab's name, in the same order.
        * `eye_problems` (`list[str]`):
          Why each tab's eye can not be clicked, "" when it can.
        * `running` (`list[bool] | None`):
          Whether each tab's machine is running (#b07); `None` for
          none.
        * `selected` (`list[bool] | None`):
          Whether each tab is selected (#c19); `None` for none.
        * `pages` (`list[PageState | None] | None`):
          Each tab's page icon (`T.d~8` #g26), `None` for none; `None`
          for no icons at all.
        """
        count: int = len(holder.tabs)
        self.running = [False] * count if running is None else list(running)
        self.selected = [False] * count if selected is None else list(selected)

        # The old tabs go.
        frame: TabFrame
        for frame in self.frames:
            frame.hide()
            frame.setParent(None)
            frame.deleteLater()
        self.frames = []
        self.eyes = []
        self.pages = []
        self.names = []
        self.closers = []

        # Each tab, before the stretch at the end; where the tree's is.
        self.tree_place = next(
            (place for place, tab in enumerate(holder.tabs) if tab.is_tree()),
            -1,
        )
        place: int
        for place, tab in enumerate(holder.tabs):
            self.add_tab(
                place,
                titles[place],
                eye=tab.eye,
                eye_problem=eye_problems[place],
                tree=tab.is_tree(),
                focused=place == holder.focus,
                running=running is not None and running[place],
                page=None if pages is None else pages[place],
            )
            if tab.node == self.preview:
                italic: QFont = self.names[-1].font()
                italic.setItalic(True)
                self.names[-1].setFont(italic)

        # As high as a tab; placed over the panes, as last known.
        if self.frames:
            self.setFixedHeight(self.frames[0].sizeHint().height())
        self.line_up()

    def add_tab(  # pylint: disable=too-many-arguments
        self,
        place: int,
        title: str,
        *,
        eye: bool,
        eye_problem: str,
        tree: bool,
        focused: bool,
        running: bool = False,
        page: PageState | None = None,
    ) -> None:
        """Add one tab at the bar's end.

        Arguments:
        * `place` (`int`):
          Its place, given back by its clicks.
        * `title` (`str`):
          Its name.
        * `eye` (`bool`):
          Whether its view shows.
        * `eye_problem` (`str`):
          Why its eye can not be clicked, "" when it can.
        * `tree` (`bool`):
          True for the tree tab, which has no X.
        * `focused` (`bool`):
          True for the window's focused tab, highlighted.
        * `running` (`bool`):
          True for a running machine's tab: "▶" before its name, in
          red (not color alone), its X greyed (#b07, #b08h); its eye
          is greyed by the window, as its controller says (#b07a).
        * `page` (`PageState | None`):
          Its page icon, beside the eye, as the tree's (`T.d~8`
          #g26); `None` for none (the tree tab has none, #g27).
        """
        # The frame, highlighted when focused.
        frame: TabFrame = TabFrame(self, place)
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        frame.setAutoFillBackground(True)
        frame.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        frame.setBackgroundRole(
            QPalette.ColorRole.Highlight
            if focused
            else QPalette.ColorRole.Button
        )
        if tree:
            paint_tree_tab(frame, focused=focused)
        layout: QHBoxLayout = QHBoxLayout(frame)
        layout.setContentsMargins(3, 1, 3, 1)
        layout.setSpacing(3)
        layout.addWidget(
            DragCircle(
                self,
                place,
                selected=self.selected[place],
                running=running,
            )
        )

        # The eye.
        eye_button: EyeButton = EyeButton()
        eye_button.opened = eye
        eye_button.setEnabled(not eye_problem)
        eye_button.setToolTip(eye_problem or (HIDE if eye else SHOW))
        eye_button.clicked.connect(functools.partial(self.on_eye, place))
        layout.addWidget(eye_button)

        # The page icon, beside the eye, away from the X (#g26).
        self.pages.append(None if tree else self.page_button(place, page))
        if self.pages[-1] is not None:
            layout.addWidget(self.pages[-1])

        # The name; the X.
        mark: str = f"{RUNNING_MARK} " if running else ""
        name: ShortenedName = ShortenedName(
            f"{mark}{title}", len(mark) + KEPT_LETTERS
        )
        name.setToolTip(DRAG)
        if running:
            name.setStyleSheet(f"color: {colors().problem}")
        layout.addWidget(name)
        closer: QToolButton | None = None
        if not tree:
            closer = QToolButton()
            closer.setText("✕")
            closer.setAutoRaise(True)
            closer.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            closer.setToolTip(RUNNING_CLOSE if running else CLOSE)
            closer.setEnabled(not running)
            closer.clicked.connect(functools.partial(self.on_close, place))
            layout.addWidget(closer)

        # Kept; placed by `line_up()`.
        frame.setParent(self)
        frame.show()
        self.frames.append(frame)
        self.eyes.append(eye_button)
        self.names.append(name)
        self.closers.append(closer)

    def page_button(
        self, place: int, page: PageState | None
    ) -> PageButton | None:
        """Return a tab's page icon, its press passed on (`T.d~8`
        #g26).

        Arguments:
        * `place` (`int`): The tab's place.
        * `page` (`PageState | None`): What it shows; `None` for none.

        Returns:
        * (`PageButton | None`): the icon; `None` when there is no page.
        """
        if page is None:
            return None
        made: PageButton = PageButton(page)
        made.clicked.connect(functools.partial(self.page_clicked, place))
        return made

    def page_clicked(self, place: int) -> None:
        """Pass a press on a tab's page icon on, to `on_page` as it is
        now (set after the bar is made).

        Arguments:
        * `place` (`int`): The tab's place.
        """
        self.on_page(place)

    def drag_tab(self, place: int) -> None:
        """Drag a tab: dropped on a bar it moves there; dropped on the
        desktop it makes a new window; refused or cancelled (Escape),
        it springs back (#b08d, #b08g).

        Arguments:
        * `place` (`int`): The tab's place.
        """
        # A running machine's tab stays (#c28).
        if self.running[place]:
            self.on_circle(place)
            return
        data: QMimeData = QMimeData()
        data.setData(TAB_MIME, QByteArray(f"{self.number} {place}".encode()))
        drag: QDrag = QDrag(self)
        drag.setMimeData(data)

        # Its picture: the tab, or every selected tab in a row (#c26);
        # outside our windows, with what letting go does (#c25).
        places: list[int] = (
            [index for index, chosen in enumerate(self.selected) if chosen]
            if self.selected[place]
            else [place]
        )
        pictures: list[QPixmap] = [
            self.frames[index].grab() for index in places
        ]
        DRAG_PICTURES[:] = [
            row_picture(pictures, ""),
            row_picture(pictures, LET_GO),
        ]
        DRAGGING[:] = [drag]
        drag.setPixmap(DRAG_PICTURES[0])
        try:
            run_drag(drag, Qt.DropAction.MoveAction, Qt.DropAction.MoveAction)
        finally:
            DRAGGING.clear()
            DRAG_PICTURES.clear()
        if left_outside():
            self.on_desktop(place)

    def place_at(self, x: float) -> int:
        """Return where a tab dropped at an x lands: before the first
        tab whose middle is right of it.

        Arguments:
        * `x` (`float`): The drop's x, in the bar.

        Returns:
        * (`int`): The place.
        """
        place: int
        frame: TabFrame
        for place, frame in sorted(enumerate(self.frames), key=_left_edge):
            if frame.geometry().center().x() >= x:
                return place
        return len(self.frames)

    def least_width(self, place: int) -> int:
        """Return a tab's least width: its circle, eye, the first
        letters of its name and "...", and its X (#b64, #b65).

        Arguments:
        * `place` (`int`): The tab's place.

        Returns:
        * (`int`): The width, in pixels.
        """
        return self.frames[place].minimumSizeHint().width()

    def set_spans(
        self, spans: list[tuple[int, int] | None], found: list[Shape]
    ) -> None:
        """Place the tabs over their regions (#b58, #c06).

        Arguments:
        * `spans` (`list[tuple[int, int] | None]`): Each tab's region's
          left edge and width in the bar, `None` for a hidden one.
        * `found` (`list[Shape]`): What sits under each tab
          (`tabs.shapes()`).
        """
        self.spans = spans
        self.shapes = found
        self.line_up()

    def line_up(self) -> None:
        """Place the tabs, in the user's order (#b58, #b66): an open
        tab over its view, a block's over its block, a stripe's tab
        with the stripe at its left, centre or right (#c03, #c06,
        #c07); open tabs give way to the closed tabs hanging over
        them, and the open tree's tab, wider than its squeezed sliver,
        is centred over it but moves off a closed neighbour's tab
        (#b89, #c08).  Until the window gives the regions, the tabs
        sit left to right at their own widths.
        """
        height: int = self.height()
        frame: TabFrame
        place: int

        # No spans yet (or stale): left to right.
        if len(self.spans) != len(self.frames) or len(self.shapes) != len(
            self.spans
        ):
            left: int = 0
            for frame in self.frames:
                own: int = frame.sizeHint().width()
                frame.setGeometry(left, 0, own, height)
                left += own + TAB_GAP
            return

        # Each where its shape puts it.
        count: int = len(self.spans)
        places: list[list[int]] = [
            self.wanted_place(place) for place in range(count)
        ]
        closed: list[bool] = [shape is not Shape.OPEN for shape in self.shapes]

        # An open tab gives way to its closed neighbours' tabs; when
        # what is left is narrower than it (the tree's sliver), it is
        # squeezed: centred over what is left, off its closed
        # neighbours' tabs, inside the bar (#b89, #c06, #c08).
        squeezed: list[bool] = [
            not closed[place] and self.fit_open(places, closed, place)
            for place in range(count)
        ]

        # Open tabs give way to a squeezed neighbour's tab.
        for place in range(count):
            if closed[place] or squeezed[place]:
                continue
            if place > 0 and squeezed[place - 1]:
                places[place][0] = max(places[place][0], places[place - 1][1])
            if place + 1 < count and squeezed[place + 1]:
                places[place][1] = min(places[place][1], places[place + 1][0])
        for place, frame in enumerate(self.frames):
            frame.setGeometry(
                places[place][0],
                0,
                places[place][1] - places[place][0],
                height,
            )

    def fit_open(
        self, places: list[list[int]], closed: list[bool], place: int
    ) -> bool:
        """Place an open tab, given way to its closed neighbours' tabs;
        when what is left is narrower than it, squeezed: centred over
        what is left, off its closed neighbours' tabs, inside the bar.

        Arguments:
        * `places` (`list[list[int]]`): Every tab's edges; this one's
          set here.
        * `closed` (`list[bool]`): Whether each tab is closed.
        * `place` (`int`): The open tab's place.

        Returns:
        * (`bool`): Whether it is squeezed.
        """
        count: int = len(places)
        span: tuple[int, int] | None = self.spans[place]
        start: int = places[place][0] if span is None else span[0]
        end: int = places[place][1] if span is None else span[0] + span[1]
        if place > 0 and closed[place - 1]:
            start = max(start, places[place - 1][1])
        if place + 1 < count and closed[place + 1]:
            end = min(end, places[place + 1][0])
        least: int = self.least_width(place)
        if end - start >= least:
            places[place] = [start, end]
            return False
        edge: int = (start + end - least) // 2
        if place > 0 and closed[place - 1]:
            edge = max(edge, places[place - 1][1])
        if place + 1 < count and closed[place + 1]:
            edge = min(edge, places[place + 1][0] - least)
        edge = max(0, min(edge, self.width() - least))
        places[place] = [edge, edge + least]
        return True

    def wanted_place(self, place: int) -> list[int]:
        """Return where a tab goes by its own region and shape alone
        (#c06, #c07).

        Arguments:
        * `place` (`int`): The tab's place.

        Returns:
        * (`list[int]`): Its left and right edges.
        """
        least: int = self.least_width(place)
        span: tuple[int, int] | None = self.spans[place]
        if span is None:
            return [0, least]
        start: int = span[0]
        width: int = span[1]
        centred: int = (2 * start + width - least) // 2
        shape: Shape = self.shapes[place]
        match shape:
            case Shape.OPEN | Shape.BLOCK:
                if width < least:
                    return [centred, centred + least]
                return [start, start + width]
            case Shape.LEFT:
                return [start, start + least]
            case Shape.RIGHT:
                return [start + width - least, start + width]
            case Shape.CENTRE:
                return [centred, centred + least]
            case _:
                assert_never(shape)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Place the tabs again for the new width (Qt's override).

        Arguments:
        * `event` (`QResizeEvent`): The resize.
        """
        super().resizeEvent(event)
        self.line_up()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Take a dragged tab or tree node (Qt's override).

        Arguments:
        * `event` (`QDragEnterEvent`): The drag.
        """
        if event.mimeData().hasFormat(TAB_MIME) or event.mimeData().hasFormat(
            NODE_MIME
        ):
            event.acceptProposedAction()
            self.show_mark(self.place_at(event.position().x()))

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        """Keep taking it while it moves, the marker following (Qt's
        override).

        Arguments:
        * `event` (`QDragMoveEvent`): The drag.
        """
        event.acceptProposedAction()
        self.show_mark(self.place_at(event.position().x()))

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        """Take the marker away (Qt's override).

        Arguments:
        * `event` (`QDragLeaveEvent`): The leave.
        """
        super().dragLeaveEvent(event)
        self.mark.hide()

    def show_mark(self, place: int) -> None:
        """Show the insertion marker where a drop would land: just left
        of the tab now at `place`, or right of the last (#b56).

        Arguments:
        * `place` (`int`): Where the drop would land.
        """
        if not self.frames:
            self.mark.hide()
            return
        # The middle of the gap before the tab at `place`, whatever
        # the gap: a handle, a divider or none.
        x: int = (
            self.frames[0].geometry().left()
            if place == 0
            else self.frames[-1].geometry().right() + 1
            if place >= len(self.frames)
            else (
                self.frames[place - 1].geometry().right()
                + 1
                + self.frames[place].geometry().left()
            )
            // 2
        )
        x = min(max(x - MARK_WIDTH // 2, 0), self.width() - MARK_WIDTH)
        self.mark.setStyleSheet(
            f"background: {colors().handle}; border: 1px solid {colors().ink}"
        )
        self.mark.setGeometry(x, 0, MARK_WIDTH, self.height())
        self.mark.show()
        self.mark.raise_()

    def dropEvent(self, event: QDropEvent) -> None:
        """Move a dropped tab here, or open dropped nodes here (Qt's
        override).

        Arguments:
        * `event` (`QDropEvent`): The drop.
        """
        if self.take_drop(event.mimeData(), event.position().x()):
            event.acceptProposedAction()

    def take_drop(self, data: QMimeData, x: float) -> bool:
        """Take a dropped tab or tree nodes at an x along the bar; the
        window calls it too, for a drop level with the bar beside it
        (#b56).

        Arguments:
        * `data` (`QMimeData`): What was dropped.
        * `x` (`float`): Where, along the bar.

        Returns:
        * (`bool`): True when it was taken.
        """
        # Taken here, whatever Qt reports to the drag (#b43); where it
        # lands; a tab from its bar and place.
        DROP_TAKEN[0] = True
        self.mark.hide()
        at: int = self.place_at(x)
        if data.hasFormat(TAB_MIME):
            number, place = bytes(data.data(TAB_MIME).data()).split()
            source: TabBar | None = BARS.get(int(number))
            if source is None:
                return False
            self.on_tab_drop(source, int(place), at)
            return True

        # Tree nodes, each in turn.
        paths: list[str] = (
            bytes(data.data(NODE_MIME).data()).decode().splitlines()
        )
        path: str
        for offset, path in enumerate(paths):
            self.on_node_drop(path, at + offset)
        return True


# Function `row_picture()`:
def row_picture(pictures: list[QPixmap], words: str) -> QPixmap:
    """Return tabs' pictures in a row, translucent, with words under
    them (#c25, #c26).

    Arguments:
    * `pictures` (`list[QPixmap]`): The tabs' pictures.
    * `words` (`str`): What letting go does, "" for none.

    Returns:
    * (`QPixmap`): The drag's picture.
    """
    width: int = sum(picture.width() for picture in pictures) + TAB_GAP * (
        len(pictures) - 1
    )
    high: int = max((picture.height() for picture in pictures), default=0)
    room: int = 0 if not words else QFontMetrics(QFont()).height() + 6
    if words:
        width = max(width, QFontMetrics(QFont()).horizontalAdvance(words) + 12)
    made: QPixmap = QPixmap(max(1, width), max(1, high + room))
    made.fill(QColor(0, 0, 0, 0))
    painter: QPainter = QPainter(made)
    painter.setOpacity(0.8)
    left: int = 0
    picture: QPixmap
    for picture in pictures:
        painter.drawPixmap(left, 0, picture)
        left += picture.width() + TAB_GAP
    if words:
        painter.fillRect(0, high, width, room, QColor(NEW_WINDOW_GREEN))
        painter.setPen(QColor("white"))
        painter.drawText(
            0, high, width, room, Qt.AlignmentFlag.AlignCenter, words
        )
    painter.end()
    return made


# Function `run_drag()`:
def run_drag(
    drag: QDrag, actions: Qt.DropAction, default: Qt.DropAction
) -> Qt.DropAction:
    """Run a drag until it is dropped or cancelled; tests replace this
    (a real drag blocks until the mouse lets go).

    Arguments:
    * `drag` (`QDrag`): The drag, its data set.
    * `actions` (`Qt.DropAction`): The actions it offers.
    * `default` (`Qt.DropAction`): The one taken when a drop takes
      any.

    Returns:
    * (`Qt.DropAction`): What the drop did; `IgnoreAction` when it was
      refused, cancelled (Escape), or dropped outside every window
      (then `DRAG_INSIDE` is False).
    """
    DRAG_INSIDE[0] = True
    DROP_TAKEN[0] = False
    drag.setDragCursor(new_window_cursor(), Qt.DropAction.IgnoreAction)
    with watching():
        done: Qt.DropAction = drag.exec(actions, default)
    return done


# Function `new_window_cursor()`:
def new_window_cursor() -> QPixmap:
    """Return the cursor a drag shows where nothing takes it, outside
    our windows: a green circle with a white "+", meaning "let go for a
    new window" (#b53; the "+" says it without color).

    Returns:
    * (`QPixmap`): The cursor's picture.
    """
    size: int = CURSOR_SIZE
    picture: QPixmap = QPixmap(size, size)
    picture.fill(QColor(0, 0, 0, 0))
    painter: QPainter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("black"), 1.0))
    painter.setBrush(QBrush(QColor(NEW_WINDOW_GREEN)))
    painter.drawEllipse(QRectF(1.0, 1.0, size - 2.0, size - 2.0))
    painter.setPen(QPen(QColor("white"), 3.0))
    middle: float = size / 2.0
    arm: float = size / 4.0
    painter.drawLine(
        QPointF(middle - arm, middle), QPointF(middle + arm, middle)
    )
    painter.drawLine(
        QPointF(middle, middle - arm), QPointF(middle, middle + arm)
    )
    painter.end()
    return picture


# Function `left_outside()`:
def left_outside() -> bool:
    """Tell whether the drag just ended was let go outside our windows:
    no window of ours took it, and the pointer had left them (#b43).
    A drag cancelled (Escape) over a window springs back.

    Returns:
    * (`bool`): True for a drop on the desktop.
    """
    outside: bool = not DROP_TAKEN[0] and not DRAG_INSIDE[0]
    return outside


# Function `_application()`:
def _application() -> QApplication | None:
    """Return the application, if there is one.

    Returns:
    * (`QApplication | None`): It, or `None`.
    """
    application: object = QApplication.instance()
    return application if isinstance(application, QApplication) else None


# Function `_nothing1()`:
def _nothing1(_place: int) -> None:
    """Do nothing (a bar's callback not yet set).

    Arguments:
    * `_place` (`int`): Unused.
    """


# Function `_nothing2()`:
def _nothing2(_node: str, _at: int) -> None:
    """Do nothing (a bar's callback not yet set).

    Arguments:
    * `_node` (`str`): Unused.
    * `_at` (`int`): Unused.
    """


# Function `_nothing3()`:
def _nothing3(_bar: "TabBar", _place: int, _at: int) -> None:
    """Do nothing (a bar's callback not yet set).

    Arguments:
    * `_bar` (`TabBar`): Unused.
    * `_place` (`int`): Unused.
    * `_at` (`int`): Unused.
    """
