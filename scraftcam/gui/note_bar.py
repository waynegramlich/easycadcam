"""Notes in the page viewer (`T.d~8` #S6, #e11.1).

[Note] in the page's row makes a note on the words selected, at
once, and opens a text box under the page for it: what is typed is
written after a pause, with no [Save] (the GUI's rule).  The words
of every note on the page are underlined in yellow.  [Notes] lists
the page's notes, a detached one (its words gone) marked so; a
click selects its words and opens its box.  [Edit Notes] opens the
notes file in the user's editor.  The notes are `notes.py`'s, in
`~/scraftcam/notes.md`; the file is read again before each write.
"""

from pathlib import Path

from ..notes import (
    NOTES_HISTORY,
    NOTES_HOME,
    Note,
    find_note,
    heading_before,
    notes_file,
    page_key,
    read_notes,
    write_notes,
)
from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QTimer, Signal  # noqa: E402
from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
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

# How many words of a note's text its list entry shows.
ENTRY_WORDS: int = 8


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


# Function `entry_text()`:
def entry_text(note: Note, *, detached: bool) -> str:
    """Return a note's line in the [Notes] list.

    Arguments:
    * `note` (`Note`): The note.
    * `detached` (`bool`): Whether its words are gone.

    Returns:
    * (`str`): Its words, then the start of its text.
    """
    words: str = " ".join(note.text.split()[:ENTRY_WORDS])
    mark: str = " (detached)" if detached else ""
    return f'"{note.words}"{mark}: {words}'


