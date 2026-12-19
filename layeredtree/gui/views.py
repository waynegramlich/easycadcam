"""The views in a window: the tree, and the panels beside it.

* `TreeView`: the one tree (`T.g~6` #121), the sources' files,
  as `tree.py` reads them; an item that does not
  read cleanly is red, with the problem as its tooltip (#125).  The
  roots open one level (#128); when the tree is read again, what was
  open stays open.
* `Panel`: shows one item (#122), one machine's controls (#135), or
  the `machines/` summary (#134, `machines.py`): a shop file's plain
  fields, one row each, edited in place (S3.4, `fields.py`), with its
  kind's sketch from `Tool_Models.md` to the right (#5, #14), and the
  rest of it as TOML, read only; another TOML file's text; a Python
  file's or package's top docstring (#74), or the problem for an item
  that does not read cleanly, both wrapped.
* `TreeWatcher`: reads the trees again whenever a file or directory
  in them changes outside the GUI (#11, #123), so there is no
  [Refresh].  The
  current panel (the one last clicked) is outlined.
"""

import functools
from collections import Counter
from collections.abc import Callable, Sequence
from enum import StrEnum
from pathlib import Path
from typing import assert_never

from .. import application, identity
from ..application import SOURCES_DIRECTORY
from ..clone import editable_in_checkout
from ..docs_html import TOPS, refresh_pages, refreshed
from ..drawing.diagram_file import (
    DIAGRAMS,
    DRAWING_SUFFIX,
    SUFFIX,
    Diagram,
    dark_drawing_path,
    diagram_text,
    drawing_path,
    is_diagram,
)
from ..drawing.diagram_svg import diagram_svg
from ..drawing.geometry_file import GeometryError
from ..filters import Look, shipped_kind
from ..gui.controls import MachineControl, is_active
from ..gui.diagram_editor import open_diagram
from ..gui.doc_viewer import DocView, PathLabel
from ..gui.drags import DROP_COPIED, DROP_TAKEN, ITEM_MIME, NODE_MIME, narrow
from ..gui.geometry_editor import GeometryEditor
from ..gui.hover_text import line_of
from ..gui.message_line import MessageLine
from ..gui.node_pages import node_state, own_page, section_about
from ..gui.note_bar import NoteBar
from ..gui.note_edit import NoteEdit
from ..gui.page_edit import PageEdit
from ..gui.panel_tabs import PanelTabs
from ..gui.theme import colors, sketch_text
from ..gui.tree import (
    BOOK,
    DOCUMENT,
    ERROR,
    FILE,
    HIDDEN,
    LAYERS_PATH,
    SHOP,
    TREE_PATH,
    VIEWS_PATH,
    Box,
    Kind,
    Node,
    docstring,
    shop_relative,
    tree_label,
    tree_total,
)
from ..history import History
from ..notes import Note
from ..overlay.switches import shown as layer_shown
from ..overrides import override
from ..packages import require
from ..page_states import (
    PageState,
    icon_svg,
)
from .app import App

# Only for its type: loaded by name when an outline is shown.

# `PySide6` lives in `~/.easycadcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QAbstractItemModel,
    QByteArray,
    QEvent,
    QFileSystemWatcher,
    QItemSelectionModel,
    QMimeData,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    QPoint,
    QPointF,
    QRect,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (  # noqa: E402
    QAction,
    QBrush,
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPalette,
    QPen,
)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402
from PySide6.QtSvgWidgets import QSvgWidget  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QSplitterHandle,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order


# Class `ShopAction`:
class ShopAction(StrEnum):
    """The shop actions, in the panel of what they act on (#a40); the
    values are their buttons' labels.

    Attributes:
    * `ADD_SHOP`: [Add Shop], on the root (`T.d~8` #a54, #h71).
    * `COPY_SHOP`: [Copy Shop], on a shop's root.
    * `NEW_MACHINE`: [New Machine], on `machines/`.
    * `NEW_CATALOG`: [New Catalog], on `catalogs/` and a shop's root.
    """

    ADD_SHOP = "Add Shop"
    COPY_SHOP = "Copy Shop"
    NEW_MACHINE = "New Machine"
    NEW_CATALOG = "New Catalog"


# [Edit TOML File]'s label (#148).
EDIT: str = "Edit TOML File"
# The box on an item of a shop one copies from (`T.ge~4` #u20).
HIDDEN_BOX: str = "Hidden"

# [Copy to my shop]'s label, on a page we ship (`T.d~8` #c89a).
COPY_PAGE: str = "Copy to my shop"

# [Copy to Mine]'s label, on a shipped view, filter or mark (`T.g~6`
# #k58).
COPY_MINE: str = "Copy to Mine"

# How long a copy is shown in the tree, and its highlight (#D15).
REVEAL_MS: int = 5000
REVEAL_COLOR: str = "#fff176"

# A catalog's button, beside [Edit TOML File] (`T.c~6.3` #68).
OPEN_PAGES: str = "Open Pages"

# A splitter's handle: wide enough to see and grab, in the palette's
# colors, so it shows in light and dark mode alike (#25).
HANDLE_WIDTH: int = 7

# An immovable handle's width: a plain line dividing two regions,
# like the gap between their tabs (`T.g~6` #b91).
DIVIDER: int = 2

# A field's entry: a line, the notes' lines, or a closed choice's
# drop-down (#148).
Entry = QLineEdit | QPlainTextEdit | QComboBox

HANDLE_STYLE: str = (
    "QSplitter::handle { background: palette(mid); } "
    "QSplitter::handle:hover { background: palette(highlight); }"
)

# A handle's grip, the sign that it can be dragged: how many dots, how
# big, and how far apart (pixels).
GRIP_DOTS: int = 3
GRIP_DOT: int = 3
GRIP_GAP: int = 4

# A panel's splitters start 2:1: the field rows wider than the sketch,
# and taller than the text (Qt scales these to the room there is).
SHARES: list[int] = [2000, 1000]

# The least width the sketches keep when the rows are fitted (pixels).
MIN_SKETCH: int = 120

# The outline of the current panel, and of the others.
CURRENT_STYLE: str = "Panel { border: 2px solid palette(highlight); }"
OTHER_STYLE: str = "Panel { border: 2px solid transparent; }"

# How long the watcher waits for a burst of changes to end.
SETTLE_MS: int = 300

# Where an item keeps its path (the key into `TreeView.nodes`).
PATH_ROLE: int = Qt.ItemDataRole.UserRole

# A tree item's page state (`page_states.PageState`, `T.d~8` #c61).
DOC_ROLE: int = Qt.ItemDataRole.UserRole + 7

# A layer's top node's layer name, its box's (`T.d~8` #i58).
SWITCH_ROLE: int = Qt.ItemDataRole.UserRole + 8

# A filter's node's filter name, its box's (`T.d~8` #j07).
VIEW_ROLE: int = Qt.ItemDataRole.UserRole + 9

# A line between the top sections, drawn across its row (#j55).
RULE_ROLE: int = Qt.ItemDataRole.UserRole + 10

# A node's underline colour, the second view's highlight (`T.g~6`
# #k32): drawn under its row.
UNDERLINE_ROLE: int = Qt.ItemDataRole.UserRole + 11

# A view's node: its box drawn as a radio button, one view being
# active per window (`T.g~6` #k77).
RADIO_ROLE: int = Qt.ItemDataRole.UserRole + 12

# The active view's tip: a click on it does nothing (#k77).
ACTIVE_VIEW_TIP: str = (
    "The active view, in this window: click another to change it"
)

# What a click on each kind of box under Views does (`T.g~6` #S5).
BOX_TIPS: dict[str, str] = {
    str(Box.VIEW): "Click to see the tree this view's way, in this window",
    str(Box.FILTER): (
        "Untick to leave this filter out, in this window; drag it onto "
        "another filter to run it just before that one (the last filter "
        "to speak of a node decides)"
    ),
    str(Box.MARK): "Tick to mark the nodes it picks, whatever the view",
    str(Box.IMPORTANT): "Tick to show them whatever the view hides",
}

# A layer box's tooltip (#i58).
SHOW_LAYER: str = "Show this source"


# One `case` per kind, as the rule for a `StrEnum` asks; splitting it
# would hide a missed kind from `mypy`.
def item_text(node: Node) -> str:  # pylint: disable=too-many-branches
    """Return what a panel shows for an item.

    Arguments:
    * `node` (`Node`): The item.

    Returns:
    * (`str`): Its problem, its text, its docstring, or a count.
    """
    # Every kind, so that `mypy` names a new one left out (#761).
    text: str
    match node.kind:
        case Kind.ERROR:
            text = f"{node.path}:\n{node.error}"
        case (
            Kind.SHOP
            | Kind.FILE
            | Kind.OUTLINE
            | Kind.ASSEMBLY
            | Kind.DOCUMENT
            | Kind.BOOK
        ):
            try:
                text = node.path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                text = f"{node.path}: can not be read: {error}"
        case Kind.OTHER:
            # Any other file: its text, else its size (`T.d~8` #i99).
            try:
                text = node.path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = f"{node.path}\n{node.path.stat().st_size} bytes."
            except OSError as error:
                text = f"{node.path}: can not be read: {error}"
        case Kind.ROOT:
            word: str = application.current().root_word()  # #j90.
            text = (
                f"{identity.current().name}: everything is under this "
                f"root.\n\n* The Guide's pages, then your {word}s, the "
                f"{word}s you follow and the library ([Add "
                f"{word.title()}] in this panel).\n\n"
                "Choose an item: its view opens in the current panel."
            )
        case Kind.RULE:
            text = ""  # A line, not an item (`T.d~8` #j55).
        case Kind.HIDDEN:
            text = (
                f"{len(node.children)} items hidden here.  Choose one, "
                "then [Unhide] shows it in its place again."
            )
        case Kind.DIRECTORY:
            text = application.current().directory_text(node.path) or (
                f"{node.path}\n{len(node.children)} items."
            )
        case Kind.PACKAGE if not (node.path / "__init__.py").is_file():
            text = f"{node.path}"
        case Kind.PACKAGE | Kind.DESIGN | Kind.PYTHON:
            text = docstring(node.path)
        case _:
            assert_never(node.kind)
    return text


# A role line's badge: its word, bold and boxed (#b45).
ROLE_BADGE: str = (
    '<span style="font-weight: bold; border: 1px solid; '
    'padding: 0px 4px;">&nbsp;{}&nbsp;</span>'
)


# A field's ▶ is named this, then its key, for MCP (`field_help`).
HELP_ARROW: str = "help:"


# Function `entry_text()`:
def entry_text(entry: Entry) -> str:
    """Return what a field's entry holds, as the file would.

    Arguments:
    * `entry` (`Entry`): The entry.

    Returns:
    * (`str`): Its text, or a drop-down's value (#148).
    """
    if isinstance(entry, QComboBox):
        return str(entry.currentData())
    if isinstance(entry, QPlainTextEdit):
        return entry.toPlainText()
    return entry.text()


# Function `text_view()`:
def text_view() -> QPlainTextEdit:
    """Return a panel's text: read only, not wrapped.

    Returns:
    * (`QPlainTextEdit`): The text.
    """
    text: QPlainTextEdit = QPlainTextEdit()
    text.setReadOnly(True)
    text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
    return text


# Function `no_edit()`:
def no_edit() -> None:
    """Do nothing: a panel's `edit_file` (or `open_pages`) until the
    window's."""


# Function `no_controls()`:
def no_controls() -> list[MachineControl]:
    """Return no machines: a panel's `controls` until the window's.

    Returns:
    * (`list[MachineControl]`): `[]`.
    """
    return []


# Function `no_machine()`:
def no_machine(_name: str) -> None:
    """Do nothing: a panel's `open_machine`, `open_path` and `say`
    until the window's."""


# Function `no_page()`:
def no_page(_path: Path) -> None:
    """Do nothing: a panel's `show_page` until the window's.

    Arguments:
    * `_path` (`Path`): The diagram (unused).
    """


# Function `no_status()`:
def no_status(_path: Path) -> tuple[str, bool]:
    """Say nothing: a panel's `copy_status` until the window's.

    Arguments:
    * `_path` (`Path`): The item (unused).

    Returns:
    * (`tuple[str, bool]`): No line, no [Update].
    """
    return "", False


# Function `no_update()`:
def no_update(_path: Path) -> None:
    """Do nothing: a panel's `update_copy` until the window's."""


# Function `no_new_problem()`:
def no_new_problem(_path: Path) -> str:
    """Refuse: a panel's `new_tool_problem` until the window's.

    Arguments:
    * `_path` (`Path`): The outline (unused).

    Returns:
    * (`str`): Why.
    """
    return "Not ready."


# Function `no_new_tool()`:
def no_new_tool(_path: Path) -> None:
    """Do nothing: a panel's `new_tool` until the window's."""


# Function `no_copy_name()`:
def no_copy_name(_page: Path, _node: Path | None) -> str:
    """Offer no name: a panel's `page_copy_offer` until the window's.

    Returns:
    * (`str`): "".
    """
    return ""


# Function `no_page_copy_problem()`:
def no_page_copy_problem(_page: Path, _name: str) -> str:
    """Refuse: a panel's `page_copy_problem` until the window's.

    Returns:
    * (`str`): Why.
    """
    return "Not ready."


# Function `no_page_copy()`:
def no_page_copy(_page: Path, _name: str) -> None:
    """Do nothing: a panel's `copy_page` until the window's."""


# Function `no_name_problem()`:
def no_name_problem(_name: str, _place: Path | None) -> str:
    """Allow any name: a panel's `name_problem` until the window's.

    Returns:
    * (`str`): "".
    """
    return ""


# Function `no_action()`:
def no_action(_action: "ShopAction") -> None:
    """Do nothing: a panel's `shop_action` until the window's."""


# Function `no_comparison()`:
def no_comparison(_path: Path) -> tuple[list[tuple[str, str, bool]], bool]:
    """Compare nothing: a panel's `copy_comparison` until the window's.

    Arguments:
    * `_path` (`Path`): The item (unused).

    Returns:
    * (`tuple[list[tuple[str, str, bool]], bool]`): No rows.
    """
    return [], False


# Function `no_settle()`:
def no_settle(_path: Path, _theirs: bool) -> None:
    """Do nothing: a panel's `settle_copy` until the window's."""


# Function `compare_box()`:
def compare_box() -> QPlainTextEdit:
    """Return the box a copy and its original are shown in (#a33):
    monospace, read only, about 12 lines high, hidden.

    Returns:
    * (`QPlainTextEdit`): The box.
    """
    box: QPlainTextEdit = QPlainTextEdit()
    box.setReadOnly(True)
    box.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
    font: QFont = QFont("monospace")
    font.setStyleHint(QFont.StyleHint.Monospace)
    box.setFont(font)
    box.setMaximumHeight(box.fontMetrics().lineSpacing() * 13)
    box.hide()
    return box


# Function `comparison_text()`:
def comparison_text(compared: list[tuple[str, str, bool]]) -> str:
    """Return a copy beside its original as text: "here" on the left,
    "there" on the right, a changed row marked "▶" (not color alone,
    #102).

    Arguments:
    * `compared` (`list[tuple[str, str, bool]]`): From
      `side_by_side()`.

    Returns:
    * (`str`): The lines, with a heading.
    """
    width: int = min(40, max([4, *(len(left) for left, _, _ in compared)]))
    lines: list[str] = [f"  {'here':<{width}} │ there"]
    lines.extend(
        f"{'▶' if changed else ' '} {left[:width]:<{width}} │ {right}"
        for left, right, changed in compared
    )
    return "\n".join(lines)


# Function `no_hide_state()`:
def no_hide_state(_path: Path) -> bool | None:
    """Say nothing: a panel's `hide_state` until the window's.

    Arguments:
    * `_path` (`Path`): The item (unused).

    Returns:
    * (`bool | None`): `None`: it may not be hidden.
    """
    return None


# Function `no_set_hidden()`:
def no_set_hidden(_path: Path, _hidden: bool) -> None:
    """Do nothing: a panel's `set_hidden` until the window's."""


# Function `no_targets()`:
def no_targets(_path: Path) -> list[tuple[Path, str]]:
    """Return no shops: a panel's `copy_targets` until the window's.

    Arguments:
    * `_path` (`Path`): The item (unused).

    Returns:
    * (`list[tuple[Path, str]]`): Nothing.
    """
    return []


