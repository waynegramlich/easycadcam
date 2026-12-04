"""Notes in the page viewer (`T.d~8` #S6, #e11.1, #e55).

A page's notes are shown in it, never written into it: the viewer
loads the page with them put in (`notes.with_notes()`), the noted
words in bold italics and yellow, each note a one-item list after
them.  [Note] in the page's row makes a note on the words selected,
at once, and opens a box under the page for its text: what is typed
is written after a pause, with no [Save] (the GUI's rule), and the
page shows it.  Clicking a note's line opens its box; [Close] closes
it, and a note left empty goes.  Editing the page ([Edit]) and
editing a note are apart: the notes are `notes.py`'s, private, in
`~/scraftcam/notes.md`, read again before each write.
"""

from pathlib import Path

from ..notes import (
    EMPTY_NOTE,
    NOTES_HISTORY,
    NOTES_HOME,
    Note,
    find_note,
    heading_before,
    notes_file,
    notes_on,
    page_key,
    read_notes,
    write_notes,
)
from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QEvent, QObject, QTimer, Signal  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QMouseEvent,
    QTextBlock,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (  # noqa: E402
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The colour of a note's underline, and how long typing pauses before
# a note is written.
NOTE_COLOR: str = "#e6b800"
WRITE_PAUSE_MS: int = 500


# Function `same_place()`:
def same_place(one: Note, other: Note) -> bool:
    """Return whether two notes are on the same words of a page.

    Arguments:
    * `one` (`Note`): A note.
    * `other` (`Note`): Another.

    Returns:
    * (`bool`): True when their page and words agree.
    """
    return (one.page, one.before, one.words, one.after) == (
        other.page,
        other.before,
        other.words,
        other.after,
    )


# Function `shown_line()`:
def shown_line(note: Note) -> str:
    """Return the first line a note shows in its page.

    Arguments:
    * `note` (`Note`): The note.

    Returns:
    * (`str`): Its text's first line, or the empty note's words.
    """
    lines: list[str] = note.text.strip().splitlines()
    return lines[0].strip() if lines else EMPTY_NOTE


# Class `NoteBar`:
class NoteBar(QWidget):  # pylint: disable=too-many-instance-attributes
    """A page's notes: [Note], and the box a note is written in.

    Attributes:
    * `browser` (`QTextBrowser`):
      The page's viewer.
    * `note_button` (`QPushButton`):
      [Note], for the words selected.
    * `close_button` (`QPushButton`):
      [Close], closing the box (a note left empty goes).
    * `box` (`QPlainTextEdit`):
      The note being written.
    * `timer` (`QTimer`):
      The pause after typing.
    * `editing` (`Note | None`):
      The note in the box, as last written.
    * `undone` (`Note | None`):
      The note whose box [Undo] closed, reopened when [Redo] brings
      it back (`T.d~8` #S8).
    * `hits` (`list[QTextEdit.ExtraSelection]`):
      The search's marks, kept with the notes' marks.
    * `shown` (`list[Note]`):
      The page's notes, in the order of the notes file.
    * `last_page` (`Path`):
      The page shown last, to tell a reload from a new page.
    * `problem` (`Signal`):
      Says what went wrong (`str`).
    """

    # What went wrong.
    problem: Signal = Signal(str)

    def __init__(self, browser: QTextBrowser) -> None:
        """Make [Note], [Close] and the box, the box hidden at first.

        Arguments:
        * `browser` (`QTextBrowser`): The page's viewer.
        """
        super().__init__()
        self.browser: QTextBrowser = browser
        self.note_button: QPushButton = QPushButton("Note")
        self.close_button: QPushButton = QPushButton("Close")
        self.box: QPlainTextEdit = QPlainTextEdit()
        self.timer: QTimer = QTimer(self)
        self.editing: Note | None = None
        self.undone: Note | None = None
        self.hits: list[QTextEdit.ExtraSelection] = []
        self.shown: list[Note] = []
        self.last_page: Path = Path()
        self.timer.setSingleShot(True)
        self.timer.setInterval(WRITE_PAUSE_MS)
        self.timer.timeout.connect(self.write_box)
        self.box.setPlaceholderText("Your note on the words selected")
        self.box.setMaximumHeight(120)
        self.box.textChanged.connect(self.timer.start)
        self.note_button.clicked.connect(self.new_note)
        self.close_button.clicked.connect(self.close_box)
        self.close_button.setToolTip("Close the note; a note left empty goes")
        browser.selectionChanged.connect(self.show_buttons)
        browser.viewport().installEventFilter(self)

        # The box's row, then the box.
        row: QHBoxLayout = QHBoxLayout()
        row.addWidget(QLabel("Note:"))
        row.addStretch(1)
        row.addWidget(self.close_button)
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        layout.addWidget(self.box)
        self.box.hide()
        self.hide()
        self.show_buttons()

    def page(self) -> Path:
        """Return the page shown.

        Returns:
        * (`Path`): Its file.
        """
        return Path(self.browser.source().toLocalFile())

    def notes_path(self) -> Path | None:
        """Return the notes file, if notes are kept.

        Returns:
        * (`Path | None`): `~/scraftcam/notes.md`, or `None`.
        """
        return notes_file(NOTES_HOME[0]) if NOTES_HOME else None

    def read(self) -> list[Note]:
        """Read every note again (#e27); a problem is said.

        Returns:
        * (`list[Note]`): The notes; none when they can not be read.
        """
        path: Path | None = self.notes_path()
        if path is None:
            return []
        try:
            return read_notes(path)
        except (OSError, UnicodeDecodeError) as error:
            self.problem.emit(f"Notes not read: {error}")
            return []

    def show_buttons(self) -> None:
        """Show the buttons when notes are kept; [Note] greyed, with
        why, without words selected."""
        self.note_button.setVisible(bool(NOTES_HOME))
        chosen: bool = self.browser.textCursor().hasSelection()
        self.note_button.setEnabled(chosen)
        self.note_button.setToolTip(
            "Make a note on the words selected"
            if chosen
            else "Select the words to note first"
        )

    def save(self, kept: list[Note], label: str, key: str) -> bool:
        """Write the notes as one action in the GUI's History, which
        [Undo] takes back (`T.d~8` #S8); a problem is said.

        Arguments:
        * `kept` (`list[Note]`): Every note.
        * `label` (`str`): What was done, for [Undo]'s line.
        * `key` (`str`): Actions with the same key merge (typing).

        Returns:
        * (`bool`): Whether they were written.
        """
        path: Path | None = self.notes_path()
        if path is None:
            return False
        try:
            # Made empty first, private, so that [Undo] empties it
            # rather than removing it (a file made again by [Redo]
            # would lose its mode 600).
            if not path.exists():
                write_notes(path, [])
            if not NOTES_HISTORY:
                write_notes(path, kept)
                return True
            with NOTES_HISTORY[0].action(label, key=key) as action:
                action.touch(path)
                write_notes(path, kept)
        except OSError as error:
            self.problem.emit(f"Notes not written: {error}")
            return False
        return True

    def seal(self) -> None:
        """End the merging of typing into one [Undo]."""
        if NOTES_HISTORY:
            NOTES_HISTORY[0].seal()

    def after_history(self) -> None:
        """Put the page's notes back as the file now has them, after
        [Undo] or [Redo] (`T.d~8` #S8): the note being written shows
        its text then, its words selected; a note no longer there
        closes its box, its words still selected."""
        self.timer.stop()
        editing: Note | None = self.editing or self.undone
        if editing is None:
            self.show_notes()
            return
        found: Note | None = next(
            (note for note in self.read() if same_place(note, editing)),
            None,
        )
        self.reload_page()
        span: tuple[int, int] | None = find_note(
            editing, self.browser.toPlainText()
        )
        if span is not None:
            cursor: QTextCursor = QTextCursor(self.browser.document())
            cursor.setPosition(span[0])
            cursor.setPosition(span[1], QTextCursor.MoveMode.KeepAnchor)
            self.browser.setTextCursor(cursor)
        if found is None:
            self.editing = None
            self.undone = editing  # [Redo] may bring it back.
            self.box.hide()
        else:
            self.editing = found
            self.undone = None
            self.box.show()
            self.box.blockSignals(True)
            self.box.setPlainText(found.text)
            self.box.blockSignals(False)
        self.show_notes()
        self.setVisible(self.box.isVisible())

    def page_changed(self) -> None:
        """Show the new page's notes' marks; the box closes.  The same
        page shown again (a note changed) keeps it open."""
        if self.page() == self.last_page:
            self.show_notes()
            return
        self.last_page = self.page()
        self.seal()
        self.editing = None
        self.undone = None
        self.box.hide()
        self.hits = []
        self.show_notes()
        self.show_buttons()

    def show_notes(self) -> None:
        """Mark the page's notes' words in yellow, black on it."""
        if not NOTES_HOME:
            return
        self.shown = notes_on(self.page())
        text: str = self.browser.toPlainText()
        look: QTextCharFormat = QTextCharFormat()
        look.setBackground(QColor(NOTE_COLOR).lighter(170))
        look.setForeground(QColor("black"))  # Readable in dark mode too.
        marks: list[QTextEdit.ExtraSelection] = []
        note: Note
        for note in self.shown:
            span: tuple[int, int] | None = find_note(note, text)
            if span is not None:
                marks.append(self.selection(span, look))
        self.browser.setExtraSelections(marks + self.hits)

    def reload_page(self) -> None:
        """Show the page again with its notes, where it was."""
        place: int = self.browser.verticalScrollBar().value()
        self.browser.reload()
        self.browser.verticalScrollBar().setValue(place)
        self.show_notes()

    def selection(
        self, span: tuple[int, int], look: QTextCharFormat
    ) -> QTextEdit.ExtraSelection:
        """Return a mark over a span of the page.

        Arguments:
        * `span` (`tuple[int, int]`): Its start and end.
        * `look` (`QTextCharFormat`): How it looks.

        Returns:
        * (`QTextEdit.ExtraSelection`): The mark.
        """
        mark: QTextEdit.ExtraSelection = QTextEdit.ExtraSelection()
        cursor: QTextCursor = QTextCursor(self.browser.document())
        cursor.setPosition(span[0])
        cursor.setPosition(span[1], QTextCursor.MoveMode.KeepAnchor)
        mark.cursor = cursor
        mark.format = look
        return mark

    def set_hits(self, hits: list[QTextEdit.ExtraSelection]) -> None:
        """Mark a search's hits, keeping the notes' marks.

        Arguments:
        * `hits` (`list[QTextEdit.ExtraSelection]`): The marks.
        """
        self.hits = hits
        self.show_notes()
        if not NOTES_HOME:
            self.browser.setExtraSelections(hits)

    def new_note(self) -> None:
        """Make a note on the words selected, at once, show it in the
        page, and open its box ([Note])."""
        path: Path | None = self.notes_path()
        cursor: QTextCursor = self.browser.textCursor()
        if path is None or not cursor.hasSelection():
            return
        text: str = self.browser.toPlainText()
        start: int = cursor.selectionStart()
        end: int = cursor.selectionEnd()
        before: str = text[:start].rsplit("\n", 1)[-1]
        after: str = text[end:].split("\n", 1)[0]
        try:
            markdown: str = self.page().read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            markdown = ""
        note: Note = Note(
            page_key(self.page(), path.parent),
            heading_before(markdown, text, start),
            " ".join(before.split()[-4:]),
            " ".join(text[start:end].split()),
            " ".join(after.split()[:4]),
            "",
        )
        self.seal()
        if not self.save([*self.read(), note], f'noted "{note.words}"', ""):
            return
        self.reload_page()
        self.open_box(note)

    def open_box(self, note: Note) -> None:
        """Open a note's box, its text in it.

        Arguments:
        * `note` (`Note`): The note.
        """
        self.seal()
        self.editing = note
        self.box.blockSignals(True)
        self.box.setPlainText(note.text)
        self.box.blockSignals(False)
        self.box.show()
        self.show()
        self.box.setFocus()

    def write_box(self) -> None:
        """Write the box's text into its note, the file read again
        first (#e27), and show it in the page; a note gone from the
        file is added again."""
        self.timer.stop()
        path: Path | None = self.notes_path()
        if path is None or self.editing is None:
            return
        kept: list[Note] = self.read()
        changed: Note = Note(
            self.editing.page,
            self.editing.heading,
            self.editing.before,
            self.editing.words,
            self.editing.after,
            self.box.toPlainText(),
        )
        index: int = self.index_of(kept, self.editing)
        if index < 0:
            kept.append(changed)
        else:
            kept[index] = changed

        # Typing in one note is one [Undo] until its box closes.
        if not self.save(
            kept,
            f'note on "{changed.words}"',
            f"note {changed.page} {changed.before} {changed.words}",
        ):
            return
        self.editing = changed
        self.reload_page()

    def index_of(self, kept: list[Note], note: Note) -> int:
        """Return where a note is among the notes, by its place and
        text.

        Arguments:
        * `kept` (`list[Note]`): The notes.
        * `note` (`Note`): The note.

        Returns:
        * (`int`): Its index; -1 when it is not there.
        """
        return next(
            (
                index
                for index, each in enumerate(kept)
                if same_place(each, note) and each.text == note.text
            ),
            -1,
        )

    def close_box(self) -> None:
        """Close the box ([Close]); a note left empty goes, as a step
        [Undo] takes back."""
        if self.box.isVisible():
            self.write_box()
        note: Note | None = self.editing
        if note is not None and not note.text.strip():
            kept: list[Note] = self.read()
            index: int = self.index_of(kept, note)
            if index >= 0:
                del kept[index]
                self.seal()
                self.save(kept, f'removed the note on "{note.words}"', "")
        self.seal()
        self.editing = None
        self.box.hide()
        self.hide()
        self.reload_page()

    def pick(self, row: int) -> None:
        """Select the `row`th note's words, when found, and open its
        box (a click on its line, `eventFilter()`).

        Arguments:
        * `row` (`int`): The note, from 0, in the notes file's order.
        """
        if self.box.isVisible():
            self.write_box()
        if not 0 <= row < len(self.shown):
            return
        note: Note = self.shown[row]
        span: tuple[int, int] | None = find_note(
            note, self.browser.toPlainText()
        )
        if span is not None:
            cursor: QTextCursor = QTextCursor(self.browser.document())
            cursor.setPosition(span[0])
            cursor.setPosition(span[1], QTextCursor.MoveMode.KeepAnchor)
            self.browser.setTextCursor(cursor)
            self.browser.ensureCursorVisible()
        self.open_box(note)

    def note_at(self, block: QTextBlock) -> int:
        """Return which note a line of the page shows.

        Arguments:
        * `block` (`QTextBlock`): The line.

        Returns:
        * (`int`): The note's row in `shown`; -1 for none.
        """
        if block.textList() is None:
            return -1
        line: str = block.text().strip()
        row: int
        note: Note
        for row, note in enumerate(self.shown):
            if line in (shown_line(note), f"{note.words}: {shown_line(note)}"):
                return row
        return -1

    def eventFilter(  # pylint: disable=invalid-name
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Open a note's box when its line in the page is clicked
        (Qt's override); other clicks go on as before.

        Arguments:
        * `watched` (`QObject`): The page's viewport.
        * `event` (`QEvent`): What happened.

        Returns:
        * (`bool`): Always False: the click is the page's too.
        """
        if (
            isinstance(event, QMouseEvent)
            and event.type() == QEvent.Type.MouseButtonRelease
            and not self.browser.textCursor().hasSelection()
        ):
            cursor: QTextCursor = self.browser.cursorForPosition(
                event.position().toPoint()
            )
            row: int = self.note_at(cursor.block())
            if row >= 0:
                self.pick(row)
        return super().eventFilter(watched, event)
