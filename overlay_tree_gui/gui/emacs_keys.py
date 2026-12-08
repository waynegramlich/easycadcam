"""Emacs's commonest keys in the GUI's text boxes (`T.d~8` #e66).

Ctrl+A and Ctrl+E go to the start and end of the line, Ctrl+F and
Ctrl+B forward and back a character, Ctrl+N and Ctrl+P down and up a
line, Ctrl+D deletes the character after the cursor; Backspace is
Qt's own.  Installed on the built-in [Edit] tab's Markdown and the
note box (`emacs_keys()`).
"""

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeyEvent, QTextCursor
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit

from ..overrides import override

# Each key with Ctrl, and where it moves the cursor.
MOVES: dict[Qt.Key, QTextCursor.MoveOperation] = {
    Qt.Key.Key_A: QTextCursor.MoveOperation.StartOfBlock,
    Qt.Key.Key_E: QTextCursor.MoveOperation.EndOfBlock,
    Qt.Key.Key_F: QTextCursor.MoveOperation.NextCharacter,
    Qt.Key.Key_B: QTextCursor.MoveOperation.PreviousCharacter,
    Qt.Key.Key_N: QTextCursor.MoveOperation.Down,
    Qt.Key.Key_P: QTextCursor.MoveOperation.Up,
}

# A text box the keys work in.
TextBox = QPlainTextEdit | QTextEdit


# Class `EmacsKeys`:
class EmacsKeys(QObject):
    """Moves a text box's cursor as Emacs does, for the keys in
    `MOVES` and Ctrl+D; every other key goes on as before.

    Attributes:
    * `box` (`TextBox`): The text box.
    """

    def __init__(self, box: TextBox) -> None:
        """Watch a text box's keys.

        Arguments:
        * `box` (`TextBox`): The text box (the filter's parent).
        """
        super().__init__(box)
        self.box: TextBox = box
        box.installEventFilter(self)

    @override
    def eventFilter(  # pylint: disable=invalid-name
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Do an Emacs key (Qt's override).

        Arguments:
        * `watched` (`QObject`): The text box.
        * `event` (`QEvent`): What happened.

        Returns:
        * (`bool`): True when the key was ours.
        """
        # Ours only with Ctrl alone (Ctrl+Shift+A and the like go on).
        if not isinstance(event, QKeyEvent) or not ours(event):
            return super().eventFilter(watched, event)

        # Ahead of the window's shortcuts (Ctrl+F, ...): taken here.
        if event.type() == QEvent.Type.ShortcutOverride:
            event.accept()
            return True
        if event.type() != QEvent.Type.KeyPress:
            return super().eventFilter(watched, event)
        # Moves by the box, as its arrows do (Down keeps the column).
        key: Qt.Key = Qt.Key(event.key())
        if key != Qt.Key.Key_D:
            self.box.moveCursor(MOVES[key])
        elif not self.box.isReadOnly():
            cursor: QTextCursor = self.box.textCursor()
            cursor.deleteChar()
            self.box.setTextCursor(cursor)
        return True


# Function `ours()`:
def ours(event: QKeyEvent) -> bool:
    """Return whether a key is one of ours: Ctrl alone with A, E, F,
    B, N, P or D.

    Arguments:
    * `event` (`QKeyEvent`): The key.

    Returns:
    * (`bool`): True when it is ours.
    """
    control: Qt.KeyboardModifier = Qt.KeyboardModifier.ControlModifier
    if event.modifiers() != control:
        return False
    key: int = event.key()
    return key == Qt.Key.Key_D.value or any(
        key == move.value for move in MOVES
    )


# Function `emacs_keys()`:
def emacs_keys(box: TextBox) -> EmacsKeys:
    """Give a text box Emacs's commonest keys.

    Arguments:
    * `box` (`TextBox`): The text box.

    Returns:
    * (`EmacsKeys`): The filter, owned by the box.
    """
    return EmacsKeys(box)
