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

import dataclasses
import functools
from pathlib import Path

from ..notes import (
    EMPTY_NOTE,
    FOLLOWED,
    HIDDEN_LAYERS,
    NOTE_LABEL,
    NOTES_HISTORY,
    NOTES_HOME,
    NOTES_SETTINGS,
    Note,
    find_note,
    heading_before,
    notes_file,
    notes_on,
    page_key,
    read_notes,
    show_layer,
    shown_followed,
    use_tree,
    write_notes,
)
from ..packages import require
from ..settings import (
    Settings,
    SettingsError,
    read_settings,
    write_settings,
)

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QEvent,
    QObject,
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
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QTextEdit,
    QWidget,
)

from . import prompt  # noqa: E402
from .gui_recorder import observe  # noqa: E402
from .notes_manager import NotesManager  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The notes' text and words in the page: one medium blue, about
# 4:1 against white and against a dark page (`T.d~8` #e89).
NOTE_TEXT_COLOR: str = "#3a78e0"

# A followed layer's colour, by its place among them: six, readable
# on light and dark, then they repeat (`T.d~8` #h37, #h42).
LAYER_COLORS: tuple[str, ...] = (
    "#d0661c",
    "#2e9e5b",
    "#9b59b6",
    "#c0398a",
    "#1f9eab",
    "#b8860b",
)


# Function `layer_color()`:
def layer_color(name: str) -> str:
    """Return a followed layer's colour (`T.d~8` #h37, #h42).

    Arguments:
    * `name` (`str`): The layer's name.

    Returns:
    * (`str`): Its colour, `#rrggbb`.
    """
    names: list[str] = [each for each, _ in FOLLOWED]
    place: int = names.index(name) if name in names else len(names)
    return LAYER_COLORS[place % len(LAYER_COLORS)]


# How long typing pauses before a note is written.
WRITE_PAUSE_MS: int = 500

# The button's words, and the guide's colours: more than one place
# matches the highlight, or only it does (#e74).
ATTACH: str = "Private Notes"

# The answer that chooses another place for the notes tree (#h52).
ELSEWHERE: str = "Somewhere else"
MATCH_MANY: str = "#d00000"
MATCH_ONE: str = "#008000"


