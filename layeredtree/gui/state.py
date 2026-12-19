"""Gather what the GUI shows as plain data (`T.mi~2` #S2, #y02,
#y12): the one reader of its state, for MCP's `gui_state`, the
recorder and the tests.

The areas and what is done with them are `gui_states.py`'s, which
knows nothing of Qt.  A node is named by its path, as the calls that
act on it name it.
"""

from __future__ import annotations

from collections.abc import Callable

from ..gui_states import GUI, Area, State, changes, window_area
from ..packages import require
from ..tabs import PREVIEW, Tab
from . import editor_exposed, prompt, window
from .doc_viewer import DocBrowser
from .geometry_editor import GeometryEditor
from .mode_tabs import ModeTabs
from .page_edit import PageEdit
from .views import Panel, entry_text

require("PySide6")

# PySide6 only after `require()` puts it on the path.
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractScrollArea,
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QLayout,
    QLayoutItem,
    QLineEdit,
    QPushButton,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order


# Function `buttons_of()`:
def buttons_of(holder: QWidget) -> dict[str, bool]:
    """Return the labelled push buttons showing in a widget.

    Arguments:
    * `holder` (`QWidget`): The widget.

    Returns:
    * (`dict[str, bool]`): Each one's label, and whether it can be
      pressed (False: greyed).
    """
    return {
        button.text().replace("&", ""): button.isEnabled()
        for button in holder.findChildren(QPushButton)
        if button.text() and button.isVisibleTo(holder)
    }


# Function `row_fields()`:
def row_fields(row: ModeTabs | None) -> Area:
    """Return a row of one-open tabs' state.

    Arguments:
    * `row` (`ModeTabs | None`): The row; `None` for none.

    Returns:
    * (`Area`): `tabs`, left to right; `open`, the one open; `chosen`,
      those whose circles are filled; `barred`, why each greyed one
      can not be opened.
    """
    if row is None:
        return {"tabs": [], "open": "", "chosen": [], "barred": {}}
    strip = row.strip
    return {
        "tabs": list(strip.names),
        "open": strip.focused(),
        "chosen": [
            name
            for name, chosen in zip(strip.names, strip.chosen, strict=True)
            if chosen
        ],
        "barred": {
            name: why
            for name, why in zip(strip.names, strip.barred, strict=True)
            if why
        },
    }


# Function `scroll_of()`:
def scroll_of(area: QAbstractScrollArea) -> int:
    """Return how far down a widget is scrolled, in Qt's steps.

    Arguments:
    * `area` (`QAbstractScrollArea`): The widget.

    Returns:
    * (`int`): Its vertical scroll bar's value.
    """
    return area.verticalScrollBar().value()


# Function `scroller()`:
def scroller(area: str) -> QAbstractScrollArea | None:
    """Return what scrolls in an area (`T.mi~2` #y10).

    Arguments:
    * `area` (`str`): The area's name.

    Returns:
    * (`QAbstractScrollArea | None`): The tree, the Preview's page, or
      a tab's page; `None` when nothing recorded scrolls there.
    """
    number: int
    top: window.Window
    for number, top in enumerate(window.WINDOWS):
        if area == window_area(number, "workspace"):
            return top.tree
        if area == window_area(number, "preview"):
            return top.preview.page
        node: str
        panel: Panel
        for node, panel in top.tab_panels.items():
            if area == window_area(number, f"tab {node}"):
                return shown_browser(panel)
    return None


# Function `shown_browser()`:
def shown_browser(panel: Panel) -> DocBrowser | None:
    """Return the page a panel shows.

    Arguments:
    * `panel` (`Panel`): The panel.

    Returns:
    * (`DocBrowser | None`): The first page showing; `None` for none.
    """
    return next(
        (
            each
            for each in panel.findChildren(DocBrowser)
            if each.isVisibleTo(panel)
        ),
        None,
    )


