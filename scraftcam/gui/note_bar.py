"""Notes in the page viewer (`T.d~8` #S6, #e11.1, #e55).

A page's notes are shown in it, never written into it: the viewer
loads the page with them put in (`notes.with_notes()`), the noted
words in bold italics and blue, each note after their paragraph,
"Note:" and its text in blue between horizontal lines (#e87a).
[Attach Private Note] makes a note on the words highlighted and
opens a card for its text: what is typed is written after a pause,
with no [Save] (the GUI's rule), and the page shows it.  Clicking
a note's line opens its card; [Accept] closes it, and a note left
empty goes.  Editing the page ([Edit]) and
editing a note are apart: the notes are `notes.py`'s, private, in
`~/scraftcam/notes.md`, read again before each write.
"""

import html
from pathlib import Path

from ..notes import (
    EMPTY_NOTE,
    NOTE_LABEL,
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
from PySide6.QtCore import (  # noqa: E402
    QEvent,
    QObject,
    QRect,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QKeyEvent,
    QMouseEvent,
    QTextBlock,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (  # noqa: E402
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollBar,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .emacs_keys import emacs_keys  # noqa: E402
from .gui_recorder import observe  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The colour of the note card's border.
NOTE_COLOR: str = "#e6b800"

# The notes' text and words in the page: one medium blue, about
# 4:1 against white and against a dark page (`T.d~8` #e89).
NOTE_TEXT_COLOR: str = "#3a78e0"

# How long typing pauses before a note is written.
WRITE_PAUSE_MS: int = 500

# The button's words, and the guide's colours: more than one place
# matches the highlight, or only it does (#e74).
ATTACH: str = "Attach Private Note"
MATCH_MANY: str = "#d00000"
MATCH_ONE: str = "#008000"

# The note card's room from the page's edges and the words, and the
# most its typing box and its note as shown take (#e72a).
CARD_MARGIN: int = 8
CARD_BOX: int = 90
CARD_PREVIEW: int = 90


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
      [Attach Private Note], never greyed (#e74).
    * `guide_row` (`AttachGuide`):
      What to do while a highlight is waited for, put under the
      page's buttons by the page's view.
    * `close_button` (`QPushButton`):
      [Accept], keeping the note (a note left empty goes).
    * `not_now_button` (`QPushButton`):
      [Not Now]: nothing typed since the card opened is kept.
    * `delete_button` (`QPushButton`):
      [Delete Note], shown for a note that had text when opened.
    * `opened_text` (`str`):
      The note's text when its card opened.
    * `opened_file` (`Path | None`):
      The notes file then; a pending write to another is dropped
      (#e83).
    * `card` (`QFrame`):
      The note card, over the page's buttons (#e72a, #e78).
    * `about` (`QLabel`):
      "Note on: WORDS", on the card.
    * `preview` (`QTextBrowser`):
      The note alone as it will show, at each key.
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
        self.note_button: QPushButton = QPushButton(ATTACH)
        self.close_button: QPushButton = QPushButton("Accept")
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
        self.box.setObjectName("noteBox")  # In recordings (#e82).
        self.box.setMaximumHeight(CARD_BOX)
        self.box.textChanged.connect(self.timer.start)
        self.note_button.clicked.connect(self._start_attach)

        # Pressed, a line under the page's buttons says what to do,
        # and counts the places that match what is highlighted (#e74).
        self.guide_row: AttachGuide = AttachGuide(browser)
        self.guide_row.attach.connect(self.new_note)
        browser.installEventFilter(self)  # Esc while waiting.
        emacs_keys(self.box)
        self.close_button.clicked.connect(self.close_box)
        self.close_button.setToolTip("Keep the note as typed")
        browser.selectionChanged.connect(self.show_buttons)
        browser.viewport().installEventFilter(self)

        # The note card, over the page under the words (#e72a): what
        # the note is on, the typing, the note as shown, the buttons.
        self.card: QFrame = QFrame(browser.viewport())
        self.card.setObjectName("noteCard")
        self.card.setStyleSheet(
            "QFrame#noteCard { background: palette(window);"
            " border: 2px solid " + NOTE_COLOR + "; border-radius: 6px; }"
        )
        self.about: QLabel = QLabel()
        self.about.setWordWrap(True)
        self.preview: QTextBrowser = QTextBrowser()
        self.preview.setMaximumHeight(CARD_PREVIEW)
        self.preview.setPlaceholderText("Your note, as it will show")
        self.box.textChanged.connect(self._show_preview)
        self.not_now_button: QPushButton = QPushButton("Not Now")
        self.not_now_button.setToolTip(
            "Close, keeping nothing typed since the note was opened"
        )
        self.not_now_button.clicked.connect(self._not_now)
        self.delete_button: QPushButton = QPushButton("Delete Note")
        self.delete_button.setToolTip("Delete this note")
        self.delete_button.clicked.connect(self._delete_note)
        self.opened_text: str = ""
        self.opened_file: Path | None = None
        self._lay_out_card()
        self.card.hide()
        self.hide()
        self.show_buttons()

    def _lay_out_card(self) -> None:
        """Lay the card out: what the note is on, the typing, the note
        as shown, then [Delete Note], [Not Now] and [Accept] (#e79a)."""
        row: QHBoxLayout = QHBoxLayout()
        row.addWidget(self.delete_button)
        row.addStretch(1)
        row.addWidget(self.not_now_button)
        row.addWidget(self.close_button)
        inside: QVBoxLayout = QVBoxLayout(self.card)
        inside.addWidget(self.about)
        inside.addWidget(self.box)
        inside.addWidget(self.preview)
        inside.addLayout(row)

    def _show_card(self) -> None:
        """Show the note card over the page's buttons, its words
        scrolled to just under it, the cursor in it (#e78)."""
        words: str = "" if self.editing is None else self.editing.words
        self.about.setText(f"Note on: <i>{html.escape(words)}</i>")
        self._show_preview()
        host: QWidget | None = self.guide_row.parentWidget()
        if host is not None and self.card.parentWidget() is not host:
            self.card.setParent(host)
        self.card.show()
        self.card.raise_()
        self._place_card()
        self.box.setFocus()

    def _place_card(self) -> None:
        """Put the card at the top of the page's view, over its buttons
        (a pop-up may hide them, the user, #e78), and scroll the page so
        that the note's words show just under it."""
        host: QWidget | None = self.card.parentWidget()
        if host is None or self.card.isHidden():
            return
        self.card.setFixedWidth(max(host.width() - 2 * CARD_MARGIN, 0))
        self.card.adjustSize()
        self.card.move(CARD_MARGIN, 0)

        # The note's words, found again (the page was read again since
        # they were selected), else the selection.
        span: tuple[int, int] | None = (
            None
            if self.editing is None
            else find_note(self.editing, self.browser.toPlainText())
        )
        start: QTextCursor = QTextCursor(self.browser.document())
        start.setPosition(
            self.browser.textCursor().selectionStart()
            if span is None
            else span[0]
        )
        spot: QRect = self.browser.cursorRect(start)
        top: int = self.browser.viewport().mapTo(host, spot.topLeft()).y()
        wanted: int = self.card.geometry().bottom() + CARD_MARGIN
        scroll: QScrollBar = self.browser.verticalScrollBar()
        before: int = scroll.value()
        scroll.setValue(before + top - wanted)

        # Near the page's top it can not scroll so far: the card goes
        # just under the words instead.
        top -= scroll.value() - before
        if top < wanted:
            self.card.move(CARD_MARGIN, top + spot.height() + CARD_MARGIN)

    def _show_preview(self) -> None:
        """Show the note as it will look, at each key."""
        self.preview.setMarkdown(self.box.toPlainText())

    def _delete_note(self) -> None:
        """Delete the note ([Delete Note]): emptied, then closed."""
        self.box.setPlainText("")
        self.close_box()

    def _not_now(self) -> None:
        """Close the card keeping nothing typed since it opened ([Not
        Now], #e79a): a new note goes, an older one stays as it was."""
        self.box.setPlainText(self.opened_text)
        self.close_box()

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
        """Show [Attach Private Note] when notes are kept, never greyed;
        while waiting for a highlight, count its matches (#e74)."""
        self.note_button.setVisible(bool(NOTES_HOME))
        self.note_button.setToolTip(
            "Attach a private note to some text of this page; it is"
            " kept apart and never written into the page"
        )
        if self.guide_row.waiting:
            self.guide_row.show_count()

    def _start_attach(self) -> None:
        """Wait for a highlight to attach a note to ([Attach Private
        Note], #e74); a note being written is written first."""
        if self.box.isVisible():
            self.write_box()
        self.guide_row.start()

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
            self.card.hide()
        else:
            self.editing = found
            self.undone = None
            self.box.blockSignals(True)
            self.box.setPlainText(found.text)
            self.box.blockSignals(False)
            self._show_card()
        self.show_notes()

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
        self.card.hide()
        self.hits = []
        self.show_notes()
        self.show_buttons()

    def show_notes(self) -> None:
        """Show the page's notes' words and their notes in blue, no
        background, one blue in light and dark (`T.d~8` #e89-#e91)."""
        if not NOTES_HOME:
            return
        self.shown = notes_on(self.page())
        text: str = self.browser.toPlainText()
        look: QTextCharFormat = QTextCharFormat()
        look.setForeground(QColor(NOTE_TEXT_COLOR))
        marks: list[QTextEdit.ExtraSelection] = []
        note: Note
        for note in self.shown:
            span: tuple[int, int] | None = find_note(note, text)
            if span is not None:
                marks.append(self.selection(span, look))

        # The notes' own paragraphs, after their words' paragraph.
        block: QTextBlock = self.browser.document().begin()
        while block.isValid():
            if self.note_at(block) >= 0:
                marks.append(
                    self.selection(
                        (
                            block.position(),
                            block.position() + block.length() - 1,
                        ),
                        look,
                    )
                )
            block = block.next()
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
        observe("note made", {"words": note.words, "after": note.after})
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
        observe("note opened", {"words": note.words, "text": note.text})
        self.editing = note
        self.box.blockSignals(True)
        self.box.setPlainText(note.text)
        self.box.blockSignals(False)
        self.opened_text = note.text
        self.opened_file = self.notes_path()
        self.delete_button.setVisible(bool(note.text.strip()))
        self._show_card()

    def write_box(self) -> None:
        """Write the box's text into its note, the file read again
        first (#e27), and show it in the page; a note gone from the
        file is added again."""
        self.timer.stop()
        path: Path | None = self.notes_path()
        if path is None or self.editing is None or path != self.opened_file:
            return  # Another notes file now (#e83): nothing written.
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
        observe(
            "note added" if index < 0 else "note replaced",
            {
                "index": index,
                "was": self.editing.text,
                "text": changed.text,
                "notes": len(kept),
            },
        )

        # Typing in one note is one [Undo] until its box closes.
        if not self.save(
            kept,
            f'note on "{changed.words}"',
            f"note {changed.page} {changed.before} {changed.words}",
        ):
            return
        self.editing = changed
        self.show_notes()  # The page itself is shown again at [Close].

    def index_of(self, kept: list[Note], note: Note) -> int:
        """Return where a note is among the notes, by its place and
        text as the notes file keeps it: without spaces or blank lines
        at its ends (#e81: a pause after a space made a second note).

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
                if same_place(each, note)
                and each.text.strip() == note.text.strip()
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
                observe("empty note removed", {"index": index})
                del kept[index]
                self.seal()
                self.save(kept, f'removed the note on "{note.words}"', "")
        self.seal()
        self.editing = None
        self.card.hide()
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
        # A note after its paragraph starts "Note:" (#e87a); one
        # whose words are gone is an item under "Detached notes".
        line: str = block.text().strip()
        row: int
        note: Note
        for row, note in enumerate(self.shown):
            first: str = shown_line(note)
            if line.startswith(f"{NOTE_LABEL} {first}") or (
                block.textList() is not None
                and line in (first, f"{note.words}: {first}")
            ):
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
            self.guide_row.waiting
            and isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() == Qt.Key.Key_Escape
        ):
            self.guide_row.cancel()
            return True
        if (
            self.guide_row.waiting
            and isinstance(event, QMouseEvent)
            and event.type() == QEvent.Type.MouseButtonRelease
        ):
            # The page finishes its selection first.
            QTimer.singleShot(0, self.guide_row, self.guide_row.released)
            return super().eventFilter(watched, event)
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


# Class `AttachGuide`:
class AttachGuide(QWidget):
    """The line under the page's buttons while [Attach Private Note]
    waits for a highlight (`T.d~8` #e74): what to do, and how many
    places on the page match what is highlighted, red while more than
    one does, green when only it does; [Cancel] beside it.

    Attributes:
    * `browser` (`QTextBrowser`):
      The page's viewer.
    * `waiting` (`bool`):
      True while waiting for a highlight.
    * `guide` (`QLabel`):
      What to do, and how many places match.
    * `cancel_button` (`QPushButton`):
      [Cancel] (Esc too): no note attached.
    * `attach` (`Signal`):
      The highlight is to have the note (only it matches).
    """

    # The highlight is to have the note.
    attach: Signal = Signal()

    def __init__(self, browser: QTextBrowser) -> None:
        """Make the line, hidden.

        Arguments:
        * `browser` (`QTextBrowser`): The page's viewer.
        """
        super().__init__()
        self.browser: QTextBrowser = browser
        self.waiting: bool = False
        self.guide: QLabel = QLabel()
        self.guide.setWordWrap(True)
        self.cancel_button: QPushButton = QPushButton("Cancel")
        self.cancel_button.setToolTip("Attach no note (Esc)")
        self.cancel_button.clicked.connect(self.cancel)
        row: QHBoxLayout = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.guide, 1)
        row.addWidget(self.cancel_button)
        self.hide()

    def start(self) -> None:
        """Wait for a highlight, nothing highlighted yet."""
        self.waiting = True
        cursor: QTextCursor = self.browser.textCursor()
        cursor.clearSelection()
        self.browser.setTextCursor(cursor)
        self.show()
        self.show_count()

    def cancel(self) -> None:
        """Stop waiting ([Cancel], Esc), the highlight taken away
        (#e84)."""
        self.stop()
        cursor: QTextCursor = self.browser.textCursor()
        cursor.clearSelection()
        self.browser.setTextCursor(cursor)

    def stop(self) -> None:
        """Stop waiting, the highlight kept (it gets the note)."""
        self.waiting = False
        self.hide()

    def matches(self) -> int:
        """Return how many places on the page match what is
        highlighted: its text, capitals counted, any run of spaces and
        line breaks as one space.

        Returns:
        * (`int`): The places; 0 when nothing is highlighted.
        """
        words: str = " ".join(self.browser.textCursor().selectedText().split())
        if not words:
            return 0
        text: str = " ".join(self.browser.toPlainText().split())
        count: int = 0
        start: int = text.find(words)
        while start >= 0:
            count += 1
            start = text.find(words, start + 1)
        return count

    def show_count(self) -> None:
        """Say what to do, and how many places match: red while more
        than one does, green when only the highlighted one does."""
        count: int = self.matches()
        color: str = ""
        text: str = (
            "Use the mouse to highlight the text to attach the note to."
        )
        if count == 1:
            text = "Only this place matches: let go to attach the note."
            color = MATCH_ONE
        elif count > 1:
            text = f"{count} places match: highlight more words."
            color = MATCH_MANY
        self.guide.setText(text)
        self.guide.setStyleSheet(
            f"QLabel {{ color: {color}; font-weight: bold; }}" if color else ""
        )

    def released(self) -> bool:
        """The mouse let go: the note is attached when only the
        highlighted place matches.

        Returns:
        * (`bool`): Whether it was.
        """
        if not self.waiting or self.matches() != 1:
            self.show_count()
            return False
        self.stop()
        self.attach.emit()
        return True