# Function `first_of()`:
def first_of(pair: tuple[int, Note]) -> int:
    """Return where a placed note's words start.

    Arguments:
    * `pair` (`tuple[int, Note]`): The start and the note.

    Returns:
    * (`int`): The start.
    """
    return pair[0]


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
    """A page's notes: [Attach Private Note], the notes' marks, and a
    click on a note sent to the note editor (`T.d~8` #S2).

    Attributes:
    * `browser` (`QTextBrowser`):
      The page's viewer.
    * `note_button` (`QPushButton`):
      [Attach Private Note], never greyed (#e74).
    * `guide_row` (`AttachGuide`):
      What to do while a highlight is waited for, put under the
      page's buttons by the page's view.
    * `hits` (`list[QTextEdit.ExtraSelection]`):
      The search's marks, kept with the notes' marks.
    * `shown` (`list[Note]`):
      The page's notes, in the order of the notes file.
    * `last_page` (`Path`):
      The page shown last, to tell a reload from a new page.
    * `offered` (`bool`):
      False keeps [Private Notes] hidden (the [Edit] tab, the note
      editor: `T.d~8` #f21).
    * `changing` (`Note | None`):
      The note whose words are being changed ([Change Words], #f09).
    * `manager` (`NotesManager`):
      This page's notes, over the page (#S3).
    * `problem` (`Signal`):
      Says what went wrong (`str`).
    * `edit_note` (`Signal`):
      A note to edit in the note editor (`T.d~8` #S2).
    """

    # What went wrong.
    problem: Signal = Signal(str)

    # A note to edit in the note editor (`T.d~8` #S2: a `Note`).
    edit_note: Signal = Signal(object)

    def __init__(self, browser: QTextBrowser) -> None:
        """Make [Attach Private Note] and its guide.

        Arguments:
        * `browser` (`QTextBrowser`): The page's viewer.
        """
        super().__init__()
        self.browser: QTextBrowser = browser
        self.note_button: QPushButton = QPushButton(ATTACH)
        self.hits: list[QTextEdit.ExtraSelection] = []
        self.shown: list[Note] = []
        self.last_page: Path = Path()
        self.note_button.clicked.connect(self.pressed)
        self.changing: Note | None = None
        self.offered: bool = True
        self.manager: NotesManager = NotesManager(browser, NOTE_TEXT_COLOR)
        self.manager.go.connect(self._go_to)
        self.manager.change.connect(self._change_words)
        self.manager.delete.connect(self._delete_note)
        self.manager.undelete.connect(self._undelete_note)

        # Pressed, a line under the page's buttons says what to do,
        # and counts the places that match what is highlighted (#e74).
        self.guide_row: AttachGuide = AttachGuide(browser)
        self.guide_row.attach.connect(self.new_note)
        browser.installEventFilter(self)  # Esc while waiting.
        browser.selectionChanged.connect(self.show_buttons)
        browser.viewport().installEventFilter(self)

        # "Notes: ■ mine ■ scraftcam": one's own always on, each
        # followed layer turned on or off, in its colour (#h36a).
        self.layer_row: QWidget = QWidget()
        row: QHBoxLayout = QHBoxLayout(self.layer_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel("Notes:"))
        mine: QCheckBox = QCheckBox("mine")
        mine.setObjectName("notesLayerMine")
        mine.setChecked(True)
        mine.setEnabled(False)
        mine.setToolTip("Your own notes are always shown")
        mine.setStyleSheet(f"color: {NOTE_TEXT_COLOR}")
        row.addWidget(mine)
        row.addStretch(1)
        self.layer_line: QHBoxLayout = row
        self.layer_boxes: dict[str, QCheckBox] = {}
        self._show_layer_boxes()

    def _show_layer_boxes(self) -> None:
        """A box per followed layer, added as layers are followed
        ([Add Source], `T.d~8` #h79), hidden when no longer; each
        ticked as the settings have it."""
        followed: list[str] = [name for name, _ in FOLLOWED]
        name: str
        for name in followed:
            if name in self.layer_boxes:
                continue
            made: QCheckBox = QCheckBox(name)
            made.setObjectName(f"notesLayer:{name}")
            made.setStyleSheet(f"color: {layer_color(name)}")
            made.setToolTip(f"Show {name}'s notes, read only")
            made.toggled.connect(functools.partial(self._show_layer, name))
            self.layer_line.insertWidget(self.layer_line.count() - 1, made)
            self.layer_boxes[name] = made
        box: QCheckBox
        for name, box in self.layer_boxes.items():
            box.setVisible(name in followed)
            box.blockSignals(True)
            box.setChecked(name not in HIDDEN_LAYERS)
            box.blockSignals(False)

    def _show_layer(self, name: str, shown: bool) -> None:
        """A followed layer's box ticked or not: its notes shown or not,
        kept (`T.d~8` #h36a).

        Arguments:
        * `name` (`str`): The layer.
        * `shown` (`bool`): True to show its notes.
        """
        try:
            show_layer(name, shown)
        except OSError as error:
            self.problem.emit(f"Not kept: {error}")
        self.reload_page()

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
        """Show [Private Notes] when notes are kept and offered, never
        greyed; while waiting for a highlight, count its matches
        (#e74)."""
        self.note_button.setVisible(bool(NOTES_HOME) and self.offered)
        self.note_button.setToolTip(
            "Attach a private note to the words highlighted, or manage"
            " this page's notes; they are kept apart and never written"
            " into the page"
        )
        if self.guide_row.waiting:
            self.guide_row.show_count()
            return

        # The line is always shown, so that the page never moves under
        # the mouse (#f28a); a highlight's places counted live (#e93).
        self.guide_row.cancel_button.setVisible(False)
        self.guide_row.setVisible(bool(NOTES_HOME) and self.offered)
        self.guide_row.show_count()

    def pressed(self) -> None:
        """[Private Notes] (`T.d~8` #f04): highlighted words, found
        once and on no other note, get a new note; other words are
        refused in the manager, saying why; nothing highlighted opens
        the manager."""
        if self.guide_row.waiting:
            self.guide_row.cancel()
        why: str = self.refusal()
        if self.browser.textCursor().hasSelection() and not why:
            if self._chosen_place():
                self.new_note()
            return
        self.open_manager(why)

    def _chosen_place(self) -> bool:
        """Ask, at the first note, where the notes tree goes, offering
        `~/scraftcam/notes/` first, and keep the answer in the settings
        (`T.d~8` #h52); with no one there, the default is taken.

        Returns:
        * (`bool`): True to go on making the note.
        """
        if not NOTES_SETTINGS or not NOTES_HOME:
            return True
        try:
            kept: Settings = read_settings(NOTES_SETTINGS[0])
        except SettingsError:
            return True
        if kept.notes is not None:
            use_tree(kept.notes)
            return True

        # The default, or another directory chosen.
        place: Path = notes_file(NOTES_HOME[0])
        if not prompt.UNATTENDED or prompt.ANSWERS:
            answer: str | None = prompt.ask_radio(
                self.browser,
                "Where your notes go",
                "Your private notes are kept in a tree of their own, "
                "never in a shop.",
                [
                    (str(place), "Recommended: beside your shops."),
                    (ELSEWHERE, "Choose a directory."),
                ],
            )
            if answer is None:
                return False
            if answer == ELSEWHERE:
                chosen: str = prompt.ask_directory(
                    self.browser, "Where your notes go", str(place.parent)
                )
                if not chosen:
                    return False
                place = Path(chosen)

        # Kept, then used.
        try:
            write_settings(
                dataclasses.replace(kept, notes=place), NOTES_SETTINGS[0]
            )
        except OSError as error:
            self.problem.emit(f"Not kept: {error}")
        use_tree(place)
        return True

    def refusal(self) -> str:
        """Return why the words highlighted can not have a note (#e93,
        #e98).

        Returns:
        * (`str`): Why; "" when they can, or nothing is highlighted.
        """
        cursor: QTextCursor = self.browser.textCursor()
        if not cursor.hasSelection():
            return ""
        text: str = self.browser.toPlainText()
        note: Note
        for note in notes_on(self.page()):
            if self.changing is not None and same_place(note, self.changing):
                continue
            span: tuple[int, int] | None = find_note(note, text)
            if (
                span is not None
                and cursor.selectionStart() < span[1]
                and span[0] < cursor.selectionEnd()
            ):
                return (
                    "The words highlighted overlap the note on"
                    f' "{note.words}": highlight other words.'
                )
        count: int = self.guide_row.matches()
        if count > 1:
            return (
                f"The words highlighted are in {count} places: highlight"
                " more words, so that only one place matches."
            )
        return ""

    def ordered(self) -> list[tuple[Note, bool]]:
        """Return the page's notes in page order, the detached last
        (#f02).

        Returns:
        * (`list[tuple[Note, bool]]`): Each note, and whether it is
          detached.
        """
        text: str = self.browser.toPlainText()
        placed: list[tuple[int, Note]] = []
        gone: list[Note] = []
        note: Note
        for note in notes_on(self.page()):
            span: tuple[int, int] | None = find_note(note, text)
            if span is None:
                gone.append(note)
            else:
                placed.append((span[0], note))
        placed.sort(key=first_of)
        return [(note, False) for _, note in placed] + [
            (note, True) for note in gone
        ]

    def open_manager(self, why: str = "") -> None:
        """Show the manager over the page (#S3).

        Arguments:
        * `why` (`str`): Why a highlight was refused; "" for none.
        """
        observe("notes managed", {"said": why})
        self.manager.open(why, self.ordered())

    def _go_to(self, note: object) -> None:
        """[→]: scroll to a note and edit it (#e96).

        Arguments:
        * `note` (`object`): The `Note`.
        """
        if not isinstance(note, Note):
            return
        span: tuple[int, int] | None = find_note(
            note, self.browser.toPlainText()
        )
        if span is not None:
            cursor: QTextCursor = QTextCursor(self.browser.document())
            cursor.setPosition(span[0])
            cursor.setPosition(span[1], QTextCursor.MoveMode.KeepAnchor)
            self.browser.setTextCursor(cursor)
            self.browser.ensureCursorVisible()
        self.edit_note.emit(note)

    def _change_words(self, note: object) -> None:
        """[Change Words]: wait for a highlight to move a note to
        (#f09); a detached note is put back this way (#f01).

        Arguments:
        * `note` (`object`): The `Note`.
        """
        if isinstance(note, Note):
            self.changing = note
            self.guide_row.start()

    def _delete_note(self, note: object) -> None:
        """[Delete] in the manager: the note goes (#f01).

        Arguments:
        * `note` (`object`): The `Note`.
        """
        if isinstance(note, Note):
            kept: list[Note] = [
                each for each in self.read() if not same_place(each, note)
            ]
            observe("note deleted", {"words": note.words})
            self.save(kept, f'deleted the note on "{note.words}"', "")
            self.reload_page()

    def _undelete_note(self, note: object) -> None:
        """[Undelete], while the manager is shown (#f01).

        Arguments:
        * `note` (`object`): The `Note`.
        """
        if isinstance(note, Note):
            observe("note undeleted", {"words": note.words})
            self.save([*self.read(), note], f'undeleted "{note.words}"', "")
            self.reload_page()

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
        """Show the page's notes as the file now has them, after [Undo]
        or [Redo] (`T.d~8` #S8)."""
        self.reload_page()

    def page_changed(self) -> None:
        """Show the new page's notes' marks; the box closes.  The same
        page shown again (a note changed) keeps it open."""
        self._show_layer_boxes()
        if self.page() == self.last_page:
            self.show_notes()
            return
        self.last_page = self.page()
        self.seal()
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
        held: list[tuple[int, int]] = []
        for note in self.shown:
            span: tuple[int, int] | None = (
                None if note.node else find_note(note, text)
            )
            if span is not None:
                marks.append(self.selection(span, look))
                held.append(span)

        # The followed layers' words, each in its layer's colour (#h37);
        # words one's own note holds keep its colour, the layer's an
        # underline (#h43).
        looks: dict[str, QTextCharFormat] = {}
        name: str
        for name, note in shown_followed(self.page()):
            if name not in looks:
                looks[name] = QTextCharFormat()
                looks[name].setForeground(QColor(layer_color(name)))
            span = None if note.node else find_note(note, text)
            if span is None:
                continue
            if any(span[0] < end and start < span[1] for start, end in held):
                under: QTextCharFormat = QTextCharFormat()
                under.setUnderlineStyle(
                    QTextCharFormat.UnderlineStyle.SingleUnderline
                )
                under.setUnderlineColor(QColor(layer_color(name)))
                marks.append(self.selection(span, under))
            else:
                marks.append(self.selection(span, looks[name]))
                held.append(span)

        # The notes' own paragraphs, after their words' paragraph; a
        # followed one starts "Note (NAME):".
        block: QTextBlock = self.browser.document().begin()
        while block.isValid():
            line: str = block.text().strip()
            shade: QTextCharFormat | None = (
                look if self.note_at(block) >= 0 else None
            )
            for name, layer_look in looks.items():
                if line.startswith(f"Note ({name}):"):
                    shade = layer_look
            if shade is not None:
                marks.append(
                    self.selection(
                        (
                            block.position(),
                            block.position() + block.length() - 1,
                        ),
                        shade,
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
        moving: Note | None = self.changing
        if moving is not None:
            why: str = self.refusal()
            self.changing = None
            if why:
                self.open_manager(why)
                return
            moved: Note = dataclasses.replace(note, text=moving.text)
            kept: list[Note] = [
                moved if same_place(each, moving) else each
                for each in self.read()
            ]
            observe("note moved", {"words": moved.words})
            if self.save(kept, f'moved a note to "{moved.words}"', ""):
                self.reload_page()
                self.open_manager()
            return
        observe("note made", {"words": note.words, "after": note.after})
        if not self.save([*self.read(), note], f'noted "{note.words}"', ""):
            return
        self.reload_page()
        self.edit_note.emit(note)  # The note editor (#f19).

    def pick(self, row: int) -> None:
        """Select the `row`th note's words, when found, and open its
        box (a click on its line, `eventFilter()`).

        Arguments:
        * `row` (`int`): The note, from 0, in the notes file's order.
        """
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
        self.edit_note.emit(note)  # The note editor (#S2).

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
        self.cancel_button.show()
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
        """Stop waiting, the highlight kept (it gets the note); the
        line stays, so that the page does not move (#f28a)."""
        self.waiting = False
        self.cancel_button.hide()
        self.show_count()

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
            "Use the mouse to highlight the words for the note."
            if self.waiting
            else "Highlight words, then press [Private Notes]."
        )
        if count == 1 and self.waiting:
            text = "Only this place matches: let go to put the note here."
            color = MATCH_ONE
        elif count == 1:
            text = (
                "Only this place matches: press [Private Notes] to attach"
                " a note."
            )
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
