"""The built-in [Edit] tab of a page (`T.d~8` #c63, #c64, #e59a,
#e64, #e66).

Markdown is typed on the left and the page as it is shown is on the
right, read again after each write; one scroll bar between them keeps
both in lock step (`lock_step`), and the Markdown has Emacs's
commonest keys (`emacs_keys`).
"""

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QFontDatabase, QTextBlock, QTextCursor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollBar,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import lock_step
from ..gui.emacs_keys import emacs_keys
from .doc_viewer import DocBrowser
from .note_bar import NoteBar

# How long typing and resizing settle before the knots are remade.
KNOTS_MS: int = 100


# Class `PageEdit`:
class PageEdit(QWidget):  # pylint: disable=too-many-instance-attributes
    """The built-in [Edit] tab of a page: every change written at once
    (no [Save]).

    The page as shown has no private notes: page editing never shows
    them (`T.d~8` #f21); `NoteEdit` shows them.

    Attributes:
    * `path` (`Path`): The page.
    * `text` (`QTextEdit`): Where the Markdown is typed (plain text).
    * `shown` (`DocBrowser`): The page as shown, read again after
      each write (its file is watched).
    * `one_bar` (`QScrollBar`): The one scroll bar, between the two.
    * `fixed` (`QPushButton`): [Fixed Pitch], checked: the typing in a
      fixed pitch font, so Markdown's tables and indents line up.
    * `notes` (`NoteBar`): Notes on the page as shown: none in the
      [Edit] tab (`T.d~8` #f21); the note editor's (`NoteEdit`).
    * `made` (`list[lock_step.Knot]`): Where the two line up.
    * `moving` (`bool`): True while the bar moves the sides (or a
      side the bar), so that they do not move each other again.
    * `remake` (`QTimer`): Remakes the knots once changes settle.
    """

    # Whether the page as shown has its private notes (#f21).
    NOTES_SHOWN: bool = False

    def __init__(self, path: Path) -> None:
        """Show a page's text for editing, beside the page.

        Arguments:
        * `path` (`Path`): The page.
        """
        super().__init__()
        self.path: Path = path
        self.made: list[lock_step.Knot] = []
        self.moving: bool = False
        self.text: QTextEdit = QTextEdit()
        self.text.setAcceptRichText(False)
        self.text.setObjectName("editMarkdown")  # In recordings (#e82).
        self.text.setPlainText(path.read_text(encoding="utf-8"))
        self.text.textChanged.connect(self.save)
        emacs_keys(self.text)
        self.shown: DocBrowser = DocBrowser()
        self.shown.notes_shown = self.NOTES_SHOWN
        self.shown.show_file(path)

        # One bar: the sides' own are hidden, but still follow wheels.
        self.one_bar: QScrollBar = QScrollBar(Qt.Orientation.Vertical)
        side: QTextEdit
        for side in (self.text, self.shown):
            side.setVerticalScrollBarPolicy(
                Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            )
            side.verticalScrollBar().rangeChanged.connect(self.soon)
        self.text.verticalScrollBar().valueChanged.connect(self.left_moved)
        self.shown.verticalScrollBar().valueChanged.connect(self.right_moved)
        self.one_bar.valueChanged.connect(self.bar_moved)
        self.remake: QTimer = QTimer(self)
        self.remake.setSingleShot(True)
        self.remake.setInterval(KNOTS_MS)
        self.remake.timeout.connect(self.make_knots)

        # [Fixed Pitch], on at first: Markdown reads best that way.
        self.fixed: QPushButton = QPushButton("Fixed Pitch")
        self.fixed.setCheckable(True)
        self.fixed.setToolTip(
            "Type in a fixed pitch font (on) or the usual font (off)"
        )
        self.fixed.toggled.connect(self.use_fixed)
        self.fixed.setChecked(True)

        # Notes on the page as shown, as on its Document tab (#e68a).
        self.notes: NoteBar = NoteBar(self.shown)
        self.shown.sourceChanged.connect(self.notes.page_changed)
        self.notes.page_changed()

        # The buttons' row, the typing, the bar and the page, the box.
        row: QHBoxLayout = QHBoxLayout()
        row.addWidget(QLabel("Markdown (left), as shown (right)"))
        row.addStretch(1)
        row.addWidget(self.notes.note_button)
        self.notes.offered = False  # [Private Notes] is the page's.
        self.notes.note_button.hide()
        row.addWidget(self.fixed)
        sides: QSplitter = QSplitter(Qt.Orientation.Horizontal)
        sides.addWidget(self.text)
        sides.addWidget(self.one_bar)
        sides.addWidget(self.shown)
        sides.setCollapsible(1, False)
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        layout.addWidget(self.notes.guide_row)  # Under its button.
        layout.addWidget(sides, 1)
        layout.addWidget(self.notes)

    def use_fixed(self, fixed: bool) -> None:
        """Type in a fixed pitch font, or the usual one.

        Arguments:
        * `fixed` (`bool`): True for fixed pitch.
        """
        font: QFont = (
            QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
            if fixed
            else QFont(self.font())
        )
        self.text.setFont(font)

    def save(self) -> None:
        """Write the text to the page; the page shown follows."""
        self.path.write_text(
            self.text.toPlainText(), encoding="utf-8", newline="\n"
        )
        self.soon()

    def soon(self) -> None:
        """Remake the knots once changes settle."""
        self.remake.start()

    def make_knots(self) -> None:
        """Find where the two sides line up, and size the bar; the
        page, read again, gets its notes' marks back."""
        self.notes.show_notes()
        markdown: str = self.text.toPlainText()
        starts: list[tuple[int, str]] = lock_step.chunk_starts(markdown)
        found: list[int] = lock_step.find_keys(
            self.shown.toPlainText(), [key for _, key in starts]
        )
        pairs: list[tuple[float, float]] = []
        number: int
        place: int
        for (number, _), place in zip(starts, found, strict=True):
            if place >= 0:
                pairs.append((self.left_top(number), self.right_top(place)))
        self.made = lock_step.knots(
            pairs,
            float(self.text.verticalScrollBar().maximum()),
            float(self.shown.verticalScrollBar().maximum()),
        )

        # The bar in pixels of its own; a page step a side's.  The
        # page shown goes to the Markdown's place: the Markdown may
        # have moved before there were knots to follow (#f30).
        u: float = lock_step.from_left(
            self.made, float(self.text.verticalScrollBar().value())
        )
        self.moving = True
        try:
            self.one_bar.setRange(0, round(self.made[-1].u))
            self.one_bar.setPageStep(self.text.viewport().height())
            self.one_bar.setValue(round(u))
            self.shown.verticalScrollBar().setValue(
                round(lock_step.to_sides(self.made, u)[1])
            )
        finally:
            self.moving = False

    def left_top(self, number: int) -> float:
        """Return where a Markdown line's top is, in pixels.

        Arguments:
        * `number` (`int`): The line (from 0).

        Returns:
        * (`float`): Its top in the Markdown's document.
        """
        block: QTextBlock = self.text.document().findBlockByNumber(number)
        return (
            self.text.document()
            .documentLayout()
            .blockBoundingRect(block)
            .top()
        )

    def right_top(self, place: int) -> float:
        """Return where a place in the page shown is, in pixels.

        Arguments:
        * `place` (`int`): The place in the page's text.

        Returns:
        * (`float`): The top of its line, in the page's document.
        """
        cursor: QTextCursor = QTextCursor(self.shown.document())
        cursor.setPosition(place)
        scroll: int = self.shown.verticalScrollBar().value()
        return float(self.shown.cursorRect(cursor).top() + scroll)

    def bar_moved(self, value: int) -> None:
        """Move both sides to the bar's place.

        Arguments:
        * `value` (`int`): The bar's place.
        """
        if self.moving or not self.made:
            return
        left: float
        right: float
        left, right = lock_step.to_sides(self.made, float(value))
        self.moving = True
        try:
            self.text.verticalScrollBar().setValue(round(left))
            self.shown.verticalScrollBar().setValue(round(right))
        finally:
            self.moving = False

    def left_moved(self, value: int) -> None:
        """Follow a scroll of the Markdown (a wheel, the cursor).

        Arguments:
        * `value` (`int`): Its scroll.
        """
        if not self.moving and self.made:
            self.follow(lock_step.from_left(self.made, float(value)), True)

    def right_moved(self, value: int) -> None:
        """Follow a scroll of the page shown (a wheel).

        Arguments:
        * `value` (`int`): Its scroll.
        """
        if not self.moving and self.made:
            self.follow(lock_step.from_right(self.made, float(value)), False)

    def follow(self, u: float, left_moved: bool) -> None:
        """Move the bar, and the side that did not move, to follow the
        side that did (it is left where it is).

        Arguments:
        * `u` (`float`): The bar's place.
        * `left_moved` (`bool`): True when the Markdown moved.
        """
        left: float
        right: float
        left, right = lock_step.to_sides(self.made, u)
        self.moving = True
        try:
            self.one_bar.setValue(round(u))
            if left_moved:
                self.shown.verticalScrollBar().setValue(round(right))
            else:
                self.text.verticalScrollBar().setValue(round(left))
        finally:
            self.moving = False
