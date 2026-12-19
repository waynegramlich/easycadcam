"""The GUI's functions reached over MCP (`T.og~6.9` #577, #585).

Importing this module registers them; `window.run()` does so when
the application's main module is given `--mcp PORT`.  They replace the old JSON
line command port (`CommandServer`, `port.py`).  Every one runs on
Qt's main thread (the server's `QtRunner` sees to that), and names a
window by its place in `window.WINDOWS`, from 0.
"""

from __future__ import annotations

import html
import importlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import cast

from .. import application
from ..exposed import exposed
from ..exposed.exposed import ExposedError
from ..gui import gui_recorder, measure
from ..gui.controls import MachineControl
from ..gui.doc_viewer import (
    DocBrowser,
    DocView,
    EditButton,
    EditTarget,
    PlayButton,
)
from ..gui.editor_exposed import check_move, tab_place
from ..gui.mode_tabs import ModeTabs
from ..gui.narration import NarrationPanel
from ..gui.note_bar import NoteBar
from ..gui.note_edit import NoteEdit
from ..gui.notes_manager import NoteRow, NotesManager
from ..gui.page_edit import PageEdit
from ..gui.page_find import Found
from ..gui.tab_bar import TabBar
from ..gui.tree import Box, Node
from ..gui.tree_preview import PreviewPane
from ..gui_states import State, StateError, pick
from ..history import Source
from ..home import SCREENSHOTS as SHOTS
from ..notes import (
    NOTES_HOME,
    find_note,
    notes_file,
    read_notes,
)
from ..overlay.switches import REMOVE, RENAME, UPDATE
from ..overlay.switches import shown as layer_shown
from ..packages import require
from ..page_states import PageState
from ..replays import Checker, differing
from ..tabs import Tab
from ..tree_paths import tree_path
from . import editor_exposed, window
from . import state as showing
from .app import App, Message
from .views import (
    DOC_ROLE,
    HELP_ARROW,
    MARK_MARGIN,
    PATH_ROLE,
    ROW_ROOM,
    SWITCH_ROLE,
    VIEW_ROLE,
    GripHandle,
    Panel,
    TreeView,
    entry_text,
)

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QElapsedTimer,
    QEvent,
    QItemSelectionModel,
    QMimeData,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QTimer,
    QUrl,
)
from PySide6.QtGui import (  # noqa: E402
    QDragMoveEvent,
    QDropEvent,
    QKeyEvent,
    QMouseEvent,
    QTextCursor,
)
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractButton,
    QAbstractScrollArea,
    QApplication,
    QComboBox,
    QDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSplitterHandle,
    QTextBrowser,
    QTextEdit,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order


# How long a window may take to become active, in milliseconds.
ACTIVE_MS: int = 1000


# Function `_window()`:
def _window(number: int) -> window.Window:
    """Return the window numbered `number`, from 0.

    Arguments:
    * `number` (`int`): The window's place in `window.WINDOWS`.

    Returns:
    * (`window.Window`): The window.

    Raises:
    * `ExposedError`: If there is no such window.
    """
    if not 0 <= number < len(window.WINDOWS):
        raise ExposedError(
            f"no window {number}; there are {len(window.WINDOWS)}"
        )
    return window.WINDOWS[number]


# Function `_model()`:
def _model() -> App:
    """Return what every window shows.

    Returns:
    * (`App`): The model, from the first window.
    """
    return _window(0).model


# Function `_from_mcp()`:
@contextmanager
def _from_mcp() -> Iterator[None]:
    """Mark the GUI's changes made during a call as made over MCP
    (`T.g~6` #a28), when there is a GUI.

    Yields:
    * (`None`): Nothing; the call runs.
    """
    if not window.WINDOWS:
        yield
        return
    with _model().history.made_by(Source.MCP):
        yield


exposed.AROUND.append(_from_mcp)


# Function `open_shop()` (`T.t~5` #S11: generic, from
# `easycadcam`'s `shop_exposed`):
@exposed.changes
def open_shop(shop: str, remember: bool = True) -> str:
    """Show the tree at `shop` (its directory or its root file).

    It is remembered as the shop shown last, for the next start
    (`T.toasl~6.8` #704, #705), unless `remember` is false (a test's
    or the demo's, #718).  The first window's machine (`--program`,
    `--hmi`), waiting for a shop, then starts in it.

    Arguments:
    * `shop` (`str`): The shop's directory or its `shop.toml`.
    * `remember` (`bool`): False to leave the settings alone.

    Returns:
    * (`str`): Its `shop.toml`'s path.

    Raises:
    * `ExposedError`: If it has no `shop.toml`, or the settings can
      not be read or written.
    """
    try:
        file: Path = _model().open_shop(Path(shop), remember=remember)
    except (ValueError, OSError) as error:
        raise ExposedError(str(error)) from error

    # The machine that waited for a shop (#718).
    if window.WAITING:
        control: MachineControl | None = window.WAITING.pop()("")
        if control is not None:
            _window(0).connect_machine(control)
    return str(file)


# Function `status()`:
@exposed.reads
def status() -> dict[str, object]:
    """Tell what the windows show.

    Returns:
    * (`dict[str, object]`): The title, shop, latest message
      (and whether it is a problem), the machines running, and per
      window its top line buttons showing, whether its tree shows,
      and its number of panels.
    """
    model: App = _model()
    latest: Message = model.latest()
    return {
        "title": model.title(),
        "shop": model.shop_title,
        "message": latest.text,
        "problem": latest.problem,
        "running": sorted(model.running),
        "windows": [
            {
                "buttons": [
                    label
                    for label, button in top.buttons.items()
                    if not button.isHidden()
                ],
                "tree": not top.tree_pane.isHidden(),
                "panels": len(top.panels),
            }
            for top in window.WINDOWS
        ],
    }


# Function `gui_state()`:
@exposed.reads
def gui_state(area: str = "") -> dict[str, dict[str, object]]:
    """Tell everything the GUI shows, or one area of it (`T.mi~2`
    #S2): the one reader the others are views of.

    Arguments:
    * `area` (`str`): An area, with the parts inside it: `gui`,
      `window 0`, `window 0 > workspace`, `window 0 > preview`,
      `window 0 > tab NODE`, `window 0 > form`, `editor NAME`; "" for
      everything.

    Returns:
    * (`dict[str, dict[str, object]]`): Each area's fields, by its
      name (`gui/state.py` says what each holds).

    Raises:
    * `ExposedError`: If there is no such area, naming those there are.
    """
    try:
        return pick(showing.gather(), area)
    except StateError as error:
        raise ExposedError(str(error)) from error


# Function `tabs()`:
@exposed.reads
def tabs() -> list[dict[str, object]]:
    """Tell every window's tabs (`T.g~6` #G11).

    Returns:
    * (`list[dict[str, object]]`): Per window, its tabs left to right
      (each a node's path, `(workspace)` for the workspace tab, "(hidden)"
      after one whose eye is closed) and the focused tab's node.
    """
    return _model().tabs.state()


# Function `tab_regions()`:
@exposed.reads
def tab_regions() -> list[dict[str, object]]:
    """Tell where every window's tabs and regions are, and where they
    disagree (`T.g~6` #b93).

    Returns:
    * (`list[dict[str, object]]`): Per window, its `width`, the
      splitter's `sizes`, each tab's measurements (`measure.measure()`:
      node, eye, least width, tab and region as (left, width), how far
      its content is scrolled sideways) and the `problems` found.
    """
    return [
        {
            "width": top.width(),
            "sizes": top.splitter.sizes(),
            "tabs": measure.measure(top),
            "problems": measure.problems(top),
        }
        for top in window.WINDOWS
    ]


# Function `handle_drag()`:
@exposed.changes
def handle_drag(
    handle: int, by: int, window_number: int = 0
) -> list[dict[str, object]]:
    """Drag a handle between two regions sideways, through Qt's mouse
    events, as a person does (`T.g~6` #b95).

    Arguments:
    * `handle` (`int`): The handle, from 1: the one left of region
      `handle` (region 0 has none).
    * `by` (`int`): How far to drag it, in pixels; negative is left.
    * `window_number` (`int`): The window.

    Returns:
    * (`list[dict[str, object]]`): Every window's regions, as
      `tab_regions()`.

    Raises:
    * `ExposedError`: If there is no such handle, or it can not move.
    """
    top: window.Window = _window(window_number)
    if not 1 <= handle < top.splitter.count():
        raise ExposedError(
            f"no handle {handle}; there are {top.splitter.count() - 1}"
        )
    grip: QSplitterHandle | None = top.splitter.handle(handle)
    if grip is None or (isinstance(grip, GripHandle) and not grip.movable):
        raise ExposedError(f"handle {handle} can not move")

    _mouse_drag(grip, by)
    return tab_regions()


# Function `_mouse_drag()`:
def _mouse_drag(widget: QWidget, by: int) -> None:
    """Press a widget's middle, move sideways with the button held,
    let go, through Qt's mouse events.

    Arguments:
    * `widget` (`QWidget`): The handle.
    * `by` (`int`): How far, in pixels; negative is left.
    """
    start: QPoint = widget.rect().center()
    end: QPoint = start + QPoint(by, 0)
    kind: QEvent.Type
    at: QPoint
    for kind, at in (
        (QEvent.Type.MouseButtonPress, start),
        (QEvent.Type.MouseMove, end),
        (QEvent.Type.MouseButtonRelease, end),
    ):
        held: Qt.MouseButton = (
            Qt.MouseButton.NoButton
            if kind == QEvent.Type.MouseButtonRelease
            else Qt.MouseButton.LeftButton
        )
        QApplication.sendEvent(
            widget,
            QMouseEvent(
                kind,
                QPointF(at),
                QPointF(widget.mapToGlobal(at)),
                Qt.MouseButton.LeftButton
                if kind != QEvent.Type.MouseMove
                else Qt.MouseButton.NoButton,
                held,
                Qt.KeyboardModifier.NoModifier,
            ),
        )
    QApplication.processEvents()


# Function `window_resize()`:
@exposed.changes
def window_resize(
    width: int, height: int, window_number: int = 0
) -> list[dict[str, object]]:
    """Resize a window, as a person does by its edge (`T.g~6` #b95);
    it never goes below its least size.

    Arguments:
    * `width` (`int`): The width wanted, in pixels.
    * `height` (`int`): The height wanted, in pixels.
    * `window_number` (`int`): The window.

    Returns:
    * (`list[dict[str, object]]`): Every window's regions, as
      `tab_regions()`.
    """
    _window(window_number).resize(width, height)
    QApplication.processEvents()
    return tab_regions()


# Function `window_close()`:
@exposed.changes
def window_close(window_number: int = 0) -> list[dict[str, object]]:
    """Close a window, as its own [x] does (`T.g~6` #b94); refused
    while it controls a running machine.

    Arguments:
    * `window_number` (`int`): The window.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.
    """
    _window(window_number).close()
    QApplication.processEvents()
    return tabs()


# Function `recording_file()`:
@exposed.reads
def recording_file() -> str:
    """Tell where this run of the GUI is being recorded (`T.g~6`
    #b94).

    Returns:
    * (`str`): The recording's file, "" when none is made.
    """
    return (
        ""
        if not gui_recorder.RECORDING
        else str(gui_recorder.RECORDING[0].path)
    )


# How long a replayed step may take to change what it did when
# recorded, before it is said to differ.
REPLAY_WAIT_MS: int = 1000


