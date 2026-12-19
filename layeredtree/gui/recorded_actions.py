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
* a mouse press, drag or release in a page: `page_mouse kind= x= y=`;
* a window's top line button: `top_button label=`; a button on the
  Preview's bar: `preview_button label=` (`T.ge~4` #u34);
* a drawing editor's button: `button editor= word=`; its mode tab:
  `editor_tab editor= name=`; a mouse press, drag or release in its
  drawing: `gesture editor= grab= drop= bound= lands=` (#u38g-k), a
  pan or the wheel: `editor_view editor= shows=` (#u38l), a press on
  a subclass's own circle: `editor_mouse editor= kind= x= y=`
  (#u34);
* the tree or a page scrolled by the wheel or its scroll bar: `scroll
  area= to=` (`T.mi~2` #y10).  Scrolled by a key, the key is recorded.

Each press is made inside its step, so that what it calls is not
recorded again.
"""

from collections.abc import Sequence

from ..drawing.geometry import Point
from ..gui import gui_recorder
from ..gui.gui_recorder import Call
from ..overrides import override
from ..packages import require

# `state` reads the windows, whose module imports this one: only used
# once both are loaded.
from . import state  # pylint: disable=cyclic-import
from .editor_exposed import UNCHECKED, editor_name, gesture_settled
from .geometry_editor import (
    GeometryEditor,
    GeometryView,
    spot_text,
)
from .mode_tabs import ModeTab, ModeTabs
from .panel_tabs import PanelTabs
from .prompt import FloatingBox
from .tree_preview import PreviewPane
from .views import Panel, TreeView

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent, QMouseEvent, QWheelEvent  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractScrollArea,
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollBar,
    QTabBar,
    QTabWidget,
    QTextBrowser,
    QToolButton,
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


# Function `mouse_kind()`:
def mouse_kind(event: QMouseEvent) -> str:
    """Return what a mouse event in a drawing is, as recorded.

    Arguments:
    * `event` (`QMouseEvent`): A press, release or move.

    Returns:
    * (`str`): `press`, `release` or `move` (a drag's); "" for a
      move with no button down.
    """
    match event.type():
        case QEvent.Type.MouseButtonPress:
            return "press"
        case QEvent.Type.MouseButtonRelease:
            return "release"
        case _:
            if not event.buttons() & Qt.MouseButton.LeftButton:
                return ""
            return "move"


# Class `ActionWatcher`:
class ActionWatcher(QObject):
    """Records presses in panels and forms while a run is recorded.

    Attributes:
    * `windows` (`Sequence[QWidget]`): The windows, numbered by place
      (`window.WINDOWS`).
    * `grabbing` (`tuple[str, Point, Point] | None`): The gesture under
      way in a drawing editor: what it grabbed, where the press was,
      and where that thing is grabbed (`T.ge~4` #u38g); None.
    * `gestures` (`int`): How many gestures began, so that each one's
      moves are its own step.
    * `grabbed_at` (`Point | None`): Where what the gesture under way
      grabbed lay at its press (`GeometryView.where_of()`), None for
      an edge or empty space.
    * `free` (`bool`): Whether Shift was held during the gesture under
      way, so that it was not snapped.
    * `free` (`bool`): Whether Shift was held during the gesture under
      way, so that it was not snapped.
    * `panned` (`bool`): Whether the gesture under way on empty space
      has moved, panning (`T.ge~4` #u38l).
    * `pressed_pixel` (`QPoint`): Where its press was, in the
      viewport.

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
        self.grabbing: tuple[str, Point, Point] | None = None
        self.gestures: int = 0
        self.panned: bool = False
        self.free: bool = False
        self.grabbed_at: Point | None = None
        self.pressed_pixel: QPoint = QPoint()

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
        # One return: what each case's handler says (R0911).
        made: bool = False
        if gui_recorder.recording() is None or not isinstance(
            watched, QWidget
        ):
            return made
        # A press in the tree ends the step before it, so that a branch
        # it opens, recorded only once Qt has, is not that step's.
        if event.type() == QEvent.Type.MouseButtonPress and isinstance(
            watched.parentWidget(), TreeView
        ):
            gui_recorder.RECORDING[0].settle()
        match event.type():
            case QEvent.Type.MouseButtonRelease if (
                isinstance(watched, QToolButton)
                and ancestor(watched, GeometryEditor) is not None
            ):
                made = self.editor_button(watched, event)
            case QEvent.Type.MouseButtonRelease if isinstance(
                watched, QToolButton
            ) and isinstance(watched.parentWidget(), FloatingBox):
                made = self.box_close(watched, event)
            case QEvent.Type.MouseButtonRelease if isinstance(
                watched, QPushButton
            ):
                made = self.button(watched, event)
            case QEvent.Type.MouseButtonPress if isinstance(watched, QTabBar):
                made = self.tab(watched, event)
            case QEvent.Type.MouseButtonRelease if isinstance(
                watched, (ModeTab, ModeTabs)
            ):
                made = (
                    self.mode_tab(watched, event)
                    if isinstance(watched, ModeTab)
                    else self.row_empty(watched, event)
                )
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
            case (
                QEvent.Type.MouseButtonPress
                | QEvent.Type.MouseButtonRelease
                | QEvent.Type.MouseMove
            ) if isinstance(event, QMouseEvent) and isinstance(
                watched.parentWidget(), GeometryView
            ):
                self.editor_mouse(watched, event)
            case (
                QEvent.Type.Wheel
                | QEvent.Type.MouseButtonPress
                | QEvent.Type.MouseMove
                | QEvent.Type.MouseButtonRelease
            ):
                self.scrolled(watched, event)
        return made

    def scrolled(self, watched: QWidget, event: QEvent) -> None:
        """Record a drawing editor's wheel (`editor_wheel()`); else the
        tree or a page scrolled by the wheel or its scroll bar, as
        where it is once Qt has settled; a run of them is one step
        (`T.mi~2` #y10).

        Arguments:
        * `watched` (`QWidget`): The widget the event is for.
        * `event` (`QEvent`): The wheel, or the mouse.
        """
        if isinstance(event, QWheelEvent) and isinstance(
            watched.parentWidget(), GeometryView
        ):
            self.editor_wheel(watched, event)
            return

        # A move counts only with the button down.
        if (
            event.type() == QEvent.Type.MouseMove
            and isinstance(event, QMouseEvent)
            and not event.buttons() & Qt.MouseButton.LeftButton
        ):
            return
        mouse: bool = event.type() != QEvent.Type.Wheel
        if mouse and not isinstance(watched, QScrollBar):
            return
        area: str = state.area_of(watched)
        place: QAbstractScrollArea | None = state.scroller(area)
        if place is None or not (
            watched is place.viewport() or watched is place.verticalScrollBar()
        ):
            return

        def arguments() -> dict[str, object]:
            """Return the call's arguments, as far as known."""
            return {"area": area, "to": state.scroll_of(place)}

        def finish() -> dict[str, object]:
            """Return where it is, once Qt has settled."""
            return {"to": state.scroll_of(place)}

        with gui_recorder.step(
            Call.SCROLL, arguments, key=f"scroll {area}", finish=finish
        ):
            pass

    def editor_mouse(self, viewport: QWidget, event: QMouseEvent) -> None:
        """Record a mouse press, drag or release in a drawing editor's
        drawing as what it did: a `gesture` grabbing a named part (a
        circle, a shape, a label, an arrow, or empty space: a click),
        in the drawing's units (`T.ge~4` #u38g-k); a pan, as the
        `editor_view` it left (#u38l); a press on a subclass's own
        circle, in the viewport's pixels (#u34).

        Arguments:
        * `viewport` (`QWidget`): The drawing's viewport.
        * `event` (`QMouseEvent`): The press, move or release.
        """
        editor: GeometryEditor | None = ancestor(viewport, GeometryEditor)
        view: QWidget | None = viewport.parentWidget()
        if (
            editor is None
            or not isinstance(view, GeometryView)
            or event.button()
            not in (Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton)
        ):
            return
        kind: str = mouse_kind(event)
        if not kind:
            return

        # Where, in the drawing; a press names what it grabs.
        pixel: QPoint = event.position().toPoint()
        scene: QPointF = view.mapToScene(pixel)
        point: Point = (scene.x(), scene.y())
        if kind == "press":
            self.press_part(view, point, pixel)
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.free = True  # Not snapped: no grid recorded.
        if self.grabbing is None:
            self.editor_pixels(editor, kind, pixel)
            return
        grabbed: str
        pressed: Point
        start: Point
        grabbed, pressed, start = self.grabbing
        if kind == "release":
            self.grabbing = None

        # Empty space dragged pans: what the view shows then.
        if grabbed.startswith("Empty"):
            if pixel != self.pressed_pixel:
                self.panned = True
            if self.panned:
                self.editor_shows(editor, view)
            elif kind == "release":
                self.editor_gesture(editor, view, grabbed, None, start)
            return
        self.editor_gesture(
            editor,
            view,
            grabbed,
            (
                None
                if point == pressed
                else (
                    start[0] + point[0] - pressed[0],
                    start[1] + point[1] - pressed[1],
                )
            ),
            start,
        )

    def press_part(
        self, view: GeometryView, point: Point, pixel: QPoint
    ) -> None:
        """Begin a gesture at a press: what it grabs, and where that
        is grabbed; none for a subclass's own circle.

        Arguments:
        * `view` (`GeometryView`): The drawing.
        * `point` (`Point`): The press, in the drawing's units.
        * `pixel` (`QPoint`): The press, in the viewport.
        """
        self.grabbing = None
        self.panned = False
        self.free = False
        self.pressed_pixel = pixel
        part: str = view.part_at(point)
        self.grabbed_at = view.where_of(part)
        grab: Point | None = (
            point if part.startswith("Empty") else view.part_point(part)
        )
        if part and grab is not None:
            self.gestures += 1
            self.grabbing = (part, point, grab)

    def editor_gesture(
        self,
        editor: GeometryEditor,
        view: GeometryView,
        grabbed: str,
        drop: Point | None,
        start: Point,
    ) -> None:
        """Record a gesture, or its later moves (one step): what it
        grabbed, where it is dropped (none: a click), and, once Qt has
        settled, what it is bound to and where it lies, for the replay
        to check (`T.ge~4` #u38k).

        Arguments:
        * `editor` (`GeometryEditor`): The editor.
        * `view` (`GeometryView`): Its drawing.
        * `grabbed` (`str`): What was grabbed (`part_of()`).
        * `drop` (`Point | None`): Where, so far; None: not moved.
        * `start` (`Point`): Where it was grabbed.
        """
        name: str = editor_name(editor)
        grid: str = (
            f"{view.step():g}" if view.snap_on and not self.free else ""
        )

        def arguments() -> dict[str, object]:
            """Return the call's arguments, as far as known."""
            return {
                "editor": name,
                "grab": grabbed,
                "drop": "" if drop is None else spot_text(drop),
                "grid": grid,
                "bound": UNCHECKED,
                "lands": UNCHECKED,
            }

        before: Point | None = self.grabbed_at

        def finish() -> dict[str, object]:
            """Return what the gesture did, once Qt has settled."""
            return gesture_settled(view, grabbed, drop, start, before)

        with gui_recorder.step(
            Call.EDITOR_GESTURE,
            arguments,
            key=f"editor gesture {self.gestures}",
            finish=finish,
        ):
            pass

    def editor_shows(self, editor: GeometryEditor, view: GeometryView) -> None:
        """Record what a drawing editor's view shows after a pan or a
        turn of the wheel, once Qt has settled (`T.ge~4` #u38l); a run
        of them is one step.

        Arguments:
        * `editor` (`GeometryEditor`): The editor.
        * `view` (`GeometryView`): Its drawing.
        """
        name: str = editor_name(editor)

        def arguments() -> dict[str, object]:
            """Return the call's arguments, as far as known."""
            return {"editor": name, "shows": view.shown_box()}

        def finish() -> dict[str, object]:
            """Return what the view shows, once Qt has settled."""
            return {"shows": view.shown_box()}

        with gui_recorder.step(
            Call.EDITOR_VIEW, arguments, key="editor view", finish=finish
        ):
            pass

    def editor_pixels(
        self, editor: GeometryEditor, kind: str, place: QPoint
    ) -> None:
        """Record a press, drag or release on a subclass's own circle,
        in the viewport's pixels; a drag's moves are one step, the
        last place kept (`T.ge~4` #u34).

        Arguments:
        * `editor` (`GeometryEditor`): The editor.
        * `kind` (`str`): `press`, `move` or `release`.
        * `place` (`QPoint`): Where, in the viewport.
        """
        handle: str = editor_name(editor)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {
                "editor": handle,
                "kind": kind,
                "x": place.x(),
                "y": place.y(),
            }

        with gui_recorder.step(
            Call.EDITOR_MOUSE,
            arguments,
            key="editor drag" if kind == "move" else "",
        ):
            pass

    def editor_wheel(self, viewport: QWidget, event: QWheelEvent) -> None:
        """Record the wheel turned in a drawing editor's drawing, as
        what the view shows then (`T.ge~4` #u34, #u38l).

        Arguments:
        * `viewport` (`QWidget`): The drawing's viewport.
        * `event` (`QWheelEvent`): The turn.
        """
        editor: GeometryEditor | None = ancestor(viewport, GeometryEditor)
        view: QWidget | None = viewport.parentWidget()
        if editor is None or not isinstance(view, GeometryView):
            return
        del event  # Only what it left counts.
        self.editor_shows(editor, view)

    def box_close(self, pressed: QToolButton, event: QEvent) -> bool:
        """Record and make a press of a floating form's [×], which
        closes it as [Cancel] does: as `form_press label=Cancel`
        (`T.ge~4` #u34).

        Arguments:
        * `pressed` (`QToolButton`): The [×] released on.
        * `event` (`QEvent`): The release.

        Returns:
        * (`bool`): True when it was pressed here.
        """
        box: QWidget | None = pressed.parentWidget()
        if (
            not isinstance(box, FloatingBox)
            or not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
            or not pressed.isDown()
            or not any(
                button.text() == "Cancel"
                for button in box.dialog.findChildren(QPushButton)
            )
        ):
            return False
        number: int = self.number(pressed)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {"label": "Cancel", "window_number": number}

        with gui_recorder.step(Call.FORM_PRESS, arguments):
            pressed.setDown(False)
            pressed.click()
        return True

    def editor_button(self, pressed: QToolButton, event: QEvent) -> bool:
        """Record and make a press of a drawing editor's button
        (`T.ge~4` #u34).

        Arguments:
        * `pressed` (`QToolButton`): The button released on.
        * `event` (`QEvent`): The release.

        Returns:
        * (`bool`): True when it was pressed here.
        """
        editor: GeometryEditor | None = ancestor(pressed, GeometryEditor)
        if (
            editor is None
            or not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
            or not pressed.rect().contains(event.position().toPoint())
            or not pressed.isDown()
        ):
            return False
        # A word shown in several modes has a button in each, all for
        # its one action.
        word: str = next(
            (
                name
                for name, action in editor.button_actions.items()
                if action is pressed.defaultAction()
                or editor.buttons.get(name) is pressed
            ),
            "",
        )
        if not word:
            return False
        handle: str = editor_name(editor)

        def arguments() -> dict[str, object]:
            """Return the call's arguments."""
            return {"editor": handle, "word": word}

        with gui_recorder.step(Call.EDITOR_BUTTON, arguments):
            pressed.setDown(False)
            pressed.click()
        return True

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
        elif ancestor(pressed, PreviewPane) is not None:
            call = Call.PREVIEW_BUTTON
        elif ancestor(pressed, Panel) is not None:
            call = Call.PANEL_BUTTON
        elif any(
            pressed in getattr(top, "buttons", {}).values()
            for top in self.windows
        ):
            call = Call.TOP_BUTTON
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
        """Record and make a click on a one-open tab (`T.ge~4` #q76):
        on its name, on its circle, or a drag of it (`T.ge~4` #u37),
        in a drawing editor's modes or a panel's inner tabs.

        Arguments:
        * `tab` (`ModeTab`): The tab released on.
        * `event` (`QEvent`): The release.

        Returns:
        * (`bool`): True when the tab was clicked here.
        """
        # Only a left release after a press on the tab.
        if (
            not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
            or tab.pressed is None
        ):
            return False

        # A drag, a click on the circle, or one on the name (unless
        # refused, which the tab says itself).
        row: ModeTabs = tab.owner
        label: str = row.strip.names[tab.place]
        spot: QPoint = event.position().toPoint()
        at: int = row.place_at(tab.mapTo(row, spot).x())
        kind: str = (
            "move"
            if tab.dragging
            else "choose"
            if tab.on_circle(spot)
            else "click"
        )
        if kind == "click" and row.policy.click_problem(row.strip, tab.place):
            return False

        # Which row it is says which call; one of another kind is left
        # to itself.
        found: tuple[Call, dict[str, object], str] | None = self.row_call(
            row, kind
        )
        if found is None:
            return False
        call: Call
        arguments: dict[str, object]
        word: str
        call, arguments, word = found

        # A choice says which way, a move names every tab it takes
        # (`T.mi~2` #y07, #y08).
        match kind:
            case "move":
                arguments[f"{word}s"] = row.dragged(tab.place)
                arguments["to"] = at
            case "choose":
                arguments[word] = label
                arguments["on"] = not row.strip.chosen[tab.place]
            case _:
                arguments[word] = label

        # Made inside its step, as the tab would have.
        tab.pressed = None
        tab.dragging = False
        row.mark.hide()
        with gui_recorder.step(call, lambda: arguments):
            match kind:
                case "move":
                    row.drop(tab.place, at)
                case "choose":
                    row.choose(tab.place)
                case _:
                    row.click(tab.place)
        return True

    def row_call(
        self, row: ModeTabs, kind: str
    ) -> tuple[Call, dict[str, object], str] | None:
        """Return the call for a click on a row of one-open tabs: a
        drawing editor's modes (`T.ge~4` #u34), a window's workspace
        sub-tabs (`T.was~7` #w75) or a panel's inner tabs.

        Arguments:
        * `row` (`ModeTabs`): The row.
        * `kind` (`str`): "click", "choose", "move", or "let go" for its
          empty space.

        Returns:
        * (`tuple[Call, dict[str, object], str] | None`): The call, its
          arguments but for the tab, and what it calls a tab; `None`
          for any other row.
        """
        editor: GeometryEditor | None = ancestor(row, GeometryEditor)
        tabs: QWidget | None = row.parentWidget()
        if editor is not None and row is editor.mode_tabs:
            return (
                {
                    "click": Call.EDITOR_TAB,
                    "choose": Call.EDITOR_TAB_CHOOSE,
                    "move": Call.EDITOR_TAB_MOVE,
                    "let go": Call.EDITOR_TABS_LET_GO,
                }[kind],
                {"editor": editor_name(editor)},
                "name",
            )
        where: dict[str, object] = {"window_number": self.number(row)}
        if any(
            getattr(each, "sub_tabs", None) is row for each in self.windows
        ):
            return (
                {
                    "click": Call.WORKSPACE_TAB,
                    "choose": Call.WORKSPACE_TAB_CHOOSE,
                    "move": Call.WORKSPACE_TAB_MOVE,
                    "let go": Call.WORKSPACE_TABS_LET_GO,
                }[kind],
                where,
                "name",
            )
        if isinstance(tabs, PanelTabs) and ancestor(tabs, Panel) is not None:
            return (
                {
                    "click": Call.PANEL_TAB,
                    "choose": Call.PANEL_TAB_CHOOSE,
                    "move": Call.PANEL_TAB_MOVE,
                    "let go": Call.PANEL_TABS_LET_GO,
                }[kind],
                where,
                "label",
            )
        return None

    def row_empty(self, row: ModeTabs, event: QEvent) -> bool:
        """Record and make a click on a row's empty space (`T.was~7`
        #w95).

        Arguments:
        * `row` (`ModeTabs`): The row released on.
        * `event` (`QEvent`): The release.

        Returns:
        * (`bool`): True when the click was made here.
        """
        found: tuple[Call, dict[str, object], str] | None = self.row_call(
            row, "let go"
        )
        if (
            found is None
            or not isinstance(event, QMouseEvent)
            or event.button() != Qt.MouseButton.LeftButton
        ):
            return False
        call: Call = found[0]
        arguments: dict[str, object] = found[1]
        with gui_recorder.step(call, lambda: arguments):
            row.let_go()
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


# Function `_focus_changed()`:
def _focus_changed(_old: QWidget | None, _new: QWidget | None) -> None:
    """Have the recording look where the input focus is.

    Arguments:
    * `_old` (`QWidget | None`): The widget it left (unused: looked at
      once Qt has settled).
    * `_new` (`QWidget | None`): The widget it entered (unused).
    """
    gui_recorder.focus_moved()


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
            application.focusChanged.connect(_focus_changed)
        WATCHERS.append(watcher)
    return WATCHERS[0]