# Function `gui_area()`:
def gui_area() -> Area:
    """Return what belongs to no one window.

    Returns:
    * (`Area`): `title`; `tree`, its name; `message` and whether it is
      a `problem`; `selection`, the nodes chosen; `undo` and `redo`,
      what each would do ("" for nothing); `running`, the machines;
      `windows`, how many; `editors`, the drawing editors open.
    """
    if not window.WINDOWS:
        return {"windows": 0}
    model = window.WINDOWS[0].model
    latest = model.latest()
    return {
        "title": model.title(),
        "tree": model.shop_title,
        "message": latest.text,
        "problem": latest.problem,
        "selection": window.selection_now(),
        "undo": model.history.undo_text(),
        "redo": model.history.redo_text(),
        "running": sorted(model.running),
        "windows": len(window.WINDOWS),
        "editors": editor_exposed.editors(),
    }


# Function `window_fields()`:
def window_fields(top: window.Window) -> Area:
    """Return a window's own state.

    Arguments:
    * `top` (`window.Window`): The window.

    Returns:
    * (`Area`): `width` and `height`; `tabs`, each a node, left to
      right; `open`, those open; `focus`, the focused one; `chosen`,
      those whose circles are filled; `widths`, each open one's, in
      pixels; `buttons`, the top line's, and whether each can be
      pressed.
    """
    tabs: list[Tab] = top.tab_window().tabs
    selected: set[str] = set(window.SELECTION)
    widths: dict[QWidget, int] = top.splitter_widths()
    shown: dict[str, int] = {}
    tab: Tab
    for tab in tabs:
        widget: QWidget | None = (
            top.tab_widget(tab)
            if tab.is_glued()
            else top.tab_panels.get(tab.node)
        )
        if tab.eye and widget is not None:
            shown[tab.node] = widths.get(widget, 0)
    return {
        "width": top.width(),
        "height": top.height(),
        "tabs": [tab.node for tab in tabs],
        "open": [tab.node for tab in tabs if tab.eye],
        "focus": tabs[top.tab_window().focus].node,
        "chosen": [tab.node for tab in tabs if tab.node in selected],
        "widths": shown,
        "buttons": {
            label: button.isEnabled()
            for label, button in top.buttons.items()
            if button.isVisibleTo(top)
        },
    }


# Function `workspace_fields()`:
def workspace_fields(top: window.Window) -> Area:
    """Return a window's Workspace tab's state.

    Arguments:
    * `top` (`window.Window`): The window.

    Returns:
    * (`Area`): Its sub-tabs (`row_fields()`); `branches`, the tree's
      open nodes; `current`, the row last clicked; `scroll`; `view`,
      `filters` (those running, in order), `marks`, `important`;
      `search`, what is typed, and `hits`, what was found; `preview`,
      whether it is ticked; `editor`, the preference's field.
    """
    item = top.tree.currentItem()
    node = None if item is None else top.tree.node_of(item)
    return {
        **row_fields(top.sub_tabs),
        "branches": top.tree.opened(),
        "current": "" if node is None else str(node.path),
        "scroll": scroll_of(top.tree),
        "view": top.view,
        "filters": [each.name for each, on in top.active_filters() if on],
        "marks": sorted(top.marks_on),
        "important": top.show_important,
        "search": top.search.field.text(),
        "hits": top.search.count.text(),
        "preview": top.preview_box.isChecked(),
        "editor": top.editor_field.text(),
    }


# Function `preview_fields()`:
def preview_fields(top: window.Window) -> Area:
    """Return a window's Preview tab's state.

    Arguments:
    * `top` (`window.Window`): The window, its Preview ticked.

    Returns:
    * (`Area`): `node`; `page`, the file shown; `scroll`; `buttons`,
      its bar's; `missing`, the line saying an image has no diagram.
    """
    pane = top.preview_pane
    page = pane.page_file()[0]
    return {
        "node": top.preview.node,
        "page": "" if page is None else str(page),
        "scroll": scroll_of(top.preview.page),
        "buttons": buttons_of(pane),
        "missing": "" if pane.missing.isHidden() else pane.missing_line.text(),
    }