# Function `no_drop()`:
def no_drop(_paths: list[Path], _place: Path) -> None:
    """Do nothing: a tree's `drop` until the window's."""


# Function `no_copy()`:
def no_copy(_path: Path, _place: Path) -> None:
    """Do nothing: a panel's `copy_to` until the window's."""


# Function `no_drop_problem()`:
def no_drop_problem(_paths: list[Path], _place: Path) -> str:
    """Refuse every drop: a tree's `drop_problem` until the window's.

    Returns:
    * (`str`): Why.
    """
    return "Not ready to copy."


# Function `field_area()`:
def field_area() -> QScrollArea:
    """Return a panel's area for its field rows, hidden until used.

    Returns:
    * (`QScrollArea`): The area.
    """
    area: QScrollArea = QScrollArea()
    area.setWidgetResizable(True)
    area.hide()
    return area


# Function `sketch_box()`:
def sketch_box() -> QWidget:
    """Return a panel's box for its sketches, hidden until used.

    Returns:
    * (`QWidget`): The box, with an empty vertical layout.
    """
    box: QWidget = QWidget()
    QVBoxLayout(box).setContentsMargins(0, 0, 0, 0)
    box.hide()
    return box


# Function `guide_label()`:
def guide_label() -> QLabel:
    """Return the label a panel shows its guide in, hidden (#139).

    Returns:
    * (`QLabel`): Wrapped, at the top left.
    """
    label: QLabel = QLabel()
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    label.hide()
    return label


# Function `shared()`:
def shared(
    orientation: Qt.Orientation, first: QWidget, second: QWidget
) -> QSplitter:
    """Return a splitter between two widgets, the first taking 2:1.

    Arguments:
    * `orientation` (`Qt.Orientation`): Side by side, or one above.
    * `first` (`QWidget`): The left or upper one.
    * `second` (`QWidget`): The other.

    Returns:
    * (`QSplitter`): The splitter, holding both.
    """
    split: QSplitter = splitter(orientation)
    split.addWidget(first)
    split.addWidget(second)
    split.setStretchFactor(0, 2)
    split.setStretchFactor(1, 1)
    split.setSizes(SHARES)
    return split


# Function `missing_label()`:
def missing_label() -> QLabel:
    """Return the label for the fields not initialized yet, hidden.

    Returns:
    * (`QLabel`): Wrapped, in the quiet color (not a problem, #145).
    """
    label: QLabel = QLabel()
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {colors().quiet}")
    label.hide()
    return label


def _no_issues(_node: Node) -> list[str]:
    """Return no issue lines (until the window gives its own).

    Arguments:
    * `_node` (`Node`): The node (unused).

    Returns:
    * (`list[str]`): None.
    """
    return []


