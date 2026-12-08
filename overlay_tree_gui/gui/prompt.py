"""Prompts inside a panel, never over the whole screen (`T.og~6.9` #606).

A question, a choice, a file to open or a form (any `QDialog`) is
shown inside the rectangle where the user must go to answer it (a
panel, the HMI, the letters table, ...): a grey layer covers that
widget, the dialog sits in its middle, and only that widget waits.
The rest of the GUI stays usable; nothing grabs all of the input.

`run_in()` hosts any `QDialog` and gives back its result, waiting in
a local event loop, so a caller reads as it did with `exec()`;
`show_in()` hosts one that acts by itself (a form), without waiting.
`float_in()` puts a form in a `FloatingBox` instead (`T.d~8` #971):
inside the window, moved by its title and resized from its corner,
blocking nothing, so what the user needs to read stays in reach.
The helpers `ask_yes_no()`, `ask_item()`, `ask_open_file()` and
`ask_directory()` build the usual dialogs for it.  Answers queued in
`ANSWERS` (tests, Claude over MCP) are taken first, in order, with
no dialog shown, and each question is kept in `ASKED`.  Unattended
(`use_headless(unattended=True)`), a question with no answer queued
gets "" (No, or Cancel), never a dialog that no one could answer.
"""

from __future__ import annotations

import os
import sys

