"""The manager of a page's private notes (`T.d~8` #S3, #e93-#f03,
#f07a, #f23): [Private Notes] with nothing highlighted.

It sits over the page, greying only it: what to do, a filter (page
search's glob rules), this page's notes in page order, the detached
last and greyed, each with [→] (the note editor on it), [Change
Words] and the box "Deleted" (unticked again until the manager is
dismissed, `T.ge~4` #u21), and
[Done] (Esc).
"""

import html

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..notes import Note
from ..overrides import override
from ..page_search import Glob

# How much of a note's first line a row shows.
ROW_TEXT: int = 60

# What the manager says with nothing to refuse (#e97).
HIGHLIGHT_FIRST: str = "Highlight text prior to making a new private note."


# Class `NoteRow`:
class NoteRow(QWidget):
    """One note in the manager.

    Attributes:
    * `note` (`Note`): The note.
    * `detached` (`bool`): True when its words are not on the page.
    * `deleted` (`bool`): True once deleted (until undeleted).
    * `label` (`QLabel`): Its words and first line.
    * `go_button` (`QPushButton`): [→], the note editor on it.
    * `change_button` (`QPushButton`): [Change Words].
    * `deleted_box` (`QCheckBox`): "Deleted", ticked to delete the
      note, unticked to bring it back.
    """

    def __init__(self, note: Note, detached: bool, color: str) -> None:
        """Make a note's row.

        Arguments:
        * `note` (`Note`): The note.
        * `detached` (`bool`): True when its words are gone.
        * `color` (`str`): The notes' blue.
        """
        super().__init__()
        self.note: Note = note
        self.detached: bool = detached
        self.deleted: bool = False
        lines: list[str] = note.text.strip().splitlines()
        first: str = lines[0] if lines else ""
        if len(first) > ROW_TEXT:
            first = first[: ROW_TEXT - 3] + "..."
        shown: str = "#9a9a9a" if detached else color
        self.label: QLabel = QLabel(
            f'<b><i style="color: {shown}">{html.escape(note.words)}</i></b>'
            f" {html.escape(first)}"
        )
        self.label.setToolTip(
            "Its words are no longer on the page: [Change Words] puts"
            " it on new ones"
            if detached
            else note.text
        )
        self.go_button: QPushButton = QPushButton("→")
        self.go_button.setToolTip("Edit this note")
        self.change_button: QPushButton = QPushButton("Change Words")
        self.change_button.setToolTip(
            "Highlight other words of the page for this note"
        )
        self.deleted_box: QCheckBox = QCheckBox("Deleted")
        self.deleted_box.setToolTip(
            "Ticked: the note is deleted; untick to bring it back"
        )
        row: QHBoxLayout = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.label, 1)
        row.addWidget(self.go_button)
        row.addWidget(self.change_button)
        row.addWidget(self.deleted_box)

    def matches(self, glob: Glob | None) -> bool:
        """Return whether the filter keeps the row.

        Arguments:
        * `glob` (`Glob | None`): The filter; `None` keeps every row.

        Returns:
        * (`bool`): True when its words or text match.
        """
        return glob is None or bool(
            glob.spans(f"{self.note.words}\n{self.note.text}")
        )


# Function `claims_escape()`:
def claims_escape(event: QEvent) -> bool:
    """Claim Esc for the widget that has the focus, so that the
    window's Esc shortcut (clearing the selection, `T.d~8` #i87) lets
    the key through to it (`T.d~8` #j19).

    Arguments:
    * `event` (`QEvent`): What happened.

    Returns:
    * (`bool`): True when it was Esc's shortcut override, now
      accepted.
    """
    if (
        event.type() == QEvent.Type.ShortcutOverride
        and isinstance(event, QKeyEvent)
        and event.key() == Qt.Key.Key_Escape
    ):
        event.accept()
        return True
    return False