# Function `replay()`:
@exposed.changes
def replay(file: str, upto: int = 0) -> list[str]:
    """Replay a recording's steps in this GUI, which should have
    started from the recording's layout (`T.g~6` #b94), comparing what
    each changes with what it changed then; the first difference, or
    refusal, ends it (`T.mi~2` #S6).

    Arguments:
    * `file` (`str`): The recording (`.rec`).
    * `upto` (`int`): How many steps to replay, 0 for all.

    Returns:
    * (`list[str]`): Where the start differs, if it does; then per
      step, its number and call, and `as recorded`, what refused it, or
      what differs, under its area (`-` recorded, `+` now).

    Raises:
    * `ExposedError`: When the recording is of another format.
    """
    try:
        recording: dict[str, object] = gui_recorder.load(Path(file))
    except ValueError as error:
        raise ExposedError(str(error)) from error
    QApplication.processEvents()
    before: State = showing.gather()
    checker: Checker = Checker(
        recording,
        {
            name: str(top)
            for name, top in _window(0).model.layer_roots().items()
        },
        before,
    )
    told: list[str] = []
    found: list[str] = checker.start_differs()
    if found:
        told.append("\n".join(["the start differs:", *found]))
    index: int
    step: dict[str, object]
    for index, step in enumerate(checker.steps[: upto or None]):
        call: str = str(step.get("call", ""))
        arguments: dict[str, object] = checker.arguments(index)
        line: str = f"step {index + 1}: {call} {arguments}"
        if call == gui_recorder.Call.OBSERVED:
            told.append(f"{line}: not replayed")
            continue
        try:
            exposed.call(call, arguments)
        except ExposedError as error:
            told.append(f"{line}: refused: {error}")
            break
        found, before = _replayed(checker, index, before)
        if found:
            told.append("\n".join([f"{line}: differs:", *found]))
            break
        told.append(f"{line}: as recorded")
    return told


# Function `_replayed()`:
def _replayed(
    checker: Checker, index: int, before: State
) -> tuple[list[str], State]:
    """Compare a step just replayed, giving what it started time to
    finish.

    Arguments:
    * `checker` (`Checker`): What compares.
    * `index` (`int`): The step, from 0.
    * `before` (`State`): What the GUI showed before it.

    Returns:
    * (`tuple[list[str], State]`): What differs, and what the GUI shows
      now.
    """
    waited: QElapsedTimer = QElapsedTimer()
    waited.start()
    while True:
        QApplication.processEvents()
        after: State = showing.gather()
        found: list[str] = checker.differs(index, before, after)
        then: object = checker.steps[index].get("problems", [])
        wrong: list[str] = differing(
            [str(each) for each in then] if isinstance(then, list) else [],
            window.problems_now(),
        )
        if wrong:
            found += ["  problems", *(f"    {each}" for each in wrong)]
        if not found or waited.hasExpired(REPLAY_WAIT_MS):
            return found, after
        QTest.qWait(10)


# Function `tab_view()`:
@exposed.reads
def tab_view(node: str, window_number: int = 0) -> dict[str, object]:
    """Tell everything about one tab and what its view shows, for
    debugging together (`T.g~6` #c35).

    Arguments:
    * `node` (`str`): The tab's node, or `(workspace)` for the workspace tab.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): The model's eye and focus; the tab_bar's
      tab's colour and tooltip (`T.g~6` #g47), circle (selected,
      running) and tab place; its region's
      widget, shown, place and least width; and what the view shows
      (`_view_shows()`).
    """
    top: window.Window = _window(window_number)
    place: int = _tab_place(node, window_number)
    tab: Tab = top.tab_holder.tabs[place]
    tab_bar: TabBar = top.tab_bar
    region: QWidget | None = measure.region_of(top, tab)
    told: dict[str, object] = {
        "node": tab.node,
        "place": place,
        "model_eye": tab.eye,
        "focused": place == top.tab_holder.focus,
        "selected": tab.node in window.SELECTION,
        "running": top.tab_running(tab.node),
    }
    if place < len(tab_bar.frames):
        frame: QWidget = tab_bar.frames[place]
        told["tab_colour"] = str(frame.property("fill"))
        told["tab_tooltip"] = tab_bar.names[place].toolTip()
        told["tab"] = (measure.left_of(top, frame), frame.width())
        told["tab_name"] = tab_bar.names[place].text()
    told["region_widget"] = "" if region is None else type(region).__name__
    told["region_shown"] = region is not None and region.isVisible()
    told["region"] = (
        None
        if region is None
        else (measure.left_of(top, region), region.width(), region.height())
    )
    told["region_least"] = 0 if region is None else region.minimumWidth()
    told["shows"] = _view_shows(top, tab)
    return told


# Function `_view_shows()`:
def _view_shows(top: window.Window, tab: Tab) -> dict[str, object]:
    """Tell what a tab's region shows on the screen.

    Arguments:
    * `top` (`window.Window`): The window.
    * `tab` (`Tab`): The tab.

    Returns:
    * (`dict[str, object]`): For the tree whether it is a sliver
      with its contents hidden and the rows in sight; for a panel its
      title, inner tab, scroll and visibility.
    """
    if tab.is_tree():
        rows_tree: QTreeWidget = top.tree
        rows: list[str] = []
        item: QTreeWidgetItem | None = rows_tree.topLevelItem(0)
        while item is not None and len(rows) < 12:
            if rows_tree.visualItemRect(item).intersects(
                rows_tree.viewport().rect()
            ):
                rows.append(item.text(0))
            item = rows_tree.itemBelow(item)
        return {
            "sliver": top.tree_pane.autoFillBackground(),
            "tree_widget_shown": rows_tree.isVisible(),
            "tree_width": rows_tree.width(),
            "rows_in_sight": rows,
        }
    panel: Panel | None = top.tab_panels.get(tab.node)
    if panel is None:
        return {"panel": None}
    inner: str = (
        panel.tabs.tabText(panel.tabs.currentIndex())
        if panel.tabs.count()
        else ""
    )
    return {
        "panel_title": panel.title.text(),
        "panel_shown": panel.isVisible(),
        "inner_tab": inner,
        "scrolled": panel.scroller.horizontalScrollBar().value(),
        "content_width": panel.inner.width(),
    }


# Function `tab_picture()`:
@exposed.reads
def tab_picture(node: str, window_number: int = 0) -> str:
    """Save a picture of a tab and its region, as on the screen, to
    look at while debugging (`T.g~6` #c35).

    Arguments:
    * `node` (`str`): The tab's node, or `(workspace)` for the workspace tab.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The PNG's path, in `~/.easycadcam/screenshots/`.
    """
    top: window.Window = _window(window_number)
    place: int = _tab_place(node, window_number)
    tab: Tab = top.tab_holder.tabs[place]
    shown: QRect = QRect()
    widget: QWidget | None
    for widget in (top.tab_bar.frames[place], measure.region_of(top, tab)):
        if widget is not None and widget.isVisible():
            shown = shown.united(
                QRect(widget.mapTo(top, QPoint(0, 0)), widget.size())
            )
    SHOTS.mkdir(parents=True, exist_ok=True)
    name: str = "".join(
        letter if letter.isalnum() else "_" for letter in tab.node
    )[-40:]
    path: Path = SHOTS / f"window{window_number}_{name}.png"
    top.grab(shown.adjusted(-4, -4, 4, 4)).save(str(path))
    return str(path)


# Function `_tab_place()`:
def _tab_place(node: str, window_number: int) -> int:
    """Return the place of a node's tab in a window.

    Arguments:
    * `node` (`str`): The node's path, or `(workspace)` for the workspace tab.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`int`): The tab's place in its window.

    Raises:
    * `ExposedError`: when the window has no tab for it.
    """
    nodes: list[str] = [
        tab.node for tab in _window(window_number).tab_window().tabs
    ]
    if node not in nodes:
        raise ExposedError(
            f"Window {window_number} has no tab for {node!r}; its tabs: "
            + ", ".join(nodes)
        )
    return nodes.index(node)


# Function `tab_name()`:
@exposed.changes
def tab_name(node: str, window_number: int = 0) -> list[dict[str, object]]:
    """Click a tab, as its colour says (`T.g~6` #g47): closed, it
    opens and is focused; open, it is focused; focused, it closes
    (refused when it may not, said on the top line, #g48).

    Arguments:
    * `node` (`str`): The tab's node, or `(workspace)` for the workspace tab.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.
    """
    place: int = _tab_place(node, window_number)
    QTest.mouseClick(
        _window(window_number).tab_bar.names[place],
        Qt.MouseButton.LeftButton,
    )
    return tabs()


# Function `preview_toggle()`:
@exposed.changes
def preview_toggle(
    on: bool, window_number: int = 0
) -> list[dict[str, object]]:
    """Tick or untick "Preview" on the tree's line: the preview tab,
    `(preview)`, opens right of the tree tab, or goes (`T.d~8` #i42).

    Arguments:
    * `on` (`bool`): True to tick it.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.
    """
    box: QAbstractButton = _window(window_number).preview_box
    if box.isChecked() != on:
        box.click()
    return tabs()


# Function `preview_back()`:
@exposed.changes
def preview_back(window_number: int = 0) -> dict[str, object]:
    """Press ◀ Back: the Preview shows what it showed before, as it
    was (`T.ge~4` #o29).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `node`, the node then shown, and `back`
      and `forward`, whether each may still be pressed.
    """
    return _history_press(window_number, window.BACK)


# Function `preview_forward()`:
@exposed.changes
def preview_forward(window_number: int = 0) -> dict[str, object]:
    """Press Forward ▶: the Preview shows what it showed after going
    back (`T.ge~4` #o29).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): As `preview_back()`'s.
    """
    return _history_press(window_number, window.FORWARD)


# Function `_history_press()`:
def _history_press(window_number: int, label: str) -> dict[str, object]:
    """Press ◀ Back or Forward ▶, as the mouse would.

    Arguments:
    * `window_number` (`int`): The window, from 0.
    * `label` (`str`): The button's label.

    Returns:
    * (`dict[str, object]`): `node`, `back` and `forward`.

    Raises:
    * `ExposedError`: If the button is greyed.
    """
    top: window.Window = _window(window_number)
    page_bar: PreviewPane = top.preview_pane
    button: QPushButton = (
        page_bar.back if label == window.BACK else page_bar.forward
    )
    if not button.isVisible() or not button.isEnabled():
        raise ExposedError(f"[{label}] is greyed: {button.toolTip()}")
    button.click()
    return {
        "node": top.preview.node,
        "back": page_bar.back.isEnabled(),
        "forward": page_bar.forward.isEnabled(),
    }


# Function `preview_link()`:
@exposed.changes
def preview_link(href: str, window_number: int = 0) -> dict[str, object]:
    """Click a link in the page the Preview shows (`T.ge~4` #o28): the
    page it names is shown there, its node selected in the tree.

    Arguments:
    * `href` (`str`): The link as written in the page (relative to
      it, or a URL).
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `node`, the node the Preview then shows
      ("" for a page that is no node's), and `page`, the page shown.
    """
    top: window.Window = _window(window_number)
    top.preview.link_clicked(QUrl(href))
    return {
        "node": top.preview.node,
        "page": top.preview.page.page.toLocalFile(),
    }


# Function `preview_images()`:
@exposed.reads
def preview_images(window_number: int = 0) -> list[dict[str, object]]:
    """Return the images of the page the Preview shows, each with its
    yellow circle (`T.ge~4` #o65a).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): For each image, in page order:
      `image`, its URL as the page names it; `chosen`, whether its
      circle is filled; `at`, its circle's middle in the page's
      viewport.
    """
    page: DocBrowser = _window(window_number).preview.page
    images: list[dict[str, object]] = []
    at: int
    name: str
    box: QRectF
    for at, name, box in page.image_circles():
        images.append(
            {
                "image": name,
                "chosen": at == page.chosen_at,
                "source": page.has_source(name),
                "at": [round(box.center().x()), round(box.center().y())],
            }
        )
    return images


