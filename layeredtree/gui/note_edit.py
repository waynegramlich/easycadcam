"""The note editor: a page's private notes written in Markdown beside
the page as shown (`T.d~8` #S2, #f10-#f22).

The page's Markdown is on the left with every note in place between
its `***` lines; only the note being edited takes keys, the rest is
greyed.  The page as shown is on the right, shown again after each
pause in typing, in lock step (`PageEdit`).  A click into another
note edits it; a click on a note in the page on the right does too.
Esc and [Done] leave; a note left empty goes.
"""

from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QKeyEvent, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from ..gui.gui_recorder import observe
from ..notes import Note, editor_text, notes_on, placeholder
from ..overrides import override
from .note_bar import WRITE_PAUSE_MS, same_place
from .notes_manager import claims_escape
from .page_edit import PageEdit

# The page's text and the other notes, greyed (#f20).
GREY: str = "#9a9a9a"

# What keys typed on the right say, blinking red (#f33).
LEFT_ONLY: str = "Type your text into the left window only"
WARN_COLOR: str = "#d00000"
BLINKS: int = 6
BLINK_MS: int = 250


# Class `NoteEdit`:
class NoteEdit(PageEdit):  # pylint: disable=too-many-instance-attributes
    """A page's notes written beside the page (`T.d~8` #S2).

    Attributes:
    * `spans` (`list[tuple[Note, int, int]]`): Each placed note, as
      last written, with its text's start and end on the left.
    * `current` (`int`): The note being edited, in `spans`; -1 none.
    * `snapshot` (`str`): The left's text after the last allowed
      change, put back when a key would change the page's text.
    * `loading` (`bool`): True while the left is filled by the code.
    * `writer` (`QTimer`): The pause after typing.
    * `done_button` (`QPushButton`): [Done], as Esc.
    * `said` (`QLabel`): What a refused key was refused for.
    * `holding` (`str`): The placeholder in an empty note being
      edited, selected so the first key replaces it (#f31); "" once
      typed over.
    * `reveal` (`bool`): True until the note being edited has been
      scrolled into view on both sides, once shown and lined up
      (#f30, #f32).
    * `blinks` (`int`): How many blinks of the red message are left.
    * `blinker` (`QTimer`): Blinks the red message (#f33).
    * `finished` (`Signal`): Sent at [Done] or Esc, with the note last
      edited (`object`: a `Note`, or `None` when it went).
    """

    # The editor is left.
    finished: Signal = Signal(object)

    # The page as shown has its notes.
    NOTES_SHOWN: bool = True

    def __init__(self, path: Path, note: Note) -> None:
        """Show a page's Markdown and its notes, editing one.

        Arguments:
        * `path` (`Path`): The page.
        * `note` (`Note`): The note to edit first.
        """
        super().__init__(path)
        self.loading: bool = True
        self.spans: list[tuple[Note, int, int]] = []
        self.current: int = -1
        self.snapshot: str = ""
        self.writer: QTimer = QTimer(self)
        self.writer.setSingleShot(True)
        self.writer.setInterval(WRITE_PAUSE_MS)
        self.writer.timeout.connect(self.write)
        self.text.setObjectName("noteMarkdown")  # In recordings.
        self.text.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.text.setAcceptDrops(False)
        self.text.document().contentsChange.connect(self.changed)
        self.text.cursorPositionChanged.connect(self.moved)
        self.text.installEventFilter(self)
        self.notes.edit_note.connect(self.edit)

        # [Done] and what was refused, above the two sides.
        self.done_button: QPushButton = QPushButton("Done")
        self.done_button.setToolTip("Back to the page (Esc)")
        self.done_button.clicked.connect(self.done)
        self.said: QLabel = QLabel(
            "Type your note between its lines; the page is greyed"
        )
        self.holding: str = ""
        self.reveal: bool = True
        self.blinks: int = 0
        self.blinker: QTimer = QTimer(self)
        self.blinker.setInterval(BLINK_MS)
        self.blinker.timeout.connect(self.blink)
        self.shown.installEventFilter(self)
        row: QHBoxLayout = QHBoxLayout()
        row.addWidget(self.said, 1)
        row.addWidget(self.done_button)
        layout: QVBoxLayout = self.layout()  # type: ignore[assignment]
        layout.insertLayout(0, row)
        self.load(note)

    @override
    def save(self) -> None:
        """Never write the page: only its notes are edited here."""
        self.soon()

    def load(self, note: Note | None) -> None:
        """Fill the left with the page and its notes as they are, and
        edit a note.

        Arguments:
        * `note` (`Note | None`): The note to edit; `None` keeps the
          one being edited, when it is still there.
        """
        keep: Note | None = (
            note
            if note is not None
            else (self.spans[self.current][0] if self.current >= 0 else None)
        )
        try:
            markdown: str = self.path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            markdown = ""
        text: str
        text, self.spans = editor_text(markdown, notes_on(self.path))
        self.loading = True
        try:
            self.text.setPlainText(text)
        finally:
            self.loading = False
        self.snapshot = text
        self.current = next(
            (
                index
                for index, (placed, _, _) in enumerate(self.spans)
                if keep is not None and same_place(placed, keep)
            ),
            -1,
        )
        self.holding = ""
        if self.current >= 0:
            placed, start, stop = self.spans[self.current]
            if start == stop:
                self.hold(placeholder(placed.words))
            cursor: QTextCursor = self.text.textCursor()
            _, start, stop = self.spans[self.current]
            cursor.setPosition(start if self.holding else stop)
            if self.holding:
                cursor.setPosition(stop, QTextCursor.MoveMode.KeepAnchor)
            self.text.setTextCursor(cursor)
        self.reveal = True
        self.grey()
        self.text.setFocus()
        self.soon()

    def hold(self, text: str) -> None:
        """Put a placeholder in the empty note being edited (#f31).

        Arguments:
        * `text` (`str`): The placeholder.
        """
        placed, start, stop = self.spans[self.current]
        cursor: QTextCursor = QTextCursor(self.text.document())
        cursor.setPosition(start)
        self.loading = True
        try:
            cursor.insertText(text)
        finally:
            self.loading = False
        size: int = len(text)
        self.spans = [
            (note, first + (size if first > stop else 0), last + size)
            if last >= stop
            else (note, first, last)
            for note, first, last in self.spans
        ]
        self.spans[self.current] = (placed, start, stop + size)
        self.snapshot = self.text.toPlainText()
        self.holding = text

    @override
    def make_knots(self) -> None:
        """Line the sides up; then, once shown, the note being edited
        is scrolled into view on the left and the right follows it
        (#f30, #f32)."""
        super().make_knots()
        if self.reveal and self.isVisible() and self.made:
            self.reveal = False
            self.text.ensureCursorVisible()
            self.left_moved(self.text.verticalScrollBar().value())

    def grey(self) -> None:
        """Grey all but the note being edited."""
        look: QTextCharFormat = QTextCharFormat()
        look.setForeground(QColor(GREY))
        end: int = len(self.text.toPlainText())
        parts: list[tuple[int, int]] = [(0, end)]
        if self.current >= 0:
            _, start, stop = self.spans[self.current]
            parts = [(0, start), (stop, end)]
        marks: list[QTextEdit.ExtraSelection] = []
        first: int
        last: int
        for first, last in parts:
            mark: QTextEdit.ExtraSelection = QTextEdit.ExtraSelection()
            cursor: QTextCursor = QTextCursor(self.text.document())
            cursor.setPosition(first)
            cursor.setPosition(last, QTextCursor.MoveMode.KeepAnchor)
            mark.cursor = cursor
            mark.format = look
            marks.append(mark)
        self.text.setExtraSelections(marks)

    def changed(self, where: int, removed: int, added: int) -> None:
        """Keep a change inside the note being edited; put back one
        that reaches outside it (#f15).

        Arguments:
        * `where` (`int`): Where the change starts.
        * `removed` (`int`): How many characters went.
        * `added` (`int`): How many came.
        """
        if self.loading:
            return
        start: int = -1
        stop: int = -1
        if self.current >= 0:
            _, start, stop = self.spans[self.current]
        if self.current < 0 or where < start or where + removed > stop:
            self.refuse(where)
            return
        delta: int = added - removed
        self.spans = [
            (
                placed,
                first + (delta if first > stop else 0),
                last + (delta if last >= stop else 0),
            )
            for placed, first, last in self.spans
        ]
        self.snapshot = self.text.toPlainText()
        if self.holding and self.note_text() != self.holding:
            self.holding = ""
        self.quiet()
        self.writer.start()
        self.grey()

    def refuse(self, where: int) -> None:
        """Put the text back as it was, and say why.

        Arguments:
        * `where` (`int`): Where the cursor goes back to.
        """
        self.loading = True
        try:
            self.text.setPlainText(self.snapshot)
        finally:
            self.loading = False
        cursor: QTextCursor = self.text.textCursor()
        cursor.setPosition(min(where, len(self.snapshot)))
        self.text.setTextCursor(cursor)
        self.said.setText(
            "Only the note's text can be changed: the page is greyed"
        )
        self.grey()

    def moved(self) -> None:
        """A click (or cursor key) into another note edits it (#f20)."""
        if self.loading:
            return
        cursor: QTextCursor = self.text.textCursor()
        if cursor.hasSelection():
            return
        place: int = cursor.position()
        index: int
        for index, (_, start, stop) in enumerate(self.spans):
            if start <= place <= stop and index != self.current:
                self.write()
                self.current = index
                self.said.setText("Type your note between its lines")
                self.grey()
                return

    def note_text(self) -> str:
        """Return the note being edited as typed, its lines no longer
        indented to its list item.

        Returns:
        * (`str`): Its Markdown.
        """
        _, start, stop = self.spans[self.current]
        text: str = self.text.toPlainText()
        line_start: int = text.rfind("\n", 0, start) + 1
        pad: int = len(text[line_start:start]) - len(
            text[line_start:start].lstrip(" ")
        )
        if self.holding and text[start:stop] == self.holding:
            return ""
        lines: list[str] = text[start:stop].split("\n")
        return "\n".join(
            [lines[0]]
            + [
                line[pad:] if line[:pad].strip() == "" else line.lstrip()
                for line in lines[1:]
            ]
        )

    def write(self) -> None:
        """Write the note being edited, one [Undo] per pause (#f22),
        and show the page again."""
        self.writer.stop()
        if self.current < 0:
            return
        placed: Note = self.spans[self.current][0]
        text: str = self.note_text()
        if text == placed.text:
            return
        kept: list[Note] = self.notes.read()
        index: int
        for index, note in enumerate(kept):
            if same_place(note, placed):
                kept[index] = Note(
                    note.page,
                    note.heading,
                    note.before,
                    note.words,
                    note.after,
                    text,
                )
                if self.notes.save(kept, f'note "{note.words}"', ""):
                    self.spans[self.current] = (
                        kept[index],
                        *self.spans[self.current][1:],
                    )
                    observe(
                        "note replaced",
                        {"words": note.words, "text": text},
                    )
                    place: int = self.shown.verticalScrollBar().value()
                    self.shown.reload()
                    self.shown.verticalScrollBar().setValue(place)
                    self.notes.show_notes()
                    self.soon()
                return

    def edit(self, note: object) -> None:
        """Edit another note (a click on it in the page shown).

        Arguments:
        * `note` (`object`): The `Note`.
        """
        if isinstance(note, Note):
            self.write()
            self.load(note)

    def done(self) -> None:
        """Leave ([Done], Esc): written first; a note left empty goes."""
        self.write()
        last: Note | None = (
            self.spans[self.current][0] if self.current >= 0 else None
        )
        if last is not None and not last.text.strip():
            kept: list[Note] = [
                note
                for note in self.notes.read()
                if not same_place(note, last)
            ]
            self.notes.save(kept, f'removed note "{last.words}"', "")
            observe("empty note removed", {"words": last.words})
            last = None
        self.finished.emit(last)

    @override
    def eventFilter(  # pylint: disable=invalid-name
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Esc is [Done] (#f17).

        Arguments:
        * `watched` (`QObject`): The left side.
        * `event` (`QEvent`): What happened.

        Returns:
        * (`bool`): True when it was Esc.
        """
        if watched is self.text and claims_escape(event):
            return True
        if (
            watched is self.text
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() == Qt.Key.Key_Escape
        ):
            self.done()
            return True

        # Typing on the right: a red message blinks; the cursor stays
        # where it is (#f33).
        if (
            watched is self.shown
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.text().strip()
        ):
            self.warn()
            return True
        return super().eventFilter(watched, event)

    def warn(self) -> None:
        """Blink "Type your text into the left window only" in red,
        until a key is typed on the left (#f33)."""
        self.said.setText(LEFT_ONLY)
        self.blinks = BLINKS
        self.blinker.start()
        self.blink()

    def blink(self) -> None:
        """One blink of the red message: it ends red."""
        self.blinks -= 1
        red: bool = self.blinks % 2 == 0
        self.said.setStyleSheet(
            f"QLabel {{ color: {WARN_COLOR}; font-weight: bold; }}"
            if red
            else "QLabel { color: transparent; font-weight: bold; }"
        )
        if self.blinks <= 0:
            self.blinker.stop()

    def quiet(self) -> None:
        """Take the red message away (a key typed on the left)."""
        if self.said.text() == LEFT_ONLY:
            self.blinker.stop()
            self.said.setStyleSheet("")
            self.said.setText("Type your note between its lines")