# Function `panel_fields()`:
def panel_fields(panel: Panel) -> Area:
    """Return a tab's panel's state.

    Arguments:
    * `panel` (`Panel`): The panel.

    Returns:
    * (`Area`): `title`; its inner tabs (`row_fields()`); `page`, the
      page shown; `editing`, the page in its [Edit] tab; `typed`, that
      tab's text; `scroll`, the page's; `fields`, each entry's text;
      `editors`, the drawing editors it shows; `buttons`.
    """
    page = panel.shown_page()
    edit: PageEdit | None = panel.page_edit
    browser: DocBrowser | None = shown_browser(panel)
    return {
        "title": panel.title.text(),
        **row_fields(panel.tabs.row),
        "page": "" if page is None else str(page),
        "editing": "" if edit is None else str(edit.path),
        "typed": [] if edit is None else edit.text.toPlainText().splitlines(),
        "scroll": 0 if browser is None else scroll_of(browser),
        "fields": {
            key: entry_text(entry) for key, entry in panel.entries.items()
        },
        "editors": [
            editor_exposed.editor_name(each)
            for each in panel.findChildren(GeometryEditor)
            if each.isVisibleTo(panel)
        ],
        "buttons": buttons_of(panel),
    }


# Function `open_forms()`:
def open_forms(top: QWidget) -> list[QDialog]:
    """Return the forms floating in a window, oldest first.

    Arguments:
    * `top` (`QWidget`): The window.

    Returns:
    * (`list[QDialog]`): Their forms.
    """
    return [
        box.dialog
        for box in top.findChildren(prompt.FloatingBox)
        if not box.isHidden()
    ]


# Function `form_rows()`:
def form_rows(dialog: QDialog) -> list[tuple[str, QLineEdit | QComboBox]]:
    """Return a form's labelled fields, by their labels' text.

    Arguments:
    * `dialog` (`QDialog`): The form.

    Returns:
    * (`list[tuple[str, QLineEdit | QComboBox]]`): Each label ("URL:")
      and the first field on its row.
    """
    found: list[tuple[str, QLineEdit | QComboBox]] = []
    layout: object = dialog.layout()
    if not isinstance(layout, QFormLayout):
        return found
    row: int
    for row in range(layout.rowCount()):
        label: QLayoutItem | None = layout.itemAt(
            row, QFormLayout.ItemRole.LabelRole
        )
        held: QLayoutItem | None = layout.itemAt(
            row, QFormLayout.ItemRole.FieldRole
        )
        text: QWidget | None = None if label is None else label.widget()
        if held is None or not isinstance(text, QLabel):
            continue

        # The field itself, or the first in a row of several widgets.
        widgets: list[QWidget | None] = [held.widget()]
        inner: QLayout | None = held.layout()
        if inner is not None:
            items = [inner.itemAt(place) for place in range(inner.count())]
            widgets += [each.widget() for each in items if each is not None]
        field = next(
            (
                each
                for each in widgets
                if isinstance(each, QLineEdit | QComboBox)
            ),
            None,
        )
        if field is not None:
            found.append((text.text(), field))
    return found


# Function `form_fields()`:
def form_fields(dialog: QDialog) -> Area:
    """Return a form's state.

    Arguments:
    * `dialog` (`QDialog`): The form.

    Returns:
    * (`Area`): `title`; `fields`, each label's value; `buttons`, and
      whether each can be pressed; `lines`, its labels showing.
    """
    return {
        "title": dialog.windowTitle(),
        "fields": {
            label: (
                field.text()
                if isinstance(field, QLineEdit)
                else field.currentText()
            )
            for label, field in form_rows(dialog)
        },
        "buttons": {
            button.text(): button.isEnabled()
            for button in dialog.findChildren(QPushButton)
            if button.isVisibleTo(dialog)
        },
        "lines": [
            label.text()
            for label in dialog.findChildren(QLabel)
            if label.isVisibleTo(dialog) and label.text()
        ],
    }