# Function `preview_image_click()`:
@exposed.changes
def preview_image_click(
    index: int, window_number: int = 0
) -> list[dict[str, object]]:
    """Click an image's circle in the page the Preview shows (`T.ge~4`
    #o65a): it is chosen, or let go when it was.

    Arguments:
    * `index` (`int`): The image, from 0, in page order.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): As `preview_images()`'s, after.

    Raises:
    * `ExposedError`: When the page has no such image.
    """
    page: DocBrowser = _window(window_number).preview.page
    circles: list[tuple[int, str, QRectF]] = page.image_circles()
    if not 0 <= index < len(circles):
        raise ExposedError(
            f"no image {index}: the page shows {len(circles)} images"
        )
    QTest.mouseClick(
        page.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        circles[index][2].center().toPoint(),
    )
    return preview_images(window_number)


# Function `preview_edit()`:
@exposed.changes
def preview_edit(window_number: int = 0) -> dict[str, object]:
    """Press [Edit: WHAT] on the Preview's bar (`T.ge~4` #o75-#o80):
    the page opens in the editor chosen, or the chosen image's source
    in its editor, in a tab beside the Preview.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `what`, the button's word; `opened`, the
      file opened.

    Raises:
    * `ExposedError`: When the button is greyed (its reason).
    """
    button: EditButton = _window(window_number).preview_pane.edit_button
    target: EditTarget = button.target()
    if target.file is None or target.why:
        raise ExposedError(target.why)
    button.click()
    return {"what": target.what, "opened": str(target.file)}


# Function `preview_button()`:
@exposed.changes
def preview_button(label: str, window_number: int = 0) -> str:
    """Press the button `label` on the Preview's bar, or under it
    ([New Diagram]), as a person does (`T.ge~4` #u34): what the
    recorder records for a press there.

    Arguments:
    * `label` (`str`): The button's label (e.g. "Next Page").
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "pressed LABEL".

    Raises:
    * `ExposedError`: When there is no such button, or it is hidden or
      greyed (its tooltip).
    """
    pane: PreviewPane = _window(window_number).preview_pane
    found: list[QAbstractButton] = [
        button
        for button in pane.findChildren(QAbstractButton)
        if button.text() == label and button.isVisibleTo(pane)
    ]
    if not found:
        shown: str = ", ".join(
            sorted(
                {
                    button.text()
                    for button in pane.findChildren(QAbstractButton)
                    if button.text() and button.isVisibleTo(pane)
                }
            )
        )
        raise ExposedError(f"no button `{label}`; there are: {shown}")
    if not found[0].isEnabled():
        raise ExposedError(found[0].toolTip() or f"`{label}` is greyed")
    found[0].click()
    return f"pressed {label}"


# Function `preview_new_diagram()`:
@exposed.changes
def preview_new_diagram(window_number: int = 0) -> dict[str, object]:
    """Press [New Diagram] under the Preview's bar (`T.ge~4` #s45c):
    the page's first image with no diagram gets one, opened in its tab.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `name`, the image's name, without `.svg`.

    Raises:
    * `ExposedError`: When no image lacks a diagram, or the button is
      greyed (its reason).
    """
    pane: PreviewPane = _window(window_number).preview_pane
    name: str = pane.missing_name
    if not name:
        raise ExposedError("Every image on the page has its diagram")
    if not pane.new_button.isEnabled():
        raise ExposedError(pane.new_button.toolTip())
    pane.new_button.click()
    return {"name": name}


# Function `preview_play()`:
@exposed.changes
def preview_play(window_number: int = 0) -> dict[str, object]:
    """Press [▶ Play] on the Preview's bar (`T.t~5` #S3): the
    tutorial shown plays in a new tab, or the top line says why not.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `page`, the tutorial; `said`, the top
      line after the press.

    Raises:
    * `ExposedError`: When the Preview shows no tutorial.
    """
    top: window.Window = _window(window_number)
    player: PlayButton = top.preview_pane.player
    if not player.isVisibleTo(top.preview_pane):
        raise ExposedError(
            "no tutorial in the Preview: [▶ Play] shows only on a "
            "`NAME.steps.md` page"
        )
    player.click()
    return {"page": str(player.page()), "said": _model().latest().text}


# Function `tab_page()`:
@exposed.changes
def tab_page(node: str, window_number: int = 0) -> list[dict[str, object]]:
    """Click a tab's page icon, as the tree's (`T.d~8` #g26): its page
    in [Page], or a page not yet written made and opened for editing.

    Arguments:
    * `node` (`str`): The tab's node.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.

    Raises:
    * `ExposedError`: when the tab has no page icon.
    """
    place: int = _tab_place(node, window_number)
    icon: QWidget | None = _window(window_number).tab_bar.pages[place]
    if icon is None:
        raise ExposedError(f"{node}: its tab has no page icon")
    QTest.mouseClick(icon, Qt.MouseButton.LeftButton)
    return tabs()


# Function `tab_select()`:
@exposed.changes
def tab_select(
    node: str, on: bool, window_number: int = 0
) -> list[dict[str, object]]:
    """Select a tab by its yellow circle, or let it go; already so,
    nothing changes; a running machine's tab only says why it can not
    be (`T.g~6` #c19, #c28, `T.mi~2` #y07).

    Arguments:
    * `node` (`str`): The tab's node, or `(workspace)` for the workspace tab.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`,
      each with its `selected` nodes.
    """
    place: int = _tab_place(node, window_number)
    with gui_recorder.step(
        gui_recorder.Call.TAB_SELECT,
        lambda: {"node": node, "on": on, "window_number": window_number},
    ):
        if (node in window.SELECTION) != on:
            _window(window_number).circle_clicked(place)
    told: list[dict[str, object]] = tabs()
    shown: dict[str, object]
    for shown, other in zip(told, window.WINDOWS, strict=False):
        shown["selected"] = sorted(
            tab.node
            for tab in other.tab_holder.tabs
            if tab.node in window.SELECTION
        )
    return told


