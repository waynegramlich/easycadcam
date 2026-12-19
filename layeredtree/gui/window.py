"""A window of the GUI: the top line, the action rows and the panels.

From the top down (`T.g~6` #82):

* The top line: [Stop All] (always first and shown: greyed while no
  machine runs, red, bold and boxed while any does, #2, #100),
  [Undo] [Redo] (#b16), the latest message (red for a problem,
  #95), [Exit].
* The tab bar (`tab_bar.py`, `T.g~6` #G12): the tree tab and one tab
  per node shown, each with its eye and (but the tree's) its X.
* The tree and the panels, side by side in the tabs' order, with a
  splitter between them; a tab's eye shows or hides its panel.

Each window draws from the one `App` (`app.py`), and redraws whenever
it changes, so all of the windows agree (#3).  A window that controls
a running machine refuses to close (#67).

With `--mcp PORT`, `run()` serves MCP on that port, with the GUI's
functions (`window_exposed.py`, #577, #585).
"""

import contextlib
import copy
import functools
import getpass
import html
import importlib
import os
import shutil
import signal
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import FrameType
from typing import (
    Concatenate,
    ParamSpec,
    Protocol,
    TypeVar,
    assert_never,
    cast,
)

from .. import (
    GUIDE,
    application,
    doc_server,
    filters,
    identity,
    launches,
)
from ..doc_editor import (
    BUILT_IN,
    BUILT_IN_NAME,
    FILE,
    OTHER_NAME,
    Choice,
    choices,
    edit,
)
from ..drawing.diagram_file import SUFFIX as DIAGRAM_SUFFIX
from ..exposed import steps
from ..exposed.exposed import ExposedError
from ..filters import (
    DOCUMENTATION,
    FIRST_VIEW,
    Catalog,
    Filter,
    FilterError,
    Look,
    Mark,
    State,
    Verb,
    apply,
    copy_to_mine,
    layer_keeper,
    looks,
    mine_place,
    read_catalog,
    resolve,
)
from ..gui import (
    gui_recorder,
    hover_text,
    measure,
    prompt,
    tab_bar,
    theme,
    tree_preview,
)
from ..gui.controls import MachineControl, is_active
from ..gui.doc_viewer import DocBrowser, DocView
from ..gui.drags import DROP_COPIED, DROP_TAKEN, NODE_MIME, narrow
from ..gui.gui_recorder import Call
from ..gui.layout import layout_path, read_layout, save_layout
from ..gui.message_line import MessageLine
from ..gui.mode_tabs import ModeTabs
from ..gui.node_pages import SECTIONS, node_state, own_page
from ..gui.note_bar import ELSEWHERE
from ..gui.page_find import (
    HIT_COLOR,
    Found,
    SearchRow,
    count_text,
    descendants,
    next_span,
    prev_span,
)
from ..gui.tab_bar import KEPT_SHOWN, TAB_MIME, TabBar
from ..gui.theme import colors
from ..gui.tree import (
    BOOK,
    DOCUMENT,
    LAYERS_PATH,
    OUTLINE,
    ROOT,
    ROOT_PATH,
    SHOP,
    TREE_PATH,
    Box,
    Kind,
    LayerState,
    Node,
    WorkspaceTab,
    carry_fresh,
    edit_path,
    mark_layer,
    rule_node,
    switches_node,
    tab_section,
    tree_node,
    views_node,
)
from ..gui.tree_preview import PreviewPane, TreePreview
from ..gui.undo_bar import UndoBar
from ..history import Entry, Focus
from ..notes import (
    Note,
    note_hits,
    notes_file,
    page_paths,
    read_notes,
)
from ..overlay.checks import Issue, Severity
from ..overlay.switches import (
    DO_NOT_FOLLOW,
    FOLLOW,
    REMOVE,
    RENAME,
    UPDATE,
    Switch,
)
from ..overlay.switches import shown as layer_shown
from ..overrides import override
from ..packages import require
from ..page_search import Glob
from ..page_states import PageState
from ..pictures import owning_page
from ..seen import Fresh
from ..sources import (
    FetchKind,
    Source,
    SourcesError,
    guess_kind,
    missing_tool,
)
from ..tabs import (
    OLD_TREE,
    PREVIEW,
    TREE,
    Snapshot,
    Tab,
    TabsError,
    TabWindow,
    overhangs,
)
from ..view_history import ViewHistory, ViewStep
from ..workspace import (
    WorkspaceError,
    copies_home,
    preferences_file,
    read_preferences,
    write_preferences,
)

# Only for its type: imported when a catalog is opened (#68), since it
# fetches the PDF packages.
from . import recorded_actions
from .app import (
    FIRST_SHOP,
    App,
    Message,
    copy_problem,
    shop_name,
)
from .fetching import Fetcher
from .views import (
    PATH_ROLE,
    GripHandle,
    Panel,
    ShopAction,
    TreeView,
    TreeWatcher,
    splitter,
)

# The answers to which pages a source checkout shows (`T.d~8` #e17).