# Function `editor_fields()`:
def editor_fields(editor: GeometryEditor) -> Area:
    """Return a drawing editor's state.

    Arguments:
    * `editor` (`GeometryEditor`): The editor.

    Returns:
    * (`Area`): Its modes (`row_fields()`); `read_only`; `status`, its
      message line; `selected`, the things chosen; `down`, the buttons
      staying down; `greyed`, those that can not be pressed; `shows`,
      the drawing's box in sight; `drawing`, what it holds, a line
      each (`GeometryEditor.exposed_state()`).
    """
    view = editor.view_shown()
    return {
        **row_fields(editor.mode_tabs),
        "read_only": editor.read_only,
        "status": editor.status.text(),
        "selected": [
            view.thing_name(kind, index)
            for kind, index in view.everything_chosen()
        ],
        "down": [
            word
            for word, action in editor.button_actions.items()
            if action.isCheckable() and action.isChecked()
        ],
        "greyed": [
            word
            for word, action in editor.button_actions.items()
            if not action.isEnabled()
        ],
        "shows": view.shown_box(),
        "drawing": editor.exposed_state().splitlines(),
    }


# Function `looking()`:
def looking() -> Callable[[], list[str]]:
    """Look at the GUI before a call over MCP (`T.mi~2` #y06).

    Returns:
    * (`Callable[[], list[str]]`): Called after it, once Qt has
      settled: what changed, a line each.
    """
    before: State = gather()

    def told() -> list[str]:
        """Return what changed since."""
        QApplication.processEvents()
        return [each.text() for each in changes(before, gather())]

    return told


# Function `editor_area()`:
def editor_area(name: str) -> str:
    """Return a drawing editor's area's name.

    Arguments:
    * `name` (`str`): The editor's name (`editor_exposed.editors()`).

    Returns:
    * (`str`): The area's name.
    """
    return f"editor {name}"


# Function `gather()`:
def gather() -> State:
    """Return everything the GUI shows, by area (`gui_states.py`).

    Returns:
    * (`State`): The state.
    """
    state: State = {GUI: gui_area()}
    number: int
    top: window.Window
    for number, top in enumerate(window.WINDOWS):
        state[window_area(number)] = window_fields(top)
        state[window_area(number, "workspace")] = workspace_fields(top)
        tab: Tab
        for tab in top.tab_window().tabs:
            panel: Panel | None = top.tab_panels.get(tab.node)
            if tab.node == PREVIEW:
                state[window_area(number, "preview")] = preview_fields(top)
            elif panel is not None:
                state[window_area(number, f"tab {tab.node}")] = panel_fields(
                    panel
                )
        forms: list[QDialog] = open_forms(top)
        if forms:
            state[window_area(number, "form")] = form_fields(forms[-1])
    name: str
    for name in editor_exposed.editors():
        state[editor_area(name)] = editor_fields(
            editor_exposed.editor_of(name)
        )
    return state


# Function `area_of()`:
def area_of(widget: QWidget | None) -> str:
    """Return the name of the area a widget is in.

    Arguments:
    * `widget` (`QWidget | None`): The widget, such as the one with
      the input focus.

    Returns:
    * (`str`): The innermost area: a drawing editor's, a form's, a
      tab's, the Workspace tab's, or its window's; "" for none.
    """
    place: QWidget | None = widget
    inner: str = ""  # The part of its window.
    while place is not None:
        if isinstance(place, GeometryEditor):
            return editor_area(editor_exposed.editor_name(place))
        if place in window.WINDOWS:
            return window_area(window.WINDOWS.index(place), inner)
        if not inner:
            inner = _part_of(place)
        place = place.parentWidget()
    return ""


# Function `_part_of()`:
def _part_of(widget: QWidget) -> str:
    """Return the part of a window a widget itself is.

    Arguments:
    * `widget` (`QWidget`): The widget.

    Returns:
    * (`str`): `form`, `tab NODE`, `preview` or `workspace`; "" when
      it is none of them.
    """
    if isinstance(widget, prompt.FloatingBox):
        return "form"
    top: window.Window
    for top in window.WINDOWS:
        if widget is top.preview_pane:
            return "preview"
        if widget is top.tree_pane:
            return "workspace"
        node: str
        panel: Panel
        for node, panel in top.tab_panels.items():
            if widget is panel:
                return f"tab {node}"
    return ""


# Function `focused_area()`:
def focused_area() -> str:
    """Return the area with the input focus.

    Returns:
    * (`str`): Its name; "" when no widget of the GUI has it.
    """
    return area_of(QApplication.focusWidget())