# Class `NotesManager`:
class NotesManager(QFrame):  # pylint: disable=too-many-instance-attributes
    """This page's notes, over the page (`T.d~8` #S3).

    Attributes:
    * `panel` (`QFrame`): The manager itself, on the grey.
    * `said` (`QLabel`): What to do, or why a highlight was refused.
    * `filter` (`QLineEdit`): Narrows the rows (page search's globs).
    * `rows` (`list[NoteRow]`): The notes, in page order.
    * `holder` (`QVBoxLayout`): Where the rows are.
    * `done_button` (`QPushButton`): [Done] (Esc).
    * `go` (`Signal`): [→] on a row (`object`: its `Note`).
    * `change` (`Signal`): [Change Words] on a row (`object`).
    * `delete` (`Signal`): "Deleted" ticked on a row (`object`).
    * `undelete` (`Signal`): "Deleted" unticked on a row (`object`).
    * `color` (`str`): The notes' blue.
    """

    # The rows' buttons.
    go: Signal = Signal(object)
    change: Signal = Signal(object)
    delete: Signal = Signal(object)
    undelete: Signal = Signal(object)

    def __init__(self, over: QWidget, color: str) -> None:
        """Make the manager over a page, hidden.

        Arguments:
        * `over` (`QWidget`): The page's viewer, greyed while shown.
        * `color` (`str`): The notes' blue.
        """
        super().__init__(over)
        self.color: str = color
        self.setObjectName("notesGrey")
        self.setStyleSheet(
            "QFrame#notesGrey { background: rgba(128, 128, 128, 140); }"
        )
        self.panel: QFrame = QFrame(self)
        self.panel.setObjectName("notesManager")
        self.panel.setStyleSheet(
            "QFrame#notesManager { background: palette(window);"
            " border-radius: 6px; }"
        )
        self.said: QLabel = QLabel(HIGHLIGHT_FIRST)
        self.said.setWordWrap(True)
        self.filter: QLineEdit = QLineEdit()
        self.filter.setObjectName("notesFilter")
        self.filter.setPlaceholderText("Filter the notes (* ? [abc])")
        self.filter.textChanged.connect(self.narrow)
        self.filter.installEventFilter(self)
        self.rows: list[NoteRow] = []
        inside: QWidget = QWidget()
        self.holder: QVBoxLayout = QVBoxLayout(inside)
        self.holder.addStretch(1)
        scroll: QScrollArea = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inside)
        self.done_button: QPushButton = QPushButton("Done")
        self.done_button.setToolTip("Back to the page (Esc)")
        self.done_button.clicked.connect(self.hide)
        bottom: QHBoxLayout = QHBoxLayout()
        bottom.addStretch(1)
        bottom.addWidget(self.done_button)
        layout: QVBoxLayout = QVBoxLayout(self.panel)
        layout.addWidget(self.said)
        layout.addWidget(self.filter)
        layout.addWidget(scroll, 1)
        layout.addLayout(bottom)
        self.hide()

    def open(self, said: str, notes: list[tuple[Note, bool]]) -> None:
        """Show the manager over the page.

        Arguments:
        * `said` (`str`): What to say first ("" for what to do).
        * `notes` (`list[tuple[Note, bool]]`): The page's notes in page
          order, each with whether it is detached.
        """
        self.said.setText(said or HIGHLIGHT_FIRST)
        self.fill(notes)
        self.filter.clear()
        over: QWidget | None = self.parentWidget()
        if over is not None:
            self.setGeometry(over.rect())
        margin: int = 12
        self.panel.setGeometry(
            self.rect().adjusted(margin, margin, -margin, -margin)
        )
        self.show()
        self.raise_()
        self.filter.setFocus()

    def fill(self, notes: list[tuple[Note, bool]]) -> None:
        """Make the rows.

        Arguments:
        * `notes` (`list[tuple[Note, bool]]`): The notes, in order.
        """
        old: NoteRow
        for old in self.rows:
            self.holder.removeWidget(old)
            old.deleteLater()
        self.rows = []
        note: Note
        detached: bool
        for note, detached in notes:
            row: NoteRow = NoteRow(note, detached, self.color)
            row.go_button.clicked.connect(self._pressed)
            row.change_button.clicked.connect(self._pressed)
            row.deleted_box.clicked.connect(self._pressed)
            self.holder.insertWidget(len(self.rows), row)
            self.rows.append(row)

    def _pressed(self) -> None:
        """A row's button: send its signal."""
        button: QObject | None = self.sender()
        row: NoteRow
        for row in self.rows:
            if button is row.go_button:
                self.hide()
                self.go.emit(row.note)
            elif button is row.change_button:
                self.hide()
                self.change.emit(row.note)
            elif button is row.deleted_box:
                self.toggle_deleted(row)

    def toggle_deleted(self, row: NoteRow) -> None:
        """Delete a row's note, or bring it back, as "Deleted" was
        ticked (#f01, `T.ge~4` #u21).

        Arguments:
        * `row` (`NoteRow`): The row.
        """
        row.deleted = row.deleted_box.isChecked()
        row.label.setEnabled(not row.deleted)
        row.go_button.setEnabled(not row.deleted)
        row.change_button.setEnabled(not row.deleted)
        (self.delete if row.deleted else self.undelete).emit(row.note)

    def narrow(self, text: str) -> None:
        """Show only the rows the filter matches (#f23).

        Arguments:
        * `text` (`str`): The filter.
        """
        glob: Glob | None = Glob(text) if text.strip() else None
        row: NoteRow
        for row in self.rows:
            row.setVisible(row.matches(glob))

    @override
    def eventFilter(  # pylint: disable=invalid-name
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Esc is [Done] (#f03).

        Arguments:
        * `watched` (`QObject`): The filter field.
        * `event` (`QEvent`): What happened.

        Returns:
        * (`bool`): True when it was Esc.
        """
        if claims_escape(event):
            return True
        if (
            event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() == Qt.Key.Key_Escape
        ):
            self.hide()
            return True
        return super().eventFilter(watched, event)
