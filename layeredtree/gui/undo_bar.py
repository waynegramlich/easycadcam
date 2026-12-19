"""[Undo] and [Redo] above the tree, with what [Undo] would undo.

Always shown in the tree view (`T.g~6` #990): the two buttons on one
line, and under them, the tree's width, the change [Undo] would
undo, shortened in the middle when it does not fit, in full in its
tooltip (#a23).  A button that can not be pressed is greyed, why in
its tooltip.  Both act on the GUI's one History
(`App.history`); the window calls `show_history()`
whenever it redraws, so a file changed outside the GUI greys them
too.
"""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QGuiApplication, QResizeEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..gui.drags import narrow
from ..history import Entry, Focus, History
from ..overrides import override


# Class `ShortLabel`:
class ShortLabel(QLabel):
    """A line of text shortened in the middle to the room it is given,
    never setting its panel's width; the full text in its tooltip.

    Attributes:
    * `full` (`str`): The text before it is shortened.
    """

    def __init__(self) -> None:
        """Make an empty label."""
        super().__init__()
        self.full: str = ""
        self.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.setMinimumWidth(0)

        # Selectable, to paste into a search; its menu's Copy takes the
        # whole text, shortened or not (`T.was~7` #w73).
        self.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.copy_menu)

    def copy_menu(self, where: QPoint) -> None:
        """Offer to copy the whole text (#w73).

        Arguments:
        * `where` (`QPoint`): Where it was asked for, in the label.
        """
        menu: QMenu = QMenu(self)
        menu.addAction("Copy the whole message", self.copy_full)
        menu.exec(self.mapToGlobal(where))

    def copy_full(self) -> None:
        """Put the whole text on the clipboard (#w73)."""
        QGuiApplication.clipboard().setText(self.full)

    def show_text(self, text: str) -> None:
        """Show a line of text.

        Arguments:
        * `text` (`str`): The line, in full.
        """
        self.full = text
        self.setToolTip(text)
        self.fit()

    def fit(self) -> None:
        """Shorten the text to the label's width."""
        self.setText(
            self.fontMetrics().elidedText(
                self.full, Qt.TextElideMode.ElideMiddle, self.width()
            )
        )

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        """Shorten the text again (Qt's override).

        Arguments:
        * `event` (`QResizeEvent`): The resize.
        """
        super().resizeEvent(event)
        self.fit()


# Class `UndoBar`:
class UndoBar(QWidget):
    """[Undo] [Redo], and the line saying what [Undo] would undo.

    Attributes:
    * `history` (`History`): The History acted on.
    * `after` (`Callable[[list[Path], Focus], None]`): Called after an undo
      or redo with the files it changed and the tree's focus to put
      back: before the change for [Undo], after it for [Redo]
      (#a16, #a59).
    * `undo_button` (`QPushButton`): [Undo].
    * `redo_button` (`QPushButton`): [Redo].
    * `line` (`ShortLabel`): What [Undo] would undo.
    """

    def __init__(
        self,
        history: History,
        after: Callable[[list[Path], Focus], None],
        *,
        one_line: bool = False,
    ) -> None:
        """Make the bar, showing the History now.

        Arguments:
        * `history` (`History`): The History acted on.
        * `after` (`Callable[[list[Path], Focus], None]`): Called
          after an undo or redo.
        * `one_line` (`bool`): True to put the line beside the buttons
          (the window's top line, `T.g~6` #b16), not under them.
        """
        super().__init__()
        self.history: History = history
        self.after: Callable[[list[Path], Focus], None] = after

        # The buttons on one line, at the left.
        self.undo_button: QPushButton = QPushButton("Undo")
        self.redo_button: QPushButton = QPushButton("Redo")
        self.undo_button.clicked.connect(self.undo)
        self.redo_button.clicked.connect(self.redo)
        buttons: QHBoxLayout = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        for button in (self.undo_button, self.redo_button):
            narrow(button)
            buttons.addWidget(button)

        # The line beside them, or under them.
        self.line: ShortLabel = ShortLabel()
        if one_line:
            buttons.addWidget(self.line, 1)
            self.setLayout(buttons)
        else:
            buttons.addStretch(1)
            layout: QVBoxLayout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addLayout(buttons)
            layout.addWidget(self.line)
        self.show_history()

    def show_history(self) -> None:
        """Grey what can not be pressed, and say what [Undo] would do."""
        undo_problem: str = self.history.undo_problem()
        redo_problem: str = self.history.redo_problem()
        self.undo_button.setEnabled(not undo_problem)
        self.redo_button.setEnabled(not redo_problem)
        self.undo_button.setToolTip(undo_problem or self.history.undo_text())
        self.redo_button.setToolTip(redo_problem or self.history.redo_text())
        self.line.show_text(undo_problem or self.history.undo_text())

    def undo(self) -> None:
        """Undo the last change ([Undo]); then show what it changed."""
        if not self.history.undo_problem():
            entry: Entry = self.history.done[-1]
            self.history.undo()
            self.after([change.path for change in entry.changes], entry.before)

    def redo(self) -> None:
        """Redo the last change undone ([Redo]); then show what it
        changed."""
        if not self.history.redo_problem():
            entry: Entry = self.history.undone[-1]
            self.history.redo()
            self.after([change.path for change in entry.changes], entry.after)
