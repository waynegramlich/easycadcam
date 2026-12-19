"""A row of tabs ruled by a `TabPolicy`: the drawing editors' modes
(`T.ge~4` #q57-#q62).

The tabs look and act as a window's (`tab_bar.py`): each is coloured
by its state (closed light red, open and focused green), carries a
yellow circle (hollow, filled when chosen), and is dragged along the
row to a new place, taking every chosen tab with it.  What a click
does is the policy's: with `OneOpen`, a click on a closed tab opens
it, and a click on the open one is refused, its tooltip and the
`refused` signal saying why.  No eye, no X: one tab is always open.
"""

from collections.abc import Callable

from ..overrides import override
from ..packages import require
from ..tab_policy import OneOpen, TabPolicy, TabPolicyError, TabStrip

require("PySide6")

# PySide6 only after `require()` puts it on the path.
# pylint: disable=wrong-import-position,wrong-import-order

from PySide6.QtCore import QPoint, QRectF, Qt, Signal  # noqa: E402
from PySide6.QtGui import QMouseEvent, QPainter, QPaintEvent  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QFrame,
    QHBoxLayout,
    QSizePolicy,
    QWidget,
)

from .tab_bar import (  # noqa: E402
    CIRCLE,
    KEPT_LETTERS,
    ShortenedName,
    paint_circle,
    paint_tab,
    paint_tab_halo,
    show_mark_at,
)
from .theme import colors  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# What resting on a tab says (`R.ldr`: a control says what a press
# does).
CHOOSE_TAB: str = (
    "Click to choose this tab (filled) or not (hollow); dragging a "
    "chosen tab takes every chosen tab"
)
OPEN_TAB: str = "Click to change to this mode; drag to move the tab"

# The space always left beside a row's tabs, in pixels, so that there is
# somewhere to click to let the chosen ones go (`T.was~7` #w95).
EMPTY: int = 24


# Class `ModeCircle`:
class ModeCircle(QWidget):
    """A tab's yellow circle: hollow, filled when chosen.  Its tab's
    frame takes its clicks.

    Attributes:
    * `chosen` (`bool`): Whether its tab is chosen.
    """

    def __init__(self, *, chosen: bool) -> None:
        """Make the circle, its size fixed.

        Arguments:
        * `chosen` (`bool`): Whether its tab is chosen.
        """
        super().__init__()
        self.chosen: bool = chosen
        self.setFixedSize(CIRCLE + 2, CIRCLE + 2)
        self.setToolTip(CHOOSE_TAB)

    # Method `ModeCircle.paintEvent()`:
    @override
    def paintEvent(self, _event: QPaintEvent) -> None:
        """Draw the circle (Qt's override).

        Arguments:
        * `_event` (`QPaintEvent`): Unused.
        """
        painter: QPainter = QPainter(self)
        paint_circle(
            painter,
            QRectF(1.0, 1.0, CIRCLE, CIRCLE),
            filled=self.chosen,
            colour=colors().handle,
        )


