"""The person's presses in panels and forms, recorded as the MCP calls
that do the same (`T.g~6` #b94, `T.d~8` #d39).

A window's own methods record what they do (`window.recorded()`);
what a press inside a panel or a form does is the panel's or the
form's, so this filter, installed on the application while a run is
recorded, records it where it is pressed:

* a panel's button: `panel_button label=` ([Edit], [Copy to my
  shop], [Add Shop], ...);
* a panel's inner tab: `panel_tab label=` ([Fields], [Page], ...);
* a form's button: `form_press label=`;
* a form's field left after typing: `form_fill field= text=`;
  the name beside [Copy to my shop]: `panel_copy_name name=`;
* every key pressed, with the box it went to: `key_press target=
  key= text= modifiers=` (`T.d~8` #e82);
* a mouse press, drag or release in a page: `page_mouse kind= x= y=`.

Each press is made inside its step, so that what it calls is not
recorded again.
"""

from collections.abc import Sequence

from ..gui import gui_recorder
from ..gui.gui_recorder import Call
from ..overrides import override
from ..packages import require
from .mode_tabs import ModeTab
from .panel_tabs import PanelTabs
from .views import Panel

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QEvent, QObject, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent, QMouseEvent  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabBar,
    QTabWidget,
    QTextBrowser,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order


# Function `ancestor()`:
def ancestor[W: QWidget](widget: QWidget, kind: type[W]) -> W | None:
    """Return a widget's nearest ancestor of a kind (itself included).

    Arguments:
    * `widget` (`QWidget`): The widget.
    * `kind` (`type[W]`): The kind.

    Returns:
    * (`W | None`): The ancestor, or `None`.
    """
    place: QWidget | None = widget
    while place is not None:
        if isinstance(place, kind):
            return place
        place = place.parentWidget()
    return None


# Function `field_label()`:
def field_label(field: QWidget) -> str:
    """Return a form field's label, as `form_fill` names it.

    Arguments:
    * `field` (`QWidget`): A form's line or combo box.

    Returns:
    * (`str`): Its label without the colon; "" for none.
    """
    form: QDialog | None = ancestor(field, QDialog)
    if form is None:
        return ""
    layout: QFormLayout
    for layout in form.findChildren(QFormLayout):
        place: QWidget | None = field
        while place is not None and place is not form:
            label: QWidget | None = layout.labelForField(place)
            if isinstance(label, QLabel):
                return label.text().rstrip(":")
            place = place.parentWidget()
    return ""