from ..overrides import override
from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QEvent,
    QEventLoop,
    QMessageLogContext,
    QObject,
    QPoint,
    QRect,
    Qt,
    QtMsgType,
    qInstallMessageHandler,
)
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QResizeEvent,
)
from PySide6.QtWidgets import (  # noqa: E402
    QButtonGroup,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSizeGrip,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The grey laid over the widget that waits (alpha of 255).
SHADE: QColor = QColor(0, 0, 0, 110)

# Where each kind of floating form was last left, by its class's name
# (`T.d~8` #971), for this run.
PLACES: dict[str, QRect] = {}

# Answers given ahead, taken by the next questions in order: "yes" or
# "no", a choice, a file or directory ("" for Cancel).
ANSWERS: list[str] = []

# The questions answered from `ANSWERS`, or unattended, in order.
ASKED: list[str] = []

# True when no one is there to answer questions (or press Start).
UNATTENDED: bool = False

# What Qt's offscreen platform says each time a window is shown; it
# means nothing here, so `use_headless()` drops it.
OFFSCREEN_NOISE: str = "This plugin does not support propagateSizeHints()"


# Function `use_headless()`:
def use_headless(*, unattended: bool = False) -> None:
    """Draw offscreen from now on (tests, and `--headless`).

    It must be called before the `QApplication` is made.

    Arguments:
    * `unattended` (`bool`): True when no one is there either: a
      question with no answer queued then gets "" (`UNATTENDED`).
    """
    # One switch for the whole program, set once at the start.
    # pylint: disable-next=global-statement
    global UNATTENDED
    UNATTENDED = UNATTENDED or unattended
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    qInstallMessageHandler(qt_message)


# Function `qt_message()`:
def qt_message(
    _kind: QtMsgType, _context: QMessageLogContext, message: str
) -> None:
    """Write a message from Qt, less `OFFSCREEN_NOISE` (headless).

    Arguments:
    * `_kind` (`QtMsgType`): Debug, warning and so on (ignored).
    * `_context` (`QMessageLogContext`): Where it came from (ignored).
    * `message` (`str`): The message.
    """
    if message != OFFSCREEN_NOISE:
        print(message, file=sys.stderr)


# Function `given()`:
def given(question: str) -> str | None:
    """Return a queued answer to a question, or `None` to ask it.

    Arguments:
    * `question` (`str`): The question, kept in `ASKED` when answered.

    Returns:
    * (`str | None`): The next of `ANSWERS`; "" unattended when none
      is queued; else `None` (show the dialog).
    """
    if not ANSWERS and not UNATTENDED:
        return None
    ASKED.append(question)
    return ANSWERS.pop(0) if ANSWERS else ""


# Class `Shade`:
class Shade(QWidget):
    """The grey layer over the widget that waits, holding the dialog.

    It covers its parent exactly, following its resizes, and takes
    every click on it, so the widget under it cannot be used.

    Attributes:
    * `host` (`QWidget`): The widget it covers.
    """

    def __init__(self, host: QWidget, dialog: QDialog) -> None:
        """Cover `host`, and put `dialog` in the middle.

        Arguments:
        * `host` (`QWidget`): The widget that waits.
        * `dialog` (`QDialog`): The dialog, made a plain widget here.
        """
        super().__init__(host)
        self.host: QWidget = host
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dialog.setWindowFlags(Qt.WindowType.Widget)
        dialog.setAutoFillBackground(True)
        layout.addWidget(dialog, 0, Qt.AlignmentFlag.AlignCenter)
        self.setGeometry(host.rect())
        host.installEventFilter(self)
        self.show()
        self.raise_()

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Follow the host's size.

        Arguments:
        * `watched` (`QObject`): The host.
        * `event` (`QEvent`): Any of its events.

        Returns:
        * (`bool`): False, so the host gets the event too.
        """
        if watched is self.host and event.type() == QEvent.Type.Resize:
            self.setGeometry(self.host.rect())
        return super().eventFilter(watched, event)

    @override
    def paintEvent(self, _event: QPaintEvent) -> None:
        """Grey the host under it.

        Arguments:
        * `_event` (`QPaintEvent`): The paint (unused).
        """
        painter: QPainter = QPainter(self)
        painter.fillRect(self.rect(), SHADE)
        painter.end()


# Function `run_in()`:
def run_in(host: QWidget, dialog: QDialog) -> int:
    """Show `dialog` inside `host`, and wait for its answer there.

    Arguments:
    * `host` (`QWidget`): The widget where the answer is given.
    * `dialog` (`QDialog`): The dialog (a question, a form, ...).

    Returns:
    * (`int`): Its result (`QDialog.DialogCode.Accepted`, ...).
    """
    # Only this widget waits: a local loop, ended by the dialog.
    shade: Shade = Shade(host, dialog)
    loop: QEventLoop = QEventLoop()
    dialog.finished.connect(loop.quit)
    host.destroyed.connect(loop.quit)
    dialog.show()
    dialog.setFocus()
    loop.exec()
    result: int = dialog.result()
    shade.hide()
    shade.deleteLater()
    return result


# Function `show_in()`:
def show_in(host: QWidget, dialog: QDialog) -> None:
    """Show `dialog` inside `host`, not waiting: it acts by itself
    (a form's [Create]), and its shade goes when it closes.

    Arguments:
    * `host` (`QWidget`): The widget where it is filled in.
    * `dialog` (`QDialog`): The dialog.
    """
    shade: Shade = Shade(host, dialog)
    dialog.finished.connect(shade.hide)
    dialog.finished.connect(shade.deleteLater)
    dialog.show()
    dialog.setFocus()


# Class `TitleBar`:
class TitleBar(QLabel):
    """A floating box's title, which moves the box when dragged.

    Attributes:
    * `box` (`FloatingBox`): The box it moves.
    * `hold` (`QPoint | None`): Where in the box the drag took hold,
      or `None` when not dragging.
    """

    def __init__(self, box: FloatingBox, text: str) -> None:
        """Make the title.

        Arguments:
        * `box` (`FloatingBox`): The box it moves.
        * `text` (`str`): The title.
        """
        super().__init__(text)
        self.box: FloatingBox = box
        self.hold: QPoint | None = None
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.setToolTip("Drag to move")

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Take hold of the box (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The press.
        """
        self.hold = self.box.mapFromGlobal(event.globalPosition().toPoint())

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Move the box with the mouse, inside the window (Qt's
        override).

        Arguments:
        * `event` (`QMouseEvent`): The move.
        """
        parent: QWidget | None = self.box.parentWidget()
        if self.hold is None or parent is None:
            return
        spot: QPoint = parent.mapFromGlobal(event.globalPosition().toPoint())
        self.box.move(spot - self.hold)
        self.box.keep_inside()

    @override
    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
        """Let go of the box (Qt's override).

        Arguments:
        * `_event` (`QMouseEvent`): The release (unused).
        """
        self.hold = None
        self.box.remember()


# Class `FloatingBox`:
class FloatingBox(QFrame):
    """A form floating inside the window (`T.d~8` #971): moved by its
    title, resized from its corner, kept inside the window, blocking
    nothing; it goes when the form closes.

    Attributes:
    * `dialog` (`QDialog`): The form, made a plain widget here.
    * `key` (`str`): Its kind, for `PLACES`.
    * `title` (`TitleBar`): Its title, which moves it.
    """

    def __init__(self, window: QWidget, dialog: QDialog) -> None:
        """Put a form in a box over `window`, its title from the form's.

        Arguments:
        * `window` (`QWidget`): The window it floats in.
        * `dialog` (`QDialog`): The form.
        """
        # A frame: the title and [x], the form, the corner grip.
        super().__init__(window)
        self.dialog: QDialog = dialog
        self.key: str = type(dialog).__name__
        self.setFrameShape(QFrame.Shape.Box)
        self.setLineWidth(2)
        self.setAutoFillBackground(True)
        self.title: TitleBar = TitleBar(self, dialog.windowTitle())
        self.title.setStyleSheet("font-weight: bold; padding: 2px;")
        close: QToolButton = QToolButton()
        close.setText("×")
        close.setToolTip("Close (as Cancel)")
        close.clicked.connect(dialog.reject)
        heading: QHBoxLayout = QHBoxLayout()
        heading.addWidget(self.title, 1)
        heading.addWidget(close)
        corner: QHBoxLayout = QHBoxLayout()
        corner.addStretch(1)
        corner.addWidget(QSizeGrip(self))
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addLayout(heading)
        dialog.setWindowFlags(Qt.WindowType.Widget)
        layout.addWidget(dialog, 1)
        layout.addLayout(corner)
        window.installEventFilter(self)
        dialog.finished.connect(self.deleteLater)

    def place(self, near: QWidget) -> None:
        """Put the box where its kind was left, else in the middle of
        `near` (the panel it is about), then show it.

        Arguments:
        * `near` (`QWidget`): The widget to centre it on at first.
        """
        # Its own size, at least; then inside the window.
        size: QRect = PLACES.get(self.key, QRect())
        if size.isValid():
            self.setGeometry(size)
        else:
            self.resize(self.sizeHint())
            parent: QWidget | None = self.parentWidget()
            middle: QPoint = (
                near.mapTo(parent, near.rect().center())
                if (parent is not None)
                else near.rect().center()
            )
            self.move(middle - self.rect().center())
        self.keep_inside()
        self.show()
        self.raise_()
        self.dialog.setFocus()

    def keep_inside(self) -> None:
        """Move (and shrink) the box back inside the window."""
        parent: QWidget | None = self.parentWidget()
        if parent is None:
            return
        room: QRect = parent.rect()
        width: int = min(self.width(), room.width())
        height: int = min(self.height(), room.height())
        if (width, height) != (self.width(), self.height()):
            self.resize(width, height)
        left: int = max(0, min(self.x(), room.width() - width))
        top: int = max(0, min(self.y(), room.height() - height))
        if (left, top) != (self.x(), self.y()):
            self.move(left, top)

    def remember(self) -> None:
        """Keep where this kind of form was left (#971)."""
        PLACES[self.key] = self.geometry()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        """Keep the new size for next time (Qt's override).

        Arguments:
        * `event` (`QResizeEvent`): The resize.
        """
        super().resizeEvent(event)
        if self.isVisible():
            self.remember()

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Stay inside the window when it is resized.

        Arguments:
        * `watched` (`QObject`): The window.
        * `event` (`QEvent`): Any of its events.

        Returns:
        * (`bool`): False, so the window gets the event too.
        """
        if watched is self.parentWidget() and (
            event.type() == QEvent.Type.Resize
        ):
            self.keep_inside()
        return super().eventFilter(watched, event)


# Function `float_in()`:
def float_in(near: QWidget, dialog: QDialog) -> FloatingBox:
    """Show a form floating inside `near`'s window (`T.d~8` #971):
    nothing waits, the form acts by itself (its [Create]), and the box
    goes when it closes.

    Arguments:
    * `near` (`QWidget`): The widget it is about (a panel); the box
      starts over its middle.
    * `dialog` (`QDialog`): The form.

    Returns:
    * (`FloatingBox`): The box.
    """
    box: FloatingBox = FloatingBox(near.window(), dialog)
    box.place(near)
    return box


# Function `ask_yes_no()`:
def ask_yes_no(host: QWidget, title: str, message: str) -> bool:
    """Ask a yes or no question inside `host` (No by default).

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title, bold over the message.
    * `message` (`str`): The question.

    Returns:
    * (`bool`): True for Yes.
    """
    answer: str | None = given(f"{title}: {message}")
    if answer is not None:
        return answer == "yes"
    box: QMessageBox = QMessageBox(host)
    box.setText(f"<b>{title}</b>")
    box.setInformativeText(message)
    yes: QMessageBox.StandardButton = QMessageBox.StandardButton.Yes
    no: QMessageBox.StandardButton = QMessageBox.StandardButton.No
    box.setStandardButtons(yes | no)
    box.setDefaultButton(no)
    run_in(host, box)
    return box.standardButton(box.clickedButton()) == yes


# Function `ask_choice()`:
def ask_choice(
    host: QWidget, title: str, message: str, choices: list[str]
) -> str | None:
    """Ask inside `host` for one of a few answers, a button each that
    says what it does (no [OK] to press after a choice, `T.d~8` #e40).

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title, bold over the message.
    * `message` (`str`): What it is about.
    * `choices` (`list[str]`): The buttons' words, left to right.

    Returns:
    * (`str | None`): The button pressed; `None` when none was (the
      question closed).
    """
    answer: str | None = given(f"{title}: {message}")
    if answer is not None:
        return answer if answer in choices else None
    box: QMessageBox = QMessageBox(host)
    box.setText(f"<b>{title}</b>")
    box.setInformativeText(message)
    buttons: dict[int, str] = {}
    choice: str
    for choice in choices:
        button: QPushButton = box.addButton(
            choice, QMessageBox.ButtonRole.AcceptRole
        )
        buttons[id(button)] = choice
    run_in(host, box)
    pressed: object = box.clickedButton()
    return None if pressed is None else buttons.get(id(pressed))


# Function `explanation()`:
def explanation(line: str, indent: int) -> QLabel:
    """Return the line under a radio button saying what it means.

    Arguments:
    * `line` (`str`): The words.
    * `indent` (`int`): How far in, to line up with the button's
      words.

    Returns:
    * (`QLabel`): The line, greyed.
    """
    label: QLabel = QLabel(line)
    label.setIndent(indent)
    label.setEnabled(False)
    return label


# Function `ask_radio()`:
def ask_radio(
    host: QWidget,
    title: str,
    message: str,
    choices: list[tuple[str, str]],
) -> str | None:
    """Ask inside `host` for one of a few answers: radio buttons, each
    with a line saying what it means, none chosen at first, and
    [Continue] greyed until one is (`T.d~8` #e44).

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title, bold over the message.
    * `message` (`str`): What it is about.
    * `choices` (`list[tuple[str, str]]`): Each answer's words and
      the line under it.

    Returns:
    * (`str | None`): The answer's words; `None` when the question
      closed without one.
    """
    answer: str | None = given(f"{title}: {message}")
    if answer is not None:
        return answer if answer in [words for words, _ in choices] else None

    # The title, the message, each answer and its line, [Continue].
    box: QDialog = QDialog(host)
    layout: QVBoxLayout = QVBoxLayout(box)
    layout.addWidget(QLabel(f"<b>{title}</b>"))
    layout.addWidget(QLabel(message))
    group: QButtonGroup = QButtonGroup(box)
    words: str
    line: str
    for words, line in choices:
        radio: QRadioButton = QRadioButton(words)
        group.addButton(radio)
        layout.addWidget(radio)
        layout.addWidget(explanation(line, radio.sizeHint().height()))
    go: QPushButton = QPushButton("Continue")
    go.setEnabled(False)
    go.setToolTip("Choose one above first")

    # [Continue] once one is chosen (the group's signal gives the
    # button first, so it can not go to `setEnabled()` itself).
    def chosen_one() -> None:
        """Let [Continue] be pressed, now that one is chosen."""
        go.setEnabled(group.checkedButton() is not None)
        go.setToolTip("")

    group.buttonClicked.connect(chosen_one)
    go.clicked.connect(box.accept)
    row: QHBoxLayout = QHBoxLayout()
    row.addStretch(1)
    row.addWidget(go)
    layout.addLayout(row)
    if run_in(host, box) != QDialog.DialogCode.Accepted:
        return None
    chosen: object = group.checkedButton()
    return chosen.text() if isinstance(chosen, QRadioButton) else None


# Function `ask_item()`:
def ask_item(
    host: QWidget, title: str, label: str, items: list[str]
) -> str | None:
    """Ask for one of `items` inside `host`.

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title.
    * `label` (`str`): What to choose.
    * `items` (`list[str]`): The choices, the first chosen to start.

    Returns:
    * (`str | None`): The choice, or `None` when cancelled.
    """
    answer: str | None = given(f"{title}: {label}")
    if answer is not None:
        return answer if answer in items else None
    box: QInputDialog = QInputDialog(host)
    box.setWindowTitle(title)
    box.setLabelText(label)
    box.setComboBoxItems(items)
    box.setComboBoxEditable(False)
    if run_in(host, box) != QDialog.DialogCode.Accepted:
        return None
    return box.textValue()


# Function `ask_text()`:
def ask_text(host: QWidget, title: str, label: str) -> str | None:
    """Ask for a line of text inside `host`.

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title.
    * `label` (`str`): What to type.

    Returns:
    * (`str | None`): The text, or `None` when cancelled.
    """
    answer: str | None = given(f"{title}: {label}")
    if answer is not None:
        return answer
    box: QInputDialog = QInputDialog(host)
    box.setWindowTitle(title)
    box.setLabelText(label)
    box.setInputMode(QInputDialog.InputMode.TextInput)
    if run_in(host, box) != QDialog.DialogCode.Accepted:
        return None
    return box.textValue()


# Function `ask_open_file()`:
def ask_open_file(
    host: QWidget, title: str, filters: str, start: str = ""
) -> str:
    """Ask for a file to open inside `host`.

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title.
    * `filters` (`str`): Qt's name filters (`"G-code (*.ngc)"`).
    * `start` (`str`): Where it starts.

    Returns:
    * (`str`): The file, or "" when cancelled.
    """
    return _ask_path(
        host,
        title,
        filters,
        QFileDialog.FileMode.ExistingFile,
        start=start,
    )


# Function `ask_directory()`:
def ask_directory(host: QWidget, title: str, start: str = "") -> str:
    """Ask for a directory inside `host`.

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title.
    * `start` (`str`): Where it starts.

    Returns:
    * (`str`): The directory, or "" when cancelled.
    """
    return _ask_path(
        host, title, "", QFileDialog.FileMode.Directory, start=start
    )


# Function `_ask_path()`:
def _ask_path(
    host: QWidget,
    title: str,
    filters: str,
    mode: QFileDialog.FileMode,
    *,
    start: str = "",
) -> str:
    """Ask for a file or directory inside `host`.

    Arguments:
    * `host` (`QWidget`): Where it is asked.
    * `title` (`str`): Its title.
    * `filters` (`str`): Qt's name filters, or "".
    * `mode` (`QFileDialog.FileMode`): A file, or a directory.
    * `start` (`str`): Where it starts.

    Returns:
    * (`str`): The path, or "" when cancelled.
    """
    answer: str | None = given(title)
    if answer is not None:
        return answer
    box: QFileDialog = QFileDialog(host, title, start, filters)
    box.setOption(QFileDialog.Option.DontUseNativeDialog)
    box.setFileMode(mode)
    if mode == QFileDialog.FileMode.Directory:
        box.setOption(QFileDialog.Option.ShowDirsOnly)
    if run_in(host, box) != QDialog.DialogCode.Accepted:
        return ""
    chosen: list[str] = box.selectedFiles()
    return chosen[0] if chosen else ""