# Class `Panel`:
# A panel shows an item, a machine, the guide or the `machines/`
# summary, each with its own few methods, so the counts are fine.
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class Panel(QFrame):
    """A panel: shows one item, outlined while it is the current one.

    Attributes:
    * `title` (`QLabel`): The item's label.
    * `issue_lines` (`QLabel`): The item's issues, a line each, under
      its title (`T.d~8` #i09); hidden with none.
    * `issues_of` (`Callable[[Node], list[str]]`): A node's issue
      lines (the window's).
    * `text` (`QPlainTextEdit`): What the item holds, read only (for
      a shop file, what its fields do not show).
    * `node` (`Node | None`): The item shown, if any.
    * `role_line` (`QLabel`): Under the path, for a tool or a kind's
      outline: a "Tool" or "Template" badge in words and what it is
      made from or makes (#b45).
    * `path_line` (`PathLabel`): Where it is on disk, under the title
      (#a57).
    * `history` (`History`): Where its changes are recorded, for
      [Undo] (the window's model's; its own until it has a window).
    * `machines` (`list[MachineControl]`): The machine it controls,
      if any (`show_machine()`), at most one (#135); then it shows
      nothing else.
    * `header` (`MachineTab | None`): Its header: its name over its
      bar.
    * `summary` (`MachinesView | None`): The `machines/` summary,
      while it shows that (#134).
    * `controls` (`Callable[[], list[MachineControl]]`): Gives the
      machines connected, for the summary (set by the window).
    * `open_machine` (`Callable[[str], None]`): Shows a machine's
      own panel, by name (set by the window).
    * `guide` (`QLabel`): The guide shown at start, until an item or
      machine is (#139).
    * `inner` (`QWidget`): Holds everything shown, inside `scroller`
      (#b55).
    * `scroller` (`QScrollArea`): Scrolls `inner` when the panel is
      narrower (or shorter) than it (#b55).
    * `copied` (`QLabel`): Which template a machine's controller
      was copied from (#151), hidden when none.
    * `missing` (`QLabel`): The fields the item needs to run that it
      does not have yet, "Not initialized yet" (#145), hidden when
      none.
    * `follow_up` (`FollowUpView | None`): What a change to the
      controller template shown means for its machines (#142).
    * `say` (`Callable[[str], None]`): Reports a problem (set by the
      window).
    * `tell` (`Callable[[str], None]`): Says what was done, on the
      top line (set by the window, #d06).
    * `editing` (`bool`): True while its fields may be edited
      ([Allow Changes], #140); a new item starts read only, unless
      it was just made.
    * `edit_row` (`QWidget`): [Allow Changes] and [Edit TOML File],
      under the title, for an item that can be edited (#153).
    * `edit_button` (`QPushButton`): [Edit TOML File], greyed in a
      read only shop.
    * `edit_file` (`Callable[[], None]`): What [Edit TOML File] calls
      (set by the window).
    * `pages_button` (`QPushButton`): [Open Pages], for a catalog
      (`T.c~6.3` #68), never greyed: marking pages does not
      change the catalog's file.
    * `open_pages` (`Callable[[], None]`): What [Open Pages] calls
      (set by the window).
    * `remove_button` (`QPushButton`): [Remove from Tree], on a
      shop's root other than the library (`T.g~6` #G2).
    * `remove_shop` (`Callable[[], None]`): What [Remove from Tree]
      calls (set by the window).
    * `copy_button` (`QPushButton`): [Copy to ▸], on a tool or
      tooling item (#G3), its menu `copy_menu`.
    * `copy_menu` (`QMenu`): The other shops, filled as it opens.
    * `copy_targets` (`Callable[[Path], list[tuple[Path, str]]]`):
      Gives the other shops and why each may not take an item (set
      by the window).
    * `copy_to` (`Callable[[Path, Path], None]`): Copies an item into
      a shop (set by the window).
    * `page_copy_button` (`QPushButton`): [Copy to my shop], on a
      page we ship, greyed with why (`T.d~8` #c89a).
    * `page_copy_name` (`QLineEdit`): The copy's name, beside [Copy to
      my shop] when the page's object is copied whole; red when the
      name is bad or taken (`T.d~8` #D16).
    * `page_copy_for` (`str`): The page the name was offered for.
    * `page_copy_offer` (`Callable[[Path, Path | None], str]`): The
      name offered for a page's copy, shown for a node, "" for a page
      copied alone (set by the window).
    * `page_copy_problem` (`Callable[[Path, str], str]`): Why a page
      may not be copied under a name, "" when it may (set by the
      window).
    * `copy_page` (`Callable[[Path, str], None]`): What [Copy to my
      shop] calls, with the name (set by the window).
    * `mine_button` (`QPushButton`): [Copy to Mine], on a shipped
      view, filter or mark, greyed with why (`T.g~6` #k58).
    * `mine_name` (`QLineEdit`): The copy's name, beside it.
    * `mine_for` (`Path`): The file the name was offered for.
    * `mine_problem` (`Callable[[Path, str], str]`): Why a shipped
      file may not be copied under a name, "" when it may (set by the
      window).
    * `copy_mine` (`Callable[[Path, str], None]`): What [Copy to Mine]
      calls, with the name (set by the window).
    * `edit_page` (`Callable[[Path], None]`): What a page's [Edit]
      calls: the window's editing, in the editor chosen (`T.d~8`
      #L7).
    * `play_tutorial` (`Callable[[Path], None]`): What [▶ Play] on a
      tutorial's page calls (set by the window, `T.d~8` #D12).
    * `origin_row` (`QWidget`): How a copied item stands
      (`origin_line`) and [Update] (`update_button`), hidden for an
      item not copied (#G5).
    * `origin_line` (`QLabel`): How it stands, in plain words.
    * `update_button` (`QPushButton`): [Update], greyed unless newer
      there and unchanged here.
    * `copy_status` (`Callable[[Path], tuple[str, bool]]`): Gives the
      line and whether [Update] may be pressed (set by the window).
    * `update_copy` (`Callable[[Path], None]`): What [Update] calls
      (set by the window).
    * `compare_box` (`QPlainTextEdit`): A copy beside its original,
      when that changed (#a33).
    * `take_button` (`QPushButton`): [Take Theirs], when it changed
      here too.
    * `keep_button` (`QPushButton`): [Keep Mine], the same.
    * `copy_comparison` (`Callable[[Path], tuple[list[tuple[str, str,
      bool]], bool]]`): Gives the rows, and whether it changed here
      too (set by the window).
    * `settle_copy` (`Callable[[Path, bool], None]`): Takes theirs or
      keeps mine (set by the window).
    * `hidden_box` (`QCheckBox`): "Hidden", ticked for a hidden
      item, on an item of a shop one copies from (#G7).
    * `source_button` (`QPushButton`): [Update Source] on a followed
      source's root (#G8; [Add Source] is on the switch row, `T.d~8`
      #S4).
    * `unfollow_button` (`QPushButton`): [Remove Source] beside it
      (`T.d~8` #h81).
    * `remove_source` (`Callable[[], None]`): What [Remove Source]
      calls (set by the window).
    * `rename_button` (`QPushButton`): [Rename Source] beside it
      (`T.was~7` #w55).
    * `rename_source` (`Callable[[], None]`): What [Rename Source]
      calls (set by the window).
    * `shop_buttons` (`dict[ShopAction, QPushButton]`): [Copy Shop], [New
      Machine] and [New Catalog], shown on what they act on (#a40).
    * `shop_action` (`Callable[[ShopAction], None]`): What a shop
      action calls (set by the window).
    * `name_problem` (`Callable[[str, Path | None], str]`): Why a
      shop may not be named so, "" when it may (#a64, set by the
      window).
    * `diagram_button` (`QPushButton`): [New Diagram], on a node of
      one's own (`T.ge~4` #S9).
    * `new_button` (`QPushButton`): [New KIND] on a kind's outline
      (#G9), greyed with why in a read only shop.
    * `new_tool_problem` (`Callable[[Path], str]`): Why [New] may not
      make a tool from an outline, "" when it may (set by the
      window).
    * `new_tool` (`Callable[[Path], None]`): What [New] calls (set by
      the window).
    * `update_source` (`Callable[[], None]`): What [Update Source]
      calls (set by the window).
    * `hide_state` (`Callable[[Path], bool | None]`): Whether an item
      is hidden, `None` when it may not be (set by the window).
    * `set_hidden` (`Callable[[Path, bool], None]`): Hides an item or
      shows it again (set by the window).
    * `clicked` (`Signal`): Sent when the panel is clicked.
    * `entries` (`dict[str, Entry]`): Each
      field's entry, by key.
    * `fields` (`QScrollArea`): The field rows, hidden for an item
      that has none.
    * `item` (`dict[str, object]`): The shop file shown, as read.
    * `rows` (`list[Row]`): Its plain fields.
    * `shown` (`dict[str, QLabel]`): Each measurement's value in the
      shop's units, by key.
    * `sketch` (`QWidget`): The item's kind's sketches, one above
      another, hidden when it has none.
    * `views` (`list[QSvgWidget]`): Those sketches, top first.
    * `split` (`QSplitter`): The field rows above the text.
    * `tabs` (`PanelTabs`): One-open tabs (`T.ge~4` #q76): [Fields]
      (`split`) and, for a tool whose
      kind has an outline file, [Outline] (#587); or, in place of
      [Fields], its own tab (`own`).  The tab bar always shows
      (#586).
    * `diagram` (`GeometryEditor | None`): A diagram file's editor, in
      its [Diagram] tab (`T.ge~4` #S4), if shown.
    * `own` (`QWidget | None`): The tab shown in place of [Fields],
      if any: [Guide] (`guide`), [Machines] (`summary`), or
      [Machine] (`header` over the machine's controls).
    * `outline` (`GeometryEditor | None`): That outline's editor
      (#578), if shown; a kind's outline is changed only in its
      [Edit] tab (`T.toasl~6.8` #755), a tool's never, and it saves
      every change (#578c).
    * `open_path` (`Callable[[str], None]`): Shows the tree item at
      a path (the window's), as a tool's link to its outline (#757).
    * `outline_path` (`Path | None`): Its outline file.
    * `show_page` (`Callable[[Path], None]`): Shows a diagram's page in
      the window's Preview ([Show in Page], the window's, `T.ge~4`
      #u16).
    * `outlined` (`bool`): True when the item is a tool with an
      outline: its lettered fields show read only (#b46).
    * `outline_waiting` (`QWidget | None`): The stand in for a tool's
      [Outline] tab until it is first opened or its editor is asked
      for (`outline`); building an editor is slow (`T.g~6` #b22).
    * `outline_item` (`Path | None`): The item its [Outline] tab was
      made for: a tool, or the outline file itself (#750, #751).
    * `note_edit` (`NoteEdit | None`): A page's [Notes] tab, if shown
      (`T.d~8` #S2).
    * `page_edit` (`PageEdit | None`): A page's [Edit] tab, if shown
      (`T.d~8` #c64).
    * `page_view` (`DocView | None`): The node's own page in its
      [Page] tab, beside its other tabs, if it has one (`T.d~8` #L3,
      #d33a).
    * `page_shown` (`Path | None`): The page in [Page], if any.
    * `pages` (`QWidget | None`): A catalog's pages in `catxtract`,
      in the [Pages] tab ([Open Pages], #600), if open; closed (its
      marks saved) when the panel shows anything else.
    * `top` (`QSplitter`): The field rows left of the sketch.
    * `units` (`str`): The shop's units.
    * `written` (`str`): The text last written, so that the file
      watcher's redraw does not rebuild the rows under the cursor.
    """

    clicked: Signal = Signal()

    # It makes every one of the panel's widgets, a statement or two
    # each; split up, it would only scatter them.
    # pylint: disable-next=too-many-statements
    def __init__(self, number: int) -> None:
        """Make an empty panel.

        Arguments:
        * `number` (`int`): Its number (from 1), until it shows an item.
        """
        super().__init__()
        self.node: Node | None = None
        self.history: History = History()
        self.machines: list[MachineControl] = []
        self.header: QWidget | None = None  # A machine's tab.
        self.summary: QWidget | None = None
        self.controls: Callable[[], list[MachineControl]] = no_controls
        self.open_machine: Callable[[str], None] = no_machine
        self.open_path: Callable[[str], None] = no_machine
        self.show_page: Callable[[Path], None] = no_page
        self.editing: bool = False
        self.follow_up: QWidget | None = None  # A template's.
        self.say: Callable[[str], None] = no_machine
        self.tell: Callable[[str], None] = no_machine
        self.edit_file: Callable[[], None] = no_edit
        self.open_pages: Callable[[], None] = no_edit
        self.remove_shop: Callable[[], None] = no_edit
        self.copy_status: Callable[[Path], tuple[str, bool]] = no_status
        self.update_copy: Callable[[Path], None] = no_update
        self.copy_comparison: Callable[
            [Path], tuple[list[tuple[str, str, bool]], bool]
        ] = no_comparison
        self.settle_copy: Callable[[Path, bool], None] = no_settle
        self.hide_state: Callable[[Path], bool | None] = no_hide_state
        self.shop_action: Callable[[ShopAction], None] = no_action
        self.name_problem: Callable[[str, Path | None], str] = no_name_problem
        self.new_tool_problem: Callable[[Path], str] = no_new_problem
        self.new_tool: Callable[[Path], None] = no_new_tool
        self.update_source: Callable[[], None] = no_edit
        self.remove_source: Callable[[], None] = no_edit
        self.rename_source: Callable[[], None] = no_edit
        self.set_hidden: Callable[[Path, bool], None] = no_set_hidden
        self.copy_targets: Callable[[Path], list[tuple[Path, str]]] = (
            no_targets
        )
        self.copy_to: Callable[[Path, Path], None] = no_copy
        self.page_copy_offer: Callable[[Path, Path | None], str] = no_copy_name
        self.page_copy_problem: Callable[[Path, str], str] = (
            no_page_copy_problem
        )
        self.copy_page: Callable[[Path, str], None] = no_page_copy
        self.mine_problem: Callable[[Path, str], str] = no_page_copy_problem
        self.copy_mine: Callable[[Path, str], None] = no_page_copy
        self.play_tutorial: Callable[[Path], None] = no_update
        self.edit_page: Callable[[Path], None] = no_update
        self.guide: QLabel = guide_label()
        self.missing: QLabel = missing_label()
        self.copied: QLabel = missing_label()
        self.item: dict[str, object] = {}
        self.entries: dict[str, Entry] = {}
        self.shown: dict[str, QLabel] = {}
        self.units: str = "in"
        self.written: str = ""
        self.title: QLabel = QLabel(f"Panel {number}: click an item.")
        self.title.setStyleSheet(f"color: {colors().quiet}")
        self.fields: QScrollArea = field_area()
        self.sketch: QWidget = sketch_box()
        self.views: list[QSvgWidget] = []
        self.text: QPlainTextEdit = text_view()

        # Everything inside a scroll area, so that a panel narrower
        # than its content scrolls inside itself, and the panels share
        # the window's width down to its tab's least width (#b55,
        # #b69).
        self.inner: QWidget = QWidget()
        self.scroller: QScrollArea = QScrollArea()
        self.scroller.setFrameShape(QFrame.Shape.NoFrame)
        self.scroller.setWidgetResizable(True)
        self.scroller.setWidget(self.inner)
        outer: QVBoxLayout = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.scroller)
        layout: QVBoxLayout = QVBoxLayout(self.inner)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addLayout(self._make_title_line())
        self.issue_lines: QLabel = QLabel()
        self.issue_lines.setObjectName("panelIssues")
        self.issue_lines.setWordWrap(True)
        self.issue_lines.setStyleSheet(f"color: {colors().problem}")
        self.issue_lines.hide()
        layout.addWidget(self.issue_lines)
        self.issues_of: Callable[[Node], list[str]] = _no_issues
        self.path_line: PathLabel = PathLabel()
        self.path_line.hide()
        layout.addWidget(self.path_line)
        self.role_line: QLabel = QLabel()
        self.role_line.setTextFormat(Qt.TextFormat.RichText)
        # Wrapped, so that it never sets the panel's width (#b62).
        self.role_line.setWordWrap(True)
        self.role_line.hide()
        layout.addWidget(self.role_line)
        self.edit_button: QPushButton = QPushButton(EDIT)
        self.pages_button: QPushButton = QPushButton(OPEN_PAGES)
        self.remove_button: QPushButton = QPushButton("Remove from Tree")
        self.hidden_box: QCheckBox = QCheckBox(HIDDEN_BOX)
        self.source_button: QPushButton = QPushButton("Add Source")
        self.unfollow_button: QPushButton = self._unfollow_button()
        self.rename_button: QPushButton = self._rename_button()
        self.shop_buttons: dict[ShopAction, QPushButton] = {
            action: QPushButton(application.worded(action.value))
            for action in ShopAction
        }
        self.copy_button: QPushButton = QPushButton("Copy to ▸")
        self.copy_menu: QMenu = QMenu(self.copy_button)
        self.page_copy_button: QPushButton = QPushButton(
            application.worded(COPY_PAGE)
        )
        self.page_copy_name: QLineEdit = QLineEdit()
        self.page_copy_for: str = ""
        self.mine_button: QPushButton = QPushButton(COPY_MINE)
        self.mine_name: QLineEdit = QLineEdit()
        self.mine_for: Path = Path()
        self.edit_row: QWidget = self._make_edit_row()
        layout.addWidget(self.edit_row)
        self.origin_line: QLabel = QLabel()
        self.update_button: QPushButton = QPushButton("Update")
        self.origin_row: QWidget = self._make_origin_row()
        layout.addWidget(self.origin_row)
        self.compare_box: QPlainTextEdit = compare_box()
        layout.addWidget(self.compare_box)
        self.take_button: QPushButton = QPushButton("Take Theirs")
        self.keep_button: QPushButton = QPushButton("Keep Mine")
        settle_line: QHBoxLayout = QHBoxLayout()
        for button, theirs in (
            (self.take_button, True),
            (self.keep_button, False),
        ):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(
                functools.partial(self._press_settle, theirs)
            )
            narrow(button)
            button.hide()
            settle_line.addWidget(button)
        settle_line.addStretch(1)
        layout.addLayout(settle_line)
        self.new_button: QPushButton = QPushButton("New")
        self.new_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.new_button.clicked.connect(self._press_new)
        self.new_button.hide()
        new_line: QHBoxLayout = QHBoxLayout()
        new_line.addWidget(self.new_button)
        self.diagram_button: QPushButton = QPushButton("New Diagram")
        self.diagram_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.diagram_button.clicked.connect(self._press_new_diagram)
        self.diagram_button.setToolTip(
            "Draw a new diagram of this node, in its _diagrams/ "
            "(`![text](NAME.svg)` shows it in a page)"
        )
        self.diagram_button.hide()
        new_line.addWidget(self.diagram_button)
        new_line.addStretch(1)
        layout.addLayout(new_line)
        layout.addWidget(self.missing)
        layout.addWidget(self.copied)

        # The field rows, with the sketch to their right, above the
        # text; the user drags the lines between them (#25).
        self.top: QSplitter = shared(
            Qt.Orientation.Horizontal, self.fields, self.sketch
        )
        self.split: QSplitter = shared(
            Qt.Orientation.Vertical, self.top, self.text
        )
        self.tabs: PanelTabs = PanelTabs()
        self.tabs.addTab(self.split, "Fields")
        self.tabs.currentChanged.connect(self.outline_opened)
        self.own: QWidget | None = None
        self.diagram: GeometryEditor | None = None
        self.outline_waiting: QWidget | None = None
        self.outlined: bool = False
        self.outline_path: Path | None = None
        self.outline_item: Path | None = None
        self.pages: QWidget | None = None
        self.page_edit: PageEdit | None = None
        self.note_edit: NoteEdit | None = None
        self.page_view: DocView | None = None
        self.page_shown: Path | None = None
        layout.addWidget(self.tabs, 1)
        self.text.viewport().installEventFilter(self)
        self.set_current(False)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Notice a click on the text, and `notes` losing the focus.

        Arguments:
        * `watched` (`QObject`): The text's viewport, or an entry.
        * `event` (`QEvent`): Any event; a mouse press makes this the
          current panel; a multi-line entry losing the focus is
          written.

        Returns:
        * (`bool`): False, so the text gets the event too.
        """
        if event.type() == QEvent.Type.MouseButtonPress:
            self.clicked.emit()
        elif (
            event.type() == QEvent.Type.KeyPress
            and isinstance(watched, QLineEdit)
            and isinstance(event, QKeyEvent)
            and event.modifiers() == Qt.KeyboardModifier.NoModifier
            and event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down)
        ):
            # Up and Down move between the one-line fields, the cursor
            # at the same place (#b44).
            return self.step_field(
                watched, -1 if event.key() == Qt.Key.Key_Up else 1
            )
        elif event.type() == QEvent.Type.FocusOut:
            key: str
            entry: Entry
            for key, entry in self.entries.items():
                if entry is watched:
                    self.write(key)
        return super().eventFilter(watched, event)

    def step_field(self, entry: QLineEdit, step: int) -> bool:
        """Move to the one-line field above (-1) or below (1), the
        cursor at the same place; none there: stay (#b44).

        Arguments:
        * `entry` (`QLineEdit`): The field with the cursor.
        * `step` (`int`): -1 or 1.

        Returns:
        * (`bool`): True: the key is used up.
        """
        lines: list[QLineEdit] = [
            each
            for each in self.entries.values()
            if isinstance(each, QLineEdit) and each.isVisibleTo(self)
        ]
        if entry not in lines:
            return False
        place: int = lines.index(entry) + step
        if 0 <= place < len(lines):
            target: QLineEdit = lines[place]
            target.setFocus(Qt.FocusReason.OtherFocusReason)
            target.setCursorPosition(
                min(entry.cursorPosition(), len(target.text()))
            )
        return True

    @override
    def mousePressEvent(self, event: object) -> None:
        """Make this the current panel when it is clicked.

        Arguments:
        * `event` (`object`): The mouse press (unused).
        """
        del event
        self.clicked.emit()

    def drop_machine(self) -> None:
        """Give up the machine shown, if any, so an item can be (#154).

        Only for a machine that is not active; its controls are kept
        (hidden, with no parent) until it is opened again.
        """
        if not self.machines:
            return
        machine: MachineControl = self.machines.pop()
        machine.widget.hide()
        machine.widget.setParent(None)
        self.header = None
        page: QWidget | None = self.show_own(None, "")
        if page is not None:
            page.deleteLater()

    def _make_title_line(self) -> QHBoxLayout:
        """Make the title line: the title alone, since a panel's tab
        moves and closes it now (`T.g~6` #G12).

        Returns:
        * (`QHBoxLayout`): The line.
        """
        self.title.setWordWrap(True)
        line: QHBoxLayout = QHBoxLayout()
        line.addWidget(self.title, 1)
        return line

    def _make_edit_row(self) -> QWidget:
        """Make the row of [Edit TOML File] (#153).

        Returns:
        * (`QWidget`): The row, hidden until an item can be edited.
        """
        self.edit_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.edit_button.clicked.connect(self._press_edit)
        row: QWidget = QWidget()
        line: QHBoxLayout = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        self.pages_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pages_button.setToolTip(
            "Mark the catalog's pages in catxtract, starting at its index"
        )
        self.pages_button.clicked.connect(self._press_pages)
        self.pages_button.hide()
        self.remove_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.remove_button.setToolTip(
            "Take this shop out of the tree; its files are kept (#G2)"
        )
        self.remove_button.clicked.connect(self._press_remove)
        self.remove_button.hide()
        self.hidden_box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.hidden_box.clicked.connect(self._press_hide)
        self.hidden_box.hide()
        self.source_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.source_button.clicked.connect(self._press_source)
        narrow(self.source_button, "Update Source")
        self.source_button.hide()
        for action, button in self.shop_buttons.items():
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(functools.partial(self.act, action))
            narrow(button)
            button.hide()
        self.copy_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.copy_button.setToolTip(
            "Copy this item, with what it needs, into another shop (#G3)"
        )
        self.copy_menu.setToolTipsVisible(True)
        self.copy_menu.aboutToShow.connect(self._fill_copy_menu)
        self.copy_button.setMenu(self.copy_menu)
        self.copy_button.hide()
        line.addWidget(self.edit_button)
        line.addWidget(self.pages_button)
        line.addWidget(self.remove_button)
        line.addWidget(self.hidden_box)
        line.addWidget(self.source_button)
        line.addWidget(self.unfollow_button)
        line.addWidget(self.rename_button)
        for button in self.shop_buttons.values():
            line.addWidget(button)
        line.addWidget(self.copy_button)
        self._add_copies(line)
        line.addStretch(1)
        row.hide()
        return row

    def _add_copies(self, line: QHBoxLayout) -> None:
        """Add [Copy to my shop] and [Copy to Mine], each after its
        name, to the edit row, hidden (`T.d~8` #c89a, `T.g~6` #k58).

        Arguments:
        * `line` (`QHBoxLayout`): The edit row's line.
        """
        self.page_copy_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.page_copy_button.clicked.connect(self._press_copy_page)
        self.page_copy_button.hide()
        self.page_copy_name.setPlaceholderText("name")
        self.page_copy_name.textChanged.connect(self._copy_name_edited)
        self.page_copy_name.hide()
        line.addWidget(self.page_copy_name)
        line.addWidget(self.page_copy_button)
        self.mine_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.mine_button.clicked.connect(self._press_mine)
        self.mine_button.hide()
        self.mine_name.setPlaceholderText("name")
        self.mine_name.textChanged.connect(self._mine_name_edited)
        self.mine_name.hide()
        line.addWidget(self.mine_name)
        line.addWidget(self.mine_button)

    def _make_origin_row(self) -> QWidget:
        """Make the row saying how a copied item stands, with [Update]
        (#G5).

        Returns:
        * (`QWidget`): The row, hidden for an item not copied.
        """
        self.origin_line.setWordWrap(True)
        self.update_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.update_button.clicked.connect(self._press_update)
        narrow(self.update_button)
        row: QWidget = QWidget()
        line: QHBoxLayout = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(self.origin_line, 1)
        line.addWidget(self.update_button)
        row.hide()
        return row

    def show_path_line(self) -> None:
        """Show where the item is on disk, under its title (#a57): any
        real file or directory, `~` for the home directory."""
        path: Path | None = None if self.node is None else self.node.path
        real: bool = path is not None and path.exists()
        self.path_line.setVisible(real)
        if path is not None and real:
            where: Path = path.resolve()
            home: Path = Path.home()
            shown: str = (
                f"~/{where.relative_to(home).as_posix()}"
                if where.is_relative_to(home)
                else str(where)
            )
            self.path_line.set_path(shown, str(where))

    def show_origin(self) -> None:
        """Say how the item stands against where it was copied from,
        [Update] greyed unless it is newer there and unchanged here."""
        text: str = ""
        can_update: bool = False
        subject: Path | None = self.copy_subject((FILE, DOCUMENT))
        if subject is not None:
            text, can_update = self.copy_status(subject)
        self.origin_row.setVisible(bool(text))
        self.origin_line.setText(text)
        self.update_button.setEnabled(can_update and self.editing)
        self.update_button.setToolTip(
            "Take the newer one; nothing changed here is written over"
            if can_update
            else "Nothing newer to take"
        )

    def show_hide_button(self) -> None:
        """Show the box "Hidden", ticked for a hidden item, on an item
        of a shop one copies from (#G7, `T.ge~4` #u20)."""
        state: bool | None = (
            None
            if self.node is None or self.node.kind == HIDDEN
            else self.hide_state(self.node.path)
        )
        self.hidden_box.setVisible(state is not None)
        self.hidden_box.setChecked(bool(state))
        self.hidden_box.setToolTip(
            "Ticked: it is with the hidden items at the end of its"
            " directory; untick to show it in its place again"
        )

    def act(self, action: ShopAction) -> None:
        """Press one of the shop actions ([Copy Shop], [New Machine],
        [New Catalog]).

        Arguments:
        * `action` (`ShopAction`): Which.
        """
        self.shop_action(action)

    def _press_new(self) -> None:
        """Make a tool from the outline shown ([New KIND])."""
        if self.node is not None:
            self.new_tool(self.node.path)

    def _press_source(self) -> None:
        """Fetch a followed source again ([Update Source])."""
        self.update_source()

    def _unfollow_button(self) -> QPushButton:
        """Return [Remove Source], hidden until a followed source's root
        is shown (`T.d~8` #h81).

        Returns:
        * (`QPushButton`): The button.
        """
        button: QPushButton = QPushButton("Remove Source")
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(self._press_unfollow)
        button.setToolTip(
            "Stop following it: it leaves the tree ([Undo] brings it back)"
        )
        button.hide()
        return button

    def _rename_button(self) -> QPushButton:
        """Return [Rename Source], hidden until a followed source's root
        is shown (`T.was~7` #w55).

        Returns:
        * (`QPushButton`): The button.
        """
        button: QPushButton = QPushButton("Rename Source")
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(self._press_rename)
        button.setToolTip(
            "Give it another name here; its notes stay with it "
            "([Undo] brings the old name back)"
        )
        button.hide()
        return button

    def _press_rename(self) -> None:
        """Rename a followed source ([Rename Source], #w55)."""
        self.rename_source()

    def _press_unfollow(self) -> None:
        """Stop following a source ([Remove Source], `T.d~8` #h81)."""
        self.remove_source()

    def _press_hide(self) -> None:
        """Hide the item, or show it again, as "Hidden" was ticked."""
        if self.node is not None:
            self.set_hidden(self.node.path, self.hidden_box.isChecked())

    def show_comparison(self) -> None:
        """Show a copy beside its original when that changed (#a33):
        above [Update], or with [Take Theirs] and [Keep Mine] when it
        changed here too."""
        compared: list[tuple[str, str, bool]] = []
        both: bool = False
        subject: Path | None = self.copy_subject((FILE,))
        if subject is not None:
            compared, both = self.copy_comparison(subject)
        self.compare_box.setVisible(bool(compared))
        self.compare_box.setPlainText(comparison_text(compared))
        for button in (self.take_button, self.keep_button):
            button.setVisible(both)
            button.setEnabled(both and self.editing)
        self.take_button.setToolTip(
            "Replace this one with theirs (on the right)"
        )
        self.keep_button.setToolTip(
            "Keep this one (on the left); theirs counts as seen"
        )

    def copy_subject(self, kinds: tuple[Kind, ...]) -> Path | None:
        """Return what the copy line and comparison are about: the page
        shown, when it is a copy of ours (`T.d~8` #S2), else the
        node's file when it is one of `kinds`.

        Arguments:
        * `kinds` (`tuple[Kind, ...]`): The node kinds that are copies.

        Returns:
        * (`Path | None`): The file; `None` for none.
        """
        page: Path | None = self.shown_page()
        if page is not None and self.copy_status(page)[0]:
            return page
        if self.node is not None and self.node.kind in kinds:
            return self.node.path
        return None

    def _press_settle(self, theirs: bool) -> None:
        """Take theirs or keep mine ([Take Theirs], [Keep Mine]).

        Arguments:
        * `theirs` (`bool`): True for [Take Theirs].
        """
        subject: Path | None = self.copy_subject((FILE,))
        if subject is not None:
            self.settle_copy(subject, theirs)

    def _press_update(self) -> None:
        """Take the newer copy ([Update])."""
        subject: Path | None = self.copy_subject((FILE, DOCUMENT))
        if subject is not None:
            self.update_copy(subject)

    def show_edit_row_if_any(self) -> None:
        """Show the row of buttons when any of them shows."""
        buttons: list[QPushButton] = self.edit_row.findChildren(QPushButton)
        self.edit_row.setVisible(
            any(not button.isHidden() for button in buttons)
        )

    def show_mine(self, node: Node | None) -> None:
        """Show [Copy to Mine] and its name on a shipped view, filter
        or mark (`T.g~6` #k58), greyed with why when the name will not
        do; hide them on any other node.

        Arguments:
        * `node` (`Node | None`): The node shown.
        """
        shipped: bool = (
            node is not None
            and node.box in (Box.VIEW, Box.FILTER, Box.MARK)
            and shipped_kind(node.path) is not None
        )
        self.mine_button.setVisible(shipped)
        self.mine_name.setVisible(shipped)
        if node is None or not shipped:
            self.show_edit_row_if_any()
            return
        if self.mine_for != node.path:
            self.mine_for = node.path
            self.mine_name.setText(f"My {node.view_name}")
        why: str = self.mine_problem(node.path, self.mine_name.text())
        self.mine_button.setEnabled(not why)
        self.mine_button.setToolTip(
            why
            or "Copy it to your own, under this name: yours to change "
            "(this one is shipped, read only)"
        )
        self.mine_name.setStyleSheet(
            f"color: {colors().problem}" if why else ""
        )
        self.show_edit_row_if_any()

    def _mine_name_edited(self, _text: str) -> None:
        """Check the copy's name as it is typed (`T.g~6` #k58).

        Arguments:
        * `_text` (`str`): The name (the field holds it).
        """
        self.show_mine(self.node)

    def _press_mine(self) -> None:
        """Copy the shipped view, filter or mark shown ([Copy to
        Mine])."""
        if self.node is not None:
            self.copy_mine(self.node.path, self.mine_name.text())

    def _copy_name_edited(self, _text: str) -> None:
        """Check the copy's name as it is typed (#D16).

        Arguments:
        * `_text` (`str`): The name (the field holds it).
        """
        self.show_page_copy_button()

    def _play(self, page: str) -> None:
        """Play a tutorial's page ([▶ Play]), from this panel.

        Arguments:
        * `page` (`str`): The page's path.
        """
        self.clicked.emit()
        self.play_tutorial(Path(page))

    def _edit(self, page: str) -> None:
        """Edit a page ([Edit]), in the editor chosen (`T.d~8` #L7).

        Arguments:
        * `page` (`str`): The page's path.
        """
        self.clicked.emit()
        self.edit_page(Path(page))

    def _edit_note(self, note: object) -> None:
        """Edit a note of the page shown in the [Notes] tab (`T.d~8`
        #S2): one just made, or one clicked.

        Arguments:
        * `note` (`object`): The `Note`.
        """
        sender: object = self.sender()
        if isinstance(note, Note) and isinstance(sender, NoteBar):
            self.open_note_edit(sender.page(), note)

    def open_note_edit(self, page: Path, note: Note) -> NoteEdit:
        """Show a page's notes in the [Notes] tab, made if need be,
        editing one (`T.d~8` #S2, #f13).

        Arguments:
        * `page` (`Path`): The page.
        * `note` (`Note`): The note.

        Returns:
        * (`NoteEdit`): The tab, made current.
        """
        if self.note_edit is None or self.note_edit.path != page:
            self.drop_note_edit()
            self.note_edit = NoteEdit(page, note)
            self.note_edit.notes.problem.connect(self.say)
            self.note_edit.finished.connect(self._notes_done)
            self.tabs.addTab(self.note_edit, "Notes")
        else:
            self.note_edit.edit(note)
        self.tabs.setCurrentWidget(self.note_edit)
        self.note_edit.text.setFocus()
        return self.note_edit

    def _notes_done(self, _note: object) -> None:
        """Leave the [Notes] tab for the page, its notes shown again."""
        self.drop_note_edit()
        view: QWidget | None = self.page_view or self.summary
        if view is not None and self.tabs.indexOf(view) >= 0:
            self.tabs.setCurrentWidget(view)
            if isinstance(view, DocView):
                view.notes.reload_page()

    def drop_note_edit(self) -> None:
        """Close the [Notes] tab, if open (its note is written)."""
        if self.note_edit is not None:
            self.note_edit.write()
            index: int = self.tabs.indexOf(self.note_edit)
            if index >= 0:
                self.tabs.removeTab(index)
            self.note_edit.deleteLater()
            self.note_edit = None

    def open_page_edit(self, page: Path) -> "PageEdit":
        """Show a page in the built-in [Edit] tab, made if need be: only
        when it is the editor chosen (`T.d~8` #L7, #d10).

        Arguments:
        * `page` (`Path`): The page.

        Returns:
        * (`PageEdit`): The tab, made current.
        """
        if self.page_edit is None or self.page_edit.path != page:
            self.drop_page_edit()
            self.page_edit = PageEdit(page)
            self.page_edit.notes.problem.connect(self.say)
            self.tabs.addTab(self.page_edit, "Edit")
        self.tabs.setCurrentWidget(self.page_edit)
        return self.page_edit

    def _page_changed(self, _source: QUrl) -> None:
        """Show [Copy to my shop] for the page the viewer moved to.

        Arguments:
        * `_source` (`QUrl`): The page (`shown_page()` reads it).
        """
        self.show_page_copy_button()
        self.show_origin()
        self.show_comparison()
        self.show_edit_row_if_any()

    def shown_page(self) -> Path | None:
        """Return the page this panel's viewer shows: a document's, the
        chapter a book shows (#b08c), or the node's in [Page] (#d33a).

        Returns:
        * (`Path | None`): the page; `None` when no page is shown.
        """
        if self.page_view is not None:
            moved: str = self.page_view.browser.page.toLocalFile()
            return Path(moved) if moved else self.page_shown
        if self.node is None or self.node.kind not in (DOCUMENT, BOOK):
            return None
        if isinstance(self.summary, DocView):
            # Its own note: Qt's `source()` lags `sourceChanged`.
            shown: str = self.summary.browser.page.toLocalFile()
            if shown:
                return Path(shown)
        return self.node.path

    def _fill_copy_menu(self) -> None:
        """List the other shops under [Copy to ▸]: one that may not take
        the item greyed, why in its tooltip (#a11)."""
        self.copy_menu.clear()
        if self.node is None:
            return
        path: Path = self.node.path
        place: Path
        problem: str
        for place, problem in self.copy_targets(path):
            action: QAction = self.copy_menu.addAction(place.name)
            action.setEnabled(not problem)
            action.setToolTip(problem or f"Copy into {place}")
            action.triggered.connect(
                functools.partial(self.copy_to, path, place)
            )

    def _press_remove(self) -> None:
        """Take the shop shown out of the tree ([Remove from Tree])."""
        self.remove_shop()

    def machine_active(self) -> bool:
        """Tell whether this panel's machine is active (#154).

        Returns:
        * (`bool`): True while its machine runs, is paused or waits.
        """
        return bool(self.machines) and is_active(self.machines[0])

    def _press_edit(self) -> None:
        """Open the item's file in an editor ([Edit TOML File])."""
        self.clicked.emit()
        self.edit_file()

    def _press_pages(self) -> None:
        """Open the catalog in `catxtract` ([Open Pages], #68)."""
        self.clicked.emit()
        self.open_pages()

    def show_guide(self, text: str) -> None:
        """Show the guide, until an item or a machine is shown (#139).

        Arguments:
        * `text` (`str`): The guide, as plain text.
        """
        self.title.setText(identity.current().name)
        self.title.setStyleSheet("font-weight: bold; font-size: 16pt")
        self.guide.setText(text)
        self.show_own(self.guide, "Guide")
        self._show_edit_row()

    def hide_guide(self) -> None:
        """Take the guide away, leaving an empty panel (#200)."""
        self.hide_own_guide()
        self.title.setText("Click an item in the tree.")
        self.title.setStyleSheet(f"color: {colors().quiet}")

    def hide_own_guide(self) -> None:
        """Put [Fields] back in place of [Guide], if it is shown."""
        if self.own is self.guide:
            self.show_own(None, "")

    def show_own(self, page: QWidget | None, label: str) -> QWidget | None:
        """Show `page` as the panel's own tab, in place of [Fields].

        Arguments:
        * `page` (`QWidget | None`): The tab's content, or `None` to
          put [Fields] back.
        * `label` (`str`): The tab's label.

        Returns:
        * (`QWidget | None`): The own tab it replaced, if any (the
          caller deletes it, unless it is `guide`).
        """
        old: QWidget | None = self.own
        if old is not None:
            self.tabs.removeTab(self.tabs.indexOf(old))
            old.setParent(None)
        self.own = page
        self.tabs.setTabVisible(0, page is None)
        if page is not None:
            self.tabs.insertTab(0, page, label)
            self.tabs.setCurrentWidget(page)
        else:
            self.tabs.setCurrentIndex(0)
        return old

    def outline_opened(self, index: int) -> None:
        """Build a tool's editor when its [Outline] tab is opened.

        Arguments:
        * `index` (`int`): The tab opened.
        """
        waiting: QWidget | None = self.outline_waiting
        if waiting is not None and self.tabs.widget(index) is waiting:
            self.build_outline()

    def show_plain(self, node: Node) -> None:
        """Show a node's title and its text alone, for a view of its
        own to follow (a document, an assembly).

        Arguments:
        * `node` (`Node`): The node.
        """
        self.show_outline(None)
        self.title.setText(node.label())
        self.title.setToolTip(shop_relative(node.path))
        self.title.setStyleSheet("")
        self.item = {}
        self.clear_rows()
        self.show_sketches([])
        self.fields.hide()
        self.text.show()
        self.text.setPlainText(item_text(node))

    def hold_titled(self, title: str) -> None:
        """Show no item, under a title, for a view held on its own.

        Arguments:
        * `title` (`str`): The panel's title.
        """
        self.drop_outline()
        self.drop_summary()
        self.node = None
        self.hide_own_guide()
        self.title.setText(title)
        self.title.setStyleSheet("")

    def show_document(self, node: Node) -> None:
        """Show a Markdown document in the documents' viewer, its text
        behind it (`T.d~8` #S8).

        Arguments:
        * `node` (`Node`): The document's item.
        """
        self.show_plain(node)
        self.summary = DocView(node.path)
        self.summary.browser.leave = self.open_path
        self.summary.problem.connect(self.say)
        self.summary.told.connect(self.tell)
        self.summary.play.connect(self._play)
        self.summary.edit.connect(self._edit)
        self.summary.notes.edit_note.connect(self._edit_note)
        self.summary.browser.sourceChanged.connect(self._page_changed)
        self.show_own(self.summary, "Document")

    def show_pages(self, pages: QWidget) -> None:
        """Show a catalog's pages in the [Pages] tab (#600).

        Arguments:
        * `pages` (`QWidget`): `catxtract`'s `App` on the catalog.
        """
        if pages is not self.pages:
            self.drop_pages()
            self.pages = pages
            self.tabs.addTab(pages, "Pages")
        self.tabs.setCurrentWidget(pages)

    def drop_pages(self) -> None:
        """Close the [Pages] tab, if open: its marks are saved."""
        if self.pages is not None:
            index: int = self.tabs.indexOf(self.pages)
            if index >= 0:
                self.tabs.removeTab(index)
            self.pages.close()
            self.pages = None

    def drop_page_edit(self) -> None:
        """Close a page's [Edit] tab, if open (its text is saved)."""
        if self.page_edit is not None:
            index: int = self.tabs.indexOf(self.page_edit)
            if index >= 0:
                self.tabs.removeTab(index)
            self.page_edit.deleteLater()
            self.page_edit = None

    def hold_view(self, view: QWidget, title: str, tab: str) -> None:
        """Show a view, on no item, as the panel's only inner tab.

        Arguments:
        * `view` (`QWidget`): The view.
        * `title` (`str`): The panel's title.
        * `tab` (`str`): Its inner tab's name.
        """
        self.hold_titled(title)
        if self.tabs.indexOf(view) < 0:
            self.tabs.addTab(view, tab)
        index: int
        for index in range(self.tabs.count()):
            self.tabs.setTabVisible(index, self.tabs.widget(index) is view)
        self.tabs.setCurrentWidget(view)

    def drop_summary(self) -> None:
        """Take the `machines/` summary away, if it is shown."""
        if self.summary is not None:
            if self.own is self.summary:
                self.show_own(None, "")
            self.summary.deleteLater()
            self.summary = None

    def set_current(self, current: bool) -> None:
        """Outline the panel, or not.

        Arguments:
        * `current` (`bool`): True for the current panel.
        """
        # Only on a change: a panel's style sheet restyles every widget
        # in it, which is slow for an outline editor (#b22).
        wanted: str = CURRENT_STYLE if current else OTHER_STYLE
        if self.styleSheet() != wanted:
            self.setStyleSheet(wanted)

    def show_node(self, node: Node, units: str = "in") -> None:
        """Show an item, and its page in [Page] (`T.d~8` #d33a).

        Arguments:
        * `node` (`Node`): The item.
        * `units` (`str`): The shop's units, `"in"` or `"mm"`.
        """
        if self.node is None or self.node.path != node.path:
            self.drop_page_view()
        self._show_node(node, units)
        self.show_page_view(node)
        self.show_fields_tab(node)
        self.show_mine(node)
        self.show_diagram(node)
        self.diagram_button.setVisible(diagrams_place(node) is not None)

        # Its issues, a line each, at the top (`T.d~8` #i09).
        lines: list[str] = self.issues_of(node)
        self.issue_lines.setText("\n".join(lines))
        self.issue_lines.setVisible(bool(lines))

    def show_page_view(self, node: Node) -> None:
        """Show a shop node's page in a [Page] tab, and a page that may
        change in an [Edit] tab after it (`T.d~8` #L3, #d33a): every
        object's page is its directory's `README.md`, not a tree item.

        Arguments:
        * `node` (`Node`): The item shown.
        """
        page: Path | None = own_page(node)
        if page is None or page == self.page_shown:
            return
        self.drop_page_view()
        self.page_shown = page
        self.page_view = DocView(page)
        self.page_view.browser.leave = self.open_path
        self.page_view.problem.connect(self.say)
        self.page_view.told.connect(self.tell)
        self.page_view.play.connect(self._play)
        self.page_view.edit.connect(self._edit)
        self.page_view.notes.edit_note.connect(self._edit_note)
        self.page_view.browser.sourceChanged.connect(self._page_changed)
        self.tabs.addTab(self.page_view, "Page")
        self.show_page_copy_button()
        self.show_origin()
        self.show_comparison()

    def _press_new_diagram(self) -> None:
        """Make a new, empty diagram of the node shown and show it
        ([New Diagram], `T.ge~4` #S9); a problem is said."""
        place: Path | None = (
            None if self.node is None else diagrams_place(self.node)
        )
        if place is None:
            return
        try:
            made: Path = new_diagram(place)
        except OSError as error:
            self.say(str(error))
            return
        self.open_path(str(made))

    def show_diagram(self, node: Node) -> None:
        """Show a diagram's file in a [Diagram] tab, its editor
        (`T.ge~4` #S4): read only when its layer is not one's own.

        Arguments:
        * `node` (`Node`): The item shown.
        """
        # Kept while the same file is shown; else made again, or gone.
        path: Path = node.path
        if self.diagram is not None and self.diagram.path == path:
            return
        self.drop_diagram()
        if not is_diagram(path) or not path.is_file():
            return
        try:
            editor: GeometryEditor = open_diagram(
                path,
                read_only=bool(
                    (
                        node.layer
                        and not editable_in_checkout(
                            path, identity.current().checkout()
                        )
                    )
                    or application.current().read_only(path)
                ),
            )
        except GeometryError as error:
            self.say(str(error))
            return
        editor.show_in_page = self.show_page
        self.diagram = editor
        self.tabs.addTab(editor, "Diagram")
        self.tabs.setCurrentWidget(editor)

    def drop_diagram(self) -> None:
        """Close the [Diagram] tab, if open."""
        if self.diagram is not None:
            index: int = self.tabs.indexOf(self.diagram)
            if index >= 0:
                self.tabs.removeTab(index)
            self.diagram.deleteLater()
            self.diagram = None

    def drop_page_view(self) -> None:
        """Close the [Page] tab (and its [Edit]), if open."""
        if self.page_view is not None:
            index: int = self.tabs.indexOf(self.page_view)
            if index >= 0:
                self.tabs.removeTab(index)
            self.page_view.deleteLater()
            self.page_view = None
            self.page_shown = None
            self.drop_page_edit()
            self.drop_note_edit()

    def fit(self) -> None:
        """Move the panel's lines in until they meet what is there (#43).

        The line between the field rows and the sketches moves left to
        the rows' own width, the sketches taking the rest; the line
        above the text moves up until the text has room for all of its
        lines, though never above a third of the panel.  What the user
        drags stays until the next item is shown.
        """
        # Lay the panel out first: with no text below, nothing else
        # makes Qt size the lines before they are measured (#148).
        panel_layout: QLayout | None = self.inner.layout()
        if panel_layout is not None:
            panel_layout.activate()
        self.split.refresh()
        self.top.refresh()

        # Across: the rows' width, with their scroll bar and frame.
        frame: int = 2 * self.fields.frameWidth()
        content: QWidget | None = self.fields.widget()
        across: int = sum(self.top.sizes())
        if content is not None and not self.sketch.isHidden() and across > 0:
            wanted: int = (
                content.sizeHint().width()
                + self.fields.verticalScrollBar().sizeHint().width()
                + frame
            )
            rows_width: int = min(wanted, across - MIN_SKETCH)
            self.top.setSizes([rows_width, across - rows_width])

        # Down: the text's lines, at most a third of the height.
        down: int = sum(self.split.sizes())
        if not self.text.isHidden() and down > 0:
            lines: int = self.text.document().lineCount()
            text_height: int = min(
                (lines + 1) * self.text.fontMetrics().lineSpacing() + frame,
                down // 3,
            )
            self.split.setSizes([down - text_height, text_height])
        elif down > 0:
            self.split.setSizes([down, 0])

    def restyle(self) -> None:
        """Draw the panel again, in the scheme now in use (#24)."""
        self.title.setStyleSheet(
            f"color: {colors().quiet}" if self.node is None else ""
        )
        if self.node is not None:
            self.written = ""
            self.show_node(self.node, self.units)

    def show_sketches(self, paths: list[Path]) -> None:
        """Show sketches one above another, each as tall as it draws.

        Arguments:
        * `paths` (`list[Path]`): The SVG files, top first; none hides
          the sketches.
        """
        layout: QLayout | None = self.sketch.layout()
        assert layout is not None
        view: QSvgWidget
        for view in self.views:
            layout.removeWidget(view)
            view.deleteLater()
        self.views = []
        path: Path
        for path in paths:
            view = QSvgWidget()
            view.load(
                QByteArray(
                    sketch_text(path.read_text(encoding="utf-8")).encode()
                )
            )
            view.renderer().setAspectRatioMode(
                Qt.AspectRatioMode.KeepAspectRatio
            )
            assert isinstance(layout, QVBoxLayout)
            layout.addWidget(
                view, max(1, view.renderer().defaultSize().height())
            )
            self.views.append(view)
        self.sketch.setVisible(bool(paths))

    def _picked(self, key: str, box: QComboBox, _index: int) -> None:
        """Check and write a choice just picked (#148).

        Arguments:
        * `key` (`str`): The field's key.
        * `box` (`QComboBox`): Its drop-down.
        * `_index` (`int`): The item picked (`box` says its value).
        """
        self.typed(key, str(box.currentData()))
        self.write(key)

    def notes_typed(self, key: str) -> None:
        """Check a multi-line field as it is typed.

        Arguments:
        * `key` (`str`): The field's key.
        """
        entry: Entry = self.entries[key]
        if isinstance(entry, QPlainTextEdit):
            self.typed(key, entry.toPlainText())

    # The shop panel's parts (`shop_panel.ShopPanel`, #j88): nothing in
    # a plain panel.
    def _show_edit_row(self) -> None:
        """Show the edit row's buttons: here [Update Source] and
        [Remove Source] (`T.t~5` #S4: they were the shop panel's,
        though following is the base's); the rest the shop panel's."""
        self.show_source_button()

    def show_source_button(self) -> None:
        """Show [Update Source] and [Remove Source] on a followed
        source's root (#G8)."""
        followed: bool = (
            self.node is not None
            and self.node.kind == SHOP
            and self.node.path.resolve().is_relative_to(
                SOURCES_DIRECTORY.resolve()
            )
        )
        # [Add Source] is on the switch row (`T.d~8` #S4); a followed
        # source's own root, shown alone before one has a shop (#i27),
        # has [Update Source] and [Remove Source], as its ▾ does.
        self.source_button.setVisible(followed)
        self.source_button.setText("Update Source")
        self.source_button.setToolTip(
            "Fetch it again: what changed is flagged New or Changed"
        )
        self.unfollow_button.setVisible(followed)
        self.rename_button.setVisible(followed)

    def show_page_copy_button(self) -> None:
        """Show [Copy to my shop] on a shipped page (the shop panel's)."""

    def _press_copy_page(self) -> None:
        """Copy the page shown into the user's shop (the shop panel's)."""

    def build_outline(self) -> None:
        """Build the [Outline] tab's editor (the shop panel's)."""

    def drop_outline(self) -> None:
        """Take the [Outline] tab away (the shop panel's)."""

    def show_fields_tab(self, _node: Node) -> None:
        """Show the [Fields] tab (the shop panel's)."""

    def _show_node(self, node: Node, _units: str) -> None:
        """Show a node: its name, where it is on disk, and a page or
        book itself (`T.t~5` #S7: the base GUI showed only its name, so
        a guide's page opened to an empty [Fields], and no path); a
        shop's item is the shop panel's."""
        self.node = node
        self.title.setText(node.label())
        self.show_path_line()
        if node.kind in (DOCUMENT, BOOK):
            self.show_document(node)
        self._show_edit_row()

    def show_outline(self, _path: Path | None) -> None:
        """Show a file in the [Outline] tab (the shop panel's)."""

    def clear_rows(self) -> None:
        """Forget the item's field rows (the shop panel's)."""

    def show_machine(self, machine: MachineControl, label: str = "") -> None:
        """Show a machine's controls, in place of any item (`T.t~5`
        #q16a: was the shop panel's alone).

        A tree click never replaces them (#58); a panel holds one
        machine, its header the application's (`machine_header()`)
        over its controls (#135).

        Arguments:
        * `machine` (`MachineControl`): The controls.
        * `label` (`str`): The title: its file's label in the tree, as
          any item's (#183), or "" for its name.
        """
        assert not self.machines, "a panel holds one machine"
        self.drop_summary()
        self.machines.append(machine)
        self.node = None
        self.title.setText(label or machine.name)
        self.title.setStyleSheet("")
        self.show_outline(None)
        self.drop_pages()
        self.drop_page_edit()
        self.drop_note_edit()
        self._show_edit_row()
        # None in the base; an application's hook gives its bar.
        self.header = self.machine_header(machine)  # pylint: disable=assignment-from-none
        page: QWidget = QWidget()
        column: QVBoxLayout = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        if self.header is not None:
            column.addWidget(self.header)
        column.addWidget(machine.widget, 1)
        machine.widget.show()
        self.show_own(page, "Machine")

    def machine_header(self, _machine: MachineControl) -> QWidget | None:
        """Return the bar over a machine's controls: none in the base
        (`easycadcam`'s says when the operator is next needed).

        Arguments:
        * `_machine` (`MachineControl`): The machine.

        Returns:
        * (`QWidget | None`): The bar, or `None`.
        """
        return None

    def show_dues(self, _blink: bool) -> None:
        """Show the machines' next interventions (the shop panel's)."""

    def typed(self, _key: str, _text: str) -> None:
        """Check a field as it is typed (the shop panel's)."""

    def write(self, _key: str) -> None:
        """Write a changed field (the shop panel's)."""


# Class `GripHandle`:
class GripHandle(QSplitterHandle):
    """A splitter's handle with a grip: a few dots at its middle (#44).
    A handle that can not move is not there at all: no width, no grip,
    no mouse (`T.g~6` #b86).

    Attributes:
    * `movable` (`bool`): Whether it can move; set by its window.
    * `pressed_at` (`int`): Where it was when the mouse pressed it,
      -1 when not pressed (for the recording, `T.g~6` #b94).
    """

    def __init__(self, orientation: Qt.Orientation, parent: QSplitter) -> None:
        """Make the handle, movable until told otherwise.

        Arguments:
        * `orientation` (`Qt.Orientation`): Its splitter's.
        * `parent` (`QSplitter`): Its splitter.
        """
        super().__init__(orientation, parent)
        self.movable: bool = True
        self.pressed_at: int = -1

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Remember where it was when pressed (Qt's override, #b94).

        Arguments:
        * `event` (`QMouseEvent`): The press.
        """
        self.pressed_at = self.pos().x()
        super().mousePressEvent(event)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Forget the press (Qt's override, #b94).

        Arguments:
        * `event` (`QMouseEvent`): The release.
        """
        super().mouseReleaseEvent(event)
        self.pressed_at = -1

    def set_movable(self, movable: bool) -> None:
        """Say whether it can move: if not, it takes no room and
        ignores the mouse (#b86).

        Arguments:
        * `movable` (`bool`): Whether it can move.
        """
        if movable == self.movable:
            return
        self.movable = movable
        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents, not movable
        )
        self.updateGeometry()

    @override
    def sizeHint(self) -> QSize:
        """Return its size: a thin divider when it can not move (Qt's
        override, #b91).

        Returns:
        * (`QSize`): The size.
        """
        return super().sizeHint() if self.movable else QSize(DIVIDER, 0)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the handle as the style says, then the grip's dots;
        nothing when it can not move.

        Arguments:
        * `event` (`QPaintEvent`): What to paint.
        """
        if not self.movable:
            # A plain line: the regions' edge, not a slider (#b91).
            line: QPainter = QPainter(self)
            mid: QColor = self.palette().color(self.backgroundRole()).darker()
            line.fillRect(self.rect(), mid)
            line.end()
            return
        super().paintEvent(event)
        draw_grip(self, across=self.orientation() == Qt.Orientation.Horizontal)


# Function `draw_grip()`:
def draw_grip(widget: QWidget, *, across: bool) -> None:
    """Draw a grip's dots at a widget's middle: a handle's (`T.g~6`
    #c15).

    Arguments:
    * `widget` (`QWidget`): The widget, being painted.
    * `across` (`bool`): True for dots one above another (a slider
      that moves sideways).
    """
    painter: QPainter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(widget.palette().color(widget.foregroundRole()))
    step: int = GRIP_DOT + GRIP_GAP
    length: int = GRIP_DOTS * step - GRIP_GAP
    middle_x: int = widget.width() // 2
    middle_y: int = widget.height() // 2
    index: int
    for index in range(GRIP_DOTS):
        along: int = index * step - length // 2
        x: int = middle_x - GRIP_DOT // 2 + (0 if across else along)
        y: int = middle_y - GRIP_DOT // 2 + (along if across else 0)
        painter.drawEllipse(x, y, GRIP_DOT, GRIP_DOT)
    painter.end()


# Class `GripSplitter`:
class GripSplitter(QSplitter):
    """A splitter whose handles show a grip (`GripHandle`).

    Attributes: none of its own.
    """

    @override
    def createHandle(
        self,
    ) -> QSplitterHandle:
        """Return a new handle, with a grip.

        Returns:
        * (`QSplitterHandle`): The handle.
        """
        return GripHandle(self.orientation(), self)


# Function `splitter()`:
def splitter(orientation: Qt.Orientation) -> QSplitter:
    """Return an empty splitter whose handles can be seen and dragged.

    Arguments:
    * `orientation` (`Qt.Orientation`): `Horizontal` puts its parts
      side by side; `Vertical`, one above another.

    Returns:
    * (`QSplitter`): The splitter.
    """
    made: QSplitter = GripSplitter(orientation)
    made.setHandleWidth(HANDLE_WIDTH)
    made.setStyleSheet(HANDLE_STYLE)
    made.setChildrenCollapsible(False)
    return made


# The drag circle on a tree row under the pointer, its diameter in
# pixels (`T.g~6` #a68), and the space kept for it before the name.
ROW_CIRCLE: float = 8.0
ROW_ROOM: int = 14

# The document icon after the circle (`T.d~8` #c61, #c84a): its
# size, and the space kept for it on every row.
DOC_ICON: int = 16
DOC_ROOM: int = 20


# Class `DragCircles`:
def show_box(item: QTreeWidgetItem, node: Node) -> None:
    """Give a box under Views its tick and tip: a view's a radio
    button, the active one taking no click (`T.g~6` #k77); a filter's
    or a mark's a check box (`T.d~8` #j07, `T.g~6` #S5).

    Arguments:
    * `item` (`QTreeWidgetItem`): Its item.
    * `node` (`Node`): Its node.
    """
    item.setData(0, VIEW_ROLE, node.view_name)
    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
    item.setCheckState(
        0,
        Qt.CheckState.Checked if node.view_on else Qt.CheckState.Unchecked,
    )
    box_tip: str = BOX_TIPS[node.box]

    # A view's is a radio button: the active one takes no
    # click (#k77).
    if node.box == Box.VIEW:
        item.setData(0, RADIO_ROLE, True)
        if node.view_on:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
            box_tip = ACTIVE_VIEW_TIP
    item.setToolTip(0, f"{node.about}\n\n{box_tip}")


def draw_radio(
    painter: QPainter,
    option: QStyleOptionViewItem,
    index: QModelIndex | QPersistentModelIndex,
    delegate: QStyledItemDelegate,
) -> None:
    """Draw a view's row as Qt does, but with a radio button where its
    check box would be: one view is active at a time (`T.g~6` #k77).

    Arguments:
    * `painter` (`QPainter`): Draws.
    * `option` (`QStyleOptionViewItem`): The row's place and state,
      after the space.
    * `index` (`QModelIndex | QPersistentModelIndex`): The row.
    * `delegate` (`QStyledItemDelegate`): The delegate filling in the
      row's style option.
    """
    # The row as Qt lays it out, its check box's place kept.
    row: QStyleOptionViewItem = QStyleOptionViewItem(option)
    delegate.initStyleOption(row, index)
    widget: QWidget | None = option.widget
    style: QStyle = (
        widget.style() if widget is not None else QApplication.style()
    )
    place: QRect = style.subElementRect(
        QStyle.SubElement.SE_ItemViewItemCheckIndicator, row, widget
    )
    on: bool = row.checkState == Qt.CheckState.Checked

    # Everything but the check box, then the radio button in its place.
    row.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
    style.drawPrimitive(
        QStyle.PrimitiveElement.PE_PanelItemViewItem, row, painter, widget
    )
    text: QStyleOptionViewItem = QStyleOptionViewItem(row)
    text.rect = row.rect.adjusted(place.right() + 1 - row.rect.left(), 0, 0, 0)
    style.drawControl(
        QStyle.ControlElement.CE_ItemViewItem, text, painter, widget
    )
    # The ring in the text's colour, so that it shows in both themes;
    # the dot when on.
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    ink: QColor = row.palette.color(QPalette.ColorRole.Text)
    centre: QPointF = QPointF(place.center()) + QPointF(0.5, 0.5)
    size: float = min(place.width(), place.height()) - 2.0
    painter.setPen(QPen(ink, 1.2))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(centre, size / 2.0, size / 2.0)
    if on:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(ink))
        painter.drawEllipse(centre, size / 4.5, size / 4.5)
    painter.restore()


class DragCircles(QStyledItemDelegate):
    """Draws a tree row as Qt does, after a small space at its front,
    where a yellow circle shows while the pointer is over it: it can be
    dragged (`T.g~6` #a68, #b51).  The space is always kept, so the
    name never moves."""

    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        """Draw the row after the space, then the circle in it under the
        pointer (Qt's override).

        Arguments:
        * `painter` (`QPainter`): Draws.
        * `option` (`QStyleOptionViewItem`): The row's place and state.
        * `index` (`QModelIndex | QPersistentModelIndex`): The row.
        """
        # A line between the top sections: a rule across the row,
        # nothing else (`T.d~8` #j55).
        rect: QRect = option.rect
        if index.data(RULE_ROLE):
            painter.save()
            painter.setPen(option.palette.color(QPalette.ColorRole.Mid))
            middle: int = rect.center().y()
            painter.drawLine(rect.left(), middle, rect.right(), middle)
            painter.restore()
            return

        # The row itself, moved right by the space; under it, the
        # second view's colour (`T.g~6` #k32).
        shifted: QStyleOptionViewItem = QStyleOptionViewItem(option)
        shifted.rect = rect.adjusted(ROW_ROOM, 0, 0, 0)
        if index.data(RADIO_ROLE):
            draw_radio(painter, shifted, index, self)
        else:
            super().paint(painter, shifted, index)
        underline: object = index.data(UNDERLINE_ROLE)
        if isinstance(underline, str) and underline:
            painter.save()
            painter.setPen(QPen(QColor(underline), 2.0))
            bottom: int = rect.bottom() - 1
            painter.drawLine(shifted.rect.left(), bottom, rect.right(), bottom)
            painter.restore()

        # The circle: filled while its node is selected, always shown;
        # hollow under the pointer, as a tab's (`T.d~8` #i87, #c19).
        tree: QObject | None = self.parent()
        chosen: bool = (
            isinstance(tree, TreeView)
            and str(index.data(PATH_ROLE)) in tree.selection()
        )
        if not chosen and not option.state & QStyle.StateFlag.State_MouseOver:
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # As a tab's: filled, inked, when chosen; else a yellow ring.
        yellow: QColor = QColor(colors().handle)
        painter.setPen(QPen(QColor(colors().ink) if chosen else yellow, 1.5))
        painter.setBrush(
            QBrush(yellow) if chosen else QBrush(Qt.BrushStyle.NoBrush)
        )
        painter.drawEllipse(
            QPointF(rect.left() + ROW_ROOM / 2.0, rect.center().y() + 0.5),
            ROW_CIRCLE / 2.0,
            ROW_CIRCLE / 2.0,
        )
        painter.restore()

    @override
    def editorEvent(
        self,
        event: QEvent,
        model: QAbstractItemModel,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> bool:
        """Take a click on a layer's box where it is drawn, after the
        space (Qt's override, `T.d~8` #i76); a click that ticks it is
        noted, so that it opens no tab (#i77).

        Arguments:
        * `event` (`QEvent`): The mouse or key event.
        * `model` (`QAbstractItemModel`): The tree's model.
        * `option` (`QStyleOptionViewItem`): The row's place and state.
        * `index` (`QModelIndex | QPersistentModelIndex`): The row.

        Returns:
        * (`bool`): True when the box took it.
        """
        shifted: QStyleOptionViewItem = QStyleOptionViewItem(option)
        shifted.rect = option.rect.adjusted(ROW_ROOM, 0, 0, 0)
        taken: bool = super().editorEvent(event, model, shifted, index)
        tree: QObject | None = self.parent()
        if (
            taken
            and isinstance(tree, TreeView)
            and event.type() == QEvent.Type.MouseButtonRelease
        ):
            tree.click_taken = True
        return taken

    @override
    def sizeHint(
        self,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> QSize:
        """Return a row's size, the space included (Qt's override).

        Arguments:
        * `option` (`QStyleOptionViewItem`): The row's place and state.
        * `index` (`QModelIndex | QPersistentModelIndex`): The row.

        Returns:
        * (`QSize`): Its size.
        """
        size: QSize = super().sizeHint(option, index)
        return QSize(size.width() + ROW_ROOM, size.height())


# Function `doc_rect()`:
def doc_rect(row: QRect) -> QRect:
    """Return where a row's document icon is drawn (#c84a).

    Arguments:
    * `row` (`QRect`): The row's place.

    Returns:
    * (`QRect`): After the circle's space, centred up and down.
    """
    top: int = row.center().y() - DOC_ICON // 2 + 1
    return QRect(row.left() + ROW_ROOM + 1, top, DOC_ICON, DOC_ICON)


# The document icons drawn so far, by what they show.
DOC_RENDERERS: dict[tuple[bool, bool], QSvgRenderer] = {}


# Function `doc_renderer()`:
def doc_renderer(state: PageState) -> QSvgRenderer:
    """Return the drawer of a document icon (#c61).

    Arguments:
    * `state` (`PageState`): What the icon shows.

    Returns:
    * (`QSvgRenderer`): It, made once per look.
    """
    key: tuple[bool, bool] = (state.written, state.ours)
    if key not in DOC_RENDERERS:
        DOC_RENDERERS[key] = QSvgRenderer(
            QByteArray(icon_svg(state).encode("utf-8"))
        )
    return DOC_RENDERERS[key]


# Function `no_doc()`:
def no_selection() -> list[str]:
    """Return no selection (the default `TreeView.selection`).

    Returns:
    * (`list[str]`): Empty.
    """
    return []


def no_circle(_node: str) -> None:
    """Do nothing (the default `TreeView.on_circle`).

    Arguments:
    * `_node` (`str`): The node (unused).
    """


def no_switch(_name: str, _on: bool) -> None:
    """Do nothing (the default `on_switch`).

    Arguments:
    * `_name` (`str`): The layer (unused).
    * `_on` (`bool`): Its tick (unused).
    """


def no_box(_box: str, _name: str, _on: bool) -> None:
    """Do nothing (the default `on_view`).

    Arguments:
    * `_box` (`str`): What the box switches (unused).
    * `_name` (`str`): Its name (unused).
    * `_on` (`bool`): Its tick (unused).
    """


def no_rank(_name: str, _before: str) -> None:
    """Do nothing (the default `on_rank`).

    Arguments:
    * `_name` (`str`): The filter moved (unused).
    * `_before` (`str`): The filter it goes before (unused).
    """


def no_doc(_path: Path, _state: PageState) -> None:
    """Open no page (a tree without a window)."""


# Class `TreeView`:
# Class `Reveals`:
class Reveals:
    """Shows where a copy landed in a tree: the way to it opened, it
    scrolled to and highlighted; after `REVEAL_MS` the tree is put
    back, unless it was pressed meanwhile (`T.d~8` #D15).

    Attributes:
    * `tree` (`TreeView`): The tree.
    * `version` (`int`): The model's `reveal_version` last shown.
    * `opened` (`list[str]`): The paths of the items opened to show
      the copy, innermost first.
    * `scroll` (`int`): Where the tree was scrolled before.
    * `pressed` (`bool`): True when the tree was pressed while the
      copy was shown: it is then left as it is.
    * `path` (`str`): The highlighted item's path ("" for none).
    """

    def __init__(self, tree: "TreeView") -> None:
        """Nothing shown yet.

        Arguments:
        * `tree` (`TreeView`): The tree.
        """
        self.tree: TreeView = tree
        self.version: int = 0
        self.opened: list[str] = []
        self.scroll: int = 0
        self.pressed: bool = False
        self.path: str = ""

    def show(self, path: str) -> QTreeWidgetItem | None:
        """Show where a copy landed: open the way to it, scroll to it
        and highlight it; after `REVEAL_MS`, close what was opened and
        scroll back, unless the tree was pressed meanwhile (`T.d~8`
        #D15).

        Arguments:
        * `path` (`str`): The copy's file or directory.

        Returns:
        * (`QTreeWidgetItem | None`): Its item; `None` when the tree
          does not show it.
        """
        # Its item: the path's own, else the first item in it.
        item: QTreeWidgetItem | None = self.tree.item_at_path(Path(path))
        if item is None:
            items: QTreeWidgetItemIterator = QTreeWidgetItemIterator(self.tree)
            while items.value() is not None:
                if Path(str(items.value().data(0, PATH_ROLE))).parent == Path(
                    path
                ):
                    item = items.value()
                    break
                items += 1
        if item is None:
            return None

        # Open the way, remembering what was shut, then scroll to it.
        self.scroll = self.tree.verticalScrollBar().value()
        self.opened = []
        parent: QTreeWidgetItem | None = item.parent()
        while parent is not None:
            if not parent.isExpanded():
                parent.setExpanded(True)
                self.opened.append(str(parent.data(0, PATH_ROLE)))
            parent = parent.parent()
        self.tree.scrollToItem(item)
        self.pressed = False
        self.path = str(item.data(0, PATH_ROLE))
        item.setBackground(0, QBrush(QColor(REVEAL_COLOR)))
        item.setForeground(0, QBrush(QColor("black")))
        QTimer.singleShot(REVEAL_MS, self.tree, self.done)
        return item

    def done(self) -> None:
        """Take the highlight away and, unless the tree was pressed,
        close what `show()` opened and scroll back (#D15)."""
        # The highlight, found again (the tree may have been refilled).
        item: QTreeWidgetItem | None = self.tree.item_at_path(Path(self.path))
        if item is not None:
            item.setBackground(0, QBrush())
            item.setForeground(0, QBrush())
        self.path = ""
        if self.pressed:
            self.opened = []
            return

        # Close what was opened, innermost first, and scroll back.
        path: str
        for path in self.opened:
            opened: QTreeWidgetItem | None = self.tree.item_at_path(Path(path))
            if opened is not None:
                opened.setExpanded(False)
        self.opened = []
        self.tree.verticalScrollBar().setValue(self.scroll)


# The severities in a mark, in order, and the room between a label and
# its mark (`T.d~8` #i08, #i11).
ISSUE_ORDER: tuple[str, ...] = ("Important", "Other")
MARK_MARGIN: int = 4


# Its state plus the window's hooks for drops (#G3, #a45).  Its issue
# marks (`T.d~8` #S6) add public methods the window and MCP call.
# Function `shown_lines()`:
def shown_lines(item: QTreeWidgetItem) -> int:
    """Return how many lines show under an item: each child, and what
    shows under each child that is open (`T.g~6` #m07).

    Arguments:
    * `item` (`QTreeWidgetItem`): The item, open.

    Returns:
    * (`int`): The count.
    """
    count: int = 0
    place: int
    for place in range(item.childCount()):
        child: QTreeWidgetItem | None = item.child(place)
        if child is None or child.isHidden():
            continue
        count += 1 + (shown_lines(child) if child.isExpanded() else 0)
    return count


# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class TreeView(QTreeWidget):
    """The one tree: the sources' files.

    Attributes:
    * `nodes` (`dict[str, Node]`): Each item's node, by its path.
    * `issues` (`dict[str, dict[str, int]]`): Each node's issues,
      counted by severity, by its path (`T.d~8` #S6).
    * `version` (`int`): The model's `tree_version` last shown.
    * `section` (`Path | None`): The top section shown alone, its
      sub-tab's (`T.was~7` #w75, #w82); `None` shows them all.
    * `active` (`set[str]`): The machines marked active (#610).
    * `machine_names` (`dict[str, str]`): Each machine file's machine
      name, by its path, read once per fill.
    * `drop_problem` (`Callable[[list[Path], Path], str]`): Why items
      may not be dropped on a shop (set by the window, #G3, #a69).
    * `drop` (`Callable[[list[Path], Path], None]`): Copies dropped
      items.
    * `say_drop` (`Callable[[str], None]`): Says why a drop is
      refused on the top line (#a45).
    * `drop_said` (`str`): The refusal said last, said once.
    * `drop_checked` (`dict[tuple[tuple[Path, ...], Path], str]`): The
      drag's refusals worked out so far, by items and place (#b53).
    * `drop_data` (`QMimeData | None`): The drag they belong to (its
      data, kept, so another drag starts afresh).
    * `open_doc` (`Callable[[Path, PageState], None]`): Opens a row's
      page (its node's path and page state),
      its document icon pressed (set by the window, `T.d~8` #c61).
    * `reveals` (`Reveals`): Shows where a copy landed (#D15).
    * `click_taken` (`bool`): True from a click that ticked a layer's
      box, or clicked a row's circle, until the window has seen it:
      such a click opens no tab and previews nothing (`T.d~8` #i77,
      #i87).
    * `circle_press` (`str`): The node whose circle the left button
      went down on, "" for none.
    * `selection` (`Callable[[], list[str]]`): The selected nodes, in
      the order chosen (the window's, `T.d~8` #i91).
    * `on_circle` (`Callable[[str], None]`): Called with a node whose
      circle was clicked: it is selected, or no longer.
    * `on_switch` (`Callable[[str, bool], None]`): Called with a
      layer's name and its box's tick when a top node's box is
      clicked (`T.d~8` #i58).
    * `on_view` (`Callable[[str, str, bool], None]`): Called with what
      a box under Views switches (a `Box`), its name and its tick, when
      it is clicked (`T.g~6` #S5).
    """

    def __init__(self) -> None:
        """Make an empty tree."""
        super().__init__()
        self.setHeaderHidden(True)
        self.nodes: dict[str, Node] = {}
        self.issues: dict[str, dict[str, int]] = {}
        self.version: int = -1
        self.section: Path | None = None
        self.active: set[str] = set()
        self.machine_names: dict[str, str] = {}

        # A tool or tooling item dragged onto another shop is copied
        # there (#G3); the tree itself never moves.
        self.drop_problem: Callable[[list[Path], Path], str] = no_drop_problem
        self.drop: Callable[[list[Path], Path], None] = no_drop
        self.say_drop: Callable[[str], None] = no_machine
        self.drop_said: str = ""
        self.drag_out: Callable[[QMimeData], None] | None = None
        self.drop_checked: dict[tuple[tuple[Path, ...], Path], str] = {}
        self.drop_data: QMimeData | None = None
        self.open_doc: Callable[[Path, PageState], None] = no_doc
        self.reveals: Reveals = Reveals(self)
        self.on_switch: Callable[[str, bool], None] = no_switch
        self.on_view: Callable[[str, str, bool], None] = no_box
        self.looks: dict[Path, Look] = {}
        self.reasons: dict[Path, str] = {}
        self.on_rank: Callable[[str, str], None] = no_rank
        self.click_taken: bool = False
        self.circle_press: str = ""
        self.selection: Callable[[], list[str]] = no_selection
        self.on_circle: Callable[[str], None] = no_circle
        self.itemChanged.connect(self.box_changed)
        self.itemExpanded.connect(self.count_tree)
        self.itemCollapsed.connect(self.count_tree)
        self.setItemDelegate(DragCircles(self))
        self.setMouseTracking(True)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QTreeWidget.DragDropMode.DragDrop)

        # Ctrl- and Shift-click select several, dragged as one (#a69).
        self.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """A press on a row's issue mark opens down to the nodes with
        issues (`T.d~8` #i12); elsewhere, as Qt does (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The press.
        """
        # A press keeps the tree as it is now (#D15).
        self.reveals.pressed = True
        point: QPoint = event.position().toPoint()
        item: QTreeWidgetItem | None = self.itemAt(point)
        self.circle_press = self.circle_at(point)
        if item is not None and self.on_mark(item, point):
            self.open_issues(item)
            event.accept()
            return
        super().mousePressEvent(event)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """A press and release on a row's circle selects its node, or
        no longer, and opens no tab (`T.d~8` #i87); else as Qt does
        (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The release.
        """
        pressed: str = self.circle_press
        self.circle_press = ""
        if (
            pressed
            and event.button() == Qt.MouseButton.LeftButton
            and self.circle_at(event.position().toPoint()) == pressed
        ):
            self.click_taken = True
            self.on_circle(pressed)
            self.viewport().update()
        super().mouseReleaseEvent(event)

    def circle_at(self, point: QPoint) -> str:
        """Return the node whose circle, in the space before its row, a
        point is on (`T.d~8` #i87).

        Arguments:
        * `point` (`QPoint`): The point, in the viewport.

        Returns:
        * (`str`): The node's path, "" for none.
        """
        item: QTreeWidgetItem | None = self.itemAt(point)
        if item is None:
            return ""
        left: int = self.visualItemRect(item).left()
        if not left <= point.x() < left + ROW_ROOM:
            return ""
        return str(item.data(0, PATH_ROLE))

    def mark(self, item: QTreeWidgetItem) -> str:
        """Return an item's issue mark (`T.d~8` #i08, #i11): its own
        issues', and, while it is closed, those under it, counted by
        severity, as `(Important:3, Other:1)!`; "" for none.

        Arguments:
        * `item` (`QTreeWidgetItem`): The item.

        Returns:
        * (`str`): The mark, with a space before it.
        """
        counts: Counter[str] = Counter()
        path: str = str(item.data(0, PATH_ROLE))
        counts.update(self.issues.get(path, {}))
        if not item.isExpanded():
            node: Node | None = self.nodes.get(path)
            below: list[Node] = [] if node is None else list(node.walk())[1:]
            each: Node
            for each in below:
                counts.update(self.issues.get(str(each.path), {}))
        if not counts:
            return ""
        parts: list[str] = [
            f"{severity}:{counts[severity]}"
            for severity in ISSUE_ORDER
            if counts[severity]
        ]
        return f" ({', '.join(parts)})!"

    def labelled(self, item: QTreeWidgetItem, node: Node) -> str:
        """Return an item's text: the views' marks (`T.g~6` #k32), its
        node's label and its issue mark.

        Arguments:
        * `item` (`QTreeWidgetItem`): The item.
        * `node` (`Node`): Its node.

        Returns:
        * (`str`): The text.
        """
        look: Look | None = self.looks.get(node.path)
        marks: str = (
            "" if look is None else "".join(f"{m} " for m in look.marks)
        )
        return marks + node.label() + self.mark(item)

    def remark(self, item: QTreeWidgetItem) -> None:
        """Show an item's text again, its mark as it is open or closed.

        Arguments:
        * `item` (`QTreeWidgetItem`): The item.
        """
        node: Node | None = self.node_of(item)
        if node is not None:
            item.setText(0, self.labelled(item, node))

    def show_issues(self, issues: dict[str, dict[str, int]]) -> None:
        """Show these issues' marks (`T.d~8` #S6).

        Arguments:
        * `issues` (`dict[str, dict[str, int]]`): Each node's issues
          counted by severity, by its path.
        """
        self.issues = issues
        found: QTreeWidgetItemIterator = QTreeWidgetItemIterator(self)
        while found.value() is not None:
            self.remark(found.value())
            found += 1

    def on_mark(self, item: QTreeWidgetItem, point: QPoint) -> bool:
        """Return whether a point is on an item's issue mark.

        Arguments:
        * `item` (`QTreeWidgetItem`): The item.
        * `point` (`QPoint`): The point, in the viewport.

        Returns:
        * (`bool`): True when right of the item's label, on its mark.
        """
        node: Node | None = self.node_of(item)
        if node is None or not self.mark(item):
            return False
        return point.x() >= self.mark_left(item, node)

    def mark_left(self, item: QTreeWidgetItem, node: Node) -> int:
        """Return where an item's mark starts, in the viewport.

        Arguments:
        * `item` (`QTreeWidgetItem`): The item.
        * `node` (`Node`): Its node.

        Returns:
        * (`int`): Its left edge's x.
        """
        rect: QRect = self.visualItemRect(item)
        return (
            rect.left()
            + ROW_ROOM
            + MARK_MARGIN
            + self.fontMetrics().horizontalAdvance(node.label())
        )

    def open_issues(self, item: QTreeWidgetItem) -> None:
        """Open down to every node under an item with issues of its own
        (`T.d~8` #i12).

        Arguments:
        * `item` (`QTreeWidgetItem`): The item whose mark was pressed.
        """
        node: Node | None = self.node_of(item)
        if node is None:
            return
        each: Node
        for each in node.walk():
            if str(each.path) not in self.issues or each is node:
                continue
            found: QTreeWidgetItem | None = self.nodes_item(str(each.path))
            parent: QTreeWidgetItem | None = (
                None if found is None else found.parent()
            )
            while parent is not None:
                parent.setExpanded(True)
                if parent is item:
                    break
                parent = parent.parent()
        item.setExpanded(True)
        self.show_issues(self.issues)

    def mark_active(self, names: set[str]) -> None:
        """Draw the active machines' items as [Stop All] is drawn
        while one runs, their branches open and in view (#610).

        Arguments:
        * `names` (`set[str]`): The active machines' names.
        """
        # Each machine file's machine, read once per fill.
        if names == self.active:
            return
        self.active = set(names)
        path: str
        node: Node
        for path, node in self.nodes.items():
            if node.kind != FILE:
                continue
            if path not in self.machine_names:
                self.machine_names[path] = application.current().machine_name(
                    node
                )
            if not self.machine_names[path]:
                continue
            item: QTreeWidgetItem | None = self.item_at_path(node.path)
            if item is None:
                continue

            # Bold white on the problem color, or as it was.
            on: bool = self.machine_names[path] in names
            font: QFont = item.font(0)
            font.setBold(on)
            item.setFont(0, font)
            item.setForeground(0, QBrush(QColor("white")) if on else QBrush())
            item.setBackground(
                0, QBrush(QColor(colors().problem)) if on else QBrush()
            )
            if on:
                parent: QTreeWidgetItem | None = item.parent()
                while parent is not None:
                    parent.setExpanded(True)
                    parent = parent.parent()
                self.scrollToItem(item)

    def wanted_width(self) -> int:
        """Return the width that shows the open items' labels whole.

        Returns:
        * (`int`): The width, in pixels, with no space to spare (#22).
        """
        # The labels' own width: the column itself stretches to fill
        # the view, so its width says nothing.
        return (
            self.sizeHintForColumn(0)
            + 2 * self.frameWidth()
            + self.verticalScrollBar().sizeHint().width()
        )

    def fill(self, roots: list[Node], version: int) -> None:
        """Show the trees, keeping open what was open.

        Arguments:
        * `roots` (`list[Node]`): The sources' roots.
        * `version` (`int`): The model's `tree_version`.
        """
        # Read again, and marked again, after this fill (#610).
        self.machine_names = {}
        self.active = set()

        # What was open, by path; the roots open at first (#128).
        first: bool = self.version < 0
        opened: set[str] = set()
        index: int
        for index in range(self.topLevelItemCount()):
            opened |= open_paths(self.topLevelItem(index))

        # What was selected and current, by path, kept (#a69).
        selected: list[str] = [
            str(each.data(0, PATH_ROLE)) for each in self.selectedItems()
        ]
        current_item: QTreeWidgetItem | None = self.currentItem()
        current: str = (
            ""
            if current_item is None
            else str(current_item.data(0, PATH_ROLE))
        )

        # The items, again; their check boxes set quietly.
        self.blockSignals(True)
        self.clear()
        self.nodes = {}
        root: Node
        for root in roots:
            item: QTreeWidgetItem = self.add(root, None, opened)

            # Open at first, but Views and Layers, kept closed: their
            # one line says how they are set (`T.d~8` #j65, `T.g~6`
            # #m06).
            if first and root.path not in (VIEWS_PATH, LAYERS_PATH):
                item.setExpanded(True)

                # The layers open too, as when they were the roots
                # (`T.d~8` #j54).
                if root.path == TREE_PATH:
                    for place in range(item.childCount()):
                        layer: QTreeWidgetItem | None = item.child(place)
                        if layer is not None:
                            layer.setExpanded(True)
        self.restore_selection(selected, current)
        self.blockSignals(False)
        self.version = version
        self.show_section(self.section)
        self.count_tree()

    def show_section(self, section: Path | None) -> None:
        """Show one top section alone, opened, the others and the lines
        between them hidden: its sub-tab's page (`T.was~7` #w75,
        #w82); `None` shows them all, as before.

        Arguments:
        * `section` (`Path | None`): The section's path.
        """
        self.section = section
        place: int
        for place in range(self.topLevelItemCount()):
            item: QTreeWidgetItem | None = self.topLevelItem(place)
            if item is None:
                continue
            mine: bool = str(item.data(0, PATH_ROLE)) == str(section)
            item.setHidden(section is not None and not mine)
            if mine and not item.isExpanded():
                item.setExpanded(True)

    def count_tree(self, _item: QTreeWidgetItem | None = None) -> None:
        """Say again on the Tree's line how many of its lines show
        (`T.g~6` #m07, #m11): after a fill, and as an item opens or
        closes.

        Arguments:
        * `_item` (`QTreeWidgetItem | None`): The item opened or
          closed (unused).
        """
        item: QTreeWidgetItem | None = self.nodes_item(str(TREE_PATH))
        node: Node | None = self.nodes.get(str(TREE_PATH))
        if item is None or node is None:
            return
        node.shown = tree_label(
            node.fresh_count(),
            shown_lines(item) if item.isExpanded() else 0,
            tree_total(node),
        )
        item.setText(0, self.labelled(item, node))

    def restore_selection(self, selected: list[str], current: str) -> None:
        """Select again the items still there, by path, the current one
        current again, without showing it again (#a69).

        Arguments:
        * `selected` (`list[str]`): The selected items' paths.
        * `current` (`str`): The current item's path, "" for none.
        """
        for path in selected:
            again: QTreeWidgetItem | None = self.nodes_item(path)
            if again is not None:
                again.setSelected(True)
        now: QTreeWidgetItem | None = self.nodes_item(current)
        if now is not None:
            self.setCurrentItem(
                now, 0, QItemSelectionModel.SelectionFlag.NoUpdate
            )

    def add(
        self, node: Node, parent: QTreeWidgetItem | None, opened: set[str]
    ) -> QTreeWidgetItem:
        """Add an item, and those under it.

        Arguments:
        * `node` (`Node`): The item.
        * `parent` (`QTreeWidgetItem | None`): Its parent; None for a
          root.
        * `opened` (`set[str]`): The paths of the items to open.

        Returns:
        * (`QTreeWidgetItem`): The item.
        """
        item: QTreeWidgetItem
        if parent is None:
            item = QTreeWidgetItem(self)
        else:
            item = QTreeWidgetItem(parent)
        key: str = str(node.path)
        item.setData(0, PATH_ROLE, key)

        # A line between sections: nothing to select, press or drop on;
        # the arrow keys pass it (`T.d~8` #j55).
        if node.kind == Kind.RULE:
            item.setData(0, RULE_ROLE, True)
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.nodes[key] = node
            return item
        item.setText(0, node.label())
        look: Look | None = self.looks.get(node.path)
        state: PageState | None = node_state(node)
        if state is not None:
            item.setData(0, DOC_ROLE, state)
        if node.kind == ERROR:
            item.setForeground(0, QBrush(QColor(colors().problem)))
            item.setToolTip(0, node.error)
        elif node.about:
            item.setToolTip(0, node.about)

        # A top section: whose page it shows (`T.ge~4` #s22).
        whose: str = section_about(node.path, given=node.page is not None)
        if whose:
            tip_now: str = item.toolTip(0)
            item.setToolTip(0, f"{tip_now}\n\n{whose}" if tip_now else whose)

        # Which filter decided it (`T.g~6` #S5).
        reason: str = self.reasons.get(node.path, "")
        if reason:
            tip: str = item.toolTip(0)
            item.setToolTip(0, f"{tip}\n\n{reason}" if tip else reason)

        # A layer's row under Layers: its box (`T.d~8` #i58; `T.g~6`
        # #m10: the layers' nodes under Tree have none).
        if node.switch and node.path.parent == LAYERS_PATH:
            item.setData(0, SWITCH_ROLE, node.switch)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                0,
                Qt.CheckState.Checked
                if layer_shown(node.switch)
                else Qt.CheckState.Unchecked,
            )
            item.setToolTip(0, SHOW_LAYER)

        # A box under Views (`T.d~8` #j07, `T.g~6` #S5).
        if node.view_name:
            show_box(item, node)
        self.nodes[key] = node
        child: Node
        for child in node.children:
            self.add(child, item, opened)
        item.setExpanded(key in opened)
        if look is not None:
            self.show_look(item, look)
        return item

    def show_look(self, item: QTreeWidgetItem, look: Look) -> None:
        """Show how the marks show a node, and why (`T.g~6` #k59):
        their signs before its label (`labelled()`), the first colour
        behind it, the next as its underline, the reasons in its
        tooltip.

        Arguments:
        * `item` (`QTreeWidgetItem`): Its item.
        * `look` (`Look`): Its look.
        """
        item.setText(
            0, self.labelled(item, self.nodes[str(item.data(0, PATH_ROLE))])
        )
        if look.colour:
            item.setBackground(0, QBrush(QColor(look.colour)))
        if look.underline:
            item.setData(0, UNDERLINE_ROLE, look.underline)
        tip: str = item.toolTip(0)
        item.setToolTip(
            0, "\n".join([*([tip, ""] if tip else []), *look.reasons])
        )

    def box_changed(self, item: QTreeWidgetItem, _column: int) -> None:
        """A top node's box clicked: its layer is shown or hidden
        (`T.d~8` #i58); or a box under Views: what it switches is
        switched (`T.g~6` #S5).

        Arguments:
        * `item` (`QTreeWidgetItem`): The item changed.
        * `_column` (`int`): Its column (unused).
        """
        on: bool = item.checkState(0) == Qt.CheckState.Checked

        # A box under Views: after the click, as a layer's.
        ticked: object = item.data(0, VIEW_ROLE)
        if isinstance(ticked, str) and ticked:
            node: Node | None = self.nodes.get(str(item.data(0, PATH_ROLE)))
            if node is not None and on != node.view_on:
                QTimer.singleShot(
                    0, functools.partial(self.on_view, node.box, ticked, on)
                )
            return
        name: object = item.data(0, SWITCH_ROLE)
        if not isinstance(name, str) or not name:
            return
        # After the click: the tree is made again, this item too.
        if on != layer_shown(name):
            QTimer.singleShot(0, functools.partial(self.on_switch, name, on))

    def opened(self) -> list[str]:
        """Return the paths of the items open (#186).

        Returns:
        * (`list[str]`): The paths, sorted.
        """
        opened: set[str] = set()
        index: int
        for index in range(self.topLevelItemCount()):
            opened |= open_paths(self.topLevelItem(index))
        return sorted(opened)

    def open_items(self, paths: list[str]) -> None:
        """Open the items with these paths, as a layout kept them (#186).

        Arguments:
        * `paths` (`list[str]`): The paths; those not in the tree are
          skipped.
        """
        wanted: set[str] = set(paths)
        items: QTreeWidgetItemIterator = QTreeWidgetItemIterator(self)
        while items.value() is not None:
            item: QTreeWidgetItem = items.value()
            item.setExpanded(item.data(0, PATH_ROLE) in wanted)
            items += 1

    def labels(self) -> list[object]:
        """Return what the tree shows (the command port's `tree`).

        Returns:
        * (`list[object]`): Per root, its label, then a list per
          child, nested as the tree is.
        """
        return [
            item_labels(self.topLevelItem(index))
            for index in range(self.topLevelItemCount())
        ]

    def nodes_item(self, path: str) -> QTreeWidgetItem | None:
        """Return the item showing a node, by the node's path as kept
        (no resolving: the root's paths are no file's, #a53).

        Arguments:
        * `path` (`str`): The node's path.

        Returns:
        * (`QTreeWidgetItem | None`): Its item, `None` when not shown.
        """
        node: Node | None = self.nodes.get(path)
        return None if node is None else self.item_at_path(node.path)

    def relabel(self, item: QTreeWidgetItem) -> None:
        """Show an item's label again, and its branches' (a New mark
        gone, the counts above it less, #G6).

        Arguments:
        * `item` (`QTreeWidgetItem`): The item.
        """
        current: QTreeWidgetItem | None = item
        while current is not None:
            node: Node | None = self.node_of(current)
            if node is not None:
                current.setText(0, self.labelled(current, node))
            current = current.parent()

    @override
    def mimeTypes(self) -> list[str]:
        """Return what a drag carries: an item's path (Qt's override).

        Returns:
        * (`list[str]`): `ITEM_MIME` alone.
        """
        return [ITEM_MIME]

    @override
    def startDrag(self, supportedActions: Qt.DropAction) -> None:
        """Drag the selected nodes: through `drag_out` when the window
        set it (a drop on the desktop opens a window, `T.g~6` #a98),
        else as Qt does (Qt's override).

        Arguments:
        * `supportedActions` (`Qt.DropAction`): Qt's actions, passed
          on.
        """
        self.circle_press = ""  # A drag, not a click.
        out: Callable[[QMimeData], None] | None = self.drag_out
        if out is None:
            super().startDrag(supportedActions)
            return

        # From a selected node: the whole selection, in its order
        # (`T.d~8` #i88); else the rows Qt selected.
        chosen: list[str] = self.selection()
        current: QTreeWidgetItem | None = self.currentItem()
        data: QMimeData = (
            self.paths_data(chosen)
            if current is not None
            and str(current.data(0, PATH_ROLE)) in chosen
            else self.mimeData(self.selectedItems())
        )
        if data.formats():
            # Narrowed above; pylint infers only the `None` it starts as.
            out(data)  # pylint: disable=not-callable

    @override
    def mimeData(self, items: Sequence[QTreeWidgetItem]) -> QMimeData:
        """Return a drag's data: the paths of the dragged items that may
        be copied, one a line (Qt's override; several, #a69).

        Arguments:
        * `items` (`Sequence[QTreeWidgetItem]`): The items dragged.

        Returns:
        * (`QMimeData`): Their paths under `ITEM_MIME`, else nothing.
        """
        return self.paths_data(
            [
                str(node.path)
                for node in (self.node_of(item) for item in items)
                if node is not None
            ]
        )

    def paths_data(self, paths: list[str]) -> QMimeData:
        """Return a drag's data for nodes by path: those that may be
        copied under `ITEM_MIME`, every one under `NODE_MIME`, in order
        (`T.g~6` #a98, `T.d~8` #i90).

        Arguments:
        * `paths` (`list[str]`): The nodes' paths.

        Returns:
        * (`QMimeData`): The data; empty for none.
        """
        data: QMimeData = QMimeData()
        copied: list[str] = [
            path
            for path in paths
            if not path.startswith("(")
            and application.current().can_copy(Path(path))
        ]
        if copied:
            data.setData(ITEM_MIME, "\n".join(copied).encode())

        # Every node, copyable or not, for a tab bar.
        if paths:
            data.setData(NODE_MIME, "\n".join(paths).encode())
        return data

    def drop_place(self, event: QDropEvent) -> tuple[list[Path], Path] | None:
        """Return a drag's items and the shop under the mouse.

        Arguments:
        * `event` (`QDropEvent`): The drag moving or dropped.

        Returns:
        * (`tuple[list[Path], Path] | None`): The items' paths and the
          To shop's directory, `None` when either is missing.
        """
        raw: bytes = bytes(event.mimeData().data(ITEM_MIME).data())
        item: QTreeWidgetItem | None = self.itemAt(event.position().toPoint())
        node: Node | None = None if item is None else self.node_of(item)
        if not raw or node is None:
            return None
        paths: list[Path] = [
            Path(line) for line in raw.decode().splitlines() if line
        ]
        # A shop not made yet (the empty first shop, `T.d~8` #S7) is
        # its own place: there is no `shop.toml` above it to find.
        if node.kind == SHOP and not node.path.is_file():
            return paths, node.path.parent
        shop: Path | None = application.root_above(node.path)
        return None if shop is None else (paths, shop)

    @override
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Take a drag of an item (Qt's override).

        Arguments:
        * `event` (`QDragEnterEvent`): The drag.
        """
        # A view's drag carries only `NODE_MIME` (`T.g~6` #k33).
        if event.mimeData().hasFormat(ITEM_MIME) or self.dragged_view(event):
            self.drop_checked = {}
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragged_view(self, event: QDropEvent) -> str:
        """Return the filter a drag carries, when it carries one of the
        active view's filters alone (`T.g~6` #S5).

        Arguments:
        * `event` (`QDropEvent`): The drag.

        Returns:
        * (`str`): The filter's name; "" for none.
        """
        raw: bytes = bytes(event.mimeData().data(NODE_MIME).data())
        lines: list[str] = [line for line in raw.decode().splitlines() if line]
        dragged: Node | None = (
            self.nodes.get(lines[0]) if len(lines) == 1 else None
        )
        if dragged is None or dragged.box != Box.FILTER:
            return ""
        return dragged.view_name

    def view_drop(self, event: QDropEvent) -> tuple[str, str] | None:
        """Return the filter dragged and the filter under the mouse,
        when a lone filter is dragged onto another (`T.g~6` #S5).

        Arguments:
        * `event` (`QDropEvent`): The drag moving or dropped.

        Returns:
        * (`tuple[str, str] | None`): The two filters' names, or
          `None`.
        """
        dragged: str = self.dragged_view(event)
        item: QTreeWidgetItem | None = self.itemAt(event.position().toPoint())
        target: Node | None = None if item is None else self.node_of(item)
        if (
            not dragged
            or target is None
            or target.box != Box.FILTER
            or target.view_name == dragged
        ):
            return None
        return dragged, target.view_name

    @override
    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        """Show whether the shop under the mouse takes the item, why
        not on the top line (#a11; Qt's override); a view dragged onto
        another goes before it (`T.g~6` #k33).

        Arguments:
        * `event` (`QDragMoveEvent`): The drag.
        """
        ranked: tuple[str, str] | None = self.view_drop(event)
        if ranked is not None:
            self.say_drag(f"Run {ranked[0]} just before {ranked[1]}")
            event.acceptProposedAction()
            return
        found: tuple[list[Path], Path] | None = self.drop_place(event)
        if found is None:
            self.say_drag("")
            event.ignore()
            return
        # Worked out once per item and place, not on every move: it
        # compares files (#b53).
        if event.mimeData() is not self.drop_data:
            self.drop_data = event.mimeData()
            self.drop_checked = {}
        where: tuple[tuple[Path, ...], Path] = (tuple(found[0]), found[1])
        if where not in self.drop_checked:
            self.drop_checked[where] = self.drop_problem(*found)
        problem: str = self.drop_checked[where]
        self.say_drag(
            f"Can not drop here: {problem}"
            if problem
            else f"Copy into {found[1].name}",
            refused=bool(problem),
        )

        # Said as a message too, once per reason (#a45): it stays
        # after the drag.
        if problem and problem != self.drop_said:
            self.say_drop(f"Can not drop here: {problem}")
        self.drop_said = problem
        if problem:
            event.ignore()
        else:
            event.acceptProposedAction()

    @override
    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        """The drag left the tree: nothing would be dropped here (Qt's
        override).

        Arguments:
        * `event` (`QDragLeaveEvent`): The leave.
        """
        super().dragLeaveEvent(event)
        self.say_drag("")

    def say_drag(self, text: str, *, refused: bool = False) -> None:
        """Say on the message line what a drop here would do, as hover
        text (`T.d~3` #w03).

        Arguments:
        * `text` (`str`): What; "" takes it away.
        * `refused` (`bool`): Whether it would be refused (red).
        """
        line: MessageLine | None = line_of(self)
        if line is not None:
            line.show_hint(text, refused=refused)

    @override
    def dropEvent(self, event: QDropEvent) -> None:
        """Copy the item into the shop it is dropped on (Qt's override:
        the tree's items never move).

        Arguments:
        * `event` (`QDropEvent`): The drop.
        """
        ranked: tuple[str, str] | None = self.view_drop(event)
        found: tuple[list[Path], Path] | None = self.drop_place(event)
        self.say_drag("")
        DROP_TAKEN[0] = True
        if ranked is not None:
            event.acceptProposedAction()
            self.on_rank(*ranked)
            return
        self.drop_checked = {}
        if found is None or self.drop_problem(*found):
            event.ignore()
            return
        event.acceptProposedAction()
        DROP_COPIED[0] = True
        self.drop(*found)

    def node_of(self, item: QTreeWidgetItem) -> Node | None:
        """Return an item's node.

        Arguments:
        * `item` (`QTreeWidgetItem`): The item.

        Returns:
        * (`Node | None`): Its node, if it has one.
        """
        return self.nodes.get(str(item.data(0, PATH_ROLE)))

    def item_at_path(self, path: Path) -> QTreeWidgetItem | None:
        """Find the item for a path.

        Arguments:
        * `path` (`Path`): The item's file or directory.

        Returns:
        * (`QTreeWidgetItem | None`): The item, if there is one.
        """
        found: list[QTreeWidgetItem] = [
            item
            for item in self.findItems(
                "", Qt.MatchFlag.MatchContains | Qt.MatchFlag.MatchRecursive
            )
            if str(item.data(0, PATH_ROLE)) == str(path)
        ]
        return found[0] if found else None


# Function `diagrams_place()`:
def diagrams_place(node: Node) -> Path | None:
    """Return the directory whose `_diagrams/` a node's new diagram goes
    in (`T.ge~4` #m60, #s45a): its own, its item's, or the one its
    `_diagrams/` is in; `None` when it may not be written (another
    layer's, or read only).

    Arguments:
    * `node` (`Node`): The node.

    Returns:
    * (`Path | None`): The directory, or `None`.
    """
    if node.layer or not node.path.is_absolute() or not node.path.exists():
        return None
    place: Path = node.path if node.path.is_dir() else node.path.parent
    if place.name == DIAGRAMS:
        place = place.parent
    if application.current().read_only(place / DIAGRAMS):
        return None
    return place


# Function `new_diagram()`:
def new_diagram(place: Path, name: str = "") -> Path:
    """Make an empty diagram in a directory's `_diagrams/`, its `.svg`
    in the directory (`T.ge~4` #s45a): `diagram1.diagram.toml`, or the
    first number unused by either.

    Arguments:
    * `place` (`Path`): The directory.
    * `name` (`str`): Its name, a page's image's (`T.ge~4` #s45c);
      "" for the first `diagramN` unused.

    Returns:
    * (`Path`): The new `.diagram.toml`.

    Raises:
    * `OSError`: When it can not be written.
    """
    folder: Path = place / DIAGRAMS
    folder.mkdir(parents=True, exist_ok=True)
    number: int = 1
    while not name and (
        (folder / f"diagram{number}{SUFFIX}").exists()
        or (place / f"diagram{number}{DRAWING_SUFFIX}").exists()
    ):
        number += 1
    made: Path = folder / f"{name or f'diagram{number}'}{SUFFIX}"
    # Its light and dark drawings (`T.ge~4` #u35).
    empty: Diagram = Diagram()
    made.write_text(diagram_text(empty), encoding="utf-8", newline="\n")
    drawing_path(made).write_text(
        diagram_svg(empty), encoding="utf-8", newline="\n"
    )
    dark_drawing_path(made).write_text(
        diagram_svg(empty, dark=True), encoding="utf-8", newline="\n"
    )
    return made


# Function `open_paths()`:
def open_paths(item: QTreeWidgetItem | None) -> set[str]:
    """Return the paths of the open items at and under an item.

    Arguments:
    * `looks` (`dict[Path, Look]`): How the marks show each node they
      pick, set by the window before each fill (`T.g~6` #k59).
    * `reasons` (`dict[Path, str]`): Why the view shows each node,
      set by the window before each fill (`T.g~6` #S5).
    * `on_rank` (`Callable[[str, str], None]`): Called with a filter's
      name and the name of the filter it was dropped on, to run it
      just before that one (`T.g~6` #S5).
    * `item` (`QTreeWidgetItem | None`): The item (None: none).

    Returns:
    * (`set[str]`): Their paths.
    """
    opened: set[str] = set()
    if item is None:
        return opened
    if item.isExpanded():
        opened.add(str(item.data(0, PATH_ROLE)))
    index: int
    for index in range(item.childCount()):
        opened |= open_paths(item.child(index))
    return opened


# Function `item_labels()`:
def item_labels(item: QTreeWidgetItem | None) -> list[object]:
    """Return an item's label, then a list per child, nested.

    Arguments:
    * `item` (`QTreeWidgetItem | None`): The item (None: none).

    Returns:
    * (`list[object]`): The labels.
    """
    if item is None:
        return []
    return [
        item.text(0),
        *[
            item_labels(item.child(index))
            for index in range(item.childCount())
        ],
    ]


# Function `node_paths()`:
def node_paths(node: Node | None) -> list[str]:
    """Return the paths of an item and of every item under it.

    Arguments:
    * `node` (`Node | None`): The item (None: none).

    Returns:
    * (`list[str]`): Their paths, the item's first.
    """
    if node is None:
        return []
    paths: list[str] = [str(node.path)]
    child: Node
    for child in node.children:
        paths.extend(node_paths(child))
    return paths


# Class `TreeWatcher`:
class TreeWatcher(QFileSystemWatcher):
    """Reads the trees again when their files change (#123).

    A burst of changes (an editor saving, `git checkout`) is read once,
    `SETTLE_MS` after the last.

    Attributes:
    * `model` (`App`): What every window shows.
    * `timer` (`QTimer`): Waits for a burst of changes to end.
    * `version` (`int`): The model's `tree_version` last watched.
    """

    def __init__(self, model: App) -> None:
        """Watch the model's trees.

        Arguments:
        * `model` (`App`): What every window shows.
        """
        super().__init__()
        self.model: App = model
        self.timer: QTimer = QTimer()
        self.timer.setSingleShot(True)
        self.timer.setInterval(SETTLE_MS)
        self.timer.timeout.connect(self.reload)
        self.fileChanged.connect(self.changed)
        self.directoryChanged.connect(self.changed)
        self.version: int = -1
        self.watch()
        model.listen(self.follow)

    def watch(self) -> None:
        """Watch every file and directory now in the trees."""
        # Directories show files added and removed; files, edits.
        watched: list[str] = self.files() + self.directories()
        if watched:
            self.removePaths(watched)
        paths: list[str] = [
            path
            for root in (
                self.model.shop_root,
                *self.model.other_roots,
            )
            for path in node_paths(root)
        ]
        shop: Path | None = self.model.shop
        if shop is not None:
            paths.append(str(shop.parent))

        # Each guide made again after a save (`T.ge~4` #s30): its
        # directories (an editor saving by renaming) and its pages.
        top: Path
        for top in TOPS:
            if refreshed(top):
                paths.extend(
                    str(path)
                    for path in (top, *top.rglob("*"))
                    if not any(part.startswith(".") for part in path.parts)
                    and (path.is_dir() or path.suffix == ".md")
                )
        existing: list[str] = sorted(
            {path for path in paths if Path(path).exists()}
        )
        if existing:
            self.addPaths(existing)
        self.version = self.model.tree_version

    def follow(self) -> None:
        """Watch the trees again once they are read again (a new shop)."""
        if self.version != self.model.tree_version:
            self.watch()

    def changed(self, _path: str) -> None:
        """Note a change; read the trees once the burst is over.

        Arguments:
        * `_path` (`str`): What changed (ignored).
        """
        self.timer.start()

    def reload(self) -> None:
        """Make the editable pages' contents, `SUMMARY.md` and `.html`
        again (`T.ge~4` #s30), then read the trees again (`follow()`
        then watches them).  What is written is a change of its own,
        read once more, when nothing is left to write."""
        problems: list[str]
        try:
            _written, problems = refresh_pages(TOPS)
        except OSError as error:
            problems = [str(error)]
        if problems:
            self.model.say(
                f"Contents not made again: {problems[0]}", problem=True
            )
        self.model.reload_tree()