# Class `ActionWatcher`:
class ActionWatcher(QObject):
    """Records presses in panels and forms while a run is recorded.

    Attributes:
    * `windows` (`Sequence[QWidget]`): The windows, numbered by place
      (`window.WINDOWS`).

    Constructor:
    * `ActionWatcher(windows)`
    """

    def __init__(self, windows: Sequence[QWidget]) -> None:
        """Watch, numbering windows by their place in `windows`.

        Arguments:
        * `windows` (`Sequence[QWidget]`): The windows.
        """
        super().__init__()
        self.windows: Sequence[QWidget] = windows

    def number(self, widget: QWidget) -> int:
        """Return the number of the window a widget is in (0 if none).

        Arguments:
        * `widget` (`QWidget`): The widget.

        Returns:
        * (`int`): Its window's place in `windows`.
        """
        place: QWidget | None = widget
        while place is not None:
            if place in self.windows:
                return list(self.windows).index(place)
            place = place.parentWidget()
        return 0

    # Qt names it so.
    @override
    def eventFilter(  # pylint: disable=invalid-name
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Record a press in a panel or a form, then make it.

        Arguments:
        * `watched` (`QObject`): What the event is for.
        * `event` (`QEvent`): The event.

        Returns:
        * (`bool`): True when the press was made here.
        """
        if gui_recorder.recording() is None or not isinstance(
            watched, QWidget
        ):
            return False
        match event.type():
            case QEvent.Type.MouseButtonRelease if isinstance(
                watched, QPushButton
            ):
                return self.button(watched, event)
            case QEvent.Type.MouseButtonPress if isinstance(watched, QTabBar):
                return self.tab(watched, event)
            case QEvent.Type.MouseButtonRelease if isinstance(
                watched, ModeTab
            ):
                return self.mode_tab(watched, event)
            case QEvent.Type.FocusOut if isinstance(
                watched, (QLineEdit, QComboBox)
            ):
                self.typed(watched)
            case QEvent.Type.KeyPress if isinstance(event, QKeyEvent):
                self.key(watched, event)
            case (
                QEvent.Type.MouseButtonPress
                | QEvent.Type.MouseButtonRelease
                | QEvent.Type.MouseMove
            ) if isinstance(event, QMouseEvent) and isinstance(
                watched.parentWidget(), QTextBrowser
            ):
                self.page_mouse(watched, event)
        return False

    def key(self, watched: QWidget, event: QKeyEvent) -> None:
        """Record a key pressed, once, where it went: the widget with
        the focus (Qt hands it on to the parents too).

        Arguments:
        * `watched` (`QWidget`): The widget it is for.
        * `event` (`QKeyEvent`): The key.
        """
        if watched is not QApplication.focusWidget():
            return
        target: str = watched.objectName() or type(watched).__name__
        key: int = event.key()
        text: str = event.text()
        modifiers: int = event.modifiers().value
        number: int = self.number(watched)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {
                "target": target,
                "key": key,
                "text": text,
                "modifiers": modifiers,
                "window_number": number,
            }

        with gui_recorder.step(Call.KEY_PRESS, arguments):
            pass

    def page_mouse(self, viewport: QWidget, event: QMouseEvent) -> None:
        """Record a mouse press, drag or release in a page; a drag's
        moves are one step, the last place kept.

        Arguments:
        * `viewport` (`QWidget`): The page's viewport.
        * `event` (`QMouseEvent`): The press, move or release.
        """
        kind: str
        match event.type():
            case QEvent.Type.MouseButtonPress:
                kind = "press"
            case QEvent.Type.MouseButtonRelease:
                kind = "release"
            case _:
                if not event.buttons() & Qt.MouseButton.LeftButton:
                    return
                kind = "move"
        place = event.position().toPoint()
        number: int = self.number(viewport)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {
                "kind": kind,
                "x": place.x(),
                "y": place.y(),
                "window_number": number,
            }

        with gui_recorder.step(
            Call.PAGE_MOUSE, arguments, key="drag" if kind == "move" else ""
        ):
            pass

    def button(self, pressed: QPushButton, event: QEvent) -> bool:
        """Record and make a press of a panel's or a form's button.

        Arguments:
        * `pressed` (`QPushButton`): The button released on.
        * `event` (`QEvent`): The release.

        Returns:
        * (`bool`): True when it was pressed here.
        """
        # Only a left click let go over a labelled, plain button.
        if (
            not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
            or not pressed.rect().contains(event.position().toPoint())
        ):
            return False
        if not pressed.isDown() or pressed.menu() is not None:
            return False
        if not pressed.text():
            return False
        call: Call
        if ancestor(pressed, QDialog) is not None:
            call = Call.FORM_PRESS
        elif ancestor(pressed, Panel) is not None:
            call = Call.PANEL_BUTTON
        else:
            return False
        label: str = pressed.text()
        number: int = self.number(pressed)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {"label": label, "window_number": number}

        with gui_recorder.step(call, arguments):
            pressed.setDown(False)
            pressed.click()
        return True

    def tab(self, tab_bar: QTabBar, event: QEvent) -> bool:
        """Record and make a click on a panel's inner tab.

        Arguments:
        * `tab_bar` (`QTabBar`): The tab tab_bar pressed on.
        * `event` (`QEvent`): The press.

        Returns:
        * (`bool`): True when the tab was chosen here.
        """
        tabs: QWidget | None = tab_bar.parentWidget()
        if (
            not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
            or not isinstance(tabs, QTabWidget)
            or ancestor(tabs, Panel) is None
        ):
            return False
        index: int = tab_bar.tabAt(event.position().toPoint())
        if index < 0 or index == tabs.currentIndex():
            return False
        label: str = tab_bar.tabText(index)
        number: int = self.number(tab_bar)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {"label": label, "window_number": number}

        with gui_recorder.step(Call.PANEL_TAB, arguments):
            tabs.setCurrentIndex(index)
        return True

    def mode_tab(self, tab: ModeTab, event: QEvent) -> bool:
        """Record and make a click on a panel's inner tab's name, a
        one-open tab (`T.ge~4` #q76); its circle and drags are not
        recorded.

        Arguments:
        * `tab` (`ModeTab`): The tab released on.
        * `event` (`QEvent`): The release.

        Returns:
        * (`bool`): True when the tab was clicked here.
        """
        # Only a left click on the name, not a drag, is a click.
        if (
            not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
            or tab.pressed is None
            or tab.dragging
            or tab.on_circle(event.position().toPoint())
        ):
            return False

        # Only a panel's inner tabs are recorded here.
        tabs: QWidget | None = tab.owner.parentWidget()
        if not isinstance(tabs, PanelTabs) or ancestor(tabs, Panel) is None:
            return False
        label: str = tab.owner.strip.names[tab.place]
        if tab.owner.policy.click_problem(tab.owner.strip, tab.place):
            return False
        number: int = self.number(tab)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {"label": label, "window_number": number}

        tab.pressed = None
        with gui_recorder.step(Call.PANEL_TAB, arguments):
            tab.owner.click(tab.place)
        return True

    def typed(self, field: QWidget) -> None:
        """Record what a form's field holds as it is left; the name
        beside [Copy to my shop] as `panel_copy_name` (`T.d~8` #D16).

        Arguments:
        * `field` (`QWidget`): The line or combo box.
        """
        # The copy's name, in a panel.
        owner: QWidget | None = field.parentWidget()
        while owner is not None and not isinstance(owner, Panel):
            owner = owner.parentWidget()
        if isinstance(owner, Panel) and field is owner.page_copy_name:
            name: str = owner.page_copy_name.text()
            where: int = self.number(field)

            def copy_arguments() -> dict[str, object]:
                """Return the call's arguments."""
                return {"name": name, "window_number": where}

            with gui_recorder.step(Call.PANEL_COPY_NAME, copy_arguments):
                pass
            return

        # A form's field.
        label: str = field_label(field)
        if not label:
            return
        text: str = (
            field.text()
            if isinstance(field, QLineEdit)
            else field.currentText()
            if isinstance(field, QComboBox)
            else ""
        )
        number: int = self.number(field)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {"field": label, "text": text, "window_number": number}

        with gui_recorder.step(Call.FORM_FILL, arguments):
            pass


# The one watcher, once installed.
WATCHERS: list[ActionWatcher] = []


# Function `watch()`:
def watch(windows: Sequence[QWidget]) -> ActionWatcher:
    """Install the watcher on the application, once.

    Arguments:
    * `windows` (`Sequence[QWidget]`): The windows, by number.

    Returns:
    * (`ActionWatcher`): The watcher.
    """
    if not WATCHERS:
        watcher: ActionWatcher = ActionWatcher(windows)
        application: QApplication | None = QApplication.instance()  # type: ignore[assignment]
        if application is not None:
            application.installEventFilter(watcher)
        WATCHERS.append(watcher)
    return WATCHERS[0]
