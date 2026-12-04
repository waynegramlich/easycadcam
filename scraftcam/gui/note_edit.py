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

from ..notes import Note, editor_text, notes_on
from .gui_recorder import observe
from .note_bar import WRITE_PAUSE_MS, same_place
from .page_edit import PageEdit

# The page's text and the other notes, greyed (#f20).
GREY: str = "#9a9a9a"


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
        row: QHBoxLayout = QHBoxLayout()
        row.addWidget(self.said, 1)
        row.addWidget(self.done_button)
        layout: QVBoxLayout = self.layout()  # type: ignore[assignment]
        layout.insertLayout(0, row)
        self.load(note)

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
        if self.current >= 0:
            cursor: QTextCursor = self.text.textCursor()
            cursor.setPosition(self.spans[self.current][2])
            self.text.setTextCursor(cursor)
            self.text.ensureCursorVisible()
        self.grey()
        self.text.setFocus()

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
        if (
            watched is self.text
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() == Qt.Key.Key_Escape
        ):
            self.done()
            return True
        return super().eventFilter(watched, event)