# Class `ModeTab`:
class ModeTab(QFrame):
    """One tab: a press and release on its circle chooses it, on its
    name clicks it; a press and a move drags it.

    Attributes:
    * `owner` (`ModeTabs`): Its row.
    * `place` (`int`): Its place in the row.
    * `circle` (`ModeCircle`): Its circle.
    * `name` (`ShortenedName`): Its name, shortened with "..." when
      the row is narrow, as a window tab's (#b64).
    * `pressed` (`QPoint | None`): Where the left button went down,
      until it is released or a drag starts.
    * `dragging` (`bool`): Whether it is being dragged.
    """

    def __init__(self, owner: "ModeTabs", place: int) -> None:
        """Make the tab, coloured and labelled from its row's strip.

        Arguments:
        * `owner` (`ModeTabs`): Its row.
        * `place` (`int`): Its place in the row.
        """
        super().__init__()
        self.owner: ModeTabs = owner
        self.place: int = place
        self.pressed: QPoint | None = None
        self.dragging: bool = False
        strip: TabStrip = owner.strip
        self.setFrameShape(QFrame.Shape.StyledPanel)
        # Narrower than its whole name when the row is short of room.
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        paint_tab(
            self,
            opened=strip.opened[place],
            focused=strip.focus == place,
            tree=False,
        )

        # The circle, then the name; a refused click said on the name.
        layout: QHBoxLayout = QHBoxLayout(self)
        layout.setContentsMargins(3, 1, 3, 1)
        layout.setSpacing(3)
        self.circle: ModeCircle = ModeCircle(chosen=strip.chosen[place])
        layout.addWidget(self.circle)
        self.name: ShortenedName = ShortenedName(
            strip.names[place], KEPT_LETTERS
        )
        problem: str = owner.policy.click_problem(strip, place)
        self.name.setToolTip(owner.policy.tip(strip, place) or OPEN_TAB)
        if problem:
            self.name.setCursor(Qt.CursorShape.ForbiddenCursor)
        if strip.barred[place]:
            self.name.setStyleSheet(f"color: {colors().quiet}")
        layout.addWidget(self.name)

    # Method `ModeTab.paintEvent()`:
    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the tab, its halo when chosen (Qt's override).

        Arguments:
        * `event` (`QPaintEvent`): The paint.
        """
        super().paintEvent(event)
        if self.circle.chosen:
            paint_tab_halo(self)

    # Method `ModeTab.on_circle()`:
    def on_circle(self, spot: QPoint) -> bool:
        """Return whether a spot in the tab is on its circle (with a
        pixel of slack).

        Arguments:
        * `spot` (`QPoint`): The spot, in the tab.

        Returns:
        * (`bool`): Whether it is on the circle.
        """
        return self.circle.geometry().adjusted(-1, -1, 1, 1).contains(spot)

    # Method `ModeTab.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Note where the left button went down (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The press.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.pressed = event.position().toPoint()
            self.dragging = False

    # Method `ModeTab.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Drag once the pointer has moved far enough, the row's
        marker following it (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The move.
        """
        if self.pressed is None:
            return
        spot: QPoint = event.position().toPoint()
        moved: QPoint = spot - self.pressed
        if moved.manhattanLength() >= QApplication.startDragDistance():
            self.dragging = True
        if self.dragging:
            self.owner.show_mark(
                self.owner.place_at(self.mapTo(self.owner, spot).x())
            )

    # Method `ModeTab.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Drop a drag where it is; else a click on the circle
        chooses, on the rest clicks the name (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The release.
        """
        if self.pressed is None:
            return
        self.pressed = None
        spot: QPoint = event.position().toPoint()
        if self.dragging:
            self.dragging = False
            self.owner.mark.hide()
            self.owner.drop(
                self.place,
                self.owner.place_at(self.mapTo(self.owner, spot).x()),
            )
        elif self.on_circle(spot):
            self.owner.choose(self.place)
        else:
            self.owner.click(self.place)


# Class `ModeTabs`:
class ModeTabs(QWidget):  # pylint: disable=too-many-instance-attributes
    """A row of tabs, drawn from a `TabStrip` by a `TabPolicy`.

    Attributes:
    * `policy` (`TabPolicy`): Its rules.
    * `strip` (`TabStrip`): Its state.
    * `tabs` (`list[ModeTab]`): The tabs drawn, left to right.
    * `row` (`QHBoxLayout`): Their layout.
    * `mark` (`QWidget`): The marker where a drag would land.
    * `on_change` (`Callable[[str], None]`): Called with the focused
      tab's name after a click changes it.
    * `on_move` (`Callable[[], None]`): Called after tabs move, so
      that the order is kept.
    * `on_refused` (`Callable[[str], None]`): Called with why a
      click is refused, for the message line.
    """

    # Qt's signal, for those who listen: the focused tab's name.
    focus_changed: Signal = Signal(str)

    def __init__(
        self, names: list[str], policy: TabPolicy | None = None
    ) -> None:
        """Make the row, started by its policy.

        Arguments:
        * `names` (`list[str]`): The tabs' names, in their first
          order.
        * `policy` (`TabPolicy | None`): Its rules (`OneOpen` when
          `None`).
        """
        super().__init__()
        self.policy: TabPolicy = OneOpen() if policy is None else policy
        self.strip: TabStrip = TabStrip(list(names))
        self.policy.start(self.strip)
        self.on_change: Callable[[str], None] = _nothing
        self.on_move: Callable[[], None] = _nothing0
        self.on_refused: Callable[[str], None] = _nothing
        self.tabs: list[ModeTab] = []
        self.row: QHBoxLayout = QHBoxLayout(self)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(2)
        self.row.addSpacing(EMPTY)
        self.row.addStretch(1)
        self.mark: QWidget = QWidget(self)
        self.mark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.mark.hide()
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        self.redraw()

    # Method `ModeTabs.redraw()`:
    def redraw(self) -> None:
        """Draw the tabs afresh from the strip."""
        tab: ModeTab
        for tab in self.tabs:
            self.row.removeWidget(tab)
            tab.hide()  # At once: Qt deletes it only later.
            tab.deleteLater()
        self.tabs = []
        place: int
        for place in range(len(self.strip.names)):
            tab = ModeTab(self, place)
            self.row.insertWidget(place, tab)
            self.tabs.append(tab)

    # Method `ModeTabs.focused()`:
    def focused(self) -> str:
        """Return the focused tab's name.

        Returns:
        * (`str`): Its name.
        """
        return self.strip.focused()

    # Method `ModeTabs.click()`:
    def click(self, place: int) -> str:
        """Click a tab's name, as its policy says; a refusal is said
        to `on_refused`.

        Arguments:
        * `place` (`int`): The tab's place.

        Returns:
        * (`str`): Why it is refused, "" when it is not.
        """
        # A click changing nothing (the open tab of a row with one
        # open) does nothing, quietly (`T.ge~4` #u33).
        before: tuple[list[bool], int] = (
            list(self.strip.opened),
            self.strip.focus,
        )
        try:
            self.policy.click(self.strip, place)
        except TabPolicyError as error:
            self.on_refused(str(error))
            return str(error)
        if (self.strip.opened, self.strip.focus) == before:
            return ""
        self.redraw()
        self.on_change(self.focused())
        self.focus_changed.emit(self.focused())
        return ""

    # Method `ModeTabs.click_name()`:
    def click_name(self, name: str) -> str:
        """Click a tab's name by its name (for MCP and the kept
        focus).

        Arguments:
        * `name` (`str`): The tab's name.

        Returns:
        * (`str`): Why it is refused, "" when it is not.

        Raises:
        * `TabPolicyError`: when no tab has that name.
        """
        return self.click(self.strip.place(name))

    # Method `ModeTabs.place_named()`:
    def place_named(self, name: str) -> int:
        """Return a tab's place by its name (for MCP, `T.ge~4` #u37).

        Arguments:
        * `name` (`str`): The tab's name.

        Returns:
        * (`int`): Its place.

        Raises:
        * `ValueError`: when no tab has that name, naming those there
          are.
        """
        if name not in self.strip.names:
            names: str = ", ".join(self.strip.names)
            raise ValueError(f"no tab [{name}]; there are: {names}")
        return self.strip.place(name)

    # Method `ModeTabs.set_barred()`:
    def set_barred(self, name: str, why: str) -> None:
        """Bar a tab, greyed and saying why, or with "" let it be
        opened again; an open tab barred hands over to the first one
        not barred, which is said to `on_change`.

        Arguments:
        * `name` (`str`): The tab's name.
        * `why` (`str`): Why it is barred; "" for not.
        """
        before: str = self.focused()
        self.policy.set_barred(self.strip, self.strip.place(name), why)
        self.redraw()
        if self.focused() != before:
            self.on_change(self.focused())
            self.focus_changed.emit(self.focused())

    # Method `ModeTabs.choose()`:
    def choose(self, place: int) -> None:
        """Click a tab's circle: chosen, or let go.

        Arguments:
        * `place` (`int`): The tab's place.
        """
        self.policy.choose(self.strip, place)
        self.redraw()

    # Method `ModeTabs.set_chosen()`:
    def set_chosen(self, place: int, *, on: bool) -> None:
        """Choose a tab or let it go, as named (for MCP, `T.mi~2`
        #y07); already so, nothing changes.

        Arguments:
        * `place` (`int`): The tab's place.
        * `on` (`bool`): Whether it is to be chosen.
        """
        if self.strip.chosen[place] != on:
            self.choose(place)

    # Method `ModeTabs.let_go()`:
    def let_go(self) -> None:
        """Let every chosen tab go (`T.was~7` #w95)."""
        if any(self.strip.chosen):
            self.strip.chosen = [False] * len(self.strip.names)
            self.redraw()

    # Method `ModeTabs.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """A click on the row's empty space lets every chosen tab go;
        the tabs take their own clicks (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The release.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.let_go()

    # Method `ModeTabs.dragged()`:
    def dragged(self, place: int) -> list[str]:
        """Return the tabs a drag from a tab takes.

        Arguments:
        * `place` (`int`): The tab dragged.

        Returns:
        * (`list[str]`): Their names, left to right.
        """
        return self.policy.dragged(self.strip, place)

    # Method `ModeTabs.drop()`:
    def drop(self, place: int, at: int) -> None:
        """Drop the tab dragged from a place, with every chosen one
        when it is chosen, at another.

        Arguments:
        * `place` (`int`): The tab dragged.
        * `at` (`int`): Where it lands, counted before it leaves.
        """
        self.move_names(self.dragged(place), at)

    # Method `ModeTabs.move_names()`:
    def move_names(self, names: list[str], at: int) -> None:
        """Move just these tabs, whatever is chosen (for MCP,
        `T.mi~2` #y08).

        Arguments:
        * `names` (`list[str]`): The tabs.
        * `at` (`int`): Where they land, counted before they leave.
        """
        self.policy.move(self.strip, names, at=at)
        self.redraw()
        self.on_move()

    # Method `ModeTabs.restore()`:
    def restore(self, order: list[str], focus: str) -> None:
        """Put a kept order and focus back (#q63).

        Arguments:
        * `order` (`list[str]`): The kept order.
        * `focus` (`str`): The kept focused tab.
        """
        self.policy.restore(self.strip, order, focus)
        self.redraw()

    # Method `ModeTabs.place_at()`:
    def place_at(self, x: float) -> int:
        """Return where a tab dropped at an x lands: before the first
        tab whose middle is right of it.

        Arguments:
        * `x` (`float`): The drop's x, in the row.

        Returns:
        * (`int`): The place.
        """
        place: int
        tab: ModeTab
        for place, tab in enumerate(self.tabs):
            if tab.geometry().center().x() >= x:
                return place
        return len(self.tabs)

    # Method `ModeTabs.show_mark()`:
    def show_mark(self, place: int) -> None:
        """Show the marker where a drop would land, as the window's
        tab bar does.

        Arguments:
        * `place` (`int`): Where the drop would land.
        """
        show_mark_at(
            self.mark,
            [tab.geometry() for tab in self.tabs],
            place,
            self.width(),
        )


# Function `_nothing()`:
def _nothing(_text: str) -> None:
    """Do nothing with a text: the default of a row's callbacks.

    Arguments:
    * `_text` (`str`): Unused.
    """


# Function `_nothing0()`:
def _nothing0() -> None:
    """Do nothing: the default of `on_move`."""