# Class `NoteBar`:
class NoteBar(QWidget):  # pylint: disable=too-many-instance-attributes
    """A page's notes: its buttons, its note box and its list.

    Attributes:
    * `browser` (`QTextBrowser`):
      The page's viewer.
    * `note_button` (`QPushButton`):
      [Note], for the words selected.
    * `list_button` (`QPushButton`):
      [Notes], showing or hiding the list.
    * `edit_button` (`QPushButton`):
      [Edit Notes], the notes file in the user's editor.
    * `box` (`QPlainTextEdit`):
      The note being written.
    * `listing` (`QListWidget`):
      The page's notes.
    * `timer` (`QTimer`):
      The pause after typing.
    * `editing` (`Note | None`):
      The note in the box, as last written.
    * `undone` (`Note | None`):
      The note whose box [Undo] closed, reopened when [Redo] brings
      it back (`T.d~8` #S8).
    * `hits` (`list[QTextEdit.ExtraSelection]`):
      The search's marks, kept with the underlines.
    * `shown` (`list[Note]`):
      The page's notes, as listed.
    * `edit` (`Signal`):
      Asks for a file to be edited (`str`, its path).
    * `problem` (`Signal`):
      Says what went wrong (`str`).
    """

    # A file to edit, and what went wrong.
    edit: Signal = Signal(str)
    problem: Signal = Signal(str)

    def __init__(self, browser: QTextBrowser) -> None:
        """Make the buttons, the box and the list, hidden at first.

        Arguments:
        * `browser` (`QTextBrowser`): The page's viewer.
        """
        super().__init__()
        self.browser: QTextBrowser = browser
        self.note_button: QPushButton = QPushButton("Note")
        self.list_button: QPushButton = QPushButton("Notes")
        self.edit_button: QPushButton = QPushButton("Edit Notes")
        self.box: QPlainTextEdit = QPlainTextEdit()
        self.listing: QListWidget = QListWidget()
        self.timer: QTimer = QTimer(self)
        self.editing: Note | None = None
        self.undone: Note | None = None
        self.hits: list[QTextEdit.ExtraSelection] = []
        self.shown: list[Note] = []
        self.timer.setSingleShot(True)
        self.timer.setInterval(WRITE_PAUSE_MS)
        self.timer.timeout.connect(self.write_box)
        self.box.setPlaceholderText("Your note on the words selected")
        self.box.setMaximumHeight(120)
        self.box.textChanged.connect(self.timer.start)
        self.listing.setMaximumHeight(120)
        self.listing.itemClicked.connect(self._picked)
        self.note_button.clicked.connect(self.new_note)
        self.list_button.setCheckable(True)
        self.list_button.toggled.connect(self.show_list)
        self.edit_button.clicked.connect(self._edit_notes)
        self.edit_button.setToolTip("Open all your notes in your editor")
        browser.selectionChanged.connect(self.show_buttons)

        # The box's row, the box, then the list.
        row: QHBoxLayout = QHBoxLayout()
        row.addWidget(QLabel("Note:"))
        row.addStretch(1)
        row.addWidget(self.edit_button)
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        layout.addWidget(self.box)
        layout.addWidget(self.listing)
        self.box.hide()
        self.listing.hide()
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
        kept: bool = bool(NOTES_HOME)
        for button in (self.note_button, self.list_button):
            button.setVisible(kept)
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
        self.setVisible(self.box.isVisible() or self.listing.isVisible())

    def page_changed(self) -> None:
        """Show the new page's notes: underlines and list; the box
        closes."""
        self.seal()
        self.editing = None
        self.undone = None
        self.box.hide()
        self.hits = []
        self.show_notes()
        self.show_buttons()

    def show_notes(self) -> None:
        """Underline the page's notes' words, and list them."""
        if not NOTES_HOME:
            return
        key: str = page_key(self.page(), NOTES_HOME[0])
        self.shown = [note for note in self.read() if note.page == key]
        text: str = self.browser.toPlainText()
        look: QTextCharFormat = QTextCharFormat()
        look.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
        look.setUnderlineColor(QColor(NOTE_COLOR))
        look.setBackground(QColor(NOTE_COLOR).lighter(170))
        underlines: list[QTextEdit.ExtraSelection] = []
        self.listing.clear()
        note: Note
        for note in self.shown:
            span: tuple[int, int] | None = find_note(note, text)
            self.listing.addItem(
                QListWidgetItem(entry_text(note, detached=span is None))
            )
            if span is not None:
                underlines.append(self.selection(span, look))
        self.browser.setExtraSelections(underlines + self.hits)
        self.list_button.setText(
            f"Notes ({len(self.shown)})" if self.shown else "Notes"
        )
        self.setVisible(self.box.isVisible() or self.listing.isVisible())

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
        """Mark a search's hits, keeping the notes' underlines.

        Arguments:
        * `hits` (`list[QTextEdit.ExtraSelection]`): The marks.
        """
        self.hits = hits
        self.show_notes()
        if not NOTES_HOME:
            self.browser.setExtraSelections(hits)

    def new_note(self) -> None:
        """Make a note on the words selected, at once, and open its
        box ([Note])."""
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
            text[start:end],
            " ".join(after.split()[:4]),
            "",
        )
        self.seal()
        if not self.save([*self.read(), note], f'noted "{note.words}"', ""):
            return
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
        self.show_notes()

    def write_box(self) -> None:
        """Write the box's text into its note, the file read again
        first (#e27); a note gone from the file is added again."""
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
        index: int = next(
            (
                index
                for index, note in enumerate(kept)
                if same_place(note, self.editing)
                and note.text == self.editing.text
            ),
            -1,
        )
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
        self.show_notes()

    def show_list(self, shown: bool) -> None:
        """Show or hide the page's notes ([Notes]).

        Arguments:
        * `shown` (`bool`): True to show.
        """
        self.listing.setVisible(shown)
        self.show_notes()
        self.setVisible(shown or self.box.isVisible())

    def _picked(self, item: QListWidgetItem) -> None:
        """Select a listed note's words and open its box.

        Arguments:
        * `item` (`QListWidgetItem`): The entry clicked.
        """
        self.pick(self.listing.row(item))

    def pick(self, row: int) -> None:
        """Select the `row`th listed note's words, when found, and open
        its box.

        Arguments:
        * `row` (`int`): The row, from 0.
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

    def _edit_notes(self) -> None:
        """Open the notes file in the user's editor ([Edit Notes])."""
        if self.box.isVisible():
            self.write_box()
        path: Path | None = self.notes_path()
        if path is not None:
            self.edit.emit(str(path))