# `PySide6` lives in `~/.easycadcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QCoreApplication,
    QEvent,
    QMimeData,
    QObject,
    QPoint,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (  # noqa: E402
    QCloseEvent,
    QColor,
    QDesktopServices,
    QDrag,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFocusEvent,
    QFont,
    QFontMetrics,
    QKeySequence,
    QResizeEvent,
    QShortcut,
    QStandardItem,
    QStandardItemModel,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QPushButton,
    QSplitter,
    QSplitterHandle,
    QTextBrowser,
    QTextEdit,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The top line's button that closes the program (#114, #156).
EXIT: str = "Exit"

# [Stop All]'s room beyond its text, in pixels: twice its running
# look's padding (10) and border (3), and a little more.
STOP_ROOM: int = 2 * 10 + 2 * 3 + 6

# A new window's size (#109): small, so SolidCraft fits beside it.
WIDTH: int = 720
HEIGHT: int = 480


# The most of the window's width the tree takes when it is fitted to
# its labels (#22); the user can drag it wider.
TREE_MOST: float = 0.5

# Whose shown runs are recorded (#c01): the developer's only, for now.
RECORDING_USER: str = "wayne"

# The least width of [Undo] [Redo] and their line on the top line, in
# pixels (#b16).
UNDO_WIDTH: int = 260

# How long `fit_width()` waits for the window's new width (ms).
FIT_MS: int = 1000

# How long `quit` waits, so its answer is sent before the GUI closes.
QUIT_DELAY_MS: int = 200

# How often the GUI looks for a signal to close, while it waits for
# the machines to stop (milliseconds, #56).
STOP_MS: int = 250

# Every open window, oldest first (the command port's `window`).
WINDOWS: list["Window"] = []

# The nodes selected by their circles, tree rows' and tabs' alike, in
# every window, in the order chosen (`T.d~8` #i87, #i91).
SELECTION: list[str] = []

# The top line's button that clears the selection (`T.d~8` #i93).
CLEAR_SELECTION: str = "✕"

# What connects a machine by name (`run()`'s `connect`), if anything.
CONNECT: list[Callable[[str], MachineControl | None]] = []

# The first window's machine (`--program`, `--hmi`), while it waits for
# `open_shop` over MCP to say which shop it is in (`T.toasl~6.8` #718).
WAITING: list[Callable[[str], MachineControl | None]] = []


# The top line's button that follows another shop or notes layer
# (`T.d~8` #i57).
ADD_SOURCE: str = "Add Source"

# The tree's buttons for New and Changed items (#G6).
PREV_NEW: str = "Prev New"
NEXT_NEW: str = "Next New"
CLEAR_NEW: str = "Clear New"

# The one preference today: the command that edits pages (`T.was~7`
# #w75).
EDITOR_PREFERENCE: str = "editor"

# The box that opens the preview tab (`T.d~8` #i42).
PREVIEW_BOX: str = "Preview"

# ◀ Back and Forward ▶, on the Preview's page bar: what it showed
# (`T.ge~4` #o29-#o40).
BACK: str = tree_preview.BACK
FORWARD: str = tree_preview.FORWARD
PREVIEW_TIP: str = (
    "Show the node clicked in a preview tab beside the tree, with ◀ Back "
    "and Forward ▶"
)

# [Next Hit], the search's next hit (`T.d~8` #S4), and how long typing
# pauses before the pages are searched.
# Named for what they step through (`T.ge~4` #o45).
NEXT_HIT: str = "Next Hit"
PREV_HIT: str = "Prev Hit"
SEARCH_PAUSE_MS: int = 300


# The browser's tab keys (`T.g~6` #b06).
NEXT_TAB_KEY: str = "Ctrl+Tab"
PREVIOUS_TAB_KEY: str = "Ctrl+Shift+Tab"
CLOSE_TAB_KEY: str = "Ctrl+W"


# Function `make_application()`:
def make_application(*, headless: bool) -> QApplication:
    """Make the one `QApplication`, or return the one already made.

    Arguments:
    * `headless` (`bool`): True to draw offscreen
      (`prompt.use_headless()`).

    Returns:
    * (`QApplication`): The application.
    """
    if headless:
        prompt.use_headless()
    existing: object = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    return QApplication(sys.argv[:1])


# Function `redraw_windows()`:
def redraw_windows() -> None:
    """Draw every open window again, in the scheme now in use (#24).

    Only `WINDOWS`: a closed window is still a top level widget until
    it is deleted, and redrawing it fails "That window is closed."
    (#b59).
    """
    top: Window
    for top in WINDOWS:
        top.tree.version = -1
        top.redraw()
        panel: Panel
        for panel in top.panels:
            panel.restyle()

        # Each page read again: its `<picture>` blocks show the new
        # scheme's drawings (`T.ge~4` #s38).
        browser: DocBrowser
        for browser in top.findChildren(DocBrowser):
            if browser.source().isLocalFile():
                browser.read_again()


# Function `add_root_label()`:
def add_root_label() -> str:
    """Return the label of the button that makes an empty tree of the
    user's own (`T.d~8` #S11c), in the application's word (#j90).

    Returns:
    * (`str`): E.g. "Add Shop".
    """
    return f"Add {application.current().root_word().title()}"


# Class `PaneFocus`:
class PaneFocus(QObject):
    """Watch every press and focus change: the pane (tree or panel)
    it lands in gives its tab the focus, highlighted at once (#b57).

    A press is seen here before the widget under the pointer takes
    it, so fields, buttons and the outline editor count too.
    """

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Focus the tab of the pane a press or the focus lands in.

        Arguments:
        * `watched` (`QObject`): The object the event is for.
        * `event` (`QEvent`): Any event; only presses and focus-ins
          matter.

        Returns:
        * (`bool`): False, so the event goes on as before.
        """
        if (
            user_chose(event)
            and isinstance(watched, QWidget)
            and watched.isWidgetType()
        ):
            top: QWidget = watched.window()
            if isinstance(top, Window) and top in WINDOWS:
                top.focus_pane(watched)
        return False


# Class `PaneWatcher`:
class PaneWatcher(QObject):
    """Start a window's line-up timer whenever a pane or its splitter
    moves, resizes, shows or hides (#b58).

    Attributes:
    * `timer` (`QTimer`): The window's `line_up_timer`.
    """

    def __init__(self, parent: QObject, timer: QTimer) -> None:
        """Watch for the window.

        Arguments:
        * `parent` (`QObject`): The window, which owns it.
        * `timer` (`QTimer`): Its line-up timer.
        """
        super().__init__(parent)
        self.timer: QTimer = timer

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Start the timer on a move, resize, show or hide.

        Arguments:
        * `watched` (`QObject`): A pane or the splitter (unused).
        * `event` (`QEvent`): Any event.

        Returns:
        * (`bool`): False, so the event goes on.
        """
        del watched
        if event.type() in PANE_CHANGES:
            self.timer.start()
        return False


# The events after which the tabs are lined up again (#b58).
PANE_CHANGES: frozenset[QEvent.Type] = frozenset(
    (
        QEvent.Type.Move,
        QEvent.Type.Resize,
        QEvent.Type.Show,
        QEvent.Type.Hide,
    )
)


# The focus changes the user makes from the keyboard: a window made
# active again, or a widget refocused by the program, is not the user
# choosing a pane (#b57).
USER_FOCUS: frozenset[Qt.FocusReason] = frozenset(
    (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
)


# Function `user_chose()`:
def user_chose(event: QEvent) -> bool:
    """Tell whether an event is the user choosing where to work: a
    press, or a focus change from the keyboard (#b57).

    Arguments:
    * `event` (`QEvent`): Any event.

    Returns:
    * (`bool`): True for a press or a Tab/Shift+Tab focus-in.
    """
    if event.type() == QEvent.Type.MouseButtonPress:
        return True
    return (
        isinstance(event, QFocusEvent)
        and event.type() == QEvent.Type.FocusIn
        and event.reason() in USER_FOCUS
    )


# The one `PaneFocus`, installed on the application by the first
# window (#b57).
PANE_FOCUS: list[PaneFocus] = []


# Function `watch_pane_focus()`:
def watch_pane_focus() -> None:
    """Install the one `PaneFocus` on the application, once."""
    qt_application: object = QApplication.instance()
    if PANE_FOCUS or not isinstance(qt_application, QApplication):
        return
    PANE_FOCUS.append(PaneFocus(qt_application))
    qt_application.installEventFilter(PANE_FOCUS[0])


# Function `delete_windows()`:
def delete_windows() -> None:
    """Close and delete every top level widget, now.

    A widget whose signals are connected to its own methods is kept
    alive by them until Python exits; PySide then deletes what is
    left in no safe order, and with many widgets left (as the tests
    leave) that can crash Python after everything has passed.  Called
    before that (`atexit`), this deletes them in Qt's own order.
    """
    qt_application: object = QApplication.instance()
    if not isinstance(qt_application, QApplication):
        return
    top: QWidget
    for top in qt_application.topLevelWidgets():
        top.close()
        top.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


# Function `new_panel()`:
def new_panel(number: int) -> Panel:
    """Return a new panel: the application's kind (`make_panel()`,
    #j79f, #j88), else a plain one.

    Arguments:
    * `number` (`int`): Its number (from 1), until it shows an item.

    Returns:
    * (`Panel`): The panel.
    """
    made: object = application.current().make_panel(number)
    return made if isinstance(made, Panel) else Panel(number)


# Function `open_mcp()`:
def open_mcp(mcp_port: int) -> bool:
    """Serve MCP, its calls run on Qt's main thread (#577).

    Arguments:
    * `mcp_port` (`int`): The port.

    Returns:
    * (`bool`): False when the port could not be opened.
    """
    # The MCP server is imported only when it is asked for.
    # pylint: disable=import-outside-toplevel
    from ..exposed import qt_runner, server

    # pylint: enable=import-outside-toplevel
    # Importing it registers its functions; by name, since it
    # imports this module (no cycle at load time).
    importlib.import_module(f"{__package__}.window_exposed")

    # Opened first by the application's main module (#a48): its calls go to
    # Qt; else (a test calling `run()`) opened here.
    from .. import early  # pylint: disable=import-outside-toplevel

    if early.EARLY is not None:
        early.EARLY.ready(qt_runner.QtRunner())
    else:
        try:
            server.serve(mcp_port, server.Server(qt_runner.QtRunner()))
        except OSError as error:
            print(f"Can not open port {mcp_port}: {error}", file=sys.stderr)
            return False
        print(f"MCP on http://127.0.0.1:{mcp_port}{server.PATH}", flush=True)
    return True


# Function `open_pages()`:
def open_pages(*, headless: bool) -> None:
    """Open the pages' port, so that a browser's bookmarks and open
    tabs work as soon as the GUI runs (`T.d~3` #S4); without one the
    GUI goes on.  Headless, no one watches: no editors are started, no
    browser (#j92).

    Arguments:
    * `headless` (`bool`): True when it draws offscreen.
    """
    if headless:
        launches.block()
        return
    try:
        print(f"Pages on {doc_server.running().url}/", flush=True)
    except OSError as error:
        print(f"No pages in a browser: {error}", file=sys.stderr)


# Function `layout_kept()`:
def layout_kept(model: App) -> str:
    """Return the layout file's text the GUI starts from.

    Arguments:
    * `model` (`App`): What every window shows.

    Returns:
    * (`str`): The text; "" when no layout is kept.
    """
    if not model.keep_layout or model.shop is None:
        return ""
    kept: Path = layout_path(model.shop)
    return kept.read_text(encoding="utf-8") if kept.is_file() else ""


# Function `run()`:
def run(
    model: App,
    *,
    headless: bool,
    mcp_port: int,
    makers: "MachineMakers | None" = None,
    first_panel: "FirstPanel | None" = None,
) -> int:
    """Show the first window, and run Qt until the last one closes.

    Arguments:
    * `model` (`App`): What every window shows.
    * `headless` (`bool`): True to draw offscreen.
    * `mcp_port` (`int`): The MCP port, or 0 for none.
    * `first_panel` (`FirstPanel | None`): What the first panel
      opens (`outline_panel.OutlinePanel`: an outline, a tutorial, a
      recording, #S5); it may stop at once (a tutorial checked
      headless), and it finishes once Qt does.
    * `makers` (`MachineMakers | None`): What makes machines'
      controls (their HMIs): the first window's, once Qt is up (step
      5, #53), and any the user opens later (#607).

    Returns:
    * (`int`): Qt's exit code, 0 normally, or 1 when the port can
      not be opened.
    """
    qt_application: QApplication = make_application(headless=headless)
    open_pages(headless=headless)
    CONNECT.clear()
    WAITING.clear()
    if makers is not None:
        CONNECT.append(makers.connect)
    theme.follow(qt_application, redraw_windows)
    first: Window = Window(model)
    first.show()
    watcher: TreeWatcher = TreeWatcher(model)
    # Driven over MCP, the first machine waits for `open_shop` (#718).
    if makers is not None and makers.first is not None and mcp_port:
        WAITING.append(makers.first)
    elif makers is not None and makers.first is not None:
        control: MachineControl | None = makers.first("")
        if control is not None:
            first.connect_machine(control)
    layout: str = layout_kept(model)
    with gui_recorder.quiet():
        restore_layout(first)
    # Shown runs are recorded, for now only the developer's; headless
    # ones are tests (#b94, #c01).
    if not headless and getpass.getuser() == RECORDING_USER:
        begin_recording(model, layout)
    stopper: Stopper = Stopper()

    # The root page from the start, unless the first panel is an
    # editor (`T.d~8` #955).
    if first_panel is None:
        first.show_root()

    # From a source checkout, which pages to show (`T.d~8` #e17).

    # The first panel's editor (#S5); a tutorial checked headless stops.
    if first_panel is not None:
        checked: int | None = first_panel.open(first)
        if checked is not None:
            model.forget(watcher.follow)
            return checked

    # MCP, if asked for: each call runs on Qt's main thread (#577).
    if mcp_port and not open_mcp(mcp_port):
        return 1

    # Followed shops not in the cache, fetched behind the GUI (#a46).
    fetcher: Fetcher = Fetcher(model)
    if model.fetch_at_start:
        fetcher.start()

    # The shops one's shops list, not yet followed or refused: asked
    # in the tree, at every start until answered (`T.was~7` #w69,
    # #w71: in every application).
    QTimer.singleShot(0, first.ask_undecided)

    # Until the last window closes, with the trees watched.
    status: int = int(qt_application.exec())
    model.forget(watcher.follow)
    del stopper
    if first_panel is not None:
        first_panel.finish()
    return status


# Class `MachineMakers`:
@dataclass(frozen=True, slots=True)
class MachineMakers:
    """What makes machines' controls, by machine name ("" for the
    program's machine); each reports its own failure and gives `None`.

    Constructor:
    * `MachineMakers(first, connect)`

    Attributes:
    * `first` (`Callable[[str], MachineControl | None] | None`): The
      first window's machine (`--program`, `--hmi`), if any.
    * `connect` (`Callable[[str], MachineControl | None]`): A machine
      the user opens that is not connected (#607).
    """

    # Constructor arguments:
    first: Callable[[str], MachineControl | None] | None = field(init=True)
    connect: Callable[[str], MachineControl | None] = field(init=True)


# Class `FirstPanel`:
class FirstPanel(Protocol):
    """What `run()` opens in the first panel, and finishes after Qt."""

    def open(self, top: "Window") -> int | None:
        """Open it in `top`'s current panel.

        Arguments:
        * `top` (`Window`): The window.

        Returns:
        * (`int | None`): An exit status to stop with, or `None`.
        """

    def finish(self) -> None:
        """Finish, once Qt has stopped."""


# Function `close_rows()`:
def close_rows() -> None:
    """Close every row ([Exit], #184), the newest first."""
    top: Window
    for top in reversed(list(WINDOWS)):
        top.close()


# Function `restore_layout()`:
def restore_layout(first: "Window") -> None:
    """Bring back the layout kept for the shop, if any (#186, #187).

    Arguments:
    * `first` (`Window`): The first row, made at start; the others
      are made here.
    """
    model: App = first.model
    if not model.keep_layout or model.shop is None:
        return
    rows: list[dict[str, object]] = read_layout(model.shop)
    index: int
    row: dict[str, object]
    for index, row in enumerate(rows):
        top: Window = first if index == 0 else Window(model)
        top.restore(row)
        top.show()


# True while [Undo] or [Redo] puts tabs back: nothing is recorded.
PUTTING: list[bool] = [False]


# Function `put_tabs()`:
def put_tabs(model: App, kept: object) -> None:
    """Put every window's tabs back as [Undo] or [Redo] kept them
    (#b54): windows made or closed to match (never one whose machine
    runs, nor moved or resized: the desktop places a new one), panels
    moved with their tabs, others shown afresh.

    Arguments:
    * `model` (`App`): The model every window shows.
    * `kept` (`object`): A `Snapshot` from `Tabs.snapshot()`.
    """
    # As many windows as were kept.
    if not isinstance(kept, tuple):
        return
    snapshot: Snapshot = kept
    PUTTING[0] = True
    quieted: contextlib.ExitStack = contextlib.ExitStack()
    quieted.enter_context(gui_recorder.quiet())
    try:
        while len(WINDOWS) < len(snapshot):
            Window(model).show()

        # Panels go to the window their tab is in, before any window
        # closes (its panels would go with it).
        top: Window
        for top, (tabs, _focus) in zip(WINDOWS, snapshot, strict=False):
            node: str
            for node, _eye in tabs:
                holder: Window | None = next(
                    (other for other in WINDOWS if node in other.tab_panels),
                    None,
                )
                if holder is not None and holder is not top:
                    holder.hand_over(node, top)
        for extra in list(reversed(WINDOWS))[: len(WINDOWS) - len(snapshot)]:
            if not extra.busy():
                extra.close()
        set_tabs(snapshot)
    finally:
        PUTTING[0] = False
        quieted.close()


# Function `selection_now()`:
def selection_now() -> list[str]:
    """Return the nodes selected, in the order chosen (`T.d~8` #i91).

    Returns:
    * (`list[str]`): A copy of `SELECTION`.
    """
    return list(SELECTION)


# Function `show_selection()`:
def show_selection() -> None:
    """Show the selection in every window: tabs' and rows' circles,
    the top line's count."""
    top: Window
    for top in WINDOWS:
        top.draw_bar()
        top.show_selected()


# Function `clear_selection()`:
def clear_selection() -> None:
    """Clear the selection ([✕], Escape, a drop, `T.d~8` #i93)."""
    if SELECTION:
        SELECTION.clear()
        show_selection()


# Function `set_tabs()`:
def set_tabs(snapshot: Snapshot) -> None:
    """Give each window the tabs kept for it, and let its panels
    follow.

    Arguments:
    * `snapshot` (`Snapshot`): Every window's tabs and focus.
    """
    top: Window
    for top, (tabs, focus) in zip(WINDOWS, snapshot, strict=False):
        top.tab_holder.tabs = [Tab(node, eye) for node, eye in tabs]
        top.tab_holder.focus = min(focus, len(tabs) - 1)
        top.tab_holder.keep_shown()
    for top in WINDOWS:
        top.show_tabs()


# Function `machine_controls()`:
def machine_controls() -> list[MachineControl]:
    """Return every machine connected, in every window (#134).

    Returns:
    * (`list[MachineControl]`): Their controls, window by window.
    """
    return [machine for top in WINDOWS for machine in top.machines]


# Class `Stopper`:
class Stopper(QObject):
    """Closes the GUI on a `SIGTERM` or `SIGINT`, never mid-cut (#56).

    The signal stops every machine at once; the windows close once
    each is stopped with its spindle off.  Python sees a signal only
    when Python runs, so a timer looks every `STOP_MS`.

    Attributes:
    * `asked` (`bool`): True once a signal has come.
    * `timer` (`QTimer`): Looks for it.
    """

    def __init__(self) -> None:
        """Catch the signals, and start looking."""
        super().__init__()
        self.asked: bool = False
        signal.signal(signal.SIGTERM, self.catch)
        signal.signal(signal.SIGINT, self.catch)
        self.timer: QTimer = QTimer(self)
        self.timer.setInterval(STOP_MS)
        self.timer.timeout.connect(self.look)
        self.timer.start()

    def catch(self, _number: int, _frame: FrameType | None) -> None:
        """Note the signal, and stop the machines at once.

        Arguments:
        * `_number` (`int`): The signal (ignored).
        * `_frame` (`FrameType | None`): Where Python was (ignored).
        """
        self.asked = True
        top: Window
        for top in WINDOWS:
            machine: MachineControl
            for machine in top.machines:
                if machine.busy():
                    machine.stop()

    def look(self) -> None:
        """Close every window, once asked and nothing is busy."""
        if self.asked and not any(top.busy() for top in WINDOWS):
            close_all()


# Class `Window`:
# A window holds a widget for each thing it shows, and a method for
# each button and each thing it follows.
# The recorded methods' arguments and results.
P = ParamSpec("P")
R = TypeVar("R")


# Function `recorded()`:
def recorded(
    call: Call,
) -> Callable[
    [Callable[Concatenate["Window", P], R]],
    Callable[Concatenate["Window", P], R],
]:
    """Return a decorator recording a window's method as the MCP call
    that does the same (`T.g~6` #b94).

    Arguments:
    * `call` (`Call`): The MCP call.

    Returns:
    * (`Callable[...]`): The decorator.
    """

    def wrap(
        method: Callable[Concatenate["Window", P], R],
    ) -> Callable[Concatenate["Window", P], R]:
        """Wrap the method."""

        def recording(
            self: "Window", /, *args: P.args, **kwargs: P.kwargs
        ) -> R:
            """Record the call, then make it."""

            def arguments() -> dict[str, object]:
                """Return the MCP call's arguments, before the action."""
                return self.recorded_arguments(call, tuple(args))

            with gui_recorder.step(call, arguments):
                return method(self, *args, **kwargs)

        functools.update_wrapper(recording, method)
        return recording

    return wrap


# Function `problems_now()`:
def problems_now() -> list[str]:
    """Say where any window's tabs and regions disagree (#b93).

    Returns:
    * (`list[str]`): Each disagreement, with its window's number.
    """
    return [
        f"window {number}: {problem}"
        for number, top in enumerate(WINDOWS)
        for problem in measure.problems(top)
    ]


# Function `begin_recording()`:
def begin_recording(model: App, layout: str) -> None:
    """Record this run of the GUI (`T.g~6` #b94), saying where.

    Arguments:
    * `model` (`App`): What every window shows.
    * `layout` (`str`): The layout file's text it started from.
    """
    # Imported here: it imports this module.
    # pylint: disable-next=import-outside-toplevel,cyclic-import
    from . import state

    path: Path = gui_recorder.begin(
        layout,
        problems_now,
        shop=model.shop,
        look=state.gather,
        focused=state.focused_area,
        roots={name: str(top) for name, top in model.layer_roots().items()},
    )
    recorded_actions.watch(WINDOWS)  # Presses in panels and forms.
    print(f"Recording the GUI in {path}", file=sys.stderr)


# Why a node is shown whatever the view hides (`T.g~6` #k35).
FOCUSED: str = "its tab is focused"
IMPORTANT: str = "it has an Important issue"


# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class Window(QWidget):
    """One window of the GUI.

    Attributes:
    * `model` (`App`): What every window shows.
    * `controls` (`set[str]`): The machines this window controls.
    * `buttons` (`dict[str, QPushButton]`): The top line's buttons,
      by label (for the command port's `press`).
    * `message_label` (`MessageLine`): The latest message, shortened
      in the middle, in full in its tooltip (#b42).
    * `panels` (`list[Panel]`): The panels, left to right, one per
      tab but the tree's (#G12).
    * `machines` (`list[MachineControl]`): The machines connected to
      this window, each shown in a panel only once it is clicked
      (#135).
    * `splitter` (`QSplitter`): The tree, then the panels.
    * `tree` (`TreeView`): The shop's and the design's files.
    * `tree_pane` (`QWidget`): The tree, shown by its tab's eye
      (#G12).
    * `preview_pane` (`PreviewPane`): The preview tab: its page bar
      above `preview` (`T.ge~4` #o43a).
    * `preview` (`TreePreview`): The preview tab's view, shown while
      Preview is ticked (`T.d~8` #i42).
    * `preview_box` (`QCheckBox`): "Preview" on the tree's line.
    * `view_history` (`ViewHistory`): What the Preview showed, for
      ◀ Back and Forward ▶ (`T.ge~4` #o29).
    * `stepping` (`bool`): True while Back or Forward shows a step
      (no new step is added).
    * `undo_bar` (`UndoBar`): [Undo] [Redo] and what [Undo] would
      undo (#G1).
    * `anchor` (`str`): The path of the item last clicked, under which
      [Prev New] and [Next New] walk (#G6).
    * `walking` (`bool`): True while [Prev New] or [Next New] shows an
      item, which keeps the anchor.
    * `current` (`int`): The current panel's index (#122).
    * `wanted` (`list[int]`): The splitter's sizes `fit_width()`
      wants once the window has its new width, or empty.
    * `machine_timer` (`QTimer`): Keeps [Stop All] and the machine
      tabs' bars up to date.
    * `blink` (`bool`): Which half of a blink it is (a waiting
      machine's bar).
    * `tab_bar` (`TabBar`): The window's tabs (`T.g~6` #G12), drawn
      from `tab_holder`.
    * `tab_holder` (`TabWindow`): Its tabs in `model.tabs`.
    * `tab_panels` (`dict[str, Panel]`): Each tab's panel, by its
      node (#G12).
    * `running_tabs` (`frozenset[str]`): The tabs whose machines ran
      when the bar was last drawn (#b07).
    * `tab_problems` (`list[str]`): Why a click may not close each tab,
      "" when it may, as last drawn (`T.g~6` #g48).
    * `line_up_timer` (`QTimer`): Lines the tabs up over the panes
      (`line_up_tabs()`) once Qt has placed them (#b58).
    * `pane_watcher` (`PaneWatcher`): Starts `line_up_timer` when a
      pane or the splitter moves, resizes, shows or hides (#b58).
    * `selected` (`set[str]`): The tabs whose circles are selected
      (#c19); only one window has any (#c27).
    * `search` (`SearchRow`): The search over the pages, above the
      tree (`T.d~8` #S4).
    * `editor_problem` (`Signal`): Carries what went wrong sending a
      page to Emacs, from its thread to Qt's (`T.d~8` #f49).
    * `catalog` (`Catalog`): Every view, filter and mark (`T.g~6`
      #S5).
    * `view` (`str`): The active view's name, kept with the layout.
    * `view_orders` (`dict[str, list[str]]`): Each view's filters in
      this window's order, where it was changed by a drag.
    * `filters_off` (`dict[str, set[str]]`): Each view's filters left
      out in this window.
    * `marks_on` (`set[str]`): The marks on in this window (#k59).
    * `show_important` (`bool`): Whether nodes with Important issues
      are shown whatever the view hides (#k35).
    * `tree_views` (`tuple[str, ...] | None`): What the tree was last
      filled for (`view_key()`); `None` before.
    * `hidden_by` (`dict[Path, str]`): Each node the view hides, and
      the filter hiding it, "" for none (#j13).
    * `marks_to` (`dict[Path, Path]`): Each node the view hides, and
      the shown node carrying its marks (#j14).
    * `looks` (`dict[Path, Look]`): How the marks show each node they
      pick, and why (#k59).
    * `reasons` (`dict[Path, str]`): Why the view shows or hides each
      node, for its tooltip.
    * `focus_kept` (`bool`): Whether the focused tab's node is shown
      only because it is focused (`Filtered.revealed_only`).
    """

    # The search over the pages, made with the tree's pane (#S4).
    search: SearchRow

    # What went wrong sending a page to Emacs, from its thread (#f49).
    editor_problem: Signal = Signal(str)

    # Every attribute is made here (pylint's W0201), so the statements
    # outnumber pylint's 50.
    def __init__(  # pylint: disable=too-many-statements
        self,
        model: App,
        controls: set[str] | None = None,
        *,
        holder: TabWindow | None = None,
    ) -> None:
        """Make a window (a PanelRow, #184), and show what it shows.

        Arguments:
        * `model` (`App`): What every window shows.
        * `controls` (`set[str] | None`): The machines this window
          controls, if any.
        * `holder` (`TabWindow | None`): Its tabs, already in
          `model.tabs` (a tab dropped on the desktop, #G13); `None`
          for a new window holding only its tree tab.
        """
        super().__init__()
        self.model: App = model
        self.controls: set[str] = set() if controls is None else controls
        self.buttons: dict[str, QPushButton] = {}
        self.resize(WIDTH, HEIGHT)

        # The views, filters and marks; Tidy active, the marks on at
        # first on (`T.g~6` #S5); a bad file is said.
        self.catalog: Catalog = Catalog()
        try:
            self.catalog = read_catalog()
        except FilterError as error:
            model.say(str(error), problem=True)
        self.view: str = (
            FIRST_VIEW
            if self.catalog.view(FIRST_VIEW) is not None
            else next((each.name for each in self.catalog.views), "")
        )
        self.view_orders: dict[str, list[str]] = {}
        self.filters_off: dict[str, set[str]] = {}
        self.marks_on: set[str] = {
            each.name for each in self.catalog.marks if each.on_at_first
        }
        self.show_important: bool = True
        self.tree_views: tuple[str, ...] | None = None
        self.hidden_by: dict[Path, str] = {}
        self.marks_to: dict[Path, Path] = {}
        self.looks: dict[Path, Look] = {}
        self.reasons: dict[Path, str] = {}
        self.focus_kept: bool = False

        # A failed send to Emacs, said on Qt's thread (#f49).
        self.editor_problem.connect(
            self.say_problem, Qt.ConnectionType.QueuedConnection
        )

        # The top line, left to right.
        top: QHBoxLayout = QHBoxLayout()
        self.add_button(top, "Stop All", self.stop_all)
        # The message, or the hover text of what the pointer rests on
        # (`T.d~3` #w02), shortened in the middle, in full in its
        # pop-up, with twice the Undo line's room (#b42).
        self.message_label: MessageLine = MessageLine()
        hover_text.watch()
        top.addWidget(self.message_label, 2)
        # [Add Shop] and [Add Source] are on the [Sources] sub-tab
        # (`T.was~7` #w79; `make_sub_tabs()`).
        # "N selected ✕", while anything is (`T.d~8` #i93).
        self.selection_label: QLabel = QLabel()
        top.addWidget(self.selection_label)
        self.add_button(top, CLEAR_SELECTION, clear_selection)
        self.buttons[CLEAR_SELECTION].setToolTip(
            "Clear the selection (Escape)"
        )
        self.add_button(top, EXIT, self.exit_program)
        self.explain_top_line()

        # The tree on the left, then the panels; the first is current.
        self.splitter: QSplitter = splitter(Qt.Orientation.Horizontal)
        self.anchor: str = ""
        self.walking: bool = False
        self.tree: TreeView = TreeView()
        # Each sub-tab's scroll position, kept as it is left and in the
        # layout, and the sub-tab shown (`T.was~7` #w78, #w84).
        self.scrolls: dict[str, int] = {}
        self.shown_tab: str = str(WorkspaceTab.TREE)
        self.preview: TreePreview = TreePreview()
        self.preview_pane: PreviewPane = PreviewPane(self.preview)
        # [Undo] [Redo] on the top line, after [Stop All], so that
        # hiding the tree never hides them (#b16).
        self.undo_bar: UndoBar = UndoBar(
            model.history, self.show_undone, one_line=True
        )
        self.undo_bar.setMinimumWidth(UNDO_WIDTH)
        self.undo_bar.undo_button.pressed.connect(self.undo_pressed)
        self.undo_bar.redo_button.pressed.connect(self.redo_pressed)
        top.insertWidget(1, self.undo_bar, 1)
        model.history.focus = self.focus
        # The tabs are lined up over the panes once Qt has placed
        # them (#b58).
        self.line_up_timer: QTimer = self.make_line_up()
        self.pane_watcher: PaneWatcher = PaneWatcher(self, self.line_up_timer)
        self.tree_pane: QWidget = self.make_tree_pane()
        self.splitter.addWidget(self.tree_pane)
        self.panels: list[Panel] = []
        self.machines: list[MachineControl] = []
        self.current: int = 0
        self.wanted: list[int] = []
        self.tab_panels: dict[str, Panel] = {}

        # Its tabs, kept in `model.tabs` at its place in `WINDOWS`
        # (#G11, #G12).
        first_window: bool = not model.tabs.windows
        model.history.put_layout = functools.partial(put_tabs, model)
        self.tab_holder: TabWindow = (
            model.tabs.windows[model.tabs.new_window()]
            if holder is None
            else holder
        )
        self.tab_bar: TabBar = self.make_tab_bar()

        # The bands, top to bottom.
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.tab_bar)
        layout.addWidget(self.splitter, 1)

        # [Stop All] follows the machines, which change on their own.
        self.blink: bool = False
        self.machine_timer: QTimer = self.watch_machines()

        # Redraw whenever the model changes, starting now; the first
        # window opens on the root's tab, with the guide (#139, #955).
        model.listen(self.redraw)
        self.redraw()
        WINDOWS.append(self)
        if first_window:
            self.open_start_page()
            self.first_sub_tab()
        self.show_tabs()
        tree_width: int = int(WIDTH * TREE_MOST)
        self.splitter.setSizes(
            [tree_width] + [WIDTH - tree_width] * len(self.panels)
        )

    def sub_tab(self) -> WorkspaceTab:
        """Return the workspace tab's open sub-tab (`T.was~7` #w75).

        Returns:
        * (`WorkspaceTab`): It.
        """
        return WorkspaceTab(self.sub_tabs.focused())

    def sub_tab_shown(self, name: str, *, keep_left: bool = True) -> None:
        """Show a sub-tab's page: its section of the tree alone, or the
        preferences (`T.was~7` #w75, #w82).

        Arguments:
        * `name` (`str`): The sub-tab's name.
        * `keep_left` (`bool`): True to keep the place of the page left
          (#w78); False when a layout gave the places.
        """
        if keep_left:
            self.scrolls[self.shown_tab] = (
                self.tree.verticalScrollBar().value()
            )
        self.shown_tab = name
        section: Path | None = tab_section(WorkspaceTab(name))
        self.tree_controls.setVisible(name == WorkspaceTab.TREE)
        self.sources_controls.setVisible(name == WorkspaceTab.SOURCES)
        self.tree.setVisible(section is not None)
        self.preferences_page.setVisible(section is None)
        if section is None:
            self.editor_field.setText(self.editor_command())
        if section is not None:
            self.tree.show_section(section)
            self.tree.doItemsLayout()
            self.tree.verticalScrollBar().setValue(self.scrolls.get(name, 0))

    def open_sub_tab(self, name: str) -> None:
        """Open a sub-tab as a layout or the start asks, not a click:
        nothing recorded (`T.was~7` #w78, #w80).

        Arguments:
        * `name` (`str`): The sub-tab's name; an unknown one is
          skipped quietly (an older layout's).
        """
        if name not in self.sub_tabs.strip.names:
            return
        self.sub_tabs.strip.focus = self.sub_tabs.strip.names.index(name)
        self.sub_tabs.redraw()
        self.sub_tab_shown(name, keep_left=False)

    def first_sub_tab(self) -> None:
        """With no layout kept, open [Sources] when a source waits for
        [Follow] or is missing, else stay on [Tree] (`T.was~7` #w80)."""
        if self.model.missing or self.model.undecided():
            self.open_sub_tab(WorkspaceTab.SOURCES)

    def open_start_page(self) -> None:
        """Open the Guide's tab with the guide, at every start while the
        Guide is switched on (#139, #955, `T.d~8` #i23).  In the
        Documentation view (a first start's), "Preview" is ticked and
        the Guide's front page shown in it, the application's own
        (`T.ge~4` #o08b, #o10), else `layeredtree`'s guide (#m92); a
        layout kept for the shop, restored after, brings back the
        user's own choice."""
        front: str = next(
            (
                each
                for each in (str(ROOT_PATH), str(GUIDE))
                if each in self.tree.nodes
            ),
            "",
        )
        if self.view == DOCUMENTATION and front:
            self.model.tabs.set_preview(self.tab_number(), shown=True)
            with gui_recorder.quiet():
                self.preview_click(front)
        elif str(ROOT_PATH) in self.tree.nodes and layer_shown("guide"):
            self.click_node(str(ROOT_PATH))
            self.panels[0].show_guide(self.guide_text())

    def explain_top_line(self) -> None:
        """Give the top line's short buttons tooltips and room (#197).

        [Stop All] gets room for its bold, boxed look while a machine
        runs (#199): `show_stop_all()`'s padding and border.
        """
        self.buttons[EXIT].setToolTip("Stop and close every window")
        stop: QPushButton = self.buttons["Stop All"]
        bold: QFont = QFont(stop.font())
        bold.setBold(True)
        stop.setMaximumWidth(
            QFontMetrics(bold).horizontalAdvance("Stop All") + STOP_ROOM
        )

    def add_button(
        self,
        line: QHBoxLayout,
        label: str,
        action: Callable[[], object],
        index: int = -1,
    ) -> None:
        """Add a button to the top line, as wide as its text (#196).

        Arguments:
        * `line` (`QHBoxLayout`): The top line.
        * `label` (`str`): The button's label.
        * `action` (`Callable[[], object]`): What a press calls.
        * `index` (`int`): Where in the line it goes (-1: last).
        """
        button: QPushButton = QPushButton(label)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(action)
        narrow(button)
        line.insertWidget(index, button)
        self.buttons[label] = button

    def redraw(self) -> None:
        """Show what the model holds now."""
        model: App = self.model
        self.setWindowTitle(model.title())
        latest: Message = model.latest()
        self.message_label.say(latest.text, problem=latest.problem)
        self.show_stop_all()
        self.show_preferences()
        self.undo_bar.show_history()

        # The tree, when it was read again, and the panels' items;
        # then the selected item's action row.
        if (
            self.tree.version != model.tree_version
            or self.tree_views != self.view_key()
        ):
            # The top nodes, filtered; their holder is never shown
            # (`T.d~8` #i03).
            roots: list[Node] = self.viewed_roots()
            first: bool = self.tree.version < 0
            self.tree.looks = self.looks
            self.tree.reasons = self.reasons
            self.tree.fill(roots, model.tree_version)
            self.tree_views = self.view_key()
            self.tree.show_issues(self.issue_counts())
            if self.search.field.text():
                self.run_search()  # The pages may have changed (#S4).
            if first:
                opened: QTreeWidgetItem | None = self.tree.item_at_path(
                    ROOT_PATH
                )
                if opened is not None:
                    opened.setExpanded(True)
                self.fit_tree()
            panel: Panel
            for panel in self.panels:
                if panel.node is not None:
                    node: Node | None = self.tree.nodes.get(
                        str(panel.node.path)
                    )
                    if node is not None:
                        panel.show_node(
                            node, application.current().units(model.shop)
                        )

            # The tabs follow their items: gone, back, renamed (#b12,
            # #b27).
            self.show_tabs()

        # Where a copy landed, shown once (`T.d~8` #D15).
        if self.tree.reveals.version != model.reveal_version:
            self.tree.reveals.version = model.reveal_version
            if model.revealed:
                self.tree.reveals.show(model.revealed)

        # The New buttons.
        self.show_new_buttons()

    def make_sub_tabs(self, layout: QVBoxLayout) -> None:
        """Make the workspace tab's sub-tabs, one open, [Tree] first
        (`T.was~7` #w75, #w76, #w80), each showing its section of the
        one tree alone, and the preferences' page.

        Arguments:
        * `layout` (`QVBoxLayout`): The tree's pane's layout.
        """
        self.sub_tabs: ModeTabs = ModeTabs(
            [str(each) for each in WorkspaceTab]
        )
        self.sub_tabs.strip.focus = list(WorkspaceTab).index(WorkspaceTab.TREE)
        self.sub_tabs.redraw()
        self.sub_tabs.on_change = self.sub_tab_shown
        layout.addWidget(self.sub_tabs)

        # [Sources]'s own buttons: [Add Shop], in the application's
        # word (`T.d~8` #i03, #j90), and [Add Source] (#i57), moved
        # from the top line (`T.was~7` #w79).
        self.sources_controls: QWidget = QWidget()
        row: QHBoxLayout = QHBoxLayout(self.sources_controls)
        row.setContentsMargins(0, 0, 0, 0)
        self.add_button(row, add_root_label(), self.add_shop)
        self.add_button(row, ADD_SOURCE, self.add_source_here)
        row.addStretch(1)
        self.sources_controls.hide()
        layout.addWidget(self.sources_controls)
        self.preferences_page: QWidget = self.make_preferences()

    def make_preferences(self) -> QWidget:
        """Return [Preferences]'s page (`T.was~7` #w75): the person's
        preferences, in every workspace, each written as it is left
        (no [Save]).

        Returns:
        * (`QWidget`): The page, hidden until its sub-tab opens.
        """
        page: QWidget = QWidget()
        form: QFormLayout = QFormLayout(page)
        form.setContentsMargins(4, 4, 4, 4)
        self.editor_field: QLineEdit = QLineEdit()
        self.editor_field.setToolTip(
            f"The command that edits pages and files; {FILE} stands for "
            "the file.  Left empty, [Edit] asks."
        )
        self.editor_field.editingFinished.connect(self.editor_typed)
        form.addRow("Editor:", self.editor_field)
        page.hide()
        return page

    def show_preferences(self) -> None:
        """Show the preferences as they are kept now, when their page is
        open ([Undo] may have put one back, `T.mi~2` #y23); one being
        typed is left alone."""
        if (
            not self.preferences_page.isHidden()
            and not self.editor_field.hasFocus()
        ):
            self.editor_field.setText(self.editor_command())

    def editor_typed(self) -> None:
        """Keep the editor command typed, when it changed (#w75)."""
        typed: str = self.editor_field.text().strip()
        if typed != self.editor_command():
            self.set_preference(EDITOR_PREFERENCE, typed)

    @recorded(Call.PREFERENCE_SET)
    def set_preference(self, name: str, value: str) -> None:
        """Change a preference, at once; [Undo] puts it back (`T.was~7`
        #w75; MCP's `preference_set`).

        Arguments:
        * `name` (`str`): Its name; only `editor` today.
        * `value` (`str`): Its new value.
        """
        if name != EDITOR_PREFERENCE or self.model.workspace is None:
            self.model.say(f"No preference `{name}` here.", problem=True)
            return
        file: Path = preferences_file(self.model.workspace)
        try:
            with self.model.history.action(f"set the {name}") as action:
                action.touch(file)
                write_preferences(
                    replace(read_preferences(file), editor=value), file
                )
        except (WorkspaceError, OSError) as error:
            self.model.say(f"Not kept: {error}", problem=True)
            return
        self.editor_field.setText(value)
        self.model.say(f"The {name} is now: {value or '(none: asked)'}")

    def make_tree_pane(self) -> QWidget:
        """Return the tree's pane, the tree's signals connected.

        Returns:
        * (`QWidget`): The pane, for the splitter's left.
        """
        self.tree.itemClicked.connect(self.tree_clicked)
        self.tree.itemExpanded.connect(self.tree_opened)
        self.tree.itemCollapsed.connect(self.tree_opened)
        self.tree.drop_problem = self.model.drops_problem
        self.tree.drop = self.copy_items
        self.tree.say_drop = functools.partial(self.model.say, problem=True)
        self.tree.open_doc = self.open_doc

        # The search over the pages (`T.d~8` #S4).
        self.search = SearchRow(self)
        self.make_search()
        pane: QWidget = QWidget()
        layout: QVBoxLayout = QVBoxLayout(pane)
        layout.setContentsMargins(0, 0, 0, 0)

        self.make_sub_tabs(layout)

        # The [Tree] sub-tab's own controls, shown only with it
        # (`T.was~7` #w83).
        self.tree_controls: QWidget = QWidget()
        controls: QVBoxLayout = QVBoxLayout(self.tree_controls)
        controls.setContentsMargins(0, 0, 0, 0)

        # [Prev New] [Next New] [Clear New] (#G6, #997).
        line: QHBoxLayout = QHBoxLayout()
        self.add_button(line, PREV_NEW, functools.partial(self.step_new, -1))
        self.add_button(line, NEXT_NEW, functools.partial(self.step_new, 1))
        self.add_button(line, CLEAR_NEW, self.clear_new)
        line.addStretch(1)

        # "Preview ☐" opens the preview tab (`T.d~8` #i42).
        self.preview_box: QCheckBox = QCheckBox(PREVIEW_BOX)
        self.preview_box.setToolTip(PREVIEW_TIP)
        self.preview_box.toggled.connect(self.preview_toggle)
        line.addWidget(self.preview_box)

        self.wire_preview_bar()
        controls.addLayout(line)

        # The search: one field, [Next Hit], the count (`T.d~8` #S4).
        found: QHBoxLayout = QHBoxLayout()
        found.addWidget(self.search.field, 1)
        self.add_button(found, PREV_HIT, self.prev_hit)
        self.add_button(found, NEXT_HIT, self.next_hit)
        found.addWidget(self.search.count)
        controls.addLayout(found)
        self.search.hidden.linkActivated.connect(self.untick_for_search)
        controls.addWidget(self.search.hidden)
        self.show_search()
        layout.addWidget(self.tree_controls)

        # No legend above the tree: "☑ Show in Tree" (#i63) puzzled
        # more than it told; each box's tooltip says it (#j61).
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.preferences_page, 1)
        self.tree.section = tab_section(WorkspaceTab.TREE)
        self.tree.on_switch = self.switch_layer
        self.tree.on_view = self.switch_box
        self.tree.on_rank = self.rank_filter

        # The preview tab's view shows the node clicked while Preview
        # is ticked (`T.d~8` #i78).
        self.preview.page_of = self.preview_page
        self.preview.file_of = self.preview_file
        self.preview.lines_of = self.issue_lines
        self.preview.follow_link = self.preview_link
        return pane

    def opened_now(self) -> tuple[str, ...]:
        """Return the tree's open branches, sorted.

        Returns:
        * (`tuple[str, ...]`): Their paths.
        """
        return tuple(sorted(self.tree.opened()))

    def view_now(self) -> ViewStep | None:
        """Return what the Preview shows now, as a step of its history
        (`T.ge~4` #o36): the node, the tree's open branches, the
        page's scroll spot.

        Returns:
        * (`ViewStep | None`): The step; `None` before any node.
        """
        if not self.preview.node:
            return None
        return ViewStep(
            self.preview.node,
            self.opened_now(),
            self.preview.page.verticalScrollBar().value(),
        )

    def draw_history(self) -> None:
        """Grey ◀ Back and Forward ▶ when there is nowhere to go,
        saying so (`T.ge~4` #o37); they leave with the Preview's tab
        (#o40), so need no word for it being off."""
        way: int
        button: QPushButton
        for way, button in (
            (-1, self.preview_pane.back),
            (1, self.preview_pane.forward),
        ):
            can: bool = self.view_history.can_go(way)
            button.setEnabled(can)
            word: str = "back" if way < 0 else "forward"
            key: str = "←" if way < 0 else "→"
            button.setToolTip(
                f"Go {word} to what the Preview showed (Alt+{key})"
                if can
                else f"Nothing to go {word} to"
            )

    def wire_preview_bar(self) -> None:
        """Wire the Preview's page bar: ◀ Back and Forward ▶, Alt+←
        and Alt+→ too, over what the Preview showed (`T.ge~4`
        #o29-#o40); its [Edit], [▶ Play] and messages as a page
        tab's; [Edit: KIND] opens a drawing's source in a tab beside
        it (#o65a, #o78)."""
        self.view_history: ViewHistory = ViewHistory()
        self.stepping: bool = False
        page_bar: PreviewPane = self.preview_pane
        page_bar.back.clicked.connect(self.preview_back)
        page_bar.forward.clicked.connect(self.preview_forward)
        QShortcut(QKeySequence("Alt+Left"), self, self.preview_back)
        QShortcut(QKeySequence("Alt+Right"), self, self.preview_forward)
        page_bar.edit.connect(self.edit_preview_page)
        page_bar.drawing.connect(self.open_after_focus)
        page_bar.play.connect(self.play_preview_page)
        page_bar.problem.connect(self.say_problem)
        page_bar.told.connect(self.say_told)

    def edit_preview_page(self, page: str) -> None:
        """Edit the Preview's page ([Edit] on its bar, `T.ge~4` #o41),
        as a page tab's [Edit] does.

        Arguments:
        * `page` (`str`): The page's path.
        """
        self.edit_page(Path(page))

    def play_preview_page(self, page: str) -> None:
        """Play the Preview's tutorial page ([▶ Play] on its bar).

        Arguments:
        * `page` (`str`): The page's path.
        """
        self.play_tutorial(Path(page))

    @recorded(Call.PREVIEW_BACK)
    def preview_back(self) -> None:
        """◀ Back: what the Preview showed before (`T.ge~4` #o29)."""
        self.preview_step(-1)

    @recorded(Call.PREVIEW_FORWARD)
    def preview_forward(self) -> None:
        """Forward ▶: what the Preview showed after (`T.ge~4` #o29)."""
        self.preview_step(1)

    def preview_step(self, way: int) -> None:
        """Show the Preview's step back or forward as it was: its node
        selected, the tree's branches opened as they were, the page at
        its scroll spot (`T.ge~4` #o33, #o36).  A step whose node is
        gone is skipped, the top line saying so.  Nothing is written:
        this is not [Undo].

        Arguments:
        * `way` (`int`): -1 for Back, 1 for Forward.
        """
        # Only while Preview is ticked (#o37).
        if self.tab_holder.preview_place() < 0:
            return
        step: ViewStep | None = self.view_history.go(way, self.view_now())
        gone: list[str] = []
        while step is not None and step.node not in self.tree.nodes:
            gone.append(Path(step.node).name)
            step = self.view_history.drop(way)
        if gone:
            self.model.say(f"Skipped, no longer shown: {', '.join(gone)}.")
        if step is None:
            self.draw_history()
            return

        # The view as it was.
        self.stepping = True
        try:
            self.tree.open_items(list(step.opened))
            with gui_recorder.quiet():
                self.preview_click(step.node)
        finally:
            self.stepping = False
        item: QTreeWidgetItem | None = self.tree.nodes_item(step.node)
        if item is not None:
            self.tree.setCurrentItem(item)
            self.tree.scrollToItem(item)
        self.preview.page.verticalScrollBar().setValue(step.scroll)
        self.draw_history()

    def preview_link(self, href: str) -> None:
        """Follow a link clicked in the Preview (`T.ge~4` #o28): a page
        that is a node's is shown as a click on that node would show
        it, the node selected in the tree; one that is no node's is
        shown all the same, the top line saying so; a web page opens
        in the browser.

        Arguments:
        * `href` (`str`): The link, resolved against the page.
        """
        # A web page: the desktop's browser.
        url: QUrl = QUrl(href)
        if not url.isLocalFile():
            if not launches.blocked(("open", href)):
                QDesktopServices.openUrl(url)
            return

        # A page: its node's, shown and selected; else the page alone.
        page: Path = Path(url.toLocalFile()).resolve()
        node: str = self.page_node(page)
        if not node:
            self.preview.show_page(page)
            self.model.say(f"{page.name} is in no source the view shows.")
            return
        self.preview_click(node)
        item: QTreeWidgetItem | None = self.tree.nodes_item(node)
        if item is not None:
            self.tree.setCurrentItem(item)
            self.tree.scrollToItem(item)
        if url.fragment():
            self.preview.page.scrollToAnchor(url.fragment())

    def page_node(self, page: Path) -> str:
        """Return the node of this window's tree whose page is a file,
        the first in the tree's order: a directory before its own
        `README.md`, which it stands for (`T.ge~4` #o28); a top
        section showing the page (`/(tree)`, `/(layers)`) only when
        no other node does, the page's own node chosen (#s50b).

        Arguments:
        * `page` (`Path`): The page, resolved.

        Returns:
        * (`str`): The node's path; "" for none.
        """
        found: list[str] = []
        path: str
        for path in self.tree.nodes:
            shown: Path | None = self.preview_page(path)
            if shown is not None and shown.resolve() == page:
                if Path(path) not in SECTIONS:
                    return path
                found.append(path)
        return found[0] if found else ""

    @recorded(Call.SELECT)
    def preview_click(self, node: str) -> None:
        """A node clicked while Preview is ticked: shown in the preview
        tab, its own tab not opened (`T.d~8` #i78); seen now.  Recorded
        as `select`, which clicks it again.

        Arguments:
        * `node` (`str`): The node's path.
        """
        left: ViewStep | None = self.view_now()
        self.preview.show_node(node)
        if not self.stepping:
            self.view_history.went(ViewStep(node, self.opened_now()), left)
            self.draw_history()
        shown: Node | None = self.tree.nodes.get(node)
        if shown is not None:
            self.model.history.focus = self.focus
            if not self.walking:
                self.anchor = node
            item: QTreeWidgetItem | None = self.tree.nodes_item(node)
            if self.model.look_at(shown) and item is not None:
                self.tree.relabel(item)
        self.draw_bar()
        self.show_new_buttons()

    @recorded(Call.PREVIEW_TOGGLE)
    def preview_toggle(self, on: bool) -> None:
        """Tick or untick "Preview ☐": the preview tab opens, glued
        right of the tree tab, or goes (`T.d~8` #i42, #i60).  Not an
        action: no [Undo] (#g88i).

        Arguments:
        * `on` (`bool`): True to open it.
        """
        if (self.tab_holder.preview_place() >= 0) == on:
            return
        self.model.tabs.set_preview(self.tab_number(), shown=on)
        if on:
            self.preview.show_node(self.preview.node)
        self.show_tabs()
        self.draw_history()

    def preview_page(self, node: str) -> Path | None:
        """Return the page the preview tab shows for a node: a page
        itself, else its `README.md` (`T.g~6` #g88r, #g88v).

        Arguments:
        * `node` (`str`): The node's path.

        Returns:
        * (`Path | None`): The page; `None` for none.
        """
        shown: Node | None = self.tree.nodes.get(node)
        if shown is None:
            return None
        if shown.kind == DOCUMENT and shown.path.suffix == ".md":
            return shown.path
        return own_page(shown)

    def preview_file(self, node: str) -> Path | None:
        """Return the file the preview tab shows as text for a node
        with no page: its own, if it is one (`T.d~8` #j58, #j59).

        Arguments:
        * `node` (`str`): The node's path.

        Returns:
        * (`Path | None`): The file; `None` for none.
        """
        shown: Node | None = self.tree.nodes.get(node)
        if shown is None or not shown.path.is_file():
            return None
        return shown.path

    def make_search(self) -> None:
        """Set up the search field and the pause after typing
        (`T.d~8` #S4); no shortcut (#e01)."""
        self.search.field.setPlaceholderText("Search pages (* ? [abc])")
        self.search.field.setClearButtonEnabled(True)
        self.search.field.setToolTip(
            "Find words in every page: * any run within a line, ? one "
            "character, [abc] one of them; case ignored"
        )
        self.search.timer.setSingleShot(True)
        self.search.timer.setInterval(SEARCH_PAUSE_MS)
        self.search.timer.timeout.connect(self.run_search)
        self.search.field.textChanged.connect(self._search_typed)
        self.search.field.returnPressed.connect(self.next_hit)

    def _search_typed(self, _text: str) -> None:
        """Search once typing pauses."""
        self.search.timer.start()

    def run_search(self) -> None:
        """Search every page for the field's glob, count the hits on the
        nodes, and mark those of the page shown (`T.d~8` #S4)."""
        self.search.timer.stop()
        text: str = self.search.field.text()
        self.search.found = None
        hidden: dict[str, int] = {}
        if text.strip("*"):
            # The hidden nodes too, after the shown, so that a page
            # both show is counted on the shown (`T.d~8` #j13).
            self.search.found = Found(Glob(text))
            self.search.found.scan(
                self.tree_nodes() + self.hidden_nodes(), self.noted_hits()
            )
            hidden = self.hidden_hits(self.search.found)
        self.show_hidden_hits(hidden)
        self.show_counts()
        self.mark_hits()
        self.show_search()

    def noted_hits(self) -> dict[Path, int]:
        """Return the search's hits in the user's notes, by page
        (`T.d~8` #S5, #e14.1); none without a home or notes.

        Returns:
        * (`dict[Path, int]`): The hits, by each note's page, resolved.
        """
        if self.model.workspace is None or self.search.found is None:
            return {}
        home: Path = copies_home(self.model.workspace)
        try:
            kept: list[Note] = read_notes(notes_file(home))
        except (OSError, UnicodeDecodeError) as error:
            self.model.say(f"Notes not searched: {error}", problem=True)
            return {}
        # A note's page, in the copies or the package (#e53).
        found: dict[Path, int] = {}
        page: str
        hits: int
        for page, hits in note_hits(self.search.found.glob, kept).items():
            for path in page_paths(page, home):
                found[path.resolve()] = found.get(path.resolve(), 0) + hits
        return found

    def hidden_nodes(self) -> list[Node]:
        """Return the nodes this window's filters hide, in tree order
        (`T.d~8` #j13).

        Returns:
        * (`list[Node]`): The nodes.
        """
        if self.model.root is None or not self.hidden_by:
            return []
        return [
            node
            for node in descendants(self.model.root)
            if node.path in self.hidden_by
        ]

    def hidden_hits(self, found: Found) -> dict[str, int]:
        """Take the hits in hidden nodes out of what a search found,
        so that [Next Hit] steps through shown nodes only.

        Arguments:
        * `found` (`Found`): What the search found; changed.

        Returns:
        * (`dict[str, int]`): The hits taken out, by the name of the
          filter hiding each node.
        """
        by_filter: dict[str, int] = {}
        path: str
        for path in list(found.order):
            name: str | None = self.hidden_by.get(Path(path))
            if name is None:
                continue
            by_filter[name] = by_filter.get(name, 0) + found.counts.pop(path)
            found.order.remove(path)
        return by_filter

    def show_hidden_hits(self, hidden: dict[str, int]) -> None:
        """Say how many hits are in hidden nodes, each filter a link
        that unticks it (`T.d~8` #j13).

        Arguments:
        * `hidden` (`dict[str, int]`): The hits, by filter.
        """
        if not hidden:
            self.search.hidden.clear()
            self.search.hidden.hide()
            return
        links: list[str] = [
            f'{count} hidden by <a href="{html.escape(name)}">'
            f"{html.escape(name)}</a>"
            if name
            else f"{count} hidden: no filter of {html.escape(self.view)} "
            "shows them"
            for name, count in sorted(hidden.items())
        ]
        self.search.hidden.setText(
            f"Also {'; '.join(links)} (click to untick)"
        )
        self.search.hidden.show()

    def untick_for_search(self, name: str) -> None:
        """A filter named in the search's hidden hits clicked: left out
        of the active view; `redraw()` runs the search again (`T.d~8`
        #j13, `T.g~6` #k49).

        Arguments:
        * `name` (`str`): The filter.
        """
        self.switch_filter(name, False)

    def tree_nodes(self) -> list[Node]:
        """Return every node of the tree, in tree order.

        Returns:
        * (`list[Node]`): The nodes, open or not.
        """
        nodes: list[Node] = []
        iterator: QTreeWidgetItemIterator = QTreeWidgetItemIterator(self.tree)
        while iterator.value() is not None:
            node: Node | None = self.tree.node_of(iterator.value())
            if node is not None:
                nodes.append(node)
            iterator += 1
        return nodes

    def show_counts(self) -> None:
        """Show each node's hits after its label; a closed node's also
        those under it (`page_find.count_text()`)."""
        counts: dict[str, int] = (
            {} if self.search.found is None else self.search.found.counts
        )
        iterator: QTreeWidgetItemIterator = QTreeWidgetItemIterator(self.tree)
        while iterator.value() is not None:
            item: QTreeWidgetItem = iterator.value()
            node: Node | None = self.tree.node_of(item)
            if node is not None:
                below: int = 0
                if not item.isExpanded():
                    below = sum(
                        counts.get(str(each.path), 0)
                        for each in descendants(node)
                    )
                item.setText(
                    0,
                    self.tree.labelled(item, node)
                    + count_text(counts.get(str(node.path), 0), below),
                )
            iterator += 1

    def show_search(self) -> None:
        """Say how many hits there are, [Next Hit] greyed without any."""
        button: QPushButton = self.buttons[NEXT_HIT]
        total: int = (
            0 if self.search.found is None else self.search.found.total()
        )
        pages: int = (
            0 if self.search.found is None else len(self.search.found.order)
        )
        self.search.count.setText(
            "" if self.search.found is None else f"{total} in {pages} pages"
        )
        button.setEnabled(total > 0)
        button.setToolTip(
            "The next hit: this page's, then the next page's in the tree"
            if total
            else "Nothing found to step through"
        )

    def shown_browser(self) -> QTextBrowser | None:
        """Return the viewer of the page a search steps in: the
        Preview's while it is open (`T.d~8` #j72), else the current
        panel's.

        Returns:
        * (`QTextBrowser | None`): it; `None` when no page is shown.
        """
        # The Preview, where [Next Hit] and [Prev Hit] step (#j72).
        if self.tab_holder.preview_place() >= 0:
            if self.preview.currentWidget() is self.preview.page:
                return self.preview.page
            return None
        if not self.panels:
            return None
        panel: Panel = self.panels[self.current]
        if (
            panel.page_view is not None
            and panel.tabs.currentWidget() is panel.page_view
        ):
            return panel.page_view.browser
        if isinstance(panel.summary, DocView):
            return panel.summary.browser
        return None

    def mark_hits(self) -> list[tuple[int, int]]:
        """Mark the hits in the page shown, as it is shown.

        Returns:
        * (`list[tuple[int, int]]`): The hits, in the viewer's text.
        """
        browser: QTextBrowser | None = self.shown_browser()
        if browser is None:
            return []
        spans: list[tuple[int, int]] = (
            []
            if self.search.found is None
            else self.search.found.glob.spans(browser.toPlainText())
        )
        look: QTextCharFormat = QTextCharFormat()
        look.setBackground(QColor(HIT_COLOR))
        look.setForeground(QColor("black"))
        marks: list[QTextEdit.ExtraSelection] = []
        start: int
        end: int
        for start, end in spans:
            mark: QTextEdit.ExtraSelection = QTextEdit.ExtraSelection()
            cursor: QTextCursor = QTextCursor(browser.document())
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            mark.cursor = cursor
            mark.format = look
            marks.append(mark)
        view: QWidget | None = browser.parentWidget()
        if isinstance(view, DocView):
            view.notes.set_hits(marks)  # The notes' underlines kept.
        else:
            browser.setExtraSelections(marks)
        return spans

    def next_hit(self) -> None:
        """Show the next hit ([Next Hit], Enter in the field)."""
        self.step_hit(1)

    def prev_hit(self) -> None:
        """Show the hit before ([Prev Hit])."""
        self.step_hit(-1)

    def hit_node(self) -> str:
        """Return the node whose page a search steps in: the
        Preview's while it is open (`T.d~8` #j72), else the current
        panel's.

        Returns:
        * (`str`): Its path; "" for none.
        """
        if self.tab_holder.preview_place() >= 0:
            return self.preview.node
        panel: Panel | None = (
            self.panels[self.current] if self.panels else None
        )
        return (
            "" if panel is None or panel.node is None else str(panel.node.path)
        )

    def step_hit(self, step: int) -> None:
        """Show the next hit, or the one before: this page's, then the
        next node with hits in tree order, wrapping (`T.d~8` #S4).
        Each is shown in the Preview, ticked if it was not, so that no
        tab is opened for it (#j72, #j68; replaced #e46's tabs).

        Arguments:
        * `step` (`int`): 1 for [Next Hit], -1 for [Prev Hit].
        """
        if self.search.timer.isActive():
            self.run_search()
        if self.search.found is None or not self.search.found.order:
            return

        # The page shown first, past the hit selected.
        browser: QTextBrowser | None = self.shown_browser()
        spans: list[tuple[int, int]] = []
        if browser is not None:
            spans = self.mark_hits()
            cursor: QTextCursor = browser.textCursor()
            at: int = (
                cursor.selectionStart()
                if cursor.hasSelection()
                else (-1 if step > 0 else len(browser.toPlainText()))
            )
            span: tuple[int, int] | None = (
                next_span(spans, at) if step > 0 else prev_span(spans, at)
            )
            if span is not None:
                self.select_hit(browser, span)
                return

        # Else on to the node with hits after (or before) this one: its
        # own page first when not shown (its hits not in view).
        here: str = self.hit_node()
        target: str = (
            here
            if here in self.search.found.counts and not spans
            else self.search.found.step(here, step)
        )
        item: QTreeWidgetItem | None = self.tree.nodes_item(target)
        if item is None:
            return
        self.tree.scrollToItem(item)
        self.tree.setCurrentItem(item)
        self.preview_toggle(True)
        self.preview_click(target)
        browser = self.shown_browser()
        if browser is not None:
            found: list[tuple[int, int]] = self.mark_hits()
            if found:
                self.select_hit(browser, found[0] if step > 0 else found[-1])

    def tree_clicked(self, item: QTreeWidgetItem) -> None:
        """A tree item clicked: with Preview ticked, shown in the
        preview tab (`T.d~8` #i78); else its own tab, right of the tree
        tab, or the one it has (#g88q, #h18).

        Arguments:
        * `item` (`QTreeWidgetItem`): The item clicked.
        """
        # A click on a layer's box or a row's circle only ticks or
        # selects it (`T.d~8` #i77, #i87).
        if self.tree.click_taken:
            self.tree.click_taken = False
            return
        node: Node | None = self.tree.node_of(item)

        # A source's row under [Sources]: its top page, with its
        # buttons (`T.was~7` #w77).
        page: QTreeWidgetItem | None = self.source_page(node)
        if page is not None:
            item = page
            node = self.tree.node_of(item)
        if node is not None and self.tab_holder.preview_place() >= 0:
            self.preview_click(str(node.path))
            return
        self.select_item(item)
        self.show_tabs()

    def source_page(self, row: Node | None) -> QTreeWidgetItem | None:
        """Return the top node a source's row under [Sources] stands for
        (`T.was~7` #w77), shown or not.

        Arguments:
        * `row` (`Node | None`): The node clicked.

        Returns:
        * (`QTreeWidgetItem | None`): The source's top node's item;
          `None` when the node is no source's row, or the source is
          switched off.
        """
        if row is None or row.path.parent != LAYERS_PATH:
            return None
        tree: QTreeWidgetItem | None = self.tree.item_at_path(TREE_PATH)
        place: int
        for place in range(0 if tree is None else tree.childCount()):
            child: QTreeWidgetItem | None = (
                None if tree is None else tree.child(place)
            )
            top: Node | None = (
                None if child is None else self.tree.node_of(child)
            )
            if top is not None and (top.switch or top.name) == (
                row.switch or row.name
            ):
                return child
        return None

    @recorded(Call.TAB_NAME)
    def named_tab(self, place: int) -> None:
        """A tab clicked, as its colour says (`T.g~6` #g47): closed, it
        opens and is focused; open, it is focused; focused, it closes,
        unless that is refused, which is said (#g48).

        Arguments:
        * `place` (`int`): The tab's place.
        """
        tab: Tab = self.tab_holder.tabs[place]
        if tab.eye and place == self.tab_holder.focus:
            problem: str = (
                self.tab_problems[place]
                if place < len(self.tab_problems)
                else ""
            )
            if problem:
                self.model.say(problem, problem=True)
                return
            self.tab_eye(place)
            return
        self.tab_name(place)

    def tab_page(self, node: str) -> PageState | None:
        """Return what a tab's page icon shows, as the tree's
        (`T.d~8` #g26).

        Arguments:
        * `node` (`str`): The tab's node.

        Returns:
        * (`PageState | None`): its page's state; `None` for the tree
          tab (#g27) and a node with no page.
        """
        if node == TREE:
            return None
        shown: Node | None = self.tree.nodes.get(node)
        return None if shown is None else node_state(shown)

    def paged_tab(self, place: int) -> None:
        """A tab's page icon pressed: as the tree's icon, its page in
        [Page], or a red "?" made into a page and opened for editing
        (`T.d~8` #g26, #c42).

        Arguments:
        * `place` (`int`): The tab's place.
        """
        node: str = self.tab_holder.tabs[place].node
        shown: Node | None = self.tree.nodes.get(node)
        state: PageState | None = self.tab_page(node)
        if shown is None or state is None:
            return
        self.open_doc(shown.path, state)

    def select_hit(self, browser: QTextBrowser, span: tuple[int, int]) -> None:
        """Select a hit in a viewer, and scroll to it.

        Arguments:
        * `browser` (`QTextBrowser`): The viewer.
        * `span` (`tuple[int, int]`): The hit's start and end.
        """
        cursor: QTextCursor = QTextCursor(browser.document())
        cursor.setPosition(span[0])
        cursor.setPosition(span[1], QTextCursor.MoveMode.KeepAnchor)
        browser.setTextCursor(cursor)
        browser.ensureCursorVisible()

    def tree_opened(self, item: QTreeWidgetItem) -> None:
        """A branch opened or closed: a search's counts follow (`T.d~8`
        #S4); the widths stay as the user left them, the tree scrolling
        sideways if need be (`T.g~6` #g44a; it was refitted, #43); its
        issue mark too (`T.d~8` #i11).

        Arguments:
        * `item` (`QTreeWidgetItem`): The branch.
        """
        self.record_branch(item)
        if self.search.found is not None:
            self.show_counts()
        else:
            self.tree.remark(item)

    def record_branch(self, item: QTreeWidgetItem) -> None:
        """Record a branch the person opened or closed (`T.mi~2` #y10),
        unless a key did, which is recorded itself.

        Arguments:
        * `item` (`QTreeWidgetItem`): The branch, already opened or
          closed.
        """
        made: gui_recorder.Recording | None = gui_recorder.recording()
        if made is None or (
            made.pending is not None and made.pending.call is Call.KEY_PRESS
        ):
            return
        path: str = str(item.data(0, PATH_ROLE))
        on: bool = item.isExpanded()
        number: int = WINDOWS.index(self) if self in WINDOWS else 0
        with gui_recorder.step(
            Call.BRANCH_OPEN,
            lambda: {"path": path, "on": on, "window_number": number},
            done=True,
        ):
            pass

    def fit_tree(self) -> None:
        """Make the tree as wide as its labels; the panels shown share
        the rest equally (#b10), wherever the tree tab is.

        No more than `TREE_MOST` of the width (#22).
        """
        # The tree's width, then equal shares; hidden ones none.
        sizes: list[int] = self.splitter.sizes()
        total: int = sum(sizes) or WIDTH
        tree_at: int = self.splitter.indexOf(self.tree_pane)
        tree_width: int = (
            0
            if self.tree_pane.isHidden()
            else min(self.tree.wanted_width(), int(total * TREE_MOST))
        )
        widgets: list[QWidget | None] = [
            self.splitter.widget(index)
            for index in range(self.splitter.count())
        ]
        shown: list[int] = [
            index
            for index, widget in enumerate(widgets)
            if index != tree_at
            and widget is not None
            and not widget.isHidden()
        ]

        # A closed tab's view is hidden and takes no width (#g42).
        fitted: list[int] = [0] * self.splitter.count()
        index: int
        each: int = (total - tree_width) // max(1, len(shown))
        fitted[tree_at] = tree_width
        for index in shown:
            fitted[index] = each
        self.splitter.setSizes(fitted)

    def add_panel(self) -> None:
        """Add an empty panel on the right ([+ Panel]); it is current.

        The window widens by the new panel, as wide as the others are
        on average (#180); the first panel only fills the window.
        """
        # The widths wanted: the others as they are, then the new one.
        sizes: list[int] = self.splitter.sizes()
        widths: list[int] = sizes[1:]
        if widths:
            sizes.append(sum(widths) // len(widths))

        # The panel.
        panel: Panel = new_panel(len(self.panels) + 1)
        self.adopt(panel)
        if widths:
            self.fit_width(sizes)
        self.make_current(panel)

    def issue_lines(self, node: Node | str) -> list[str]:
        """Return a node's issues, a line each: "Important: TEXT"
        (`T.d~8` #i09); those of the nodes the filters hide whose
        nearest shown ancestor it is too, as its mark counts them
        (#j14).

        Arguments:
        * `node` (`Node | str`): The node, or its path.

        Returns:
        * (`list[str]`): The lines, Important first.
        """
        path: str = node if isinstance(node, str) else str(node.path)
        every: dict[str, list[Issue]] = self.model.node_issues()
        found: list[Issue] = list(every.get(path, []))
        hidden: Path
        shown: Path
        for hidden, shown in self.marks_to.items():
            if str(shown) == path:
                found += every.get(str(hidden), [])
        return [
            f"{issue.severity}: {issue.text}"
            for severity in Severity
            for issue in found
            if issue.severity == severity
        ]

    def adopt(self, panel: Panel) -> None:
        """Make a panel this row's, on its right (#184).

        Arguments:
        * `panel` (`Panel`): The panel, new or from another row.
        """
        panel.history = self.model.history
        panel.issues_of = self.issue_lines
        panel.controls = machine_controls
        panel.open_machine = self.open_machine
        panel.open_path = self.open_path
        panel.show_page = self.show_in_page
        panel.say = functools.partial(self.model.say, problem=True)
        panel.tell = functools.partial(self.model.say, problem=False)
        panel.edit_file = functools.partial(self.edit, panel)
        panel.remove_shop = functools.partial(self.remove_shop, panel)
        application.current().panel_made(self, panel)
        panel.copy_targets = self.model.copy_targets
        panel.copy_to = self.copy_item
        panel.page_copy_offer = self.model.page_copy_name
        panel.page_copy_problem = self.model.page_copy_problem
        panel.copy_page = self.model.copy_page
        panel.mine_problem = self.mine_problem
        panel.copy_mine = self.copy_to_mine
        panel.play_tutorial = self.play_tutorial
        panel.edit_page = self.edit_page
        panel.copy_status = self.model.copy_status
        panel.update_copy = self.model.update_copy
        panel.copy_comparison = self.model.copy_comparison
        panel.settle_copy = self.settle_copy
        panel.hide_state = self.hide_state
        panel.set_hidden = self.model.set_hidden
        panel.remove_source = functools.partial(self.remove_source, panel)
        panel.rename_source = functools.partial(self.rename_source, panel)
        panel.shop_action = functools.partial(self.shop_action, panel)
        panel.name_problem = self.model.name_problem
        panel.new_tool_problem = self.model.new_tool_problem
        panel.new_tool = self.new_tool
        panel.update_source = functools.partial(self.update_source, panel)
        panel.clicked.connect(functools.partial(self.make_current, panel))
        self.panels.append(panel)
        self.splitter.addWidget(panel)

    def copy_item(self, path: Path, place: Path) -> None:
        """Copy an item into a shop ([Copy to ▸] or a drop, #G3); a
        refusal or failure is said on the top line.

        Arguments:
        * `path` (`Path`): The item's `.toml`.
        * `place` (`Path`): The To shop's directory.
        """
        try:
            self.model.copy_item(path, place)
        except (ValueError, OSError) as error:
            self.model.say(str(error), problem=True)

    @recorded(Call.DOC_PAGE)
    def open_doc(self, path: Path, state: PageState) -> None:
        """Open a node's page, its document icon pressed (`T.d~8`
        #c61): the page's own item, as a click on it; a page not yet
        made, or not in the tree, is said on the top line.  A red "?"
        on an item of a shop that may change opens the item's own page
        in the user's editor, made from its file first if need be
        (#c42, #c43).

        Arguments:
        * `path` (`Path`): The node's file or directory.
        * `state` (`PageState`): The node's page and its state.
        """
        # An item whose page is not written, in a shop that may change:
        # its own page, made if need be, to the editor.
        if (
            not state.written
            and path.suffix == ".toml"
            and path.is_file()
            and not application.current().read_only(path)
        ):
            try:
                made: Path | None = application.current().make_page(path)
            except OSError as error:
                self.model.say(
                    f"Its page can not be made: {error}", problem=True
                )
                return
            if made is not None:
                self.edit_page(made)
                return

        # The node itself, its page in [Page] (`T.d~8` #d33a).
        if not state.page.is_file():
            self.model.say(
                f"Its page is not written yet: {state.page}.", problem=True
            )
            return
        self.show_page_of(path, editing=False)

    def show_page_of(self, path: Path, *, editing: bool) -> None:
        """Select a node, and show its [Page] tab, or its page in the
        built-in [Edit] tab (`T.d~8` #d33a, #L7); say so when it can
        not be.

        Arguments:
        * `path` (`Path`): The node's file or directory.
        * `editing` (`bool`): True for [Edit].
        """
        item: QTreeWidgetItem | None = self.tree.item_at_path(path.resolve())
        if item is None:
            self.model.say(f"{path} is not shown in the tree.", problem=True)
            return
        self.select_item(item)
        panel: Panel = self.panels[self.current]
        page: Path | None = panel.page_shown
        if page is None:
            self.model.say(f"{path.name} has no page to show.", problem=True)
            return
        if editing:
            panel.open_page_edit(page)
        elif panel.page_view is not None:
            panel.tabs.setCurrentWidget(panel.page_view)

    def editor_command(self) -> str:
        """Return the user's editor command ("" when none is chosen;
        the built-in tab is never a choice kept, `T.ge~4` #m89).

        Returns:
        * (`str`): `Preferences.editor`, `{file}` standing for the page.
        """
        if self.model.workspace is None:
            return ""
        try:
            kept: str = read_preferences(
                preferences_file(self.model.workspace)
            ).editor
        except WorkspaceError:
            return ""
        return "" if kept == BUILT_IN else kept

    def choose_editor(self) -> str:
        """Ask, in the tab where [Edit] was pressed, which editor
        edits pages and files: the editors found first, the first
        recommended, and the built-in raw text tab last, only for now
        (`T.ge~4` #m86, #m89); keep the answer in the preferences, unless
        it is the built-in tab (#c63, #c92a, `T.d~8` #e60b).

        Returns:
        * (`str`): its command (`BUILT_IN` for the [Edit] tab), or ""
          when none is chosen.
        """
        # The editors found, the first recommended, then one of the
        # user's own (#D11), then the raw text for now (#m89).
        offered: dict[str, str] = {}
        lines: dict[str, str] = {}
        choice: Choice
        for choice in choices(os.environ):
            offered[choice.name] = choice.command
            lines[choice.name] = f"Runs: {choice.command}"
        if lines:
            first: str = next(iter(lines))
            lines[first] = f"Recommended. {lines[first]}"
        offered[OTHER_NAME] = ""
        lines[OTHER_NAME] = "Type the command of an editor of your own."
        offered[BUILT_IN_NAME] = BUILT_IN
        lines[BUILT_IN_NAME] = (
            "Edit the raw text in a tab here, the page shown as it is"
            " saved; asked again until an editor is chosen."
        )

        # Asked inside the tab where [Edit] was pressed (#e60b).
        answer: str | None = prompt.ask_radio(
            self.here(),
            "Which editor?",
            "Pages and files are edited with the one chosen; it is asked"
            " only once.  The page shown is read again at each save.",
            [(name, lines[name]) for name in offered],
        )
        command: str = offered.get(answer or "", "")
        if answer == OTHER_NAME:
            typed: str | None = prompt.ask_text(
                self.here(),
                "Editor",
                f"Command ({FILE} stands for the file):",
            )
            command = (typed or "").strip()
        if (
            command
            and command != BUILT_IN
            and self.model.workspace is not None
        ):
            try:
                file: Path = preferences_file(self.model.workspace)
                write_preferences(
                    replace(read_preferences(file), editor=command), file
                )
            except (WorkspaceError, OSError) as error:
                self.model.say(f"Not kept: {error}", problem=True)
        return command

    def edit_page(self, page: Path) -> None:
        """Open a page in the user's editor, saying so on the top line
        (`T.d~8` #c63).

        Arguments:
        * `page` (`Path`): The page.
        """
        # No editor yet: chosen once, in the window (#c63).
        command: str = self.editor_command() or self.choose_editor()
        if not command:
            self.model.say(
                f"Made {page.name}; no editor is chosen yet.", problem=True
            )
            return
        if command == BUILT_IN:
            # In the panel shown; else the page's own node, selected (a
            # page in a tree of pages, `T.t~5` #S4: its directory's
            # page was edited); else on the page's object: an item's
            # file, or its directory.
            panel: Panel = self.panels[self.current]
            if page in (panel.page_shown, panel.shown_page()):
                panel.open_page_edit(page)
                return
            own: QTreeWidgetItem | None = self.tree.item_at_path(
                page.resolve()
            )
            if own is not None:
                self.select_item(own)
                self.panels[self.current].open_page_edit(page)
                return
            owner: Path = (
                application.current().item_of(page.parent) or page.parent
            )
            self.show_page_of(owner, editing=True)
            return
        try:
            said: str = edit(command, page, self.editor_problem.emit)
        except (OSError, ValueError) as error:
            self.model.say(f"The editor did not start: {error}", problem=True)
            return
        self.model.say(said)

    def say_told(self, message: str) -> None:
        """Say a message on the top line (the Preview's bar).  A
        `Window` method, since a signal can not hold a method of a
        slotted `App` (no weak reference).

        Arguments:
        * `message` (`str`): What to say.
        """
        self.model.say(message)

    def say_problem(self, problem: str) -> None:
        """Say a problem on the top line (from another thread, through
        `editor_problem`).

        Arguments:
        * `problem` (`str`): What went wrong.
        """
        self.model.say(problem, problem=True)

    def play_tutorial(self, page: Path) -> None:
        """Play a tutorial in a new tab beside the focused one, its
        narration panel under its outline editor (`T.d~8` #D12,
        #c94a).

        Arguments:
        * `page` (`Path`): The tutorial (`NAME.steps.md`).
        """
        # Loaded first, so that a bad one is said on the top line.
        try:
            steps.load(page)
        except (OSError, ExposedError) as error:
            self.model.say(f"Not played: {error}", problem=True)
            return

        # The application's player (the outline editor's, #j80).
        if not application.current().play_tutorial(self, page):
            self.model.say(
                f"Not played: nothing here plays {page.name}", problem=True
            )

    def copy_items(self, paths: list[Path], place: Path) -> None:
        """Copy dropped items into a shop (#a69); a refusal or failure
        is said on the top line.

        Arguments:
        * `paths` (`list[Path]`): The items dropped.
        * `place` (`Path`): The To shop's directory.
        """
        # The empty first shop: made first, where the user says (#S7).
        if place.name == FIRST_SHOP and not application.is_root(place):
            made: Path | None = self.make_first_shop(place)
            if made is None:
                return
            place = made
        try:
            self.model.copy_items(paths, place)
        except (ValueError, OSError) as error:
            self.model.say(str(error), problem=True)

    def make_first_shop(self, place: Path) -> Path | None:
        """Make the user's first shop at the first drop on it: asked
        where (`~/easycadcam/shops/` offered first), made, and put under
        `git` (`T.d~8` #S7, #h41); with no one there, the place
        offered.

        Arguments:
        * `place` (`Path`): Its place offered,
          `~/easycadcam/shops/Your_Shop_Please_Rename`.

        Returns:
        * (`Path | None`): The shop's directory; `None` when not made
          (cancelled, or a problem, said).
        """
        # Where: the place offered, or another chosen.
        holder: Path = place.parent
        if not prompt.UNATTENDED or prompt.ANSWERS:
            answer: str | None = prompt.ask_radio(
                self,
                "Where your shop goes",
                "Your shop is a directory of its own, under version "
                "control; rename it at any time.",
                [
                    (str(place), "Recommended: with your shops."),
                    (ELSEWHERE, "Choose a directory."),
                ],
            )
            if answer is None:
                return None
            if answer == ELSEWHERE:
                chosen: str = prompt.ask_directory(
                    self, "Where your shop goes", str(holder)
                )
                if not chosen:
                    return None
                holder = Path(chosen)

        # Made and shown, then under `git` when it is there.
        try:
            made: Path = self.model.new_shop(FIRST_SHOP, "", holder).parent
        except (ValueError, WorkspaceError, OSError) as error:
            self.model.say(f"Your shop was not made: {error}", problem=True)
            return None
        if shutil.which("git") is None:
            self.model.say(
                f"Made {made}; `git` is not installed, so it is not under "
                "version control yet."
            )
        else:
            subprocess.run(["git", "init", "-q"], cwd=made, check=False)
        return made

    def remove_shop(self, panel: Panel) -> None:
        """Ask, in the shop's panel, whether to take it out of the tree
        ([Remove from Tree], #G2, #a63).

        Arguments:
        * `panel` (`Panel`): The panel showing the shop's root.
        """
        if panel.node is None:
            return
        dialog: RemoveShopDialog = RemoveShopDialog(
            self, self.model, panel.node.path.parent, panel.node.label()
        )
        prompt.float_in(panel, dialog)

    def new_window(self) -> None:
        """Open another window, holding only its tree tab (#200; a tab
        dropped on the desktop, #G13)."""
        top: Window = Window(self.model)
        top.show()

    def fit_width(self, sizes: list[int]) -> None:
        """Give the splitter these sizes; the window itself is never
        resized or moved: that is the user's (#b50).

        Arguments:
        * `sizes` (`list[int]`): The splitter's sizes wanted.
        """
        self.splitter.setSizes(sizes)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        """Give the panels the widths `fit_width()` wanted (#177-#180).

        Arguments:
        * `event` (`QResizeEvent`): The resize.
        """
        super().resizeEvent(event)
        if self.wanted:
            QTimer.singleShot(0, self.set_wanted)

        # Recorded when the person did it (#b94).
        if event.spontaneous():
            size: QSize = event.size()

            def arguments() -> dict[str, object]:
                """Return the new size."""
                return {
                    "width": size.width(),
                    "height": size.height(),
                    "window_number": (
                        WINDOWS.index(self) if self in WINDOWS else 0
                    ),
                }

            with gui_recorder.step(
                Call.WINDOW_RESIZE, arguments, key=f"resize {id(self)}"
            ):
                pass

    def undo_pressed(self) -> None:
        """Record [Undo] pressed (#b94)."""
        self.history_pressed("Undo")

    def redo_pressed(self) -> None:
        """Record [Redo] pressed (#b94)."""
        self.history_pressed("Redo")

    def history_pressed(self, label: str) -> None:
        """Record [Undo] or [Redo] pressed (#b94).

        Arguments:
        * `label` (`str`): "Undo" or "Redo".
        """

        def arguments() -> dict[str, object]:
            """Return the button and window."""
            return {
                "label": label,
                "window_number": WINDOWS.index(self) if self in WINDOWS else 0,
            }

        with gui_recorder.step(Call.HISTORY_BUTTON, arguments):
            pass

    def set_wanted(self) -> None:
        """Set the splitter's sizes to those wanted, once."""
        if self.wanted:
            self.splitter.setSizes(self.wanted)
            self.wanted = []

    def all_panels(self) -> list[Panel]:
        """Return this row's panels (#184).

        Returns:
        * (`list[Panel]`): Its panels, left to right.
        """
        return list(self.panels)

    def make_current(self, panel: Panel) -> None:
        """Make a panel the current one: the next item shows there.

        Arguments:
        * `panel` (`Panel`): The panel.
        """
        self.current = self.panels.index(panel)
        before: int = self.tab_holder.focus
        node: str
        for node, shown in self.tab_panels.items():
            if shown is panel:
                nodes: list[str] = [tab.node for tab in self.tab_holder.tabs]
                self.tab_holder.focus = nodes.index(node)
        other: Panel
        for other in self.panels:
            other.set_current(other is panel)

        # The focused tab is highlighted at once (#b57).
        if self.tab_holder.focus != before:
            self.draw_bar()

    def focus_pane(self, widget: QWidget) -> None:
        """Give the focus to the tab of the pane holding a widget
        just pressed or focused: the tree's or a panel's (#b57).

        Arguments:
        * `widget` (`QWidget`): The widget; outside every pane (the
          top line, the tab bar) it changes nothing.
        """
        # The splitter's child it is inside, if any.
        pane: QWidget | None = widget
        while pane is not None and pane.parentWidget() is not self.splitter:
            pane = pane.parentWidget()

        # Its tab takes the focus.
        if isinstance(pane, Panel) and pane in self.panels:
            self.make_current(pane)
        elif pane is self.tree_pane:
            nodes: list[str] = [tab.node for tab in self.tab_holder.tabs]
            if TREE in nodes and self.tab_holder.focus != nodes.index(TREE):
                self.tab_holder.focus = nodes.index(TREE)
                self.draw_bar()

    def tab_running(self, node: str) -> bool:
        """Tell whether a tab's machine is running (#b07).

        Arguments:
        * `node` (`str`): The tab's node.

        Returns:
        * (`bool`): True when its panel's machine is active.
        """
        panel: Panel | None = self.tab_panels.get(node)
        return panel is not None and any(
            is_active(machine) for machine in panel.machines
        )

    def kept_shown(self, node: str) -> bool:
        """Tell whether a machine's tab must stay in view while it runs:
        its controller's `keep_shown_while_running`, True when it does
        not say (#b07a).

        Arguments:
        * `node` (`str`): The tab's node, a machine's file or
          "(machine NAME)".

        Returns:
        * (`bool`): True to keep it shown.
        """
        shown: Node | None = self.tree.nodes.get(node)
        return shown is None or application.current().keep_shown(shown)

    def make_line_up(self) -> QTimer:
        """Return the timer that lines the tabs up over the panes, once
        Qt has placed them (#b58).

        Returns:
        * (`QTimer`): The timer, single shot, calling
          `line_up_tabs()`.
        """
        timer: QTimer = QTimer(self)
        timer.setSingleShot(True)
        timer.setInterval(0)
        timer.timeout.connect(self.line_up_tabs)
        return timer

    def make_tab_bar(self) -> TabBar:
        """Return the window's tab bar, its clicks and drops connected;
        the window takes drags too, so that one dropped off the bar
        springs back (#G12, #G13).

        Returns:
        * (`TabBar`): The bar.
        """
        made: TabBar = TabBar(self.named_tab, self.tab_close)
        made.on_tab_drop = self.tab_dropped
        made.on_node_drop = self.node_to_tabs
        made.on_desktop = self.tab_left
        made.on_circle = self.circle_clicked
        made.on_empty = self.let_go
        made.on_page = self.paged_tab
        self.setAcceptDrops(True)

        # Its tabs follow the panes (#b58) and the focus (#b57).
        self.watch_pane(self.splitter)
        self.watch_pane(self.tree_pane)
        self.splitter.splitterMoved.connect(self.handle_moved)
        watch_pane_focus()

        # Which tabs' machines run, as last drawn (#b07).
        self.running_tabs: frozenset[str] = frozenset()
        self.tab_problems: list[str] = []

        # The browser's keys (#b06), named in the tabs' tooltips.
        key: str
        for key, action in (
            (NEXT_TAB_KEY, functools.partial(self.step_tab, 1)),
            (PREVIOUS_TAB_KEY, functools.partial(self.step_tab, -1)),
            (CLOSE_TAB_KEY, self.close_focused),
            ("Escape", clear_selection),
        ):
            shortcut: QShortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(action)
        self.tree.drag_out = self.drag_nodes
        self.tree.selection = selection_now
        self.tree.on_circle = self.node_circle
        made.on_selection_drag = self.drag_selection
        return made

    def drag_nodes(self, data: QMimeData) -> None:
        """Drag tree nodes: onto a shop to copy, onto a tab bar to open;
        dropped outside every window, a new window with their tabs
        (#G3, #a98).

        Arguments:
        * `data` (`QMimeData`): What the tree's drag carries.
        """
        drag: QDrag = QDrag(self.tree)
        drag.setMimeData(data)
        carried: list[str] = (
            bytes(data.data(NODE_MIME).data()).decode().splitlines()
        )
        tab_bar.run_drag(
            drag,
            Qt.DropAction.CopyAction | Qt.DropAction.MoveAction,
            Qt.DropAction.CopyAction,
        )

        # The selection, copied into a tree, is cleared (`T.d~8` #i93);
        # opened as tabs, it stays chosen (`T.was~7` #w95).
        if SELECTION and carried == SELECTION and DROP_COPIED[0]:
            clear_selection()
        # The drop's refusal, said on the top line while dragging, goes
        # with the drag (#b52).
        self.tree.drop_checked = {}
        if self.tree.drop_said:
            self.tree.drop_said = ""
            if self.model.latest().text.startswith("Can not drop here"):
                self.model.clear_problem()
                self.model.changed()
        if not tab_bar.left_outside():
            return
        self.nodes_left(bytes(data.data(NODE_MIME).data()).decode())

    def nodes_left(self, paths: str) -> "Window | None":
        """Tree nodes dropped outside every window: one new window with
        their tabs (#a98), as one [Undo] step (`T.d~8` #i94).

        Arguments:
        * `paths` (`str`): Their paths, one a line.

        Returns:
        * (`Window | None`): The new window; `None` for no paths.
        """
        nodes: list[str] = paths.splitlines()
        if not nodes:
            return None
        with tab_bar.one_undo(f"opened {len(nodes)} items in a new window"):
            top: Window = self.node_to_desktop(nodes[0])
            node: str
            for node in nodes[1:]:
                top.node_to_tabs(node, len(top.tab_holder.tabs))
        return top

    def step_tab(self, step: int) -> None:
        """Focus the next tab right (1) or left (-1), round the ends,
        and show it (Ctrl+Tab, Ctrl+Shift+Tab, #b06).

        Arguments:
        * `step` (`int`): 1 or -1.
        """
        holder: TabWindow = self.tab_holder
        self.tab_name((holder.focus + step) % len(holder.tabs))

    def close_focused(self) -> None:
        """Close the focused tab, as its X does (Ctrl+W, #b06); the
        tree tab has none."""
        holder: TabWindow = self.tab_holder
        if not holder.tabs[holder.focus].is_tree():
            self.tab_close(holder.focus)

    def tab_title(self, node: str) -> str:
        """Return a tab's name in plain words, for the Undo line.

        Arguments:
        * `node` (`str`): The tab's node.

        Returns:
        * (`str`): Its item's label, or the node itself.
        """
        if node == TREE:
            return "Tree"
        if node == PREVIEW:
            return "Preview"
        shown: Node | None = self.tree.nodes.get(node)
        return node if shown is None else shown.label()

    def record_tabs(self, before: Snapshot, text: str, key: str) -> None:
        """Record a change of the windows' tabs for [Undo] and [Redo],
        if there was one (#b54).

        Arguments:
        * `before` (`Snapshot`): The tabs before it.
        * `text` (`str`): What was done, in plain words.
        * `key` (`str`): Changes with the same key, one after another,
          merge into one entry (a tab dragged back and forth); "" never.
        """
        after: Snapshot = self.model.tabs.snapshot()
        if after == before or PUTTING[0]:
            return
        entry: Entry = Entry(text, self.model.history.source, key, [], [])
        entry.layout_before = before
        entry.layout_after = after
        self.model.history.add(entry)

    def tab_window(self) -> TabWindow:
        """Return this window's tabs in the model (#G12).

        Returns:
        * (`TabWindow`): Its tabs.
        """
        return self.tab_holder

    def tab_number(self) -> int:
        """Return this window's place in the tab model.

        Returns:
        * (`int`): Its place in `model.tabs.windows`.
        """
        return self.model.tabs.number(self.tab_holder)

    # One return per kind of call (R0911).
    # pylint: disable-next=too-many-return-statements
    def recorded_arguments(
        self, call: Call, args: tuple[object, ...]
    ) -> dict[str, object]:
        """Return the MCP call's arguments for a recorded method's
        (#b94): a tab by its node, a window by its number.

        Arguments:
        * `call` (`Call`): The MCP call.
        * `args` (`tuple[object, ...]`): The method's arguments.

        Returns:
        * (`dict[str, object]`): The call's arguments.
        """
        tabs: list[Tab] = self.tab_holder.tabs
        number: int = WINDOWS.index(self) if self in WINDOWS else 0
        place: object = args[0] if args else -1
        node: str = (
            tabs[place].node
            if isinstance(place, int) and 0 <= place < len(tabs)
            else str(place)
        )
        match call:
            case Call.TAB_NAME | Call.TAB_CLOSE:
                return {"node": node, "window_number": number}
            case Call.TAB_SELECT | Call.NODE_SELECT:
                # Which way it goes (`T.mi~2` #y07).
                return {
                    "node" if call is Call.TAB_SELECT else "path": node,
                    "on": node not in SELECTION,
                    "window_number": number,
                }
            case Call.TAB_TO_DESKTOP:
                return {"nodes": args[0], "window_number": number}
            case Call.TAB_DRAG:
                target: object = args[1]
                return {
                    "node": node,
                    "to_window": (
                        WINDOWS.index(target)
                        if isinstance(target, Window) and target in WINDOWS
                        else 0
                    ),
                    "at": args[2],
                    "window_number": number,
                }
            case Call.NODE_TO_TABS:
                return {"path": node, "at": args[1], "window_number": number}
            case Call.NODE_TO_DESKTOP | Call.SELECT | Call.DOC_PAGE:
                return {"path": node, "window_number": number}
            case (
                Call.PANEL_TAB
                | Call.PANEL_TAB_CHOOSE
                | Call.PANEL_TAB_MOVE
                | Call.PANEL_TABS_LET_GO
                | Call.WORKSPACE_TAB
                | Call.WORKSPACE_TAB_CHOOSE
                | Call.WORKSPACE_TAB_MOVE
                | Call.WORKSPACE_TABS_LET_GO
                | Call.PANEL_BUTTON
                | Call.PANEL_COPY_NAME
                | Call.FORM_FILL
                | Call.FORM_PRESS
                | Call.KEY_PRESS
                | Call.PAGE_MOUSE
                | Call.BRANCH_OPEN
                | Call.SCROLL
                | Call.OBSERVED
                | Call.EDITOR_BUTTON
                | Call.EDITOR_GESTURE
                | Call.EDITOR_LABEL
                | Call.EDITOR_MOUSE
                | Call.EDITOR_TAB
                | Call.EDITOR_TAB_CHOOSE
                | Call.EDITOR_TAB_MOVE
                | Call.EDITOR_TABS_LET_GO
                | Call.SELECTION_CLEAR
                | Call.EDITOR_VIEW
                | Call.EDITOR_WHEEL
                | Call.PREVIEW_BUTTON
                | Call.TOP_BUTTON
            ):
                # Recorded by `recorded_actions`, `observe()` or the
                # preview tab, never by a method.
                return {"window_number": number}
            case (
                Call.VIEW_CHOOSE
                | Call.PREFERENCE_SET
                | Call.FILTER_SWITCH
                | Call.FILTER_RANK
                | Call.MARK_SWITCH
                | Call.IMPORTANT_SWITCH
                | Call.HANDLE_DRAG
                | Call.HISTORY_BUTTON
                | Call.WINDOW_CLOSE
                | Call.WINDOW_RESIZE
                | Call.PREVIEW_TOGGLE
                | Call.PREVIEW_BACK
                | Call.PREVIEW_FORWARD
            ):
                # A switch says which way (`T.d~8` #i70, #j15); a view
                # its name; a filter dragged, before which (`T.g~6`
                # #S5).
                ticked: dict[str, object] = (
                    {"on": args[0] is True}
                    if call in (Call.PREVIEW_TOGGLE, Call.IMPORTANT_SWITCH)
                    else {"name": args[0], "on": args[1] is True}
                    if call in (Call.FILTER_SWITCH, Call.MARK_SWITCH)
                    else {"name": args[0]}
                    if call is Call.VIEW_CHOOSE
                    else {"name": args[0], "before": args[1]}
                    if call is Call.FILTER_RANK
                    else {"name": args[0], "value": args[1]}
                    if call is Call.PREFERENCE_SET
                    else {}
                )
                return {**ticked, "window_number": number}
            case _:
                assert_never(call)

    def handle_moved(self, position: int, index: int) -> None:
        """Record a handle dragged by the person, one step however many
        moves it takes (#b94).

        Arguments:
        * `position` (`int`): Where the handle now is.
        * `index` (`int`): The handle, from 1.
        """
        grip: QSplitterHandle | None = self.splitter.handle(index)
        if not isinstance(grip, GripHandle) or grip.pressed_at < 0:
            return
        start: int = grip.pressed_at

        def arguments() -> dict[str, object]:
            """Return the drag so far."""
            return {
                "handle": index,
                "by": position - start,
                "window_number": WINDOWS.index(self) if self in WINDOWS else 0,
            }

        with gui_recorder.step(
            Call.HANDLE_DRAG, arguments, key=f"handle {id(self)} {index}"
        ):
            pass

    @recorded(Call.SELECT)
    def click_node(self, node: str) -> None:
        """Give a node clicked in this window's tree its tab, or focus
        the one it has, wherever it is (#b08a, #b08b).

        Arguments:
        * `node` (`str`): The node's path.
        """
        # Its tab, here or in another window, brought forward; the
        # top line says where, in case the desktop refuses (#b08a).
        number: int = self.model.tabs.click(self.tab_number(), node)
        found: TabWindow = self.model.tabs.windows[number]
        holder: Window = next(
            (top for top in WINDOWS if top.tab_holder is found), self
        )
        holder.show_tabs()
        if holder is not self:
            holder.to_front(self)
            self.model.say(f"Shown in window {WINDOWS.index(holder) + 1}.")

    def open_after_focus(self, node: str) -> None:
        """Give a node opened from a tab (not the tree) its tab right
        of the focused one, or focus the one it has: a tutorial played
        from its page lands beside it (`T.d~8` #D12, #c94a; a tree
        click's goes right of the tree tab, `T.g~6` #g88q).

        Arguments:
        * `node` (`str`): The node's path.
        """
        if self.model.tabs.find(node) is not None:
            self.click_node(node)
            return
        holder: TabWindow = self.tab_window()
        self.model.tabs.open_at(self.tab_number(), node, at=holder.focus + 1)
        self.show_tabs()

    def show_tabs(self) -> None:
        """Make the panels follow the tabs, and draw the tab bar.

        Each tab but the tree's has a panel; a closed tab's goes; the
        splitter holds the tree and the panels in the tabs' order,
        each shown by its tab's eye (#G12).
        """
        # The regions shown and their widths, before any go (#c32).
        before: list[tuple[QWidget, int]] = self.shown_widths()

        # A panel per tab; those of closed tabs go.
        holder: TabWindow = self.tab_window()
        nodes: list[str] = [
            tab.node for tab in holder.tabs if not tab.is_glued()
        ]
        node: str
        for node in [node for node in self.tab_panels if node not in nodes]:
            self.drop_panel(self.tab_panels.pop(node))

        for node in nodes:
            self.tab_panel(node)
        self.panels = [self.tab_panels[node] for node in nodes]

        # In the tabs' order, each tab's pane, hidden when its eye is
        # closed: a closed tab owns nothing below the bar (#b66,
        # `T.g~6` #g42); the focus.
        place: int
        for place, tab in enumerate(holder.tabs):
            widget: QWidget = self.tab_widget(tab)
            self.splitter.insertWidget(place, widget)
            widget.setVisible(tab.eye)
            self.watch_pane(widget)
        self.preview_pane.setVisible(holder.preview_place() >= 0)
        # Only the neighbours of what closed or opened change width;
        # every other view keeps the width its user gave it (`T.g~6`
        # #g39, #g41).
        self.make_room(self.give_to_neighbours(before))
        focused: str = holder.tabs[holder.focus].node
        if focused in self.tab_panels:
            self.make_current(self.tab_panels[focused])
        elif self.panels:
            self.current = min(self.current, len(self.panels) - 1)
        self.draw_bar()

        # A new focused node: the tree again, which never hides it
        # (`T.g~6` #S7, #k35); after the click that focused it, which
        # may still hold the tree's items.
        if self.tree_views is not None and self.tree_views != self.view_key():
            if self.focus_kept or self.focused_node() & set(self.hidden_by):
                QTimer.singleShot(0, self.refill_for_focus)
            else:
                self.tree_views = self.view_key()  # Nothing shows otherwise.

    def tab_widget(self, tab: Tab) -> QWidget:
        """Return a tab's view: the tree's pane, the preview, or the
        node's panel.

        Arguments:
        * `tab` (`Tab`): The tab, its panel made already.

        Returns:
        * (`QWidget`): Its view.
        """
        if tab.is_tree():
            return self.tree_pane
        if tab.is_preview():
            return self.preview_pane
        return self.tab_panels[tab.node]

    def shown_widths(self) -> list[tuple[QWidget, int]]:
        """Return the splitter's shown widgets and their widths, in
        order.

        Returns:
        * (`list[tuple[QWidget, int]]`): Each shown widget and its
          width.
        """
        shown: list[tuple[QWidget, int]] = []
        index: int
        size: int
        for index, size in enumerate(self.splitter.sizes()):
            widget: QWidget | None = self.splitter.widget(index)
            if widget is not None and not widget.isHidden():
                shown.append((widget, size))
        return shown

    def give_to_neighbours(
        self, before: list[tuple[QWidget, int]]
    ) -> dict[QWidget, int]:
        """Give each view that went or was hidden its width (and its
        handle's) to the nearest open views beside it, half to each,
        the left one the odd pixel, so that views further away keep
        theirs (#c32, `T.g~6` #g39).

        Arguments:
        * `before` (`list[tuple[QWidget, int]]`): The shown widgets
          and their widths before the change, in order.

        Returns:
        * (`dict[QWidget, int]`): The width of each view shown before
          and still shown, as given.
        """
        # The views still shown keep their widths; one whose tab went,
        # or whose eye closed, gives its width away.
        now: dict[QWidget, int] = dict(self.shown_widths())
        widths: dict[QWidget, int] = {
            widget: width for widget, width in before if widget in now
        }
        went: set[QWidget] = {
            widget for widget, _width in before if widget not in now
        }
        if not went or not widths:
            return widths

        # Each region that went: its width to its open neighbours.
        handle: int = self.splitter.handleWidth()
        place: int
        gone: QWidget
        for place, (gone, width) in enumerate(before):
            if gone not in went:
                continue
            sides: list[QWidget] = [
                side
                for side in (
                    self.open_beside(before, now, range(place - 1, -1, -1)),
                    self.open_beside(
                        before, now, range(place + 1, len(before))
                    ),
                )
                if side is not None
            ]
            if not sides:
                continue
            share: int = (width + handle) // len(sides)
            widths[sides[0]] += width + handle - share * (len(sides) - 1)
            if len(sides) == 2:
                widths[sides[1]] += share

        return widths

    def make_room(self, widths: dict[QWidget, int]) -> None:
        """Give each view newly shown (a new tab, an eye opened) room
        from the open views beside it: a third of its two neighbours'
        widths, each keeping a third, or half of its one neighbour's at
        an end; every other view keeps its width (`T.g~6` #g41).

        Arguments:
        * `widths` (`dict[QWidget, int]`): The widths of the views shown
          before and still shown (`give_to_neighbours()`).
        """
        # The views shown now, left to right; those new.
        order: list[QWidget] = [widget for widget, _ in self.shown_widths()]
        if not widths:
            return
        handle: int = self.splitter.handleWidth()
        place: int
        widget: QWidget
        for place, widget in enumerate(order):
            if widget in widths:
                continue

            # Its open neighbours, old ones only.
            sides: list[QWidget] = [
                side
                for side in (
                    next(
                        (
                            order[index]
                            for index in range(place - 1, -1, -1)
                            if order[index] in widths
                        ),
                        None,
                    ),
                    next(
                        (
                            order[index]
                            for index in range(place + 1, len(order))
                            if order[index] in widths
                        ),
                        None,
                    ),
                )
                if side is not None
            ]
            if not sides:
                continue

            # Its share; the neighbours split the rest, the left one the
            # odd pixel; one more handle comes out of it.
            pool: int = sum(widths[side] for side in sides) - handle
            mine: int = pool // (len(sides) + 1)
            rest: int = pool - mine
            widths[widget] = mine
            widths[sides[0]] = rest - rest // len(sides) * (len(sides) - 1)
            if len(sides) == 2:
                widths[sides[1]] = rest // 2

        # The splitter given them; hidden views as they are.
        sizes: list[int] = []
        index: int
        size: int
        for index, size in enumerate(self.splitter.sizes()):
            shown: QWidget | None = self.splitter.widget(index)
            sizes.append(
                widths.get(shown, size) if shown is not None else size
            )
        self.splitter.setSizes(sizes)

    @staticmethod
    def open_beside(
        before: list[tuple[QWidget, int]],
        now: dict[QWidget, int],
        places: range,
    ) -> QWidget | None:
        """Return the nearest open view still shown, looking through
        `before` at `places` in turn (#c32).

        Arguments:
        * `before` (`list[tuple[QWidget, int]]`): The shown widgets
          before the change, in order.
        * `now` (`dict[QWidget, int]`): The widgets shown now.
        * `places` (`range`): The places to look, nearest first.

        Returns:
        * (`QWidget | None`): The open view, or `None` if there is
          none on that side.
        """
        place: int
        for place in places:
            widget: QWidget = before[place][0]
            if widget in now:
                return widget
        return None

    def splitter_widths(self) -> dict[QWidget, int]:
        """Return each of the splitter's widgets' widths now.

        Returns:
        * (`dict[QWidget, int]`): Their widths, by widget.
        """
        widths: dict[QWidget, int] = {}
        index: int
        size: int
        for index, size in enumerate(self.splitter.sizes()):
            widget: QWidget | None = self.splitter.widget(index)
            if widget is not None:
                widths[widget] = size
        return widths

    def draw_bar(self) -> None:
        """Draw the tab bar: each tab's name, and why its eye is
        greyed."""
        holder: TabWindow = self.tab_window()
        titles: list[str] = []
        problems: list[str] = []
        place: int
        for place, tab in enumerate(holder.tabs):
            node: Node | None = self.tree.nodes.get(tab.node)
            titles.append(
                (f"WORKSPACE ({self.view})" if self.view else "WORKSPACE")
                if tab.node == TREE
                else self.preview_title()
                if tab.node == PREVIEW
                else tab.node
                if node is None
                else f"{node.label()} (template)"
                if node.kind == OUTLINE
                else node.label()
            )
            problems.append(
                self.model.tabs.eye_problem(self.tab_number(), place)
            )
        running: list[bool] = [
            self.tab_running(tab.node) for tab in holder.tabs
        ]

        # A running machine stays in view unless its controller says
        # it may be hidden (#b07a).
        index: int
        for index, busy in enumerate(running):
            shown: Tab = holder.tabs[index]
            if (
                busy
                and shown.eye
                and not problems[index]
                and self.kept_shown(shown.node)
            ):
                problems[index] = KEPT_SHOWN
        self.running_tabs = frozenset(
            tab.node
            for tab, busy in zip(holder.tabs, running, strict=True)
            if busy
        )
        # A running machine's tab is never selected (#c28).
        SELECTION[:] = [
            node for node in SELECTION if node not in self.running_tabs
        ]
        self.tab_problems = problems
        self.tree.setStyleSheet(
            f"QTreeWidget {{ background-color: {colors().tree_pane}; }}"
        )
        self.tab_bar.show_tabs(
            holder,
            titles,
            problems,
            running=running,
            selected=[tab.node in SELECTION for tab in holder.tabs],
            pages=[self.tab_page(tab.node) for tab in holder.tabs],
        )

        # "Preview ☐" follows its tab ([Undo] may bring it or take it).
        self.preview_box.blockSignals(True)
        self.preview_box.setChecked(holder.preview_place() >= 0)
        self.preview_box.blockSignals(False)
        self.draw_history()

        self.set_least_widths()
        self.show_movable_handles()
        self.line_up_tabs()
        self.line_up_timer.start()
        self.show_selected()

    def preview_title(self) -> str:
        """Return the preview tab's name: "Preview: NAME" (`T.d~8`
        #i42).

        Returns:
        * (`str`): The name, "Preview" alone before any node.
        """
        if not self.preview.node:
            return "Preview"
        return f"Preview: {self.tab_title(self.preview.node)}"

    def show_movable_handles(self) -> None:
        """Show only the handles that can move: those with an open view
        somewhere on each side (#b86)."""
        count: int = self.splitter.count()
        open_at: list[bool] = [
            widget is not None and not widget.isHidden()
            for widget in (
                self.splitter.widget(index) for index in range(count)
            )
        ]
        index: int
        for index in range(1, count):
            handle: QSplitterHandle | None = self.splitter.handle(index)
            if isinstance(handle, GripHandle):
                handle.set_movable(
                    any(open_at[:index]) and any(open_at[index:])
                )
        self.splitter.refresh()

    def set_least_widths(self) -> None:
        """Give each open pane, the tree's too, its tab's least width
        (an open view is never narrower than its tab, #c36) plus the
        room the closed tabs hang over it (`tabs.overhangs()`,
        `T.g~6` #g42), and the window their sum (#b69, #b74-#b79,
        #c06): the splitter's handles stop there, the window refuses to
        shrink below it, and Qt widens the window, only as far as
        needed, when an action raises it.
        """
        holder: TabWindow = self.tab_holder
        leasts: list[int] = [
            self.tab_bar.least_width(place)
            for place in range(len(holder.tabs))
        ]
        extra: dict[int, int] = overhangs(
            [tab.eye for tab in holder.tabs], leasts
        )
        total: int = 0
        place: int
        tab: Tab
        for place, tab in enumerate(holder.tabs):
            least: int = leasts[place]
            if not tab.eye:
                continue
            pane: QWidget = self.tab_widget(tab)
            wanted: int = least + extra.get(place, 0)
            pane.setMinimumWidth(wanted)
            total += wanted

        # With the handles between the regions: the splitter's least
        # width, which the window's layout makes the window's (with the
        # top line's, if wider).
        opened: int = sum(1 for tab in holder.tabs if tab.eye)
        total += self.splitter.handleWidth() * max(0, opened - 1)
        self.splitter.setMinimumWidth(total)

    def line_up_tabs(self) -> None:
        """Give the bar each open tab's view's place, so that every open
        tab spans the top of its view, edges lined up, the closed tabs
        hanging between (#b58, #b66, `T.g~6` #g42)."""
        holder: TabWindow = self.tab_holder
        origin: int = self.tab_bar.mapTo(self, QPoint(0, 0)).x()
        spans: list[tuple[int, int] | None] = []
        tab: Tab
        for tab in holder.tabs:
            widget: QWidget | None = (
                None
                if not tab.eye
                else self.tree_pane
                if tab.is_tree()
                else self.preview_pane
                if tab.is_preview()
                else self.tab_panels.get(tab.node)
            )
            if widget is None or widget.isHidden():
                spans.append(None)
            else:
                left: int = widget.mapTo(self, QPoint(0, 0)).x() - origin
                spans.append((left, widget.width()))
        self.tab_bar.set_spans(spans, [tab.eye for tab in holder.tabs])

    def watch_pane(self, widget: QWidget) -> None:
        """Line the tabs up again whenever a pane, or the splitter
        holding them, moves, resizes, shows or hides (#b58).

        Arguments:
        * `widget` (`QWidget`): The pane or the splitter; installing
          twice is harmless.
        """
        widget.installEventFilter(self.pane_watcher)

    def tab_panel(self, node: str) -> Panel:
        """Return a tab's panel, made and filled when it has none.

        Arguments:
        * `node` (`str`): The tab's node.

        Returns:
        * (`Panel`): Its panel.
        """
        if node in self.tab_panels:
            return self.tab_panels[node]
        panel: Panel = new_panel(len(self.tab_panels) + 1)
        self.adopt(panel)
        self.tab_panels[node] = panel
        # A node the view hides (a drawing's source opened by [Edit
        # Drawing], `T.ge~4` #o65a) is found in the whole tree.
        shown: Node | None = self.tree.nodes.get(node) or self.model_node(node)
        if shown is not None:
            panel.show_node(
                shown, application.current().units(self.model.shop)
            )
        return panel

    def model_node(self, node: str) -> Node | None:
        """Return a node of the whole tree, shown or not; for a file
        no layer's tree holds (a guide's diagram, its tree only of
        pages), a node of its own.

        Arguments:
        * `node` (`str`): Its path.

        Returns:
        * (`Node | None`): It, `None` for no such file.
        """
        found: Node
        if self.model.root is not None:
            for found in descendants(self.model.root):
                if str(found.path) == node:
                    return found
        path: Path = Path(node)
        if not path.is_file():
            return None
        found = Node(path.name, Kind.FILE, path)
        found.shown = path.name
        return found

    def drop_panel(self, panel: Panel) -> None:
        """Take away a closed tab's panel.

        Arguments:
        * `panel` (`Panel`): The panel.
        """
        panel.drop_machine()
        if panel in self.panels:
            self.panels.remove(panel)
        panel.hide()
        panel.setParent(None)
        panel.deleteLater()

    def hand_over(self, node: str, target: "Window") -> None:
        """Give a tab's panel to the window its tab moved to, as it is
        (its fields, its machine) (#G13).

        Arguments:
        * `node` (`str`): The tab's node.
        * `target` (`Window`): The window it moved to.
        """
        panel: Panel | None = self.tab_panels.pop(node, None)
        if panel is None or target is self:
            if panel is not None:
                self.tab_panels[node] = panel
            return
        if panel in self.panels:
            self.panels.remove(panel)

        # A fresh panel made for it there (a new window's) goes.
        fresh: Panel | None = target.tab_panels.pop(node, None)
        if fresh is not None:
            target.drop_panel(fresh)
        panel.clicked.disconnect()
        target.adopt(panel)
        target.tab_panels[node] = panel

    def window_of(self, holder: TabWindow) -> "Window | None":
        """Return the window showing some tabs.

        Arguments:
        * `holder` (`TabWindow`): The tabs.

        Returns:
        * (`Window | None`): Its window, `None` when none is open.
        """
        found: Window | None = next(
            (top for top in WINDOWS if top.tab_holder is holder), None
        )
        return found

    @recorded(Call.TAB_SELECT)
    def circle_clicked(self, place: int) -> None:
        """A tab's circle was clicked: it is selected, or no longer;
        a running machine's tab only says why it can not be (#c19,
        #c27, #c28).  One selection for every window, tree rows' too
        (`T.d~8` #i91).

        Arguments:
        * `place` (`int`): The tab's place.
        """
        self.toggle_selected(self.tab_holder.tabs[place].node)

    @recorded(Call.NODE_SELECT)
    def node_circle(self, node: str) -> None:
        """A tree row's circle was clicked: its node is selected, or no
        longer (`T.d~8` #i87); not an action, so no [Undo] (#i94).

        Arguments:
        * `node` (`str`): The node's path.
        """
        self.toggle_selected(node)

    def toggle_selected(self, node: str) -> None:
        """Select a node, or no longer: refused for a running machine's
        tab (#c28).

        Arguments:
        * `node` (`str`): The node.
        """
        if self.tab_running(node):
            self.model.say(tab_bar.RUNNING_SELECT, problem=True)
            return
        if node in SELECTION:
            SELECTION.remove(node)
        else:
            SELECTION.append(node)
        show_selection()

    @recorded(Call.SELECTION_CLEAR)
    def let_go(self) -> None:
        """Let every chosen tab and node go: a click on the tab bar's
        empty space (`T.was~7` #w95)."""
        clear_selection()

    def drag_selection(self) -> None:
        """Drag every selected node, from a selected tab's circle: the
        tree's drag, which a tab bar, the desktop or a shop takes
        (`T.d~8` #i88-#i90)."""
        self.drag_nodes(self.tree.paths_data(list(SELECTION)))

    def show_selected(self) -> None:
        """Show how many nodes are selected on the top line, and fill
        the tree's circles (`T.d~8` #i93)."""
        if CLEAR_SELECTION not in self.buttons:
            return  # Not made yet.
        count: int = len(SELECTION)
        self.selection_label.setText(f"{count} selected" if count else "")
        self.selection_label.setVisible(bool(count))
        self.buttons[CLEAR_SELECTION].setVisible(bool(count))
        self.tree.viewport().update()

    def dragged_nodes(self, place: int) -> list[str]:
        """Return the tabs a drag of one tab takes: every selected tab,
        in order, when it is selected; else only it (#c20).

        Arguments:
        * `place` (`int`): The tab dragged.

        Returns:
        * (`list[str]`): Their nodes.
        """
        return [self.tab_holder.tabs[place].node]

    @recorded(Call.TAB_DRAG)
    def move_tab(self, place: int, target: "Window", at: int) -> None:
        """Drop one of this window's tabs on a window's tab bar (#b08d,
        #b08f); a refusal is said on the top line (#b08g).

        Arguments:
        * `place` (`int`): The tab's place here.
        * `target` (`Window`): The window it is dropped on.
        * `at` (`int`): Where it lands on that bar.
        """
        # Recorded for [Undo] (#b54), as one step for several (#c20).
        nodes: list[str] = self.dragged_nodes(place)
        title: str = self.tab_title(self.tab_holder.tabs[place].node)
        text: str = (
            f"moved the {title} tab"
            if len(nodes) == 1
            else f"moved {len(nodes)} tabs"
        )
        key: str = f"move {' '.join(nodes)}"
        before: Snapshot = self.model.tabs.snapshot()
        try:
            try:
                if len(nodes) == 1:
                    self.model.tabs.move(
                        self.tab_number(), place, to=target.tab_number(), at=at
                    )
                else:
                    self.model.tabs.move_many(
                        self.tab_number(), nodes, to=target.tab_number(), at=at
                    )
            except TabsError as error:
                self.model.say(str(error), problem=True)
                return
            node: str
            for node in nodes:
                if target is not self and node not in (TREE, PREVIEW):
                    self.hand_over(node, target)
            self.show_tabs()
            target.show_tabs()
        finally:
            self.record_tabs(before, text, key)

    def tab_dropped(self, source: TabBar, place: int, at: int) -> None:
        """A tab dragged from a bar was dropped on this window's bar.

        Arguments:
        * `source` (`TabBar`): The bar it was dragged from.
        * `place` (`int`): Its place there.
        * `at` (`int`): Where it lands here.
        """
        top: Window | None = next(
            (other for other in WINDOWS if other.tab_bar is source), None
        )
        if top is not None:
            top.move_tab(place, self, at)

    def tab_left(self, place: int) -> None:
        """A tab was dropped outside every window: a new window.

        Arguments:
        * `place` (`int`): Its place here.
        """
        self.tab_to_desktop(place)

    @override
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Take a tab or node dragged over the window, so that a drop
        off the tab bar springs back (#b08g) (Qt's override).

        Arguments:
        * `event` (`QDragEnterEvent`): The drag.
        """
        data: QMimeData = event.mimeData()
        if data.hasFormat(TAB_MIME) or data.hasFormat(NODE_MIME):
            event.acceptProposedAction()

    @override
    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        """Show the bar's marker for a drag anywhere over the window,
        at the place nearest the pointer along the bar (#c29) (Qt's
        override).

        Arguments:
        * `event` (`QDragMoveEvent`): The drag.
        """
        event.acceptProposedAction()
        x: int | None = self.beside_bar(
            event.position().toPoint(), event.mimeData()
        )
        if x is None:
            self.tab_bar.mark.hide()
        else:
            self.tab_bar.show_mark(self.tab_bar.place_at(x))

    @override
    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        """Take the bar's marker away (Qt's override).

        Arguments:
        * `event` (`QDragLeaveEvent`): The leave.
        """
        super().dragLeaveEvent(event)
        self.tab_bar.mark.hide()

    @override
    def dropEvent(self, event: QDropEvent) -> None:
        """A drop anywhere over the window lands on its bar, at the
        place nearest the pointer (#c29); a tree item over the tree is
        left to the tree (#c30) (Qt's override).

        Arguments:
        * `event` (`QDropEvent`): The drop.
        """
        DROP_TAKEN[0] = True
        self.tab_bar.mark.hide()
        x: int | None = self.beside_bar(
            event.position().toPoint(), event.mimeData()
        )
        if x is not None and self.tab_bar.take_drop(event.mimeData(), x):
            event.acceptProposedAction()
            return
        event.ignore()

    def beside_bar(self, point: QPoint, data: QMimeData) -> int | None:
        """Return where along the bar a drop at a point lands: the
        pointer's x, kept to the bar's ends, anywhere over the window
        (#c29); `None` for a tree item over the tree, which the tree
        handles (#c30).

        Arguments:
        * `point` (`QPoint`): The point, in the window.
        * `data` (`QMimeData`): What is dragged.

        Returns:
        * (`int | None`): Its x along the bar, or `None`.
        """
        tree: QWidget = self.tree_pane
        if (
            data.hasFormat(NODE_MIME)
            and tree.isVisible()
            and tree.rect().contains(tree.mapFrom(self, point))
        ):
            return None
        inside: QPoint = self.tab_bar.mapFrom(self, point)
        return max(0, min(inside.x(), self.tab_bar.width() - 1))

    def tab_to_desktop(self, place: int) -> "Window":
        """Drop one of this window's tabs on the desktop: a new window
        (#b08d); a selected tab takes the whole selection, in its order
        (`T.d~8` #i88).

        Arguments:
        * `place` (`int`): The tab's place here.

        Returns:
        * (`Window`): The new window.
        """
        node: str = self.tab_holder.tabs[place].node
        return self.tabs_to_desktop(
            list(SELECTION) if node in SELECTION else [node]
        )

    @recorded(Call.TAB_TO_DESKTOP)
    def tabs_to_desktop(self, wanted: list[str]) -> "Window":
        """Drop tabs on the desktop, just these: one new window, as one
        [Undo] step (`T.d~8` #i94); those chosen stay so (`T.was~7`
        #w95).

        Arguments:
        * `wanted` (`list[str]`): The tabs' nodes, at least one; one
          alone is this window's.

        Returns:
        * (`Window`): The new window.
        """
        if len(wanted) > 1:
            gathered: Window | None = self.nodes_left("\n".join(wanted))
            assert gathered is not None
            return gathered
        place: int = [tab.node for tab in self.tab_holder.tabs].index(
            wanted[0]
        )

        # Recorded for [Undo] (#b54).
        nodes: list[str] = self.dragged_nodes(place)
        title: str = self.tab_title(self.tab_holder.tabs[place].node)
        text: str = (
            f"moved the {title} tab to a new window"
            if len(nodes) == 1
            else f"moved {len(nodes)} tabs to a new window"
        )
        key: str = ""
        before: Snapshot = self.model.tabs.snapshot()
        try:
            number: int = (
                self.model.tabs.to_desktop(self.tab_number(), place)
                if len(nodes) == 1
                else self.model.tabs.to_desktop_many(self.tab_number(), nodes)
            )
            top: Window = Window(
                self.model, holder=self.model.tabs.windows[number]
            )
            node: str
            for node in nodes:
                if node not in (TREE, PREVIEW):
                    self.hand_over(node, top)
            self.show_tabs()
            top.show_tabs()
            top.show()
            return top
        finally:
            self.record_tabs(before, text, key)

    @recorded(Call.NODE_TO_TABS)
    def node_to_tabs(self, node: str, at: int) -> None:
        """Drop a tree node on this window's tab bar (#a98): its tab
        opens there, or moves there with its panel.

        Arguments:
        * `node` (`str`): The node's path.
        * `at` (`int`): Where it lands on the bar.
        """
        # Recorded for [Undo] (#b54).
        title: str = self.tab_title(node)
        text: str = tab_bar.DROP_KEY[1] or f"dropped {title} on the tab bar"
        key: str = tab_bar.DROP_KEY[0]
        before: Snapshot = self.model.tabs.snapshot()
        try:
            found: tuple[int, int] | None = self.model.tabs.find(node)
            source: Window | None = (
                None
                if found is None
                else self.window_of(self.model.tabs.windows[found[0]])
            )
            self.model.tabs.open_at(self.tab_number(), node, at=at)
            if source is not None and source is not self:
                source.hand_over(node, self)
                source.show_tabs()
            self.show_tabs()
        finally:
            self.record_tabs(before, text, key)

    @recorded(Call.NODE_TO_DESKTOP)
    def node_to_desktop(self, node: str) -> "Window":
        """Drop a tree node on the desktop (#a98): a new window with
        its tab.

        Arguments:
        * `node` (`str`): The node's path.

        Returns:
        * (`Window`): The new window.
        """
        # Recorded for [Undo] (#b54).
        title: str = self.tab_title(node)
        text: str = tab_bar.DROP_KEY[1] or f"opened {title} in a new window"
        key: str = tab_bar.DROP_KEY[0]
        before: Snapshot = self.model.tabs.snapshot()
        try:
            found: tuple[int, int] | None = self.model.tabs.find(node)
            source: Window | None = (
                None
                if found is None
                else self.window_of(self.model.tabs.windows[found[0]])
            )
            number: int = self.model.tabs.node_to_desktop(node)
            top: Window = Window(
                self.model, holder=self.model.tabs.windows[number]
            )
            if source is not None:
                source.hand_over(node, top)
                source.show_tabs()
            top.show_tabs()
            top.show()
            return top
        finally:
            self.record_tabs(before, text, key)

    def tab_name(self, place: int) -> None:
        """A tab's name was clicked: it shows and is focused (#b09).

        Arguments:
        * `place` (`int`): The tab's place.
        """
        self.model.tabs.click_tab(self.tab_number(), place)
        self.show_tabs()

    def tab_eye(self, place: int) -> None:
        """A tab's view shows or hides (#b03): a click on the focused
        tab closes it (#g47), and [Undo] puts it back.

        Arguments:
        * `place` (`int`): The tab's place.
        """
        # Recorded for [Undo] (#b54).
        title: str = self.tab_title(self.tab_holder.tabs[place].node)
        verb: str = "hid" if self.tab_holder.tabs[place].eye else "showed"
        text: str = f"{verb} the {title} tab"
        key: str = f"eye {self.tab_holder.tabs[place].node}"
        before: Snapshot = self.model.tabs.snapshot()
        try:
            try:
                self.model.tabs.toggle_eye(self.tab_number(), place)
            except TabsError as error:
                self.model.say(str(error), problem=True)
            self.show_tabs()
        finally:
            self.record_tabs(before, text, key)

    @recorded(Call.TAB_CLOSE)
    def tab_close(self, place: int) -> None:
        """A tab's X was clicked: it closes (#b05).

        Arguments:
        * `place` (`int`): The tab's place.
        """
        # The preview's X unticks Preview (`T.d~8` #i60).
        if self.tab_holder.tabs[place].is_preview():
            self.preview_toggle(False)
            return

        # Recorded for [Undo] (#b54).
        title: str = self.tab_title(self.tab_holder.tabs[place].node)
        text: str = f"closed the {title} tab"
        key: str = ""
        before: Snapshot = self.model.tabs.snapshot()
        try:
            # A running machine's X is refused (#b08h; greyed in #G15).
            node: str = self.tab_holder.tabs[place].node
            panel: Panel | None = self.tab_panels.get(node)
            if panel is not None and any(
                is_active(machine) for machine in panel.machines
            ):
                self.model.say(
                    f"{panel.machines[0].name} is running: stop it before "
                    "closing its tab.",
                    problem=True,
                )
                return
            try:
                self.model.tabs.close(self.tab_number(), place)
            except TabsError as error:
                self.model.say(str(error), problem=True)
            self.show_tabs()
        finally:
            self.record_tabs(before, text, key)

    def select_item(self, item: QTreeWidgetItem) -> None:
        """Show a tree item in the current panel (#122).

        Arguments:
        * `item` (`QTreeWidgetItem`): The item clicked.
        """
        node: Node | None = self.tree.node_of(item)
        if node is not None:
            name: str = self.connected_name(node)
            book: Node | None = self.book_of(node)
            if name:
                self.open_machine(name)
            elif book is not None:
                self.open_chapter(book, node)
            else:
                # A node with a tab already: shown again, afresh.
                shown: bool = self.model.tabs.find(str(node.path)) is not None
                self.click_node(str(node.path))
                if shown:
                    self.free_panel().show_node(
                        node, application.current().units(self.model.shop)
                    )

            # This window's tree is the History's focus now (#a59).
            self.model.history.focus = self.focus

            # Seen now (#G6): its mark goes, and its branches' counts.
            if not self.walking:
                self.anchor = str(node.path)
            if self.model.look_at(node):
                self.tree.relabel(item)
        self.show_new_buttons()

    def book_of(self, node: Node) -> Node | None:
        """Return the book a chapter is in, if it is one (#b08c).

        Arguments:
        * `node` (`Node`): A tree item.

        Returns:
        * (`Node | None`): The book, `None` for anything not a book's
          chapter.
        """
        if node.kind != DOCUMENT:
            return None
        book: Node
        for book in self.tree.nodes.values():
            if book.kind == BOOK and any(
                chapter is node for chapter in book.walk()[1:]
            ):
                return book
        return None

    def open_chapter(self, book: Node, chapter: Node) -> None:
        """Show a chapter in its book's one tab, which stays on the
        book; its Back and Forward walk the chapters (#b08c).

        Arguments:
        * `book` (`Node`): The book.
        * `chapter` (`Node`): The chapter clicked.
        """
        self.click_node(str(book.path))
        holder: Window = next(
            (top for top in WINDOWS if str(book.path) in top.tab_panels),
            self,
        )
        view: QWidget | None = holder.tab_panels[str(book.path)].summary
        if isinstance(view, DocView):
            view.browser.setSource(QUrl.fromLocalFile(str(chapter.path)))

    def walked(self) -> TreeView:
        """Return the tree the anchor is in: the window's, the one
        tree since the Browsing tab went (`T.d~8` #S5, #i17).

        Returns:
        * (`TreeView`): The tree.
        """
        return self.tree

    def fresh_nodes(self) -> list[Node]:
        """Return the New and Changed items under the anchor (the item
        last clicked), in the tree's order (#998).

        Returns:
        * (`list[Node]`): The anchor and those under it that are New
          or Changed.
        """
        anchor: Node | None = self.walked().nodes.get(self.anchor)
        if anchor is None:
            return []
        return [node for node in anchor.walk() if node.fresh != Fresh.SEEN]

    def step_new(self, step: int) -> None:
        """Show the next ([Next New], `step` 1) or previous ([Prev
        New], -1) New or Changed item under the anchor (#G6).

        Arguments:
        * `step` (`int`): 1 or -1.
        """
        found: Node | None = self.new_neighbor(step)
        if found is None:
            return
        tree: TreeView = self.walked()
        item: QTreeWidgetItem | None = tree.item_at_path(found.path)
        if item is None:
            return
        tree.scrollToItem(item)
        tree.setCurrentItem(item)
        self.walking = True
        try:
            self.select_item(item)
        finally:
            self.walking = False

    def new_neighbor(self, step: int) -> Node | None:
        """Return the New or Changed item after (or before) the one
        shown, under the anchor.

        Arguments:
        * `step` (`int`): 1 for after, -1 for before.

        Returns:
        * (`Node | None`): The item, `None` when there is none.
        """
        anchor: Node | None = self.walked().nodes.get(self.anchor)
        if anchor is None:
            return None
        order: list[Node] = anchor.walk()
        # A window holding only its tree tab has no panel (#b53).
        shown: Node | None = (
            self.panels[self.current].node if self.panels else None
        )
        here: int = next(
            (
                index
                for index, node in enumerate(order)
                if shown is not None and node.path == shown.path
            ),
            0 if step > 0 else len(order),
        )
        candidates: list[Node] = (
            order[here + 1 :] if step > 0 else list(reversed(order[:here]))
        )
        return next(
            (node for node in candidates if node.fresh != Fresh.SEEN), None
        )

    def show_new_buttons(self) -> None:
        """Grey [Prev New], [Next New] and [Clear New] when they have
        nothing to do under the anchor, saying why (#G6)."""
        moves: tuple[tuple[str, int], ...] = (
            (PREV_NEW, -1),
            (NEXT_NEW, 1),
        )
        for label, step in moves:
            found: Node | None = self.new_neighbor(step)
            self.buttons[label].setEnabled(found is not None)
            self.buttons[label].setToolTip(
                f"Show {found.name}"
                if found is not None
                else "Nothing new that way under the item clicked"
            )
        fresh: bool = bool(self.fresh_nodes())
        self.buttons[CLEAR_NEW].setEnabled(fresh)
        self.buttons[CLEAR_NEW].setToolTip(
            "Mark everything under the item clicked as seen"
            if fresh
            else "Nothing new under the item clicked"
        )

    def new_tool(self, outline: Path) -> None:
        """Make a tool from a kind's outline and show it, ready to fill
        in ([New KIND], #G9); a problem is said.

        Arguments:
        * `outline` (`Path`): The kind's `KIND.mechdraw.toml`.
        """
        try:
            path: Path = self.model.new_tool(outline)
        except (ValueError, OSError) as error:
            self.model.say(str(error), problem=True)
            return
        self.open_path(str(path))

    def viewed_roots(self) -> list[Node]:
        """Return the top sections (`T.d~8` #j54-#j57, #j64): "Views"
        (`T.g~6` #S5), a line, "Layers", every layer as this window's
        view leaves it (each shop filtered, the Guide and the notes
        not), and, unless a filter hides it, a line and "Designs".

        Returns:
        * (`list[Node]`): The top nodes.
        """
        self.hidden_by = {}
        self.marks_to = {}
        self.looks = {}
        self.reasons = {}
        self.focus_kept = False
        if self.model.root is None:
            return []
        running: list[Filter] = self.running_filters()
        marks: list[Mark] = [
            each for each in self.catalog.marks if each.name in self.marks_on
        ]
        layers: list[Node] = []
        states: Callable[[Path], frozenset[State]] = self.node_states()
        revealed: dict[Path, str] = self.revealed()
        used: set[str] = set()
        shops: bool = False
        node: Node
        for node in self.model.root.children:
            if node.kind != SHOP:
                # Not filtered, but kept or hidden whole (#m92); the
                # Guide's node by the Guide's directory (#o23a).
                keeper: str = layer_keeper(
                    identity.current().guide
                    if node.kind == ROOT
                    else node.path,
                    running,
                )
                if keeper:
                    gone: Node = copy.copy(node)
                    gone.children = []
                    mark_layer(gone, LayerState.FILTERED)
                    self.reasons[node.path] = f"hidden whole by {keeper}"
                    layers.append(gone)
                    continue

                # Kept whole: each Keep picked it (`T.ge~4` #o07).
                used |= {
                    each.name for each in running if each.verb == Verb.KEEP
                }
                self.looks |= looks(node, marks, {}, states=states)
                layers.append(node)
            else:
                shown = apply(node, running, states=states, revealed=revealed)
                used |= shown.used
                shops = True
                self.hidden_by |= shown.hidden_by
                self.marks_to |= shown.marks_to
                self.reasons |= shown.reasons
                self.focus_kept |= bool(
                    shown.revealed_only & self.focused_node()
                )
                self.looks |= looks(node, marks, shown.marks_to, states=states)
                carry_fresh(node, shown.root, shown.marks_to)
                if node.children and not shown.root.children:
                    mark_layer(shown.root, LayerState.FILTERED)  # (#j62)
                layers.append(shown.root)

        # The sections, Views first: they decide what the rest shows
        # (`T.d~8` #j64); a line between each two.
        roots: list[Node] = []
        if self.catalog.views:
            roots += [
                views_node(
                    self.catalog,
                    active=self.view,
                    filters=[
                        (
                            each,
                            on,
                            on and shops and each.name not in used,
                        )
                        for each, on in self.active_filters()
                    ],
                    marks_on=self.marks_on,
                    important=self.show_important,
                ),
                rule_node(1),
            ]
        # Layers, a switch each; a line; Tree, what the enabled ones
        # hold (`T.g~6` #m06-#m10).
        enabled: list[bool] = [
            layer_shown(each.switch) if each.switch else True
            for each in layers
        ]
        roots += [
            switches_node(layers, enabled),
            rule_node(2),
            tree_node(
                [each for each, on in zip(layers, enabled, strict=True) if on]
            ),
        ]
        return roots

    def active_filters(self) -> list[tuple[Filter, bool]]:
        """Return the active view's filters in this window's order,
        each with whether it runs (`T.g~6` #S5).

        Returns:
        * (`list[tuple[Filter, bool]]`): The filters; none when the
          view is gone or names a filter not known.
        """
        view = self.catalog.view(self.view)
        if view is None:
            return []
        try:
            chosen: tuple[Filter, ...] = resolve(view, self.catalog.filters)
        except FilterError:
            return []  # Said when the catalog was read.
        left: dict[str, Filter] = {each.name: each for each in chosen}
        ordered: list[Filter] = [
            left.pop(name)
            for name in self.view_orders.get(self.view, [])
            if name in left
        ] + [each for each in chosen if each.name in left]
        off: set[str] = self.filters_off.get(self.view, set())
        return [(each, each.name not in off) for each in ordered]

    def running_filters(self) -> list[Filter]:
        """Return the active view's filters that run, in order.

        Returns:
        * (`list[Filter]`): The filters.
        """
        return [each for each, on in self.active_filters() if on]

    def revealed(self) -> dict[Path, str]:
        """Return the nodes shown whatever the view hides, and why
        (`T.g~6` #k35): the focused tab's node, and, while the switch
        is on, every node with an Important issue.

        Returns:
        * (`dict[Path, str]`): The nodes, by path.
        """
        found: dict[Path, str] = dict.fromkeys(self.focused_node(), FOCUSED)
        if self.show_important:
            path: str
            issues: list[Issue]
            for path, issues in self.model.node_issues().items():
                if any(each.severity == Severity.IMPORTANT for each in issues):
                    found.setdefault(Path(path), IMPORTANT)
        return found

    def issue_counts(self) -> dict[str, dict[str, int]]:
        """Return each shown node's issues counted by severity, those
        of a node the filters hide on its nearest shown ancestor
        (`T.d~8` #j14).

        Returns:
        * (`dict[str, dict[str, int]]`): The counts, by node path.
        """
        counts: dict[str, Counter[str]] = {}
        path: str
        found: list[Issue]
        for path, found in self.model.node_issues().items():
            shown: Path | None = self.marks_to.get(Path(path))
            key: str = path if shown is None else str(shown)
            counts.setdefault(key, Counter()).update(
                str(each.severity) for each in found
            )
        return {key: dict(count) for key, count in counts.items()}

    def use_catalog(self, catalog: Catalog | None = None) -> None:
        """Take the views, filters and marks again (read again when
        none is given, saying a bad file), keeping the active view
        when it is still there, else Tidy; the tree filled again.

        Arguments:
        * `catalog` (`Catalog | None`): The catalog; `None` to read it.
        """
        if catalog is None:
            try:
                catalog = read_catalog()
            except FilterError as error:
                self.model.say(str(error), problem=True)
                return
        self.catalog = catalog
        if catalog.view(self.view) is None:
            self.view = FIRST_VIEW
        self.tree_views = None
        self.redraw()
        self.draw_bar()

    def mine_problem(self, path: Path, name: str) -> str:
        """Return why a shipped view, filter or mark may not be copied
        to the user's own under a name ("" when it may, `T.g~6`
        #k58).

        Arguments:
        * `path` (`Path`): The shipped file.
        * `name` (`str`): The copy's name.

        Returns:
        * (`str`): Why not.
        """
        return filters.copy_problem(path, name, self.catalog)

    def copy_to_mine(self, path: Path, name: str) -> None:
        """Copy a shipped view, filter or mark to the user's own under
        a name, with its page ([Copy to Mine], `T.g~6` #k58): one
        [Undo] takes it away; every window reads them again.

        Arguments:
        * `path` (`Path`): The shipped file.
        * `name` (`str`): The copy's name.
        """
        why: str = self.mine_problem(path, name)
        if why:
            self.model.say(f"Not copied: {why}", problem=True)
            return
        target: Path = mine_place(path, name)
        try:
            with self.model.history.action(f"copied {name}") as action:
                action.touch(target.parent)
                copy_to_mine(path, name)
        except (OSError, ValueError) as error:
            self.model.say(f"Not copied: {error}", problem=True)
            return
        each: Window
        for each in WINDOWS:
            each.use_catalog()
        self.model.say(f"Copied to {target.parent}: yours to change.")

    def switch_box(self, box: str, name: str, on: bool) -> None:
        """A box under Views clicked (`T.g~6` #S5): what it switches.

        Arguments:
        * `box` (`str`): What it switches (a `Box`).
        * `name` (`str`): Its name.
        * `on` (`bool`): Its tick.
        """
        kind: Box = Box(box)
        match kind:
            case Box.VIEW if on:
                self.choose_view(name)
            case Box.VIEW:
                # The active view stays: one is always chosen.
                self.tree_views = None
                self.redraw()
            case Box.FILTER:
                self.switch_filter(name, on)
            case Box.MARK:
                self.switch_mark(name, on)
            case Box.IMPORTANT:
                self.switch_important(on)
            case _:
                assert_never(kind)

    @recorded(Call.VIEW_CHOOSE)
    def choose_view(self, name: str) -> None:
        """Make a view the active one, in this window (`T.g~6` #k57).
        Not an action: no [Undo], as ticking a box.

        Arguments:
        * `name` (`str`): The view.

        Raises:
        * `ValueError`: When there is no such view.
        """
        if self.catalog.view(name) is None:
            known: str = ", ".join(each.name for each in self.catalog.views)
            raise ValueError(f"no view `{name}`; there are: {known}")
        self.view = name
        self.redraw()
        self.draw_bar()

    def filter_names(self) -> list[str]:
        """Return the active view's filters' names, in this window's
        order.

        Returns:
        * (`list[str]`): The names.
        """
        return [each.name for each, _on in self.active_filters()]

    @recorded(Call.FILTER_SWITCH)
    def switch_filter(self, name: str, on: bool) -> None:
        """Run one of the active view's filters, or leave it out, in
        this window (`T.g~6` #S5).

        Arguments:
        * `name` (`str`): The filter.
        * `on` (`bool`): True to run it.

        Raises:
        * `ValueError`: When the active view has no such filter.
        """
        names: list[str] = self.filter_names()
        if name not in names:
            raise ValueError(
                f"{self.view} has no filter `{name}`; it has: "
                + ", ".join(names)
            )
        off: set[str] = self.filters_off.setdefault(self.view, set())
        if on:
            off.discard(name)
        else:
            off.add(name)
        self.redraw()
        self.draw_bar()

    @recorded(Call.FILTER_RANK)
    def rank_filter(self, name: str, before: str) -> None:
        """One of the active view's filters dragged onto another: run
        just before it; "" runs it last (`T.g~6` #S5).  This window's
        order, kept with its layout; not an action: no [Undo].

        Arguments:
        * `name` (`str`): The filter moved.
        * `before` (`str`): The filter it goes before; "" for the end.

        Raises:
        * `ValueError`: When either is not one of the view's filters.
        """
        names: list[str] = self.filter_names()
        if name not in names or (before and before not in names):
            raise ValueError(
                f"{self.view} has no filter "
                f"`{name if name not in names else before}`"
            )
        if name == before:
            return
        names.remove(name)
        names.insert(names.index(before) if before else len(names), name)
        self.view_orders[self.view] = names
        self.redraw()
        self.draw_bar()

    @recorded(Call.MARK_SWITCH)
    def switch_mark(self, name: str, on: bool) -> None:
        """Switch a mark on or off, in this window (`T.g~6` #k59).

        Arguments:
        * `name` (`str`): The mark.
        * `on` (`bool`): True to switch it on.

        Raises:
        * `ValueError`: When there is no such mark.
        """
        known: list[str] = [each.name for each in self.catalog.marks]
        if name not in known:
            raise ValueError(
                f"no mark `{name}`; there are: {', '.join(known)}"
            )
        if on:
            self.marks_on.add(name)
        else:
            self.marks_on.discard(name)
        self.redraw()

    @recorded(Call.IMPORTANT_SWITCH)
    def switch_important(self, on: bool) -> None:
        """Show the nodes with Important issues whatever the view
        hides, or not, in this window (`T.g~6` #k35).

        Arguments:
        * `on` (`bool`): True to show them.
        """
        self.show_important = on
        self.redraw()

    def restore_views(self, row: dict[str, object]) -> None:
        """Take a layout's view, filter order, filters left out, marks
        and Important switch (`T.g~6` #S5).  A layout saved before
        views were lists of filters (its `views` the ticks of its
        day) gets Tidy, its marks those it ticked.

        Arguments:
        * `row` (`dict[str, object]`): The window's layout, as read.
        """
        view: object = row.get("view")
        if isinstance(view, str) and self.catalog.view(view) is not None:
            self.view = view
        orders: object = row.get("view_filters")
        if isinstance(orders, dict):
            self.view_orders = {
                str(key): [str(name) for name in value]
                for key, value in orders.items()
                if isinstance(value, list)
            }
        off: object = row.get("filters_off")
        if isinstance(off, dict):
            self.filters_off = {
                str(key): {str(name) for name in value}
                for key, value in off.items()
                if isinstance(value, list)
            }
        old: object = row.get("views", row.get("filters"))
        marks: object = row.get("marks", old)
        if isinstance(marks, list):
            self.marks_on = {
                each.name for each in self.catalog.marks if each.name in marks
            }
        important: object = row.get("important")
        if isinstance(important, bool):
            self.show_important = important
        elif isinstance(old, list):
            self.show_important = "Show Important Issues" in old
        self.redraw()

    def node_states(self) -> Callable[[Path], frozenset[State]]:
        """Return a function giving a node's states, for views that
        pick by them (`T.g~6` #S7): New or Changed, and its issues.

        Returns:
        * (`Callable[[Path], frozenset[State]]`): The function, by the
          node's path.
        """
        # Each node's freshness, and its issues' severities, by path.
        fresh: dict[Path, Fresh] = {}
        node: Node
        if self.model.root is not None:
            for node in self.model.root.walk():
                fresh[node.path] = node.fresh
        severities: dict[Path, set[str]] = {
            Path(path): {str(each.severity) for each in found}
            for path, found in self.model.node_issues().items()
        }

        def states(path: Path) -> frozenset[State]:
            """Return a node's states.

            Arguments:
            * `path` (`Path`): The node's path.

            Returns:
            * (`frozenset[State]`): Its states.
            """
            found: set[State] = set()
            match fresh.get(path, Fresh.SEEN):
                case Fresh.NEW:
                    found.add(State.NEW)
                case Fresh.CHANGED:
                    found.add(State.CHANGED)
                case Fresh.SEEN:
                    pass
                case _:
                    assert_never(fresh[path])
            issues: set[str] = severities.get(path, set())
            if issues:
                found.add(State.ISSUES)
            if str(Severity.IMPORTANT) in issues:
                found.add(State.IMPORTANT)
            return frozenset(found)

        return states

    def focused_node(self) -> frozenset[Path]:
        """Return the focused tab's node, which views never hide
        (`T.g~6` #S7, #k35): none for the tree's or the preview's.

        Returns:
        * (`frozenset[Path]`): The node's path, or nothing.
        """
        tabs: list[Tab] = self.tab_holder.tabs
        focus: int = self.tab_holder.focus
        if not 0 <= focus < len(tabs) or tabs[focus].node.startswith("("):
            return frozenset()
        return frozenset({Path(tabs[focus].node)})

    def refill_for_focus(self) -> None:
        """Fill the tree again when the focused node changed since it
        was filled (`show_tabs()`, `T.g~6` #S7)."""
        if self.tree_views is not None and self.tree_views != self.view_key():
            self.redraw()

    def view_key(self) -> tuple[str, ...]:
        """Return what the tree is filled for: the view, its filters
        in order and whether each runs, the marks on, the Important
        switch, and the focused node (`focused_node()`).

        Returns:
        * (`tuple[str, ...]`): The words.
        """
        return (
            self.view,
            *(f"{each.name}={on}" for each, on in self.active_filters()),
            *sorted(self.marks_on),
            f"important={self.show_important}",
            *map(str, self.focused_node()),
        )

    def switch_layer(self, name: str, on: bool) -> None:
        """A layer's switch ticked or not (`T.d~8` #i16): kept, and
        every window's pages shown again with its notes or without.

        Arguments:
        * `name` (`str`): The layer.
        * `on` (`bool`): True to switch it on.
        """
        self.model.switch_layer(name, on)
        top: Window
        view: DocView
        for top in WINDOWS:
            for view in top.findChildren(DocView):
                view.notes.reload_page()

    def add_source_here(self) -> None:
        """[Add Source] on the top line (`T.d~8` #i57): ask for a
        shop or a notes layer to follow, floating over this window's
        panels; a shop is followed by one's first own shop."""
        places: list[Path] = self.model.own_places()
        dialog: AddSourceDialog = AddSourceDialog(
            self, self.model, places[0] if places else None
        )
        prompt.float_in(self.splitter, dialog)

    def source_chosen(self, name: str, word: str, to: str = "") -> None:
        """Update, Remove or Rename a followed source by its layer's
        name (`T.d~8` #S4; MCP's `source_action`): fetch it again, stop
        following it, or name it `to` (`T.was~7` #w55).

        Arguments:
        * `name` (`str`): Its layer's name.
        * `word` (`str`): `UPDATE`, `REMOVE` or `RENAME`.
        * `to` (`str`): The new name, for `RENAME`.
        """
        switch: Switch | None = next(
            (each for each in self.model.switches() if each.name == name),
            None,
        )
        if switch is None or not switch.url:
            return
        try:
            if word == UPDATE:
                self.model.update_source(switch.root)
            elif word == REMOVE:
                self.model.remove_source(switch.url)
            elif word == RENAME:
                self.source_renamed(switch.url, to)
        except SourcesError as error:
            self.model.say(str(error), problem=True)

    def ask_undecided(self) -> None:
        """Ask, in the tree, whether to follow each shop one's shops
        list but one has not yet chosen to follow or not (`T.was~7`
        #w69); one left unanswered is asked at the next start."""
        # Called by a timer from `run()`: its window may be gone since.
        if self not in WINDOWS:
            return
        place: Path
        source: Source
        for place, source in self.model.undecided():
            answer: str | None = prompt.ask_choice(
                self.tree,
                "Follow a source?",
                f"Your shop {place.name} follows {source.name} "
                f"({source.url}).  Follow it here too?  It is fetched "
                "only once you choose [Follow].",
                [FOLLOW, DO_NOT_FOLLOW],
            )
            if answer is None:
                continue
            self.source_decided(source.url, follow=answer == FOLLOW)

    def source_decided(self, url: str, *, follow: bool) -> None:
        """Follow a shop one's shops list, or not (`T.was~7` #w69;
        MCP's `source_follow`).

        Arguments:
        * `url` (`str`): Its URL.
        * `follow` (`bool`): True to follow it.
        """
        try:
            self.model.decide_source(url, follow=follow)
        except (WorkspaceError, OSError) as error:
            self.model.say(f"Not kept: {error}", problem=True)

    def rename_source(self, panel: Panel) -> None:
        """Give the followed source a panel shows another name
        ([Rename Source], `T.was~7` #w55), asked in the panel.

        Arguments:
        * `panel` (`Panel`): The panel showing its root.
        """
        if panel.node is None:
            return
        place: Path = panel.node.path.parent.resolve()
        url: str | None = self.model.source_urls.get(place)
        if url is None:
            return
        name: str | None = prompt.ask_text(
            panel,
            "Rename Source",
            f"A new name for {self.model.source_names.get(place, '')}:",
        )
        if name:
            self.source_renamed(url, name)

    def source_renamed(self, url: str, name: str) -> None:
        """Rename a followed source, saying why not when it can not
        be (`T.was~7` #w55).

        Arguments:
        * `url` (`str`): Its URL.
        * `name` (`str`): The new name.
        """
        try:
            self.model.rename_source(url, name)
        except (ValueError, SourcesError, OSError) as error:
            self.model.say(f"Not renamed: {error}", problem=True)

    def remove_source(self, panel: Panel) -> None:
        """Stop following the source a panel shows ([Remove Source],
        `T.d~8` #h81).

        Arguments:
        * `panel` (`Panel`): The panel showing its root.
        """
        if panel.node is None:
            return
        url: str | None = self.model.source_urls.get(
            panel.node.path.parent.resolve()
        )
        if url is None:
            return
        try:
            self.model.remove_source(url)
        except SourcesError as error:
            self.model.say(str(error), problem=True)

    def update_source(self, panel: Panel) -> None:
        """Fetch a followed shop again ([Update Source], #G8).

        Arguments:
        * `panel` (`Panel`): The panel showing its root.
        """
        if panel.node is None:
            return
        try:
            self.model.update_source(panel.node.path.parent)
        except SourcesError as error:
            self.model.say(str(error), problem=True)

    def settle_copy(self, path: Path, theirs: bool) -> None:
        """Take theirs or keep mine (a panel's `settle_copy`, #a33).

        Arguments:
        * `path` (`Path`): The item's `.toml`.
        * `theirs` (`bool`): True for [Take Theirs].
        """
        try:
            self.model.settle_copy(path, theirs=theirs)
        except OSError as error:
            self.model.say(str(error), problem=True)

    def hide_state(self, path: Path) -> bool | None:
        """Return whether an item is hidden, `None` when it may not be
        (a panel's `hide_state`, #G7).

        Arguments:
        * `path` (`Path`): The item's file.

        Returns:
        * (`bool | None`): Hidden or not, or `None`.
        """
        if not self.model.can_hide(path):
            return None
        return self.model.is_hidden(path)

    def clear_new(self) -> None:
        """Mark everything under the anchor seen ([Clear New])."""
        anchor: Node | None = self.walked().nodes.get(self.anchor)
        if anchor is not None:
            self.model.clear_new(anchor)

    def show_root(self) -> None:
        """Show the tree's root, its root page in front, when no panel
        shows anything yet (`T.d~8` #955), nor the Preview (a first
        start's front page, `T.ge~4` #S4).
        """
        if self.preview.node or any(
            panel.node is not None for panel in self.all_panels()
        ):
            return
        item: QTreeWidgetItem | None = self.tree.topLevelItem(0)
        if item is not None:
            self.tree.setCurrentItem(item)
            self.select_item(item)

    def focus(self) -> Focus:
        """Return the tree's focus now: its selected item and open
        branches (the History's `focus`, #a59).

        Returns:
        * (`Focus`): The focus.
        """
        tree: TreeView = self.walked()
        item: QTreeWidgetItem | None = tree.currentItem()
        node: Node | None = None if item is None else tree.node_of(item)
        return Focus(
            "" if node is None else str(node.path),
            tuple(sorted(self.tree.opened())),
        )

    def show_undone(self, changed: list[Path], focus: Focus) -> None:
        """Read the trees again after an undo or redo, put the tree's
        focus back (`show_undone_tree()`), then the page's notes
        (`T.d~8` #S8).

        Arguments:
        * `changed` (`list[Path]`): The files the undo or redo changed.
        * `focus` (`Focus`): The focus to put back.
        """
        # The pages' notes and note editors shown as the file now has
        # them (`T.d~8` #S2).
        self.show_undone_tree(changed, focus)
        view: DocView
        for view in self.doc_views():
            view.notes.after_history()
        for panel in self.panels:
            if panel.note_edit is not None:
                panel.note_edit.load(None)

    def doc_views(self) -> list[DocView]:
        """Return the page viewers of this window's panels.

        Returns:
        * (`list[DocView]`): Each panel's [Page] view and document.
        """
        return [
            view
            for panel in self.panels
            for view in (panel.page_view, panel.summary)
            if isinstance(view, DocView)
        ]

    def show_undone_tree(self, changed: list[Path], focus: Focus) -> None:
        """Read the trees again after an undo or redo, and put the
        tree's focus back as it was (#a59): its open branches, and its
        selected item or the nearest one above it still there; with no
        focus kept, show what changed (`T.d~8` #a16).

        Arguments:
        * `changed` (`list[Path]`): The files the undo or redo changed.
        * `focus` (`Focus`): The focus to put back.
        """
        self.model.reload_tree()
        self.redraw()
        if focus.selected:
            for path in focus.opened:
                branch: QTreeWidgetItem | None = self.tree.nodes_item(path)
                if branch is not None:
                    branch.setExpanded(True)
            selected: Path = Path(focus.selected)
            trees: list[TreeView] = [self.tree]
            for place in (selected, *selected.parents):
                for tree in trees:
                    found: QTreeWidgetItem | None = tree.nodes_item(str(place))
                    if found is not None:
                        tree.scrollToItem(found)
                        tree.setCurrentItem(found)
                        self.select_item(found)
                        return
        # The files themselves first, then where they were; a shop's
        # root is its `shop.toml`.
        places: list[Path] = [
            *changed,
            *(
                where
                for path in changed
                for place in path.parents
                for where in (
                    place,
                    place / application.current().root_file(),
                )
            ),
        ]
        # A note changed: the page stays shown, not its notes file
        # under Private Notes (`T.d~8` #S7).
        settings: Path | None = self.model.workspace
        kept: Path | None = (
            None
            if settings is None
            else notes_file(copies_home(settings)).resolve()
        )
        for place in places:
            if kept is not None and place.resolve().is_relative_to(kept):
                continue
            item: QTreeWidgetItem | None = self.tree.item_at_path(
                place.resolve()
            )
            if item is not None:
                self.tree.scrollToItem(item)
                self.tree.setCurrentItem(item)
                self.select_item(item)
                return

    def open_path(self, path: str) -> None:
        """Show the tree item at a path, as if clicked (#757).

        Arguments:
        * `path` (`str`): Its file or directory.
        """
        item: QTreeWidgetItem | None = self.tree.item_at_path(
            Path(path).resolve()
        )
        # A file just made or moved (`T.sa~6.11` #783h): read the
        # trees again, then look once more.
        if item is None and Path(path).exists():
            self.model.reload_tree()
            item = self.tree.item_at_path(Path(path).resolve())
        if item is not None:
            self.tree.setCurrentItem(item)
            self.select_item(item)

    def show_in_page(self, diagram: Path) -> None:
        """[Show in Page] (`T.ge~4` #u16): the window with the
        diagram's page's tab (else this one, the tab opened here) to
        the front, the page chosen, "Preview" ticked, the drawing
        scrolled wholly into view.

        Arguments:
        * `diagram` (`Path`): The `NAME.diagram.toml`.
        """
        # Its page (#u16b); the node standing for it in the tree.
        page: Path | None = owning_page(diagram)
        if page is None:
            self.model.say(
                f"No page shows {diagram.name}: it is not in a"
                " directory with a page",
                problem=True,
            )
            return

        # The window holding its tab, else this one (#u16c).
        node: Path = page.parent if page.name == "README.md" else page
        found: tuple[int, int] | None = self.model.tabs.find(str(node))
        holder: Window = self
        if found is not None:
            holder = next(
                (
                    top
                    for top in WINDOWS
                    if top.tab_holder is self.model.tabs.windows[found[0]]
                ),
                self,
            )
        # "Preview" ticked, then the page shown in it and chosen in
        # the tree, as a link to it is followed (#u16d).
        if not holder.preview_box.isChecked():
            holder.preview_box.click()
        holder.preview_link(QUrl.fromLocalFile(str(page)).toString())
        holder.to_front(None)

        # The drawing wholly in view, once the page is laid out (#u16e).
        name: str = diagram.name.removesuffix(DIAGRAM_SUFFIX)
        qt_app: QApplication | None = cast(
            "QApplication | None", QApplication.instance()
        )
        if qt_app is not None:
            qt_app.processEvents()
        holder.preview.page.show_image((f"{name}.svg", f"{name}.dark.svg"))

    def connected_name(self, node: Node) -> str:
        """Return the name of the connected machine an item is, if any.

        Arguments:
        * `node` (`Node`): A tree item.

        Returns:
        * (`str`): The machine's name, when the item is a machine's
          file in `machines/` and that machine is connected; or "".
        """
        name: str = application.current().machine_name(node)
        if not name:
            return ""
        connected: bool = any(
            machine.name == name for machine in machine_controls()
        )
        return name if connected else ""

    def guide_text(self) -> str:
        """Return the guide shown at start (#139).

        Returns:
        * (`str`): The shop, the NC program, and what to do first.
        """
        word: str = application.current().root_word().title()
        lines: list[str] = [f"{word}: {self.model.shop_title}"]
        if self.model.program:
            lines.append(f"NC program: {Path(self.model.program).name}")
        point: str
        for point in application.current().start_guide():
            lines.extend(("", point))
        return "\n".join(lines)

    def connect_machine(self, machine: MachineControl) -> None:
        """Hold a machine's controls, shown once it is clicked (#135).

        Arguments:
        * `machine` (`MachineControl`): The controls.
        """
        self.machines.append(machine)

    def here(self) -> QWidget:
        """Return where a form floats: the current panel, or the window
        when it holds only its tree tab.

        Returns:
        * (`QWidget`): The panel or the window.
        """
        here: QWidget = self.panels[self.current] if self.panels else self
        return here

    def item_at(self, path: Path) -> QTreeWidgetItem | None:
        """Return the tree's item for a path.

        Arguments:
        * `path` (`Path`): The item's file or directory.

        Returns:
        * (`QTreeWidgetItem | None`): The item, `None` for none.
        """
        return self.tree.item_at_path(path)

    def free_panel(self) -> Panel:
        """Return the current panel: the focused tab's (#G12).

        Returns:
        * (`Panel`): The panel.
        """
        return self.panels[self.current]

    def machine_path(self, name: str) -> str:
        """Return the path of a machine's file in the tree.

        Arguments:
        * `name` (`str`): The machine's name.

        Returns:
        * (`str`): Its path, or "" when no file in `machines/` names
          it.
        """
        node: Node
        for node in self.tree.nodes.values():
            if (
                name
                and not node.children
                and application.current().machine_name(node) == name
            ):
                return str(node.path)
        return ""

    def open_machine(self, name: str) -> None:
        """Show a machine's own panel (#134, #135).

        A machine already shown: its panel becomes the current one, in
        whichever window holds it.  One connected but not shown yet:
        shown in the panel a click uses.  One not connected is only
        said to be so.

        Arguments:
        * `name` (`str`): The machine's name.
        """
        top: Window
        machine: MachineControl
        # Its tab, where it is; or one for it (#G12), named by its
        # file, else by itself.
        path: str = self.machine_path(name) or f"(machine {name})"
        for top in WINDOWS:
            panel: Panel
            for panel in top.all_panels():
                if any(machine.name == name for machine in panel.machines):
                    self.click_node(path)
                    return
        for top in WINDOWS:
            for machine in top.machines:
                if machine.name == name:
                    self.click_node(path)
                    holder: Window = next(
                        (
                            other
                            for other in WINDOWS
                            if path in other.tab_panels
                        ),
                        self,
                    )
                    holder.tab_panels[path].show_machine(
                        machine, top.machine_label(name)
                    )
                    return
        # Not connected: connect it (#607), one LinuxCNC simulator so
        # far (`T.rslsao~5.8`).
        if not CONNECT:
            self.model.say(f"The {name} is not connected")
            return
        if machine_controls():
            self.model.say(
                f"The {name} is not connected: one LinuxCNC simulator "
                "so far, and it is in use",
                problem=True,
            )
            return
        control: MachineControl | None = CONNECT[0](name)
        if control is None:
            return
        self.connect_machine(control)
        self.open_machine(name)

    def machine_label(self, name: str) -> str:
        """Return a machine's file's label in the tree (#183).

        Arguments:
        * `name` (`str`): The machine's name.

        Returns:
        * (`str`): Its label, e.g. "Shop mill (file)", or "" when no
          file in `machines/` names it.
        """
        node: Node
        for node in self.tree.nodes.values():
            if (
                name
                and not node.children
                and application.current().machine_name(node) == name
            ):
                return node.label()
        return ""

    def to_front(self, clicked: "Window | None") -> None:
        """Bring this window to the front, unless it was clicked in.

        Arguments:
        * `clicked` (`Window | None`): The window clicked in, or
          `None` (always to the front).
        """
        if self is not clicked:
            self.raise_()
            self.activateWindow()

    def busy(self) -> str:
        """Say why this window may not close, if it may not (#56, #67).

        A row with other rows left answers only for the machines in
        its panels (#184); the last one for all.

        Returns:
        * (`str`): The first machine's reason, or the model's (a
          running machine), or "" when it may close.
        """
        # Its panels' machines; the last row answers for every one.
        others: bool = any(top is not self for top in WINDOWS)
        machines: list[MachineControl] = [
            machine for panel in self.panels for machine in panel.machines
        ]
        if not others:
            machines += self.machines
        machine: MachineControl
        for machine in machines:
            reason: str = machine.busy()
            if reason:
                return reason
        return "" if others else self.model.close_refusal(self.controls)

    def shop_action(self, panel: Panel, action: ShopAction) -> None:
        """Do a shop action pressed in a panel, for the shop of what it
        shows ([Copy Shop], [New Machine], [New Catalog], #a40).

        Arguments:
        * `panel` (`Panel`): The panel it was pressed in.
        * `action` (`ShopAction`): Which.
        """
        self.make_current(panel)
        match action:
            case ShopAction.ADD_SHOP:
                self.add_shop()
            case ShopAction.COPY_SHOP:
                self.copy_shop()
            case ShopAction.NEW_MACHINE:
                self.new_machine()
            case ShopAction.NEW_CATALOG:
                self.new_catalog()
            case _:
                assert_never(action)

    def edit(self, panel: Panel) -> None:
        """Open a panel's file in an editor ([Edit TOML File], #124).

        Arguments:
        * `panel` (`Panel`): The panel whose button was pressed.
        """
        # The file.
        node: Node | None = panel.node
        path: Path | None = None if node is None else edit_path(node)
        if path is None:
            return

        # The editor chosen for pages, asked for once (#c92a).
        command: str = self.editor_command() or self.choose_editor()
        if command and command != BUILT_IN:
            try:
                said: str = edit(command, path, self.editor_problem.emit)
            except (OSError, ValueError) as error:
                self.model.say(
                    f"The editor did not start: {error}", problem=True
                )
                return
            self.model.say(said)
            return

        # None, or the built-in tab (pages only): the desktop's own.
        if not launches.blocked(
            ("open", str(path))
        ) and not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            self.model.say(f"No editor opened {path}.", problem=True)
            return
        self.model.say(f"Opened {path.name} in the desktop's editor.")

    def stop_all(self) -> None:
        """Stop every machine ([Stop All]), each of its panels' too."""
        top: Window
        for top in WINDOWS:
            machine: MachineControl
            for machine in top.machines:
                machine.stop()
        self.model.stop_all()

    def running(self) -> bool:
        """Tell whether any machine runs (or is paused, or turns).

        Returns:
        * (`bool`): True if one of any window's machines is busy
          (`MachineControl.busy()`), or the model has one running.
        """
        return bool(self.model.running) or any(
            machine.busy() for machine in machine_controls()
        )

    def watch_machines(self) -> QTimer:
        """Start following the machines, every `STOP_MS`.

        Returns:
        * (`QTimer`): The timer, running.
        """
        timer: QTimer = QTimer(self)
        timer.setInterval(STOP_MS)
        timer.timeout.connect(self.follow_machines)
        timer.start()
        return timer

    def follow_machines(self) -> None:
        """Bring [Stop All], each machine tab's bar, and the active
        machines' tree items (#610) up to date."""
        self.blink = not self.blink
        self.show_stop_all()
        self.show_active()

        # The tabs redrawn only when a machine starts or stops, never
        # on every tick (a drag may be under way) (#b07).
        if self.running_tabs != frozenset(
            tab.node
            for tab in self.tab_holder.tabs
            if self.tab_running(tab.node)
        ):
            self.draw_bar()
        panel: Panel
        for panel in self.all_panels():
            panel.show_dues(self.blink)

        # The layout, kept on every change (#187), by the first row.
        if (
            self.model.keep_layout
            and self.model.shop is not None
            and WINDOWS
            and WINDOWS[0] is self
        ):
            save_layout(self.model.shop, [top.snapshot() for top in WINDOWS])

    def restore(self, row: dict[str, object]) -> None:
        """Lay this window out as a layout kept it (#186, #b28).

        Its tabs come back in order with their eyes and widths, each
        showing its item read only; a machine is only shown, never
        started; anything gone is skipped quietly (#187).

        Arguments:
        * `row` (`dict[str, object]`): The window's snapshot.
        """
        # The tabs still there, the tree's always (one tree tab).
        kept: object = row.get("tabs")
        tabs: list[Tab] = []
        widths: dict[str, int] = {}
        if isinstance(kept, list):
            entry: object
            for entry in kept:
                if not isinstance(entry, dict):
                    continue
                # Kept while its node or its file is there: a page
                # opened from a link has no node (#187, as
                # `App.follow_tabs()`).
                node: object = entry.get("node")
                if node == OLD_TREE:
                    node = TREE  # An older layout's (`T.was~7` #w85).
                if not isinstance(node, str) or not (
                    node in (TREE, PREVIEW)
                    or node in self.tree.nodes
                    or Path(node).is_file()
                ):
                    continue
                if any(tab.node == node for tab in tabs):
                    continue
                tabs.append(Tab(node, entry.get("eye") is not False))
                width: object = entry.get("width")
                if isinstance(width, int):
                    widths[node] = width
        if not any(tab.is_tree() for tab in tabs):
            tabs.insert(0, Tab(TREE, True))
        self.model.tabs.restore_window(
            self.tab_number(), tabs, row.get("focus")
        )
        self.show_tabs()

        # The view (`T.g~6` #S5), then the tree's open branches, the
        # widths, the size.
        self.restore_views(row)
        opened: object = row.get("opened")
        if isinstance(opened, list):
            self.tree.open_items([str(path) for path in opened])

        self.restore_sub_tab(row)
        sizes: list[int] = []
        for tab in self.tab_holder.tabs:
            sizes.append(widths.get(tab.node, 0) if tab.eye else 0)
        if any(sizes):
            self.wanted = sizes
            self.splitter.setSizes(sizes)
        width_kept: object = row.get("width")
        height: object = row.get("height")
        if isinstance(width_kept, int) and isinstance(height, int):
            self.resize(width_kept, height)

    def restore_sub_tab(self, row: dict[str, object]) -> None:
        """Open the sub-tab a layout kept, each one at its place
        (`T.was~7` #w78, #w84); anything not there is skipped quietly.

        Arguments:
        * `row` (`dict[str, object]`): The window's snapshot.
        """
        scrolls: object = row.get("scrolls")
        if isinstance(scrolls, dict):
            self.scrolls = {
                str(name): value
                for name, value in scrolls.items()
                if isinstance(value, int)
            }
        sub_tab: object = row.get("sub_tab")
        if isinstance(sub_tab, str):
            self.open_sub_tab(sub_tab)

    def snapshot(self) -> dict[str, object]:
        """Return what the layout keeps of this window (#186, #b28).

        Returns:
        * (`dict[str, object]`): Its size; the tree's open paths; its
          view, filter order, filters left out, marks and Important
          switch (`T.g~6` #S5); its tabs, left to right,
          each its `node`, `eye` and `width`; `focus`, the focused
          tab's place; `sub_tab`, the open sub-tab, and `scrolls`, each
          sub-tab's scroll position (`T.was~7` #w78, #w84).
        """
        widths: dict[QWidget, int] = self.splitter_widths()
        tabs: list[dict[str, object]] = []
        tab: Tab
        for tab in self.tab_holder.tabs:
            widget: QWidget | None = (
                self.tab_widget(tab)
                if tab.is_glued()
                else self.tab_panels.get(tab.node)
            )
            tabs.append(
                {
                    "node": tab.node,
                    "eye": tab.eye,
                    "width": 0 if widget is None else widths.get(widget, 0),
                }
            )
        return {
            "width": self.width(),
            "height": self.height(),
            "opened": self.tree.opened(),
            "view": self.view,
            "view_filters": self.view_orders,
            "filters_off": {
                key: sorted(names) for key, names in self.filters_off.items()
            },
            "marks": sorted(self.marks_on),
            "important": self.show_important,
            "tabs": tabs,
            "focus": self.tab_holder.focus,
            "sub_tab": self.sub_tab().value,
            "scrolls": {
                **self.scrolls,
                self.shown_tab: self.tree.verticalScrollBar().value(),
            },
        }

    def show_stop_all(self) -> None:
        """Make [Stop All] stand out while any machine runs (#100).

        Not by color alone (some operators are color blind): it is
        also enabled, bold and heavily boxed only then.
        """
        button: QPushButton = self.buttons["Stop All"]
        active: bool = self.running()
        button.setEnabled(active)
        button.setStyleSheet(
            f"QPushButton {{ color: white; background: {colors().problem};"
            " font-weight: bold; border: 3px solid black;"
            " padding: 3px 10px; }"
            if active
            else ""
        )

    def add_shop(self) -> None:
        """Ask which shop to add to the tree, there or new ([Add Shop],
        #G2)."""
        dialog: AddShopDialog = AddShopDialog(self, self.model)
        prompt.float_in(self.here(), dialog)

    def selected_shop(self) -> Path | None:
        """Return the shop of the current panel's item (#G2).

        Returns:
        * (`Path | None`): Its `shop.toml`; `None` (the one shown
          first) when the panel shows nothing.
        """
        node: Node | None = (
            self.panels[self.current].node if self.panels else None
        )
        if node is None:
            return None
        shop: Path | None = application.root_above(node.path)
        return (
            None if shop is None else shop / application.current().root_file()
        )

    def copy_shop(self) -> None:
        """Ask where the copy goes, and copy the shop ([Copy Shop])."""
        dialog: CopyShopDialog = CopyShopDialog(
            self, self.model, shop=self.selected_shop()
        )
        prompt.float_in(self.here(), dialog)

    def new_machine(self) -> None:
        """Ask about the new machine, and make it ([New Machine], #141)."""
        application.current().open_dialog("new_machine", self)

    def new_catalog(self) -> None:
        """Ask about the new catalog, and make it ([New Catalog])."""
        application.current().open_dialog("new_catalog", self)

    def show_created(self, path: Path) -> None:
        """Show an item just made, editing enabled (#140).

        Arguments:
        * `path` (`Path`): Its file.
        """
        self.redraw()
        node: Node | None = self.tree.nodes.get(str(path))
        if node is not None:
            self.free_panel().show_node(
                node, application.current().units(self.model.shop)
            )

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        """Close, unless this window controls a running machine (#67).

        (Qt's name for it; [x] and the window's own close come here.)

        Arguments:
        * `event` (`QCloseEvent`): Accepted, or ignored with the
          reason on the top line.
        """
        # Recorded when the person closed it (#b94).
        if event.spontaneous() and self in WINDOWS:
            number: int = WINDOWS.index(self)

            def arguments() -> dict[str, object]:
                """Return the window's number."""
                return {"window_number": number}

            with gui_recorder.step(Call.WINDOW_CLOSE, arguments):
                pass

        # Refused while a machine is active, naming each one and why,
        # their windows brought forward; no question (#606, #611).
        refusal: str = self.busy()
        if refusal:
            refuse_exit(self.model)
            event.ignore()
            return

        # Closed, with its tabs and its machine timer (whose ticks would
        # redraw tabs no longer there); its machines go to the oldest
        # row left (#184).
        self.machine_timer.stop()
        self.model.forget(self.redraw)
        before: Snapshot = self.model.tabs.snapshot()
        if self in WINDOWS:
            # Its tabs may have gone with the model's other windows.
            with contextlib.suppress(TabsError):
                self.model.tabs.close_window(self.tab_number())
            WINDOWS.remove(self)
        if WINDOWS:
            # Recorded for [Undo] by a window still open (#b54).
            WINDOWS[0].record_tabs(before, "closed a window", "")
            WINDOWS[0].machines += self.machines
            WINDOWS[0].controls |= self.controls
            self.machines = []
            self.controls = set()
        else:
            application.current().closing()
        event.accept()

    def exit_program(self) -> None:
        """Close every window ([Exit], #156), unless a machine is
        active: then say which, and why, and show them (#611)."""
        if active_reasons():
            refuse_exit(self.model)
            return
        close_rows()

    def show_active(self) -> None:
        """Keep this window's active machines in sight (#610).

        While one of its panels' machines is active, its tree is
        shown, and those machines' items are drawn as [Stop All] is
        while one runs.  (Greying the tree's eye meanwhile waits for
        #G15's forced visibility.)
        """
        names: set[str] = {
            machine.name
            for panel in self.panels
            for machine in panel.machines
            if machine.busy()
        }
        if names and self.tree_pane.isHidden():
            self.tab_holder.tabs[self.tab_holder.tree_place()].eye = True
            self.show_tabs()
        self.tree.mark_active(names)


# Function `active_reasons()`:
def active_reasons() -> list[str]:
    """Say why each active machine stops easycadcam closing (#611).

    Returns:
    * (`list[str]`): A reason per active machine, in every window
      ("The Shop mill's spindle is on: stop it first"); empty when
      none is active.
    """
    reasons: list[str] = [
        reason
        for reason in (machine.busy() for machine in machine_controls())
        if reason
    ]
    if WINDOWS:
        reasons += [
            f"{name} is running" for name in sorted(WINDOWS[0].model.running)
        ]
    return reasons


# Function `refuse_exit()`:
def refuse_exit(model: App) -> None:
    """Refuse to close: name every active machine and why, on the
    message line, and bring their windows forward (#611).

    Arguments:
    * `model` (`App`): What every window shows.
    """
    reasons: list[str] = active_reasons()
    model.say("Stop first: " + "; ".join(reasons), problem=True)
    top: Window
    for top in WINDOWS:
        if any(
            machine.busy()
            for panel in top.panels
            for machine in panel.machines
        ):
            top.show_active()
            top.raise_()
            top.activateWindow()


# Function `close_all()`:
def close_all() -> None:
    """Close every window, newest first."""
    top: Window
    for top in reversed(list(WINDOWS)):
        top.close()


# Class `CopyShopDialog`:
# A form: its widgets, its model and its shop.
class CopyShopDialog(QDialog):  # pylint: disable=too-many-instance-attributes
    """Where [Copy Shop] puts a copy of the shop shown (#709, #710).

    The copy's name, and the directory that holds it: one of the
    settings' shop directories, or one typed (`~/shops` the first
    time).  A problem with the place shows in red, and [Copy] stays
    grey until there is none (`copy_problem()`).

    Attributes:
    * `model` (`App`): What every window shows.
    * `shop` (`Path | None`): The shop's `shop.toml` it acts on.
    * `intro` (`QLabel`): What the dialog does, at its top.
    * `name` (`QLineEdit`): The copy's name, also its directory's.
    * `directory` (`QComboBox`): The directory that holds it, empty
      until chosen (#a60).
    * `target` (`QLabel`): The full place it makes, as typed.
    * `problem` (`QLabel`): What is wrong with the place, in red.
    * `copy_button` (`QPushButton`): [Copy], beside the name.
    * `buttons` (`QDialogButtonBox`): [Cancel].
    """

    def __init__(
        self, parent: QWidget, model: App, *, shop: Path | None = None
    ) -> None:
        """Make the dialog; `open()` shows it.

        Arguments:
        * `parent` (`QWidget`): The window it belongs to.
        * `model` (`App`): What every window shows.
        * `shop` (`Path | None`): The shop's `shop.toml` it acts on,
          `None` for the one shown first (#G2).
        """
        super().__init__(parent)
        self.model: App = model
        self.shop: Path | None = model.shop if shop is None else shop
        self.setWindowTitle("Copy Shop")
        form: QFormLayout = QFormLayout(self)
        self.intro: QLabel = QLabel(
            f'Copy "{shop_name(self.shop) if self.shop else ""}" as a shop '
            "of your own."
        )
        form.addRow(self.intro)

        # The name, with [Copy] beside it (Enter presses it).
        self.name: QLineEdit = QLineEdit()
        self.name.setPlaceholderText("e.g. my_shop")
        self.name.textChanged.connect(self.check)
        self.copy_button: QPushButton = QPushButton("Copy")
        self.copy_button.setDefault(True)
        self.copy_button.clicked.connect(self.copy_shop)
        named: QHBoxLayout = QHBoxLayout()
        named.addWidget(self.name, 1)
        named.addWidget(self.copy_button)
        form.addRow("Name:", named)

        # Where it goes and what is wrong, made before anything that
        # checks them.
        self.target: QLabel = QLabel("")
        self.target.setWordWrap(True)
        self.problem: QLabel = QLabel("")
        self.problem.setObjectName("problem")
        self.problem.setWordWrap(True)

        # The place: always the user's shops (`T.d~8` #L5, #d35a).
        self.holder: str = shops_place_text(model)
        form.addRow("In:", QLabel(self.holder or "(no place for shops)"))
        form.addRow(self.target)
        self.problem.setStyleSheet(f"color: {colors().problem}")
        form.addRow(self.problem)

        # [Cancel].
        self.buttons: QDialogButtonBox = cancel_row(self, form)
        self.check()

    def check(self) -> None:
        """Say where it goes and what is wrong with the name, greying
        [Copy] until nothing is."""
        name: str = self.name.text().strip()
        self.target.setText(
            f"Makes {Path(self.holder) / name}" if self.holder and name else ""
        )
        problem: str = (
            copy_problem(self.holder, self.name.text())
            if self.holder
            else "There is no place for shops (no settings file)."
        ) or (self.model.name_problem(name) if name else "")
        self.problem.setText(problem)
        self.copy_button.setEnabled(not problem)
        self.copy_button.setToolTip(problem)

        # The name red when it is the trouble (`T.d~8` #D16).
        self.name.setStyleSheet(
            f"color: {colors().problem}"
            if problem and "name" in problem.casefold()
            else ""
        )

    def copy_shop(self) -> None:
        """Copy the shop ([Copy]); on a problem, say so and stay."""
        try:
            self.model.copy_shop(self.name.text(), shop=self.shop)
        except (ValueError, OSError) as error:
            say_problem(self, self.model, error)
            return
        self.accept()


# Function `cancel_row()`:
def cancel_row(dialog: QDialog, form: QFormLayout) -> QDialogButtonBox:
    """Add a form's [Cancel] row, which closes it.

    Arguments:
    * `dialog` (`QDialog`): The form.
    * `form` (`QFormLayout`): Its layout.

    Returns:
    * (`QDialogButtonBox`): The buttons, for the form's own to join.
    """
    buttons: QDialogButtonBox = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Cancel
    )
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    return buttons


# Function `say_problem()`:
def say_problem(dialog: QDialog, model: App, error: Exception) -> None:
    """Say why a form's action failed: on the top line and in the form.

    Arguments:
    * `dialog` (`QDialog`): The form, which stays open.
    * `model` (`App`): The model, which says it on the top line.
    * `error` (`Exception`): What went wrong.
    """
    model.say(str(error), problem=True)
    show_problem(dialog, str(error))


# Function `show_problem()`:
def show_problem(dialog: QDialog, text: str) -> None:
    """Say a problem inside a form too, in red under its fields, as well
    as on the top line (the user's #a62 follow-up): a form's own
    `problem` label, else one added.

    Arguments:
    * `dialog` (`QDialog`): The form.
    * `text` (`str`): The problem.
    """
    label: QLabel | None = dialog.findChild(QLabel, "problem")
    if label is None:
        label = QLabel()
        label.setObjectName("problem")
        label.setWordWrap(True)
        label.setStyleSheet(f"color: {colors().problem}")
        layout: QLayout | None = dialog.layout()
        if isinstance(layout, QFormLayout):
            layout.insertRow(max(0, layout.rowCount() - 1), label)
        elif layout is not None:
            layout.addWidget(label)
    label.setText(text)
    label.show()


# Class `AddShopDialog`:
class AddShopDialog(CopyShopDialog):
    """Which shop [Add Shop] adds to the tree (#G2): a place that
    holds a shop adds it; a new one makes an empty shop there, in the
    units chosen (`T.d~8` #S11c).  Its button is always [Add Shop]
    (`T.ge~4` #u22); the line under the name says whether the shop
    there is added or a new one made, the units greyed for a shop that
    is there.

    Attributes:
    * `units` (`QComboBox`): A new tree's units
      (`App.UNITS_CHOICES`), shown only when there are any.
    """

    def __init__(self, parent: QWidget, model: App) -> None:
        """Make the dialog; `open()` shows it.

        Arguments:
        * `parent` (`QWidget`): The window it belongs to.
        * `model` (`App`): What every window shows.
        """
        # [Copy Shop]'s dialog, saying what this one does, with the
        # units under the name.
        self.units: QComboBox = QComboBox()
        self.units.addItems(list(model.UNITS_CHOICES))
        super().__init__(parent, model)
        self.setWindowTitle(add_root_label())
        self.intro.setText(
            "Add a shop to the tree: name one that is there, or a new "
            "name for an empty shop."
        )
        self.name.setPlaceholderText("e.g. garage")
        self.copy_button.setText(add_root_label())
        form: QLayout | None = self.layout()
        # The units only for an application with units (`T.t~5` #q15).
        if isinstance(form, QFormLayout) and model.UNITS_CHOICES:
            form.insertRow(2, "Units:", self.units)
        self.check()

    def place(self) -> Path:
        """Return the shop's directory, as typed.

        Returns:
        * (`Path`): The one in the user's shops (`T.d~8` #L5) named
          "Name:".
        """
        return Path(self.holder) / self.name.text().strip()

    def is_there(self) -> bool:
        """Return whether a shop is already at the place.

        Returns:
        * (`bool`): True when it has a `shop.toml`.
        """
        return bool(self.name.text().strip()) and application.is_root(
            self.place()
        )

    @override
    def check(self) -> None:
        """Say whether the shop there is added or a new one made, with
        what is wrong with the place."""
        there: bool = self.is_there()
        self.units.setEnabled(not there)
        self.units.setToolTip(
            "A shop that is there keeps its own units" if there else ""
        )
        if there:
            # A shop's name must be its own in the tree (#a64).
            clash: str = (
                ""
                if self.place().resolve() in self.model.shop_places()
                else self.model.name_problem(
                    shop_name(
                        self.place() / application.current().root_file()
                    ),
                    self.place(),
                )
            )
            self.problem.setText(clash)
            self.target.setText(f"Adds the shop that is at {self.place()}")
            self.copy_button.setEnabled(not clash)
            return
        super().check()
        self.problem.setText(
            self.problem.text().replace("the copy", "the shop")
        )
        if self.target.text():
            self.target.setText(f"Makes a new, empty shop at {self.place()}")

    @override
    def copy_shop(self) -> None:
        """Add or make the shop; on a problem, say so and stay."""
        try:
            if self.is_there():
                self.model.add_shop(self.place())
            else:
                self.model.new_shop(self.name.text(), self.units.currentText())
        except (ValueError, OSError, WorkspaceError) as error:
            say_problem(self, self.model, error)
            return
        self.accept()


# Class `RemoveShopDialog`:
class RemoveShopDialog(QDialog):
    """Whether to take a shop out of the tree, its files staying
    ([Remove from Tree], #a63); [Cancel] is the default.

    Attributes:
    * `model` (`App`): What every window shows.
    * `place` (`Path`): The shop's directory.
    """

    def __init__(
        self, parent: QWidget, model: App, place: Path, label: str
    ) -> None:
        """Make the question; `open()` shows it.

        Arguments:
        * `parent` (`QWidget`): The window it belongs to.
        * `model` (`App`): What every window shows.
        * `place` (`Path`): The shop's directory.
        * `label` (`str`): The shop as the tree shows it.
        """
        super().__init__(parent)
        self.model: App = model
        self.place: Path = place
        self.setWindowTitle("Remove from Tree")
        layout: QVBoxLayout = QVBoxLayout(self)
        question: QLabel = QLabel(
            f"Remove {label} from the tree?\n\nIts files stay where they "
            f"are:\n{place}\n\n[{add_root_label()}] brings it back."
        )
        question.setWordWrap(True)
        layout.addWidget(question)
        buttons: QDialogButtonBox = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel
        )
        remove: QPushButton = QPushButton("Remove")
        remove.setAutoDefault(False)
        buttons.addButton(remove, QDialogButtonBox.ButtonRole.AcceptRole)
        cancel: QPushButton | None = buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        )
        if cancel is not None:
            cancel.setDefault(True)
        buttons.accepted.connect(self.remove)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def remove(self) -> None:
        """Take it out ([Remove]); a problem is said."""
        try:
            self.model.remove_shop(self.place)
        except (OSError, WorkspaceError) as error:
            say_problem(self, self.model, error)
        self.accept()


# Class `AddSourceDialog`:
class AddSourceDialog(QDialog):
    """Which shop or notes layer to follow, how it is fetched, and its
    name ([Add Source], #G8, `T.d~8` #h79, #h86).

    Attributes:
    * `model` (`App`): What every window shows.
    * `place` (`Path | None`): One's own shop that follows a shop
      (`None` before there is one: notes only).
    * `name` (`QLineEdit`): What it is called.
    * `url` (`QLineEdit`): An archive, a GitHub, git or hg repository,
      or a directory.
    * `kind` (`QComboBox`): How it is fetched, guessed as typed; git
      and hg greyed when not installed.
    * `follow_button` (`QPushButton`): [Follow], greyed with no URL.
    """

    def __init__(
        self, parent: QWidget, model: App, place: Path | None
    ) -> None:
        """Make the form; `open()` shows it.

        Arguments:
        * `parent` (`QWidget`): The window it belongs to.
        * `model` (`App`): What every window shows.
        * `place` (`Path | None`): One's own shop that follows a shop.
        """
        super().__init__(parent)
        self.model: App = model
        self.place: Path | None = place
        self.setWindowTitle("Add Source")
        form: QFormLayout = QFormLayout(self)
        form.addRow(
            QLabel(
                "Follow a shop or someone's notes: a shop's items can "
                "then be copied, notes shown, and what changes is "
                "flagged."
            )
        )
        self.url: QLineEdit = QLineEdit()
        self.url.setPlaceholderText(
            "a .zip or .tar.gz, a GitHub, git or hg repository, or a directory"
        )
        self.url.textChanged.connect(self.check)
        form.addRow("URL:", self.url)

        # How it is fetched: guessed, changeable; a missing program's
        # kind greyed, saying why (#h86).
        self.kind: QComboBox = QComboBox()
        each: FetchKind
        for each in FetchKind:
            self.kind.addItem(each.value)
            tool: str = missing_tool(each)
            if tool:
                index: int = self.kind.count() - 1
                item: QStandardItem | None = cast(
                    QStandardItemModel, self.kind.model()
                ).item(index)
                if item is not None:
                    item.setEnabled(False)
                    item.setToolTip(f"`{tool}` is not installed")
        self.kind_chosen: bool = False
        self.kind.activated.connect(self.chose_kind)
        form.addRow("Kind:", self.kind)
        self.name: QLineEdit = QLineEdit()
        self.name.setPlaceholderText("e.g. Shars catalog")
        form.addRow("Name:", self.name)
        self.follow_button: QPushButton = QPushButton("Follow")
        self.follow_button.setDefault(True)
        self.follow_button.clicked.connect(self.follow)
        buttons: QDialogButtonBox = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.addButton(
            self.follow_button, QDialogButtonBox.ButtonRole.AcceptRole
        )
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.check()

    def chose_kind(self, _index: int) -> None:
        """The kind chosen by hand: no longer guessed."""
        self.kind_chosen = True

    def check(self) -> None:
        """Guess the kind (unless chosen), and grey [Follow] until there
        is a URL, saying why."""
        if not self.kind_chosen:
            self.kind.setCurrentText(guess_kind(self.url.text()).value)
        empty: bool = not self.url.text().strip()
        self.follow_button.setEnabled(not empty)
        self.follow_button.setToolTip("First give its URL" if empty else "")

    def follow(self) -> None:
        """Fetch and follow it ([Follow]); on a problem, say so, stay."""
        try:
            self.model.add_source(
                self.place,
                self.name.text(),
                self.url.text(),
                self.kind.currentText(),
            )
        except (SourcesError, OSError) as error:
            say_problem(self, self.model, error)
            return
        self.accept()


# Function `shops_place_text()`:
def shops_place_text(model: App) -> str:
    """Return where new and copied shops go, as text (`T.d~8` #L5).

    Arguments:
    * `model` (`App`): What every window shows, for its settings.

    Returns:
    * (`str`): `~/easycadcam/shops/`'s path; "" when there is none
      (no settings file), said on the top line.
    """
    try:
        return str(model.shops_place())
    except (ValueError, OSError) as error:
        model.say(str(error), problem=True)
        return ""