# Function `node_select()`:
@exposed.changes
def node_select(path: str, on: bool, window_number: int = 0) -> list[str]:
    """Select a node by its tree row's circle, or let it go; already
    so, nothing changes (`T.d~8` #i87, `T.mi~2` #y07); one selection
    for every window, tabs' too (#i91).

    Arguments:
    * `path` (`str`): The node's path, as `tree` names it.
    * `on` (`bool`): True to select it, False to let it go.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[str]`): The selection, in the order chosen.

    Raises:
    * `ExposedError`: If no row has that path.
    """
    rows: TreeView = _window(window_number).tree
    item: QTreeWidgetItem | None = rows.nodes_item(path)
    if item is None:
        item = rows.item_at_path(Path(path).resolve())
    if item is None:
        raise ExposedError(f"no item for {path}")
    with gui_recorder.step(
        gui_recorder.Call.NODE_SELECT,
        lambda: {"path": path, "on": on, "window_number": window_number},
    ):
        if (str(item.data(0, PATH_ROLE)) in window.SELECTION) != on:
            rows.scrollToItem(item)
            rect: QRect = rows.visualItemRect(item)
            QTest.mouseClick(
                rows.viewport(),
                Qt.MouseButton.LeftButton,
                pos=QPoint(rect.left() + ROW_ROOM // 2, rect.center().y()),
            )
    return list(window.SELECTION)


# Function `selection()`:
@exposed.reads
def selection() -> list[str]:
    """Return the nodes selected, tree rows' and tabs', in the order
    chosen (`T.d~8` #i91).

    Returns:
    * (`list[str]`): Their paths.
    """
    return list(window.SELECTION)


# Function `selection_clear()`:
@exposed.changes
def selection_clear(window_number: int = 0) -> list[str]:
    """Let every chosen tab and node go, as the top line's ✕ does, or
    a click on the tab bar's empty space (`T.d~8` #i93, `T.was~7` #w95).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[str]`): The selection, empty.
    """
    _window(window_number).let_go()
    return list(window.SELECTION)


# Function `tab_close()`:
@exposed.changes
def tab_close(node: str, window_number: int = 0) -> list[dict[str, object]]:
    """Click a tab's X: it closes (`T.g~6` #b05).

    Arguments:
    * `node` (`str`): The tab's node.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.

    Raises:
    * `ExposedError`: for the tree tab, which has no X.
    """
    place: int = _tab_place(node, window_number)
    closer: QWidget | None = _window(window_number).tab_bar.closers[place]
    if closer is None:
        raise ExposedError("The workspace tab has no X.")
    cast(QAbstractButton, closer).click()
    return tabs()


# Function `tab_drag()`:
@exposed.changes
def tab_drag(
    node: str, to_window: int, at: int, window_number: int = 0
) -> list[dict[str, object]]:
    """Drag a tab onto a window's tab bar: reordered there, or moved
    to another window (`T.g~6` #b08d, #b08f, #G13).

    Arguments:
    * `node` (`str`): The tab's node, or `(workspace)` for the workspace tab.
    * `to_window` (`int`): The window it is dropped on, from 0.
    * `at` (`int`): Where it lands on that bar, from 0.
    * `window_number` (`int`): The window it is dragged from.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.
    """
    place: int = _tab_place(node, window_number)
    _window(window_number).move_tab(place, _window(to_window), at)
    return tabs()


# Function `tab_to_desktop()`:
@exposed.changes
def tab_to_desktop(
    nodes: list[str], window_number: int = 0
) -> list[dict[str, object]]:
    """Drag tabs, just these, onto the desktop: one new window holding
    them (`T.g~6` #b08d, `T.mi~2` #y08).

    Arguments:
    * `nodes` (`list[str]`): The tabs' nodes, or `(workspace)` for the
      workspace tab; of several, some may be another window's, or
      nodes of the tree with no tab yet.
    * `window_number` (`int`): The window they are dragged from.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.

    Raises:
    * `ExposedError`: If none is named, or one alone has no tab there.
    """
    if not nodes:
        raise ExposedError("no tab is named")
    if len(nodes) == 1:
        _tab_place(nodes[0], window_number)
    _window(window_number).tabs_to_desktop(nodes)
    return tabs()


# Function `node_to_tabs()`:
@exposed.changes
def node_to_tabs(
    path: str, at: int, window_number: int = 0
) -> list[dict[str, object]]:
    """Drag a tree node onto a window's tab bar: its tab opens (or
    moves) there (`T.g~6` #a98).

    Arguments:
    * `path` (`str`): The node's path.
    * `at` (`int`): Where it lands on the bar, from 0.
    * `window_number` (`int`): The window dropped on.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.
    """
    _window(window_number).node_to_tabs(path, at)
    return tabs()


# Function `node_to_desktop()`:
@exposed.changes
def node_to_desktop(
    path: str, window_number: int = 0
) -> list[dict[str, object]]:
    """Drag a tree node onto the desktop: a new window with its tab
    (`T.g~6` #a98).

    Arguments:
    * `path` (`str`): The node's path.
    * `window_number` (`int`): The window whose tree it is dragged
      from.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.
    """
    _window(window_number).node_to_desktop(path)
    return tabs()


# Function `tab_key()`:
@exposed.changes
def tab_key(keys: str, window_number: int = 0) -> list[dict[str, object]]:
    """Press one of the browser's tab keys in a window: "Ctrl+Tab",
    "Ctrl+Shift+Tab" or "Ctrl+W" (`T.g~6` #b06).

    Arguments:
    * `keys` (`str`): The keys.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): Every window's tabs, as `tabs()`.

    Raises:
    * `ExposedError`: for other keys.
    """
    # Each key as Qt delivers it (Ctrl+Shift+Tab is a back tab).
    control: Qt.KeyboardModifier = Qt.KeyboardModifier.ControlModifier
    known: dict[str, tuple[Qt.Key, Qt.KeyboardModifier]] = {
        window.NEXT_TAB_KEY: (Qt.Key.Key_Tab, control),
        window.PREVIOUS_TAB_KEY: (
            Qt.Key.Key_Backtab,
            control | Qt.KeyboardModifier.ShiftModifier,
        ),
        window.CLOSE_TAB_KEY: (Qt.Key.Key_W, control),
    }
    if keys not in known:
        raise ExposedError(f"{keys!r} is not one of {', '.join(known)}")
    # Pressed in the window, made active first, as a person's click
    # in it would (Qt fires a window's keys only while it is active).
    key, modifiers = known[keys]
    top: window.Window = _window(window_number)
    top.activateWindow()
    QTest.qWaitForWindowActive(top, ACTIVE_MS)
    QTest.keyClick(top, key, modifiers)
    return tabs()


# Function `key_press()`:
@exposed.changes
def key_press(
    target: str,
    key: int,
    text: str = "",
    modifiers: int = 0,
    window_number: int = 0,
) -> str:
    """Press a key in a box, as a recording has it (`T.d~8` #e82).

    Arguments:
    * `target` (`str`): The box's name ("noteMarkdown", "editMarkdown",
      "pageSearch"), or its kind for one with none; the shown one of
      that name in the window.
    * `key` (`int`): Qt's key code.
    * `text` (`str`): What the key types.
    * `modifiers` (`int`): Qt's modifiers (Ctrl, Shift, ...).
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The box's text afterwards, when it has text.

    Raises:
    * `ExposedError`: If no box of that name is shown.
    """
    top: window.Window = _window(window_number)
    found: QWidget | None = next(
        (
            widget
            for widget in top.findChildren(QWidget)
            if widget.isVisible()
            and (widget.objectName() or type(widget).__name__) == target
        ),
        None,
    )
    if found is None:
        raise ExposedError(f"no {target!r} is shown")
    found.setFocus()
    pressed: QKeyEvent = QKeyEvent(
        QEvent.Type.KeyPress,
        key,
        Qt.KeyboardModifier(modifiers),
        text,
    )
    QApplication.sendEvent(found, pressed)
    released: QKeyEvent = QKeyEvent(
        QEvent.Type.KeyRelease,
        key,
        Qt.KeyboardModifier(modifiers),
        text,
    )
    QApplication.sendEvent(found, released)
    if isinstance(found, (QPlainTextEdit, QTextEdit)):
        return found.toPlainText()
    if isinstance(found, QLineEdit):
        return found.text()
    return ""


# Function `page_mouse()`:
@exposed.changes
def page_mouse(
    kind: str, x: int, y: int, window_number: int = 0
) -> dict[str, object]:
    """Press, drag or let go the mouse in the page shown, as a
    recording has it (`T.d~8` #e82).

    Arguments:
    * `kind` (`str`): "press", "move" (dragging) or "release".
    * `x` (`int`): Across the page's viewport, in pixels.
    * `y` (`int`): Down it.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `selected`, the text selected after.

    Raises:
    * `ExposedError`: If no page is shown, or for another kind.
    """
    notes: NoteBar = shown_notes(window_number)
    viewport: QWidget = notes.browser.viewport()
    place: QPoint = QPoint(x, y)
    left: Qt.MouseButton = Qt.MouseButton.LeftButton
    match kind:
        case "press":
            QTest.mousePress(viewport, left, pos=place)
        case "move":
            moved: QMouseEvent = QMouseEvent(
                QEvent.Type.MouseMove,
                QPointF(place),
                viewport.mapToGlobal(QPointF(place)),
                Qt.MouseButton.NoButton,
                left,
                Qt.KeyboardModifier.NoModifier,
            )
            QApplication.sendEvent(viewport, moved)
        case "release":
            QTest.mouseRelease(viewport, left, pos=place)
        case _:
            raise ExposedError(f"{kind!r} is not press, move or release")
    QApplication.processEvents()
    return {"selected": notes.browser.textCursor().selectedText()}


# Function `observed()`:
@exposed.reads
def observed(what: str, details: str = "") -> str:
    """What the program did then, in a recording (`T.d~8` #e82):
    replayed, nothing is done.

    Arguments:
    * `what` (`str`): What was done ("note replaced", ...).
    * `details` (`str`): Its particulars, as JSON.

    Returns:
    * (`str`): `what`, as recorded.
    """
    del details
    return what


# Function `history_button()`:
@exposed.changes
def history_button(label: str, window_number: int = 0) -> str:
    """Press [Undo] or [Redo] on a window's top line (`T.g~6` #b16).

    Arguments:
    * `label` (`str`): "Undo" or "Redo".
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "pressed LABEL", then what [Undo] would undo next.

    Raises:
    * `ExposedError`: for another label, or a greyed button (saying
      why).
    """
    top: window.Window = _window(window_number)
    buttons: dict[str, QPushButton] = {
        "Undo": top.undo_bar.undo_button,
        "Redo": top.undo_bar.redo_button,
    }
    if label not in buttons:
        raise ExposedError(f"{label!r} is not Undo or Redo")
    button: QPushButton = buttons[label]
    if not button.isEnabled():
        raise ExposedError(f"`{label}` is greyed: {button.toolTip()}")
    button.click()
    return f"pressed {label}; {top.undo_bar.line.full}"


# Function `field_help()`:
@exposed.changes
def field_help(key: str, window_number: int = 0) -> bool:
    """Click a field's ▶ in the current panel: how to fill it in shows
    or hides (#149).

    Arguments:
    * `key` (`str`): The field's key.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`bool`): True when it now shows.

    Raises:
    * `ExposedError`: when the panel has no such field.
    """
    arrow: QToolButton | None = _panel(window_number).findChild(
        QToolButton, f"{HELP_ARROW}{key}"
    )
    if arrow is None:
        raise ExposedError(f"no field `{key}` in the current panel")
    arrow.click()
    return arrow.arrowType() == Qt.ArrowType.DownArrow


# Function `top_button()`:
@exposed.changes
def top_button(label: str, window_number: int = 0) -> str:
    """Press the `label` button on window `window_number`'s top line,
    or [Add Tree] and [Add Source] on its [Sources] sub-tab (`T.was~7`
    #w79).

    Arguments:
    * `label` (`str`): The button's label (e.g. "Exit").
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "pressed LABEL".

    Raises:
    * `ExposedError`: If there is no such button, or it is hidden or
      greyed.
    """
    top: window.Window = _window(window_number)
    button: QPushButton | None = top.buttons.get(label)
    if button is None:
        raise ExposedError(
            f"no button `{label}`; there are: {', '.join(top.buttons)}"
        )
    if button.isHidden() or not button.isEnabled():
        raise ExposedError(f"`{label}` is not showing")
    button.click()
    return f"pressed {label}"


# Function `copy_shop()`:
@exposed.changes
def copy_shop(name: str) -> str:
    """Copy the shop shown into the user's shops (`~/easycadcam/shops/`,
    `T.d~8` #L5) as `name`, as [Copy Shop] does.

    Arguments:
    * `name` (`str`): The copy's name, also its directory's.

    Returns:
    * (`str`): The copy's `shop.toml`.

    Raises:
    * `ExposedError`: If it can not be copied there, and why.
    """
    try:
        file: Path = _model().copy_shop(name)
    except (ValueError, OSError) as error:
        raise ExposedError(str(error)) from error
    return str(file)


# Function `tree()`:
@exposed.reads
def tree(window_number: int = 0, icons: bool = False) -> list[object]:
    """Tell what window `window_number`'s tree shows.

    Arguments:
    * `window_number` (`int`): The window, from 0.
    * `icons` (`bool`): True to give each item's document icon after
      its label (`T.d~8` #d40): "[page PATH: written|?, ours|yours]".

    Returns:
    * (`list[object]`): Per root, its label, then a list per child.
    """
    shown: TreeView = _window(window_number).tree
    if not icons:
        return shown.labels()

    def labelled(item: QTreeWidgetItem | None) -> list[object]:
        """Return an item's label with its icon, then its children's."""
        if item is None:
            return []
        label: str = item.text(0)
        state: object = item.data(0, DOC_ROLE)
        if isinstance(state, PageState):
            label += (
                f" [page {state.page}: "
                f"{'written' if state.written else '?'}, "
                f"{'ours' if state.ours else 'yours'}]"
            )
        children: list[object] = [
            labelled(item.child(index)) for index in range(item.childCount())
        ]
        return [label, *children]

    return [
        labelled(shown.topLevelItem(index))
        for index in range(shown.topLevelItemCount())
    ]


# Function `branch_open()`:
@exposed.changes
def branch_open(path: str, on: bool, window_number: int = 0) -> str:
    """Open or close a branch of the tree, as a click on its arrow
    does (`T.mi~2` #y10).

    Arguments:
    * `path` (`str`): The node's path, as `tree` names it.
    * `on` (`bool`): True to open it, False to close it.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "opened PATH" or "closed PATH".

    Raises:
    * `ExposedError`: If no row has that path.
    """
    rows: TreeView = _window(window_number).tree
    item: QTreeWidgetItem | None = rows.nodes_item(path)
    if item is None:
        raise ExposedError(f"no item for {path}")
    with gui_recorder.step(
        gui_recorder.Call.BRANCH_OPEN,
        lambda: {"path": path, "on": on, "window_number": window_number},
    ):
        item.setExpanded(on)
    return f"{'opened' if on else 'closed'} {path}"


# Function `scroll()`:
@exposed.changes
def scroll(area: str, to: int) -> int:
    """Scroll the tree or a page (`T.mi~2` #y10).

    Arguments:
    * `area` (`str`): `window 0 > workspace`, `window 0 > preview` or
      `window 0 > tab NODE`, as `gui_state` names it.
    * `to` (`int`): How far down, in its scroll bar's steps.

    Returns:
    * (`int`): How far down it is: less when the window is larger.

    Raises:
    * `ExposedError`: If nothing scrolls there.
    """
    place: QAbstractScrollArea | None = showing.scroller(area)
    if place is None:
        raise ExposedError(f"nothing scrolls in `{area}`")
    with gui_recorder.step(
        gui_recorder.Call.SCROLL, lambda: {"area": area, "to": to}
    ):
        place.verticalScrollBar().setValue(to)
    return showing.scroll_of(place)


# Function `doc_page()`:
@exposed.changes
def doc_page(path: str, window_number: int = 0) -> dict[str, object]:
    """Open the page of the tree item for `path`, as its document icon
    did (`T.d~8` #c61; the tree's icons went, #i14): its [Page], or a
    red "?" made into a page.

    Arguments:
    * `path` (`str`): The item's file or directory.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): The icon's `page`, whether it is
      `written` and `ours`, and the `message` then on the top line.

    Raises:
    * `ExposedError`: If no item has that path, or it has no icon.
    """
    # The item, in view, and its icon.
    top: window.Window = _window(window_number)
    item: QTreeWidgetItem | None = top.tree.item_at_path(Path(path).resolve())
    if item is None:
        raise ExposedError(f"no item for {path}")
    state: object = item.data(0, DOC_ROLE)
    if not isinstance(state, PageState):
        raise ExposedError(f"{path} has no page")
    top.tree.open_doc(Path(str(item.data(0, PATH_ROLE))), state)
    return {
        "page": str(state.page),
        "written": state.written,
        "ours": state.ours,
        "message": top.model.messages[-1].text if top.model.messages else "",
    }


# Function `issue_mark()`:
@exposed.changes
def issue_mark(path: str, window_number: int = 0) -> list[object]:
    """Press the issue mark of the tree item for `path`, with Qt's
    mouse events (`T.d~8` #i12): the tree opens down to the nodes with
    issues.

    Arguments:
    * `path` (`str`): The item's file or directory.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[object]`): The tree's labels then (`tree`).

    Raises:
    * `ExposedError`: If no item has that path, or it has no mark.
    """
    top: window.Window = _window(window_number)
    item: QTreeWidgetItem | None = top.tree.item_at_path(Path(path).resolve())
    node: Node | None = None if item is None else top.tree.node_of(item)
    if item is None or node is None:
        raise ExposedError(f"no item for {path}")
    if not top.tree.mark(item):
        raise ExposedError(f"{path} has no issue mark")
    top.tree.scrollToItem(item)
    QApplication.processEvents()
    rect: QRect = top.tree.visualItemRect(item)
    where: QPoint = QPoint(
        top.tree.mark_left(item, node) + 2 * MARK_MARGIN, rect.center().y()
    )
    QTest.mouseClick(top.tree.viewport(), Qt.MouseButton.LeftButton, pos=where)
    return top.tree.labels()


# Function `search()`:
@exposed.changes
def search(text: str, window_number: int = 0) -> dict[str, object]:
    """Type a glob in window `window_number`'s search field and search
    every page at once (`T.d~8` #S4); [Next Hit] is `top_button`.

    Arguments:
    * `text` (`str`): The glob ("" clears the search).
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `count` (what the window says),
      `counts` (each node's hits, by path, in tree order) and
      `marked` (the hits marked in the page shown).
    """
    top: window.Window = _window(window_number)
    top.search.field.setText(text)
    top.run_search()
    found: Found | None = top.search.found
    return {
        "count": top.search.count.text(),
        "counts": (
            {}
            if found is None
            else {path: found.counts[path] for path in found.order}
        ),
        "marked": len(top.mark_hits()),
    }


# Function `search_hit()`:
@exposed.reads
def search_hit(window_number: int = 0) -> dict[str, object]:
    """Return the hit selected in window `window_number`'s page shown
    (`T.d~8` #S4).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `node` (the path of the node whose page
      the search steps in, the Preview's while it is open, #j72),
      `text` (the words selected) and `start` (where, in the page's
      shown text; -1 for none).
    """
    top: window.Window = _window(window_number)
    browser: QTextBrowser | None = top.shown_browser()
    node: str = top.hit_node()
    if browser is None or not browser.textCursor().hasSelection():
        return {"node": node, "text": "", "start": -1}
    cursor: QTextCursor = browser.textCursor()
    return {
        "node": node,
        "text": cursor.selectedText(),
        "start": cursor.selectionStart(),
    }


# Function `search_untick()`:
@exposed.changes
def search_untick(name: str, window_number: int = 0) -> dict[str, object]:
    """Click a filter's link in the search's "Also N hidden by ..."
    line, unticking it; the search runs again (`T.d~8` #j13, `T.g~6`
    #j40).  Recorded as the `filter_switch` it does.

    Arguments:
    * `name` (`str`): The filter named in the line.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `hidden`, the line's text after ("" when
      it is gone), and `on`, the active view's filters still running.

    Raises:
    * `ExposedError`: If the line is not shown, or does not name it.
    """
    top: window.Window = _window(window_number)
    line: QLabel = top.search.hidden
    if line.isHidden() or f'href="{html.escape(name)}"' not in line.text():
        raise ExposedError(
            f"no link `{name}` in the search's hidden hits: "
            f"{line.text() if not line.isHidden() else '(none shown)'}"
        )
    line.linkActivated.emit(name)
    QApplication.processEvents()
    return {
        "hidden": "" if line.isHidden() else line.text(),
        "on": [each.name for each in top.running_filters()],
    }


# Function `shown_notes()`:
def shown_notes(window_number: int) -> NoteBar:
    """Return the notes of the page window `window_number` shows.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`NoteBar`): The page viewer's notes.

    Raises:
    * `ExposedError`: If no page is shown.
    """
    # The [Edit] tab in front: its page as shown (#e68a).
    top: window.Window = _window(window_number)
    if not 0 <= top.current < len(top.panels):
        raise ExposedError("no page is shown")
    panel: Panel = top.panels[top.current]
    edit: PageEdit | None = panel.page_edit
    if edit is not None and panel.tabs.currentWidget() is edit:
        return edit.notes
    browser: QTextBrowser | None = top.shown_browser()
    view: QWidget | None = None if browser is None else browser.parentWidget()
    if not isinstance(view, DocView):
        raise ExposedError("no page is shown")
    return view.notes


# Function `page_select()`:
@exposed.changes
def page_select(
    words: str, occurrence: int = 0, window_number: int = 0
) -> dict[str, object]:
    """Select words in the page shown, as a drag over them would
    (`T.d~8` #S6).

    Arguments:
    * `words` (`str`): The words, as shown.
    * `occurrence` (`int`): Which of their places, from 0.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `start` (where, in the shown text) and
      `matches` (how many places match them, #e74).

    Raises:
    * `ExposedError`: If no page is shown or the words are not there.
    """
    notes: NoteBar = shown_notes(window_number)
    text: str = notes.browser.toPlainText()
    start: int = -1
    for _ in range(occurrence + 1):
        start = text.find(words, start + 1)
        if start < 0:
            raise ExposedError(f"{words!r} is not on the page that often")
    cursor: QTextCursor = QTextCursor(notes.browser.document())
    cursor.setPosition(start)
    cursor.setPosition(start + len(words), QTextCursor.MoveMode.KeepAnchor)
    notes.browser.setTextCursor(cursor)
    return {"start": start, "matches": notes.guide_row.matches()}


# Function `note_release()`:
@exposed.changes
def note_release(window_number: int = 0) -> dict[str, object]:
    """Let the mouse go after highlighting, while [Change Words]
    waits for a highlight (`T.d~8` #e74, #f09): the note is moved
    when only the highlighted place matches.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `attached` (whether it was), `guide`
      (what the line under the buttons says).

    Raises:
    * `ExposedError`: If no page is shown, or [Change Words] is not
      waiting.
    """
    notes: NoteBar = shown_notes(window_number)
    if not notes.guide_row.waiting:
        raise ExposedError("[Change Words] is not waiting")
    attached: bool = notes.guide_row.released()
    return {"attached": attached, "guide": notes.guide_row.guide.text()}


# Function `shown_note_edit()`:
def shown_note_edit(window_number: int) -> NoteEdit:
    """Return the [Notes] tab of window `window_number`'s panel.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`NoteEdit`): The note editor (`T.d~8` #S2).

    Raises:
    * `ExposedError`: If no note is being edited.
    """
    top: window.Window = _window(window_number)
    edit: NoteEdit | None = top.panels[top.current].note_edit
    if edit is None:
        raise ExposedError("no note is being edited")
    return edit


# Function `note_type()`:
@exposed.changes
def note_type(text: str, window_number: int = 0) -> dict[str, object]:
    """Type a note's whole text in the note editor, in place of what
    it had, and write it at once rather than after the pause
    (`T.d~8` #S2).

    Arguments:
    * `text` (`str`): The note's whole text.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `notes` (the page's notes, as listed).

    Raises:
    * `ExposedError`: If no note is being edited.
    """
    edit: NoteEdit = shown_note_edit(window_number)
    if edit.current < 0:
        raise ExposedError("no note is being edited")
    _, start, stop = edit.spans[edit.current]
    cursor: QTextCursor = edit.text.textCursor()
    cursor.setPosition(start)
    cursor.setPosition(stop, QTextCursor.MoveMode.KeepAnchor)
    edit.text.setTextCursor(cursor)
    edit.text.insertPlainText(text)
    edit.write()
    return {"notes": [note.text for note in edit.notes.read()]}


# Function `note_editor()`:
@exposed.reads
def note_editor(window_number: int = 0) -> dict[str, object]:
    """Describe the note editor (`T.d~8` #S2).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `left_in_view` (the cursor shown on the
      left), `right_in_view` (the note's words shown on the right),
      `selected`, `cursor`, `markdown` (the left side), `editing` (the
      note's words, "" for none), `text` (its text as typed), `said`
      (the line above the sides).

    Raises:
    * `ExposedError`: If no note is being edited.
    """
    edit: NoteEdit = shown_note_edit(window_number)
    left: bool = edit.text.viewport().rect().contains(edit.text.cursorRect())
    right: bool = False
    if edit.current >= 0:
        span: tuple[int, int] | None = find_note(
            edit.spans[edit.current][0], edit.shown.toPlainText()
        )
        if span is not None:
            spot: QTextCursor = QTextCursor(edit.shown.document())
            spot.setPosition(span[0])
            right = (
                edit.shown.viewport()
                .rect()
                .contains(edit.shown.cursorRect(spot))
            )
    return {
        "left_in_view": left,
        "right_in_view": right,
        "selected": edit.text.textCursor().selectedText(),
        "cursor": edit.text.textCursor().position(),
        "markdown": edit.text.toPlainText(),
        "editing": (
            edit.spans[edit.current][0].words if edit.current >= 0 else ""
        ),
        "text": edit.note_text() if edit.current >= 0 else "",
        "said": edit.said.text(),
    }


# Function `note_pick()`:
@exposed.changes
def note_pick(row: int, window_number: int = 0) -> dict[str, object]:
    """Click the `row`th note's line in the page shown (`T.d~8` #S6,
    #S2), counted in the notes file's order: the note editor opens
    on it.

    Arguments:
    * `row` (`int`): The row, from 0.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `words` (the note edited) and `text`.

    Raises:
    * `ExposedError`: If no page is shown or there is no such row.
    """
    notes: NoteBar = shown_notes(window_number)
    if not 0 <= row < len(notes.shown):
        raise ExposedError(f"no note {row} on the page")
    notes.pick(row)
    state: dict[str, object] = note_editor(window_number)
    return {"words": state["editing"], "text": state["text"]}


# Function `note_close()`:
@exposed.changes
def note_close(window_number: int = 0) -> dict[str, object]:
    """Press [Done] in the note editor (`T.d~8` #S2, #f17): a note
    left empty goes, and the page is shown again.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `notes` (the page's notes' texts).

    Raises:
    * `ExposedError`: If no note is being edited.
    """
    edit: NoteEdit = shown_note_edit(window_number)
    notes: list[str] = []
    edit.done_button.click()
    if NOTES_HOME:
        notes = [note.text for note in read_notes(notes_file(NOTES_HOME[0]))]
    return {"notes": notes}


# Function `source_switches()`:
@exposed.reads
def source_switches(window_number: int = 0) -> list[dict[str, object]]:
    """Return the sources' switches, the boxes on the tree's top nodes
    (`T.d~8` #S4, #i58).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`list[dict[str, object]]`): Each switch's `name`, `flavor`,
      `on`, `color` and `followed` (Update, Remove, Rename), in the
      sources' order.
    """
    top: window.Window = _window(window_number)
    return [
        {
            "name": switch.name,
            "flavor": switch.flavor,
            "on": layer_shown(switch.name),
            "color": switch.color,
            "followed": bool(switch.url),
        }
        for switch in top.model.switches()
    ]


# Function `source_switch()`:
@exposed.changes
def source_switch(
    name: str, shown: bool, window_number: int = 0
) -> dict[str, object]:
    """Tick a source's box on its top node, or untick it (`T.d~8` #i16,
    #i58, #i70).

    Arguments:
    * `name` (`str`): The source's name (e.g. "easycadcam", "mine").
    * `shown` (`bool`): True to switch it on.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `sources`, each source's name and whether
      it is on, and `text`, the page as shown ("" for none).

    Raises:
    * `ExposedError`: If there is no such source.
    """
    # The layer's top node's box (`T.d~8` #i58, #i70), ticked as a
    # click does; the rows is made again after it.
    rows: QTreeWidget = _window(window_number).tree
    boxes: dict[str, QTreeWidgetItem] = top_boxes(rows)
    item: QTreeWidgetItem | None = boxes.get(name)
    if item is None:
        raise ExposedError(
            f"no source `{name}`; there are: {', '.join(boxes)}"
        )
    wanted: Qt.CheckState = (
        Qt.CheckState.Checked if shown else Qt.CheckState.Unchecked
    )
    if item.checkState(0) != wanted:
        item.setCheckState(0, wanted)
        QApplication.processEvents()
    text: str = ""
    try:
        text = shown_notes(window_number).browser.toPlainText()
    except ExposedError:
        pass  # No page shown.
    return {
        "sources": {
            each: box.checkState(0) == Qt.CheckState.Checked
            for each, box in top_boxes(rows).items()
        },
        "text": text,
    }


# Function `views()`:
@exposed.reads
def views(window_number: int = 0) -> dict[str, object]:
    """Return what a window's Views section shows (`T.g~6` #S5): the
    active view, every view, the active view's filters in this
    window's order, the marks, and the Important switch.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `view`, the active view's name; `views`,
      each view's `name` and `description`; `filters`, each of the
      active view's filters' `name`, `verb`, `on` and `description`;
      `marks`, each mark's `name`, `on` and `description`;
      `important`, whether nodes with Important issues are always
      shown.
    """
    top: window.Window = _window(window_number)
    return {
        "view": top.view,
        "views": [
            {"name": each.name, "description": each.description}
            for each in top.catalog.views
        ],
        "filters": [
            {
                "name": each.name,
                "verb": str(each.verb),
                "on": on,
                "description": each.description,
            }
            for each, on in top.active_filters()
        ],
        "marks": [
            {
                "name": each.name,
                "on": each.name in top.marks_on,
                "description": each.picks.description,
            }
            for each in top.catalog.marks
        ],
        "important": top.show_important,
    }


# Function `click_box()`:
def click_box(
    window_number: int, box: Box, name: str, on: bool
) -> dict[str, object]:
    """Tick a box under Views, or untick it, as a click does; the
    tree is made again after it.

    Arguments:
    * `window_number` (`int`): The window, from 0.
    * `box` (`Box`): What the box switches.
    * `name` (`str`): Its name.
    * `on` (`bool`): True to tick it.

    Returns:
    * (`dict[str, object]`): The Views section, as `views()` gives it.

    Raises:
    * `ExposedError`: If there is no such box.
    """
    rows: TreeView = _window(window_number).tree
    boxes: dict[str, QTreeWidgetItem] = view_boxes(rows, box)
    item: QTreeWidgetItem | None = boxes.get(name)
    if item is None:
        raise ExposedError(
            f"no {box} `{name}`; there are: {', '.join(boxes) or '(none)'}"
        )
    wanted: Qt.CheckState = (
        Qt.CheckState.Checked if on else Qt.CheckState.Unchecked
    )
    if item.checkState(0) != wanted:
        item.setCheckState(0, wanted)
        QApplication.processEvents()
    return views(window_number)


# Function `view_choose()`:
@exposed.changes
def view_choose(name: str, window_number: int = 0) -> dict[str, object]:
    """Click a view under Views: it becomes the window's active view
    (`T.g~6` #k57).

    Arguments:
    * `name` (`str`): The view's name (e.g. "Shopping").
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): The Views section, as `views()` gives it.

    Raises:
    * `ExposedError`: If there is no such view.
    """
    return click_box(window_number, Box.VIEW, name, True)


# Function `filter_switch()`:
@exposed.changes
def filter_switch(
    name: str, on: bool, window_number: int = 0
) -> dict[str, object]:
    """Tick one of the active view's filters, or untick it to leave it
    out, in this window (`T.g~6` #S5).

    Arguments:
    * `name` (`str`): The filter's name (e.g. "Hide Pages").
    * `on` (`bool`): True to run it.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): The Views section, as `views()` gives it.

    Raises:
    * `ExposedError`: If the active view has no such filter.
    """
    return click_box(window_number, Box.FILTER, name, on)


# Function `filter_rank()`:
@exposed.changes
def filter_rank(
    name: str, before: str = "", window_number: int = 0
) -> dict[str, object]:
    """Run one of the active view's filters just before another, as a
    drag of one onto the other does (`T.g~6` #S5).

    Arguments:
    * `name` (`str`): The filter moved (e.g. "Hide Pages").
    * `before` (`str`): The filter it goes before; "" puts it last.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): The Views section, as `views()` gives it.

    Raises:
    * `ExposedError`: If the active view has no such filter.
    """
    top: window.Window = _window(window_number)
    try:
        top.rank_filter(name, before)
    except ValueError as error:
        raise ExposedError(str(error)) from error
    QApplication.processEvents()
    return views(window_number)


# Function `mark_switch()`:
@exposed.changes
def mark_switch(
    name: str, on: bool, window_number: int = 0
) -> dict[str, object]:
    """Tick a mark under Views › Marks, or untick it (`T.g~6` #k59).

    Arguments:
    * `name` (`str`): The mark's name (e.g. "New and Changed").
    * `on` (`bool`): True to switch it on.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): The Views section, as `views()` gives it.

    Raises:
    * `ExposedError`: If there is no such mark.
    """
    return click_box(window_number, Box.MARK, name, on)


# Function `important_switch()`:
@exposed.changes
def important_switch(on: bool, window_number: int = 0) -> dict[str, object]:
    """Tick "Always show Important issues" under Views, or untick it
    (`T.g~6` #k35).

    Arguments:
    * `on` (`bool`): True to show them whatever the view hides.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): The Views section, as `views()` gives it.

    Raises:
    * `ExposedError`: If the switch is not shown.
    """
    boxes: dict[str, QTreeWidgetItem] = view_boxes(
        _window(window_number).tree, Box.IMPORTANT
    )
    if not boxes:
        raise ExposedError("no Important issues switch under Views")
    return click_box(window_number, Box.IMPORTANT, next(iter(boxes)), on)


# Function `copy_to_mine()`:
@exposed.changes
def copy_to_mine(
    node: str, name: str, window_number: int = 0
) -> dict[str, object]:
    """Copy a shipped view, filter or mark to the user's own under a
    name, as its panel's [Copy to Mine] does (`T.g~6` #k58).

    Arguments:
    * `node` (`str`): The shipped file's node (its path).
    * `name` (`str`): The copy's name.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `message`, the top line's after, and
      `views`, the Views section as `views()` gives it.

    Raises:
    * `ExposedError`: When it may not be copied under that name.
    """
    top: window.Window = _window(window_number)
    why: str = top.mine_problem(Path(node), name)
    if why:
        raise ExposedError(why)
    top.copy_to_mine(Path(node), name)
    QApplication.processEvents()
    return {
        "message": top.model.latest().text,
        "views": views(window_number),
    }


# Function `view_boxes()`:
def view_boxes(rows: TreeView, box: Box) -> dict[str, QTreeWidgetItem]:
    """Return the items under Views with a box of one kind, by name.

    Arguments:
    * `rows` (`TreeView`): The tree.
    * `box` (`Box`): The kind of box.

    Returns:
    * (`dict[str, QTreeWidgetItem]`): Each one's item.
    """
    found: dict[str, QTreeWidgetItem] = {}
    items: QTreeWidgetItemIterator = QTreeWidgetItemIterator(rows)
    while items.value() is not None:
        item: QTreeWidgetItem = items.value()
        name: object = item.data(0, VIEW_ROLE)
        node: Node | None = rows.nodes.get(str(item.data(0, PATH_ROLE)))
        if (
            isinstance(name, str)
            and name
            and node is not None
            and node.box == box
        ):
            found[name] = item
        items += 1
    return found


# Function `top_boxes()`:
def top_boxes(rows: QTreeWidget) -> dict[str, QTreeWidgetItem]:
    """Return the layers' top nodes, each with its box, by layer: under
    "Layers" (`T.d~8` #j54).

    Arguments:
    * `rows` (`QTreeWidget`): The tree.

    Returns:
    * (`dict[str, QTreeWidgetItem]`): Each layer's top item.
    """
    found: dict[str, QTreeWidgetItem] = {}
    items: QTreeWidgetItemIterator = QTreeWidgetItemIterator(rows)
    while items.value() is not None:
        item: QTreeWidgetItem = items.value()
        name: object = item.data(0, SWITCH_ROLE)
        if isinstance(name, str) and name:
            found[name] = item
        items += 1
    return found


# Function `source_action()`:
@exposed.changes
def source_action(
    name: str, action: str, to: str = "", window_number: int = 0
) -> str:
    """Update, Remove or Rename a followed source (`T.d~8` #S4,
    `T.was~7` #w55): its panel's [Update Source], [Remove Source] and
    [Rename Source].

    Arguments:
    * `name` (`str`): The source's name.
    * `action` (`str`): "Update", "Remove" or "Rename".
    * `to` (`str`): The new name, for "Rename".
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The top line's message after it.

    Raises:
    * `ExposedError`: If it is no followed source, or the action is
      none of those.
    """
    top: window.Window = _window(window_number)
    followed: list[str] = [
        switch.name for switch in top.model.switches() if switch.url
    ]
    if name not in followed:
        raise ExposedError(
            f"`{name}` is no followed source; they are: " + ", ".join(followed)
        )
    if action not in (UPDATE, REMOVE, RENAME):
        raise ExposedError(
            f'the action is "{UPDATE}", "{REMOVE}" or "{RENAME}"'
        )
    top.source_chosen(name, action, to)
    return top.model.latest().text


# Function `source_follow()`:
@exposed.changes
def source_follow(url: str, follow: bool, window_number: int = 0) -> str:
    """Answer whether to follow a shop one's shops list (`T.was~7`
    #w69): the tree's [Follow] or [Don't follow], asked at start.

    Arguments:
    * `url` (`str`): Its URL, as its shop's `sources.toml` names it.
    * `follow` (`bool`): True to follow it.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The top line's message after it.

    Raises:
    * `ExposedError`: If no shop of one's own lists it undecided.
    """
    top: window.Window = _window(window_number)
    waiting: list[str] = [source.url for _, source in top.model.undecided()]
    if url not in waiting:
        raise ExposedError(
            f"no shop of yours lists `{url}` undecided; they are: "
            + (", ".join(waiting) or "none")
        )
    top.source_decided(url, follow=follow)
    return top.model.latest().text


# Function `source_add()`:
@exposed.changes
def source_add(window_number: int = 0) -> bool:
    """Press [Add Source] on the top line (`T.d~8` #i57): its form
    floats over the window's panels.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`bool`): True once pressed.
    """
    _window(window_number).buttons[window.ADD_SOURCE].click()
    return True


# Function `notes_press()`:
@exposed.changes
def notes_press(window_number: int = 0) -> dict[str, object]:
    """Press [Private Notes] on the page shown (`T.d~8` #f04): the
    words highlighted get a note (the note editor opens), else the
    manager opens, saying why.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `editing` (whether the note editor is
      open) and `manager` (what `notes_manager()` says).
    """
    notes: NoteBar = shown_notes(window_number)
    notes.note_button.click()
    top: window.Window = _window(window_number)
    return {
        "editing": top.panels[top.current].note_edit is not None,
        "manager": notes_manager(window_number),
    }


# Function `notes_manager()`:
@exposed.reads
def notes_manager(window_number: int = 0) -> dict[str, object]:
    """Describe the notes manager of the page shown (`T.d~8` #S3).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `shown`, `said`, `filter` and `rows`
      (each `words`, `text`, `detached`, `deleted`, `visible`).
    """
    manager: NotesManager = shown_notes(window_number).manager
    return {
        "shown": manager.isVisible(),
        "said": manager.said.text(),
        "filter": manager.filter.text(),
        "rows": [
            {
                "words": row.note.words,
                "text": row.note.text,
                "detached": row.detached,
                "deleted": row.deleted,
                "visible": not row.isHidden(),
            }
            for row in manager.rows
        ],
    }


# Function `notes_row()`:
@exposed.changes
def notes_row(
    row: int, button: str, window_number: int = 0
) -> dict[str, object]:
    """Press a button of the manager's `row`th row (`T.d~8` #S3).

    Arguments:
    * `row` (`int`): The row, from 0, in page order.
    * `button` (`str`): "go" ([→]), "change" ([Change Words]) or
      "delete" (clicks the box "Deleted": deletes, or brings back).
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): What `notes_manager()` says then.

    Raises:
    * `ExposedError`: If there is no such row or button.
    """
    manager: NotesManager = shown_notes(window_number).manager
    if not 0 <= row < len(manager.rows):
        raise ExposedError(f"no row {row} in the notes manager")
    found: NoteRow = manager.rows[row]
    buttons: dict[str, QAbstractButton] = {
        "go": found.go_button,
        "change": found.change_button,
        "delete": found.deleted_box,
    }
    if button not in buttons:
        raise ExposedError(f"no button {button!r}: go, change or delete")
    buttons[button].click()
    return notes_manager(window_number)


# Function `notes_filter()`:
@exposed.changes
def notes_filter(text: str, window_number: int = 0) -> dict[str, object]:
    """Type a filter in the notes manager (`T.d~8` #f23).

    Arguments:
    * `text` (`str`): The filter (page search's globs).
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): What `notes_manager()` says then.
    """
    shown_notes(window_number).manager.filter.setText(text)
    return notes_manager(window_number)


# Function `notes_done()`:
@exposed.changes
def notes_done(window_number: int = 0) -> dict[str, object]:
    """Press [Done] in the notes manager (`T.d~8` #f03).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): What `notes_manager()` says then.
    """
    shown_notes(window_number).manager.done_button.click()
    return notes_manager(window_number)


# Function `select()`:
@exposed.changes
def select(path: str, window_number: int = 0) -> dict[str, object]:
    """Click the tree item for `path` in window `window_number`.

    Arguments:
    * `path` (`str`): The item's file or directory.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): What the current panel then shows:
      `label`, `fields` (each field row's key and what its entry
      holds) and `text`.

    Raises:
    * `ExposedError`: If no item has that path.
    """
    top: window.Window = _window(window_number)
    item: QTreeWidgetItem | None = top.tree.item_at_path(Path(path).resolve())
    if item is None:
        raise ExposedError(f"no item for {path}")
    top.tree_clicked(item)
    panel: Panel = top.panels[top.current]
    fields: dict[str, str] = {
        key: entry_text(entry) for key, entry in panel.entries.items()
    }
    return {
        "label": panel.title.text(),
        "fields": fields,
        "text": panel.text.toPlainText(),
    }


# Function `panel_tab()`:
@exposed.changes
def panel_tab(label: str, window_number: int = 0) -> str:
    """Show the `label` tab of window `window_number`'s current panel.

    Arguments:
    * `label` (`str`): The tab's label (e.g. "Outline", "Fields").
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "showing LABEL".

    Raises:
    * `ExposedError`: If the current panel has no such tab.
    """
    top: window.Window = _window(window_number)
    panel: Panel = top.panels[top.current]
    shown: list[int] = [
        index
        for index in range(panel.tabs.count())
        if panel.tabs.isTabVisible(index)
    ]
    labels: list[str] = [panel.tabs.tabText(index) for index in shown]
    if label not in labels:
        raise ExposedError(f"no tab `{label}`; there are: {', '.join(labels)}")
    panel.tabs.setCurrentIndex(shown[labels.index(label)])
    return f"showing {label}"


# Function `panel_row()`:
def panel_row(window_number: int) -> ModeTabs:
    """Give the row of tabs of a window's current panel.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`ModeTabs`): The row.

    Raises:
    * `ExposedError`: when the panel shows no row of tabs.
    """
    top: window.Window = _window(window_number)
    row: ModeTabs | None = top.panels[top.current].tabs.row
    if row is None:
        raise ExposedError("the current panel shows no tabs")
    return row


# Function `panel_tab_choose()`:
@exposed.changes
def panel_tab_choose(label: str, on: bool, window_number: int = 0) -> str:
    """Choose the `label` tab of window `window_number`'s current panel
    by its circle, or let it go; already so, nothing changes (`T.ge~4`
    #u37, `T.mi~2` #y07).

    Arguments:
    * `label` (`str`): The tab's label.
    * `on` (`bool`): True to choose it, False to let it go.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "chosen LABEL" or "let go LABEL".

    Raises:
    * `ExposedError`: If the current panel has no such tab.
    """
    row: ModeTabs = panel_row(window_number)
    place: int = tab_place(row, label)
    with gui_recorder.step(
        gui_recorder.Call.PANEL_TAB_CHOOSE,
        lambda: {
            "label": label,
            "on": on,
            "window_number": window_number,
        },
    ):
        row.set_chosen(place, on=on)
    chosen: bool = row.strip.chosen[row.strip.place(label)]
    return f"{'chosen' if chosen else 'let go'} {label}"


# Function `panel_tabs_let_go()`:
@exposed.changes
def panel_tabs_let_go(window_number: int = 0) -> str:
    """Click the empty space beside the current panel's tabs: every
    chosen one is let go (`T.was~7` #w95).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "let go".
    """
    row: ModeTabs = panel_row(window_number)
    with gui_recorder.step(
        gui_recorder.Call.PANEL_TABS_LET_GO,
        lambda: {"window_number": window_number},
    ):
        row.let_go()
    return "let go"


# Function `panel_tab_move()`:
@exposed.changes
def panel_tab_move(labels: list[str], to: int, window_number: int = 0) -> str:
    """Drag tabs of window `window_number`'s current panel, just these,
    to place `to` (`T.ge~4` #u37, `T.mi~2` #y08).

    Arguments:
    * `labels` (`list[str]`): The tabs' labels.
    * `to` (`int`): The place, from 0, counted before they leave.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The tabs in their new order, by comma.

    Raises:
    * `ExposedError`: If the current panel has no such tab, or `to`
      is outside the row.
    """
    row: ModeTabs = panel_row(window_number)
    check_move(row, labels, to)
    with gui_recorder.step(
        gui_recorder.Call.PANEL_TAB_MOVE,
        lambda: {
            "labels": labels,
            "to": to,
            "window_number": window_number,
        },
    ):
        row.move_names(labels, to)
    return ", ".join(row.strip.names)


# Function `workspace_tab()`:
@exposed.changes
def workspace_tab(name: str, window_number: int = 0) -> str:
    """Open a sub-tab of the workspace tab ([Sources], [Views], [Tree],
    [Preferences], `T.was~7` #w75): its page shows; a click on the open
    one does nothing, its hover text saying why.

    Arguments:
    * `name` (`str`): The sub-tab's name.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "showing NAME".

    Raises:
    * `ExposedError`: If there is no such sub-tab.
    """
    row: ModeTabs = _window(window_number).sub_tabs
    place: int = tab_place(row, name)
    with gui_recorder.step(
        gui_recorder.Call.WORKSPACE_TAB,
        lambda: {"name": name, "window_number": window_number},
    ):
        row.click(place)
    return f"showing {row.focused()}"


# Function `preference_set()`:
@exposed.changes
def preference_set(name: str, value: str, window_number: int = 0) -> str:
    """Change a preference on the [Preferences] sub-tab (`T.was~7`
    #w75): today only `editor`, the command that edits pages and files
    (`{file}` stands for the file; "" asks at the next [Edit]).

    Arguments:
    * `name` (`str`): The preference's name.
    * `value` (`str`): Its new value.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The top line's message after it.
    """
    top: window.Window = _window(window_number)
    top.set_preference(name, value)
    return top.model.latest().text


# Function `workspace_tab_choose()`:
@exposed.changes
def workspace_tab_choose(name: str, on: bool, window_number: int = 0) -> str:
    """Choose a workspace sub-tab by its circle, or let it go; already
    so, nothing changes (`T.was~7` #w76, `T.mi~2` #y07).

    Arguments:
    * `name` (`str`): The sub-tab's name.
    * `on` (`bool`): True to choose it, False to let it go.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "chosen NAME" or "let go NAME".

    Raises:
    * `ExposedError`: If there is no such sub-tab.
    """
    row: ModeTabs = _window(window_number).sub_tabs
    place: int = tab_place(row, name)
    with gui_recorder.step(
        gui_recorder.Call.WORKSPACE_TAB_CHOOSE,
        lambda: {
            "name": name,
            "on": on,
            "window_number": window_number,
        },
    ):
        row.set_chosen(place, on=on)
    chosen: bool = row.strip.chosen[row.strip.place(name)]
    return f"{'chosen' if chosen else 'let go'} {name}"


# Function `workspace_tabs_let_go()`:
@exposed.changes
def workspace_tabs_let_go(window_number: int = 0) -> str:
    """Click the empty space beside the workspace's sub-tabs: every
    chosen one is let go (`T.was~7` #w95).

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "let go".
    """
    row: ModeTabs = _window(window_number).sub_tabs
    with gui_recorder.step(
        gui_recorder.Call.WORKSPACE_TABS_LET_GO,
        lambda: {"window_number": window_number},
    ):
        row.let_go()
    return "let go"


# Function `workspace_tab_move()`:
@exposed.changes
def workspace_tab_move(
    names: list[str], to: int, window_number: int = 0
) -> str:
    """Drag workspace sub-tabs, just these, to place `to` (`T.was~7`
    #w76, `T.mi~2` #y08).

    Arguments:
    * `names` (`list[str]`): The sub-tabs' names.
    * `to` (`int`): The place, from 0, counted before they leave.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The sub-tabs in their new order, by comma.

    Raises:
    * `ExposedError`: If there is no such sub-tab, or `to` is outside
      the row.
    """
    row: ModeTabs = _window(window_number).sub_tabs
    check_move(row, names, to)
    with gui_recorder.step(
        gui_recorder.Call.WORKSPACE_TAB_MOVE,
        lambda: {
            "names": names,
            "to": to,
            "window_number": window_number,
        },
    ):
        row.move_names(names, to)
    return ", ".join(row.strip.names)


# Function `open_machine()`:
@exposed.changes
def open_machine(name: str, window_number: int = 0) -> dict[str, object]:
    """Open the machine `name`'s panel, connecting it if it is not
    (#607), as clicking it in the machines list does.

    Arguments:
    * `name` (`str`): The machine's name (e.g. "Shop mill").
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `status()` afterwards (its message says
      why, when it could not be connected).
    """
    _window(window_number).open_machine(name)
    return status()


# Function `to_front()`:
@exposed.changes
def to_front(window_number: int = 0) -> str:
    """Bring window `window_number` to the front of the screen.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "in front".
    """
    top: window.Window = _window(window_number)
    top.showNormal()
    top.raise_()
    top.activateWindow()
    return "in front"


# Function `quit_all()`:
@exposed.changes
def quit_all() -> str:
    """Close every window, unless one controls a running machine.

    The windows close `window.QUIT_DELAY_MS` after the answer is
    sent, so that the answer gets out.

    Returns:
    * (`str`): "quitting".

    Raises:
    * `ExposedError`: If a window refuses (its machine runs).
    """
    top: window.Window
    for top in window.WINDOWS:
        refusal: str = top.busy()
        if refusal:
            raise ExposedError(refusal)
    QTimer.singleShot(window.QUIT_DELAY_MS, window.close_all)
    return "quitting"


# Function `_panel()`:
def _panel(window_number: int) -> Panel:
    """Return a window's current panel.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`Panel`): Its current panel.
    """
    top: window.Window = _window(window_number)
    return top.panels[top.current]


# Function `panel_state()`:
@exposed.reads
def panel_state(window_number: int = 0) -> dict[str, object]:
    """Tell what the current panel shows, beyond `select`'s fields
    (`T.d~8` #d03): its inner tabs, its buttons (greyed ones with
    why), how a copy stands, and the page its viewer shows.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `title`; `path` (its item's, "" for
      none); `tabs` (the inner tabs showing) and `tab` (the one in
      front); `buttons` (each showing button's `label`, `enabled`
      and `tooltip`, in the order made); `origin` (how a copy stands,
      "" for none); `page` (the page shown, "" for none); `editable`
      (whether its viewer offers [Edit], `T.d~8` #d41); `editing`
      (the file in the built-in [Edit] tab, "" for none); `copy_name`
      (the name beside [Copy to my shop], `text`, `red` and
      `tooltip`, `None` when not shown, `T.d~8` #D16).
    """
    panel: Panel = _panel(window_number)
    shown: list[int] = [
        index
        for index in range(panel.tabs.count())
        if panel.tabs.isTabVisible(index)
    ]
    page: Path | None = panel.shown_page()
    return {
        "title": panel.title.text(),
        "path": "" if panel.node is None else str(panel.node.path),
        "tabs": [panel.tabs.tabText(index) for index in shown],
        "tab": panel.tabs.tabText(panel.tabs.currentIndex()),
        "buttons": [
            {
                "label": button.text(),
                "enabled": button.isEnabled(),
                "tooltip": button.toolTip(),
            }
            for button in panel.findChildren(QPushButton)
            if button.isVisibleTo(panel)
        ],
        "origin": (
            panel.origin_line.text()
            if panel.origin_row.isVisibleTo(panel)
            else ""
        ),
        "page": "" if page is None else str(page),
        "editable": any(
            view.edit_button.isVisibleTo(view)
            for view in panel.findChildren(DocView)
        ),
        "editing": (
            "" if panel.page_edit is None else str(panel.page_edit.path)
        ),
        "copy_name": (
            {
                "text": panel.page_copy_name.text(),
                "red": bool(panel.page_copy_name.styleSheet()),
                "tooltip": panel.page_copy_name.toolTip(),
            }
            if panel.page_copy_name.isVisibleTo(panel)
            else None
        ),
    }


# Function `tutorial_speed()`:
@exposed.changes
def tutorial_speed(value: int, window_number: int = 0) -> str:
    """Set the speed slider of the tutorial in the current panel
    (`T.d~8` #D12).

    Arguments:
    * `value` (`int`): An index into `narration.SPEEDS` (0 slowest).
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): The speed now, as its tooltip says ("2× speed").

    Raises:
    * `ExposedError`: If no tutorial shows, or the value is out of
      range.
    """
    found: list[NarrationPanel] = _panel(window_number).findChildren(
        NarrationPanel
    )
    if not found:
        raise ExposedError("no tutorial shows in the current panel")
    slider: QSlider = found[0].speed
    if not slider.minimum() <= value <= slider.maximum():
        raise ExposedError(
            f"speed {value} is not from {slider.minimum()} to "
            f"{slider.maximum()}"
        )
    slider.setValue(value)
    return slider.toolTip()


# Function `panel_button()`:
@exposed.changes
def panel_button(label: str, window_number: int = 0) -> str:
    """Press a button showing in the current panel (e.g. "Add Shop"),
    or click a box there (e.g. "Hidden", `T.ge~4` #u20).

    Arguments:
    * `label` (`str`): The button's or the box's label.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "pressed LABEL", then the top line's message.

    Raises:
    * `ExposedError`: If no such button shows, it is greyed, or it
      opens a menu (use `panel_menu`).
    """
    panel: Panel = _panel(window_number)
    shown: list[QAbstractButton] = [
        button
        for button in panel.findChildren(QAbstractButton)
        if button.isVisibleTo(panel) and button.text()
    ]
    found: list[QAbstractButton] = [
        button for button in shown if button.text() == label
    ]
    if not found:
        raise ExposedError(
            f"no button `{label}` showing; there are: "
            + ", ".join(sorted({button.text() for button in shown}))
        )
    if not found[0].isEnabled():
        raise ExposedError(f"`{label}` is greyed: {found[0].toolTip()}")
    if isinstance(found[0], QPushButton) and found[0].menu() is not None:
        raise ExposedError(f"`{label}` opens a menu: use `panel_menu`")
    found[0].click()
    return f"pressed {label}; {_model().latest().text}"


# Function `panel_copy_name()`:
@exposed.changes
def panel_copy_name(name: str, window_number: int = 0) -> str:
    """Type the name of the copy beside [Copy to my shop] (`T.d~8`
    #D16): a bad or taken name turns it red and greys the button.

    Arguments:
    * `name` (`str`): The name, in place of what is there.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "typed NAME", then why [Copy to my shop] is greyed,
      if it is.

    Raises:
    * `ExposedError`: If no name shows (the page is copied alone).
    """
    panel: Panel = _panel(window_number)
    if not panel.page_copy_name.isVisibleTo(panel):
        raise ExposedError("no copy name shows: the page is copied alone")
    panel.page_copy_name.setText(name)
    button: QPushButton = panel.page_copy_button
    return f"typed {name}" + (
        "" if button.isEnabled() else f"; greyed: {button.toolTip()}"
    )


# Function `panel_menu()`:
@exposed.changes
def panel_menu(label: str, choice: str, window_number: int = 0) -> str:
    """Choose from a panel button's menu (e.g. "Copy to ▸", "garage").

    Arguments:
    * `label` (`str`): The button's label.
    * `choice` (`str`): The menu entry's text.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "chose CHOICE", then the top line's message.

    Raises:
    * `ExposedError`: If there is no such button or entry, or the
      entry is greyed (its tooltip says why).
    """
    panel: Panel = _panel(window_number)
    for button in panel.findChildren(QPushButton):
        menu: QMenu | None = button.menu()
        if button.text() != label or menu is None:
            continue
        menu.aboutToShow.emit()
        for action in menu.actions():
            if action.text() == choice:
                if not action.isEnabled():
                    raise ExposedError(
                        f"`{choice}` is greyed: {action.toolTip()}"
                    )
                action.trigger()
                return f"chose {choice}; {_model().latest().text}"
        raise ExposedError(
            f"no `{choice}`; there are: "
            + ", ".join(action.text() for action in menu.actions())
        )
    raise ExposedError(f"no menu button `{label}`")


# Function `_form()`:
def _form(window_number: int) -> QDialog:
    """Return the newest form floating in a window.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`QDialog`): The form.

    Raises:
    * `ExposedError`: If none is open.
    """
    found: list[QDialog] = showing.open_forms(_window(window_number))
    if not found:
        raise ExposedError("no form is open")
    return found[-1]


# Function `form()`:
@exposed.reads
def form(window_number: int = 0) -> dict[str, object]:
    """Describe the newest form floating in a window: its title, its
    fields' values, its buttons (greyed or not) and its own messages.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `title`, `fields`, `buttons`, `lines`.
    """
    return showing.form_fields(_form(window_number))


# Function `form_fill()`:
@exposed.changes
def form_fill(field: str, text: str, window_number: int = 0) -> str:
    """Type into a field of the newest form (e.g. "URL:", "/tmp/x").

    Arguments:
    * `field` (`str`): The field's label, with or without its colon.
    * `text` (`str`): What to type, in place of what is there.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "typed TEXT in FIELD".

    Raises:
    * `ExposedError`: If the form has no such field.
    """
    rows: list[tuple[str, QLineEdit | QComboBox]] = showing.form_rows(
        _form(window_number)
    )
    for label, widget in rows:
        if label.rstrip(":") == field.rstrip(":"):
            if isinstance(widget, QLineEdit):
                widget.setText(text)
            else:
                widget.setEditText(text)
                widget.setCurrentText(text)
            return f"typed {text} in {label}"
    raise ExposedError(
        f"no field `{field}`; there are: "
        + ", ".join(label for label, _ in rows)
    )


# Function `form_press()`:
@exposed.changes
def form_press(label: str, window_number: int = 0) -> str:
    """Press a button of the newest form (e.g. "Follow", "Cancel").

    Arguments:
    * `label` (`str`): The button's label.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "pressed LABEL", then the top line's message.

    Raises:
    * `ExposedError`: If there is no such button, or it is greyed.
    """
    shown: QDialog = _form(window_number)
    for button in shown.findChildren(QPushButton):
        if button.text().replace("&", "") == label:
            if not button.isEnabled():
                raise ExposedError(f"`{label}` is greyed: {button.toolTip()}")
            button.click()
            return f"pressed {label}; {_model().latest().text}"
    raise ExposedError(
        f"no button `{label}`; there are: "
        + ", ".join(
            button.text().replace("&", "")
            for button in shown.findChildren(QPushButton)
        )
    )


# Function `select_many()`:
@exposed.changes
def select_many(paths: list[str], window_number: int = 0) -> str:
    """Select several tree items, as Ctrl-click does (#a69); the last
    is shown in the current panel.

    Arguments:
    * `paths` (`list[str]`): The items' paths.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "selected N".

    Raises:
    * `ExposedError`: If an item is not in the tree.
    """
    top: window.Window = _window(window_number)
    items: list[QTreeWidgetItem] = []
    for path in paths:
        item: QTreeWidgetItem | None = top.tree.nodes_item(path)
        if item is None:
            item = top.tree.item_at_path(Path(path))
        if item is None:
            raise ExposedError(f"`{path}` is not in the tree")
        items.append(item)
    top.tree.clearSelection()
    for item in items:
        top.tree.scrollToItem(item)
        item.setSelected(True)
    top.tree.setCurrentItem(
        items[-1], 0, QItemSelectionModel.SelectionFlag.NoUpdate
    )
    top.select_item(items[-1])
    return f"selected {len(items)}"


# Function `tree_drag()`:
@exposed.changes
def tree_drag(onto: str, window_number: int = 0) -> str:
    """Drag the selected items onto an item of the tree, through the
    same drop as a mouse drag (#a69): over it first, then dropped.

    Arguments:
    * `onto` (`str`): The path of the item dropped on.
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`str`): "dropped" or "refused", then the top line's message.

    Raises:
    * `ExposedError`: If nothing is selected, or `onto` is not in the
      tree.
    """
    top: window.Window = _window(window_number)
    target: QTreeWidgetItem | None = top.tree.nodes_item(onto)
    if target is None:
        target = top.tree.item_at_path(Path(onto))
    if target is None:
        raise ExposedError(f"`{onto}` is not in the tree")
    chosen: list[QTreeWidgetItem] = top.tree.selectedItems()
    if not chosen:
        raise ExposedError("nothing is selected")
    data: QMimeData = top.tree.mimeData(chosen)
    top.tree.scrollToItem(target)
    where: QPoint = top.tree.visualItemRect(target).center()
    moving: QDragMoveEvent = QDragMoveEvent(
        where,
        Qt.DropAction.CopyAction,
        data,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    top.tree.dragMoveEvent(moving)
    accepted: bool = moving.isAccepted()
    if accepted:
        top.tree.dropEvent(
            QDropEvent(
                QPointF(where),
                Qt.DropAction.CopyAction,
                data,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
        )
    return f"{'dropped' if accepted else 'refused'}; {_model().latest().text}"


# Function `_tree_path()`:
def _tree_path(path: Path) -> str:
    """Return a drawing's file's tree path (`T.ge~4` #u38h), for the
    drawing editors' calls and recordings; the layers' directories
    read again only when the trees were.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): Its tree path, or "" (no window, or in no layer).
    """
    if not window.WINDOWS:
        return ""
    model: App = _model()
    key: tuple[int, int] = (id(model), model.tree_version)
    if key not in _ROOTS:
        _ROOTS.clear()
        _ROOTS[key] = model.layer_roots()
    return tree_path(path, _ROOTS[key])


# The layers' directories `_tree_path()` read last, by model and
# trees read.
_ROOTS: dict[tuple[int, int], dict[str, Path]] = {}


# The drawing editors' calls (`T.ge~4` #S4, #m72),
# then the application's own (`T.g~6` #j79k): imported last, since
# they use this module's helpers; importing registers them.
_name: str
for _name in (
    "layeredtree.gui.editor_exposed",
    *application.current().exposed_modules(),
):
    importlib.import_module(_name)
editor_exposed.TREE_PATHS.append(_tree_path)

# Every changing call over MCP says what it changed (`T.mi~2` #y06).
exposed.LOOKS.append(showing.looking)
