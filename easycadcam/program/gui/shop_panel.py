"""A shop item's panel (`T.g~6` #j79f, #j88): the GUI's `Panel`
with what is special to a shop: an item's field rows and sketches,
its [Outline] tab, a machine's controls and the `machines/` summary,
templates' follow-ups, and the buttons that act on shops.

`EasycadcamApplication.panel_class()` names `ShopPanel`, so that every
window's panels are shop panels.
"""

import functools
import importlib
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

from layeredtree.gui.controls import MachineControl
from layeredtree.gui.drags import narrow
from layeredtree.gui.theme import colors
from layeredtree.gui.tree import (
    ASSEMBLY,
    BOOK,
    DIRECTORY,
    DOCUMENT,
    ERROR,
    FILE,
    OUTLINE,
    ROOT,
    SHOP,
    Node,
    edit_path,
    shop_relative,
)
from layeredtree.gui.views import (
    HELP_ARROW,
    ROLE_BADGE,
    Entry,
    Panel,
    ShopAction,
    item_text,
)
from layeredtree.names import problem as name_rule
from layeredtree.overrides import override
from layeredtree.packages import require

from ..copying import is_copyable
from ..doc_pages import (
    SHIPPED_SHOP,
    shipped_page,
    shop_page_state,
)
from ..item_dirs import template_of
from ..shops import (
    EXAMPLE_SHOP,
    KIND_SUFFIX,
    KINDS,
    OUTLINE_SUFFIX,
    SOURCES_DIRECTORY,
    UNITS,
    is_read_only,
    measurement_problem,
    not_initialized,
    shop_of,
    vendor_triple,
)
from .shop_app import controller_templates

# Only for its type: loaded by name when an outline is shown.
if TYPE_CHECKING:
    from .outline_editor import DimensionedEditor


from .fields import (
    Row,
    check,
    field_help,
    read_item,
    rows,
    sketches,
    with_value,
    write_item,
)
from .machines import (
    MachinesView,
    MachineTab,
    is_catalogs_directory,
    is_machines_directory,
)
from .outline_values import ToolValues
from .templates import (
    FollowUp,
    FollowUpView,
    copied_from,
    follow_ups,
    is_template,
)
from .tree_looks import assembly_node

# `PySide6` lives in `~/.easycadcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    Qt,
    QTimer,
)
from PySide6.QtWidgets import (  # noqa: E402
    QComboBox,
    QGridLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QPlainTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order


# Class `ShopAction`:


# What a choice's drop-down shows for a value, where its value alone
# does not say enough (#148).
CHOICE_LABELS: dict[str, str] = {
    "in": "imperial (in)",
    "mm": "metric (mm)",
}


# Function `field_label()`:
def field_label(row: "Row") -> QLabel:
    """Return a field's label: its key, then its letter, the outline's
    (`OAL`) where it has one, else the old sketches' (#b46).

    Arguments:
    * `row` (`Row`): The field.

    Returns:
    * (`QLabel`): The label, its meaning in its tooltip.
    """
    letter: str = row.schema.short or row.schema.letter
    label: QLabel = QLabel(
        f"{row.schema.key} ({letter})" if letter else row.schema.key
    )
    label.setToolTip(row.schema.meaning)
    return label


# Function `toggle_help()`:
def toggle_help(arrow: QToolButton, about: QLabel) -> None:
    """Show or hide how to fill in a field, turning its ▶ to ▼ (#149).

    Arguments:
    * `arrow` (`QToolButton`): The field's ▶.
    * `about` (`QLabel`): How to fill it in.
    """
    about.setVisible(about.isHidden())
    arrow.setArrowType(
        Qt.ArrowType.RightArrow if about.isHidden() else Qt.ArrowType.DownArrow
    )


# Function `read_only()`:
def read_only(entry: Entry, fixed: bool) -> None:
    """Make a field's entry read only, or editable.

    Arguments:
    * `entry` (`Entry`): The entry.
    * `fixed` (`bool`): True for read only (a drop-down is greyed).
    """
    if isinstance(entry, QComboBox):
        entry.setEnabled(not fixed)
    else:
        entry.setReadOnly(fixed)


# Function `bad_style()`:
def bad_style() -> str:
    """Return the look of a field while its value is bad (#15, #24).

    Returns:
    * (`str`): A style sheet: the scheme's light red background.
    """
    return f"background-color: {colors().bad}"


# Function `role_kind()`:
def role_kind(outline: Path) -> str:
    """Return the kind an outline file draws, in words.

    Arguments:
    * `outline` (`Path`): `KIND.outline.toml`.

    Returns:
    * (`str`): E.g. "end mill".
    """
    return outline.name.removesuffix(OUTLINE_SUFFIX).replace("_", " ")


# Function `outline_of()`:
def outline_of(path: Path, item: dict[str, object]) -> Path | None:
    """Return the outline file of an item's kind, beside the item.

    A tool of kind `end_mill` has `end_mill.outline.toml` in its own
    directory (#584).

    Arguments:
    * `path` (`Path`): The item's file.
    * `item` (`dict[str, object]`): The item, as read.

    Returns:
    * (`Path | None`): The outline file, or `None` when it has none.
    """
    kind: object = item.get("kind")
    if not isinstance(kind, str) or not kind:
        return None
    outline: Path = template_of(path) / f"{kind}{OUTLINE_SUFFIX}"
    return outline if outline.is_file() else None


# Class `ShopPanel`:
# As `Panel`: a shop item's parts are its attributes, one each, and
# its methods many small ones, so the counts are fine.
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class ShopPanel(Panel):
    """A panel that shows a shop's items (#j88)."""

    def __init__(self, number: int) -> None:
        """Make an empty shop panel.

        Arguments:
        * `number` (`int`): Its number (from 1), until it shows an item.
        """
        self.rows: list[Row] = []
        self._outline: DimensionedEditor | None = None
        super().__init__(number)

    def show_outline_of(self, node: Node) -> None:
        """Show an item's outline: its kind's, or itself, in front.

        Arguments:
        * `node` (`Node`): The item; a kind's outline file (#730)
          opens in front, a tool shows its kind's in [Outline].
        """
        if node.kind != OUTLINE:
            self.show_outline(outline_of(node.path, self.item))
            return
        self.show_outline(node.path)
        if self.outline is not None:
            self.tabs.setCurrentWidget(self.outline)

    def hold_editor(self, editor: "DimensionedEditor", title: str) -> None:
        """Show `editor`, on no item, as the panel's [Outline] (#595).

        For a tutorial: its outline is its own and never saved, so
        changes are allowed.

        Arguments:
        * `editor` (`DimensionedEditor`): The editor, on no file.
        * `title` (`str`): The panel's title.
        """
        self.hold_titled(title)
        self._show_edit_row()
        self.editing = True
        editor.set_read_only(False)
        self.outline = editor
        self.tabs.addTab(editor, "Outline")
        self.tabs.setCurrentWidget(editor)

    def field_meaning(self, row: "Row") -> str:
        """Return a field's tooltip: its meaning, and for a tool's
        lettered size where it is changed (#b46).

        Arguments:
        * `row` (`Row`): The field.

        Returns:
        * (`str`): The tooltip.
        """
        if self.outlined and row.schema.short:
            return f"{row.schema.meaning}  Changed in the [Outline] tab."
        return row.schema.meaning

    def show_role_line(self) -> None:
        """Say whether the item is a tool or a template, and its kind's
        outline (#b45): "[Tool] A drill, made from the Drill outline.",
        or "[Template] The Drill outline: every drill is made from
        it."; nothing for anything else."""
        # A kind's outline, or a tool made from one.
        text: str = ""
        if self.node is not None and self.node.kind == OUTLINE:
            kind: str = role_kind(self.node.path)
            text = (
                f"{ROLE_BADGE.format('Template')} The {kind.capitalize()} "
                f"outline: every {kind} is made from it."
            )
        elif self.node is not None and self.outlined:
            outline: Path | None = outline_of(self.node.path, self.item)
            if outline is not None:
                kind = role_kind(outline)
                text = (
                    f"{ROLE_BADGE.format('Tool')} A {kind}, made from the "
                    f"{kind.capitalize()} outline."
                )
        self.role_line.setText(text)
        self.role_line.setVisible(bool(text))

    @override
    def clear_rows(self) -> None:
        """Forget the item's field rows."""
        self.rows = []

    @override
    def show_outline(self, path: Path | None) -> None:
        """Show `path` in the [Outline] tab, or take the tab away.

        The same file for the same item keeps its editor, so a redraw
        (the editor saving its own change) leaves it alone.  Another
        item gets a new one, though its kind's outline is the same
        file: each tool shows its own values, and the outline itself
        none (#750, #751).

        Arguments:
        * `path` (`Path | None`): The outline file, or `None` for no
          [Outline] tab.
        """
        # The same file and item: the same editor (none, none).
        item: Path | None = None if self.node is None else self.node.path
        if (
            path == self.outline_path
            and item == self.outline_item
            and (self._outline is not None or self.outline_waiting is not None)
            == (path is not None)
        ):
            return

        # The old editor goes.
        self.drop_outline()
        self.outline_path = path
        self.outline_item = item
        if path is None:
            return

        # A tool's editor waits until its tab is opened, or asked for.
        if self.node is not None and self.node.kind != OUTLINE:
            self.outline_waiting = QWidget()
            self.tabs.addTab(self.outline_waiting, "Outline")
            return
        self.build_outline()

    @property
    def outline(self) -> "DimensionedEditor | None":
        """Return the [Outline] tab's editor, built now if it waits.

        Returns:
        * (`DimensionedEditor | None`): The editor, `None` for none.
        """
        if self.outline_waiting is not None:
            self.build_outline()
        return self._outline

    @outline.setter
    def outline(self, editor: "DimensionedEditor | None") -> None:
        """Set the [Outline] tab's editor.

        Arguments:
        * `editor` (`DimensionedEditor | None`): The editor, or `None`.
        """
        self._outline = editor

    def show_assembly(self, node: Node) -> None:
        """Show an assembly file: its text, and in front its parts and
        [Solid] (`T.sa~6.11` #S6).

        Arguments:
        * `node` (`Node`): The assembly's item.
        """
        # By name, as the outline editor is: it needs SolidCraft's
        # viewer, which nothing else here does.
        panels: ModuleType = importlib.import_module(
            f"{__package__}.assembly_panel"
        )
        self.show_plain(node)
        self.summary = panels.AssemblyView(node.path)
        self.show_own(self.summary, "Assembly")

    @override
    def show_machine(self, machine: MachineControl, label: str = "") -> None:
        """Show a machine's controls, in place of any item.

        A tree click never replaces them (#58); a panel holds one
        machine, its header the machine's name over its bar (#135).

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
        self.header = MachineTab(machine.name)
        page: QWidget = QWidget()
        column: QVBoxLayout = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.header)
        column.addWidget(machine.widget, 1)
        machine.widget.show()
        self.show_own(page, "Machine")

    @override
    def show_dues(self, blink: bool) -> None:
        """Bring the machine's bar, or the summary, up to date (#102).

        Arguments:
        * `blink` (`bool`): Which half of a blink this is.
        """
        if isinstance(self.header, MachineTab):
            self.header.show_due(self.machines[0].due(), blink)
        if isinstance(self.summary, MachinesView):
            self.summary.refresh(blink)

    def set_editing(self, editing: bool) -> None:
        """Let the fields be edited, or make them read only (#140).

        Arguments:
        * `editing` (`bool`): True to let them be edited.
        """
        self.editing = editing
        built: DimensionedEditor | None = self._outline
        tool: ToolValues | None = None if built is None else built.values.tool
        if tool is not None and built is not None:
            # A tool's values may be typed in; its outline, never.
            tool.editing = editing
            built.values.show_rows()
        row: Row
        for row in self.rows:
            entry: Entry | None = self.entries.get(row.schema.key)
            if entry is not None:
                read_only(entry, not (row.editable and editing))
        self._show_edit_row()

    def show_action_buttons(self) -> None:
        """Show [Copy Shop] on a shop's root, [New Machine] on its
        `machines/`, [New Catalog] on its `catalogs/` and its root (a
        shop has no `catalogs/` until its first), #a40."""
        node: Node | None = self.node
        shop: bool = node is not None and node.kind == SHOP
        locked: bool = node is not None and is_read_only(node.path)
        machines: bool = node is not None and is_machines_directory(node)
        catalogs: bool = node is not None and (
            shop or is_catalogs_directory(node)
        )
        # [Add Shop] is on the top line now (`T.d~8` #i03).
        self.shop_buttons[ShopAction.ADD_SHOP].setVisible(False)
        self.shop_buttons[ShopAction.ADD_SHOP].setToolTip(
            "Add a shop that is there, or make a new one"
        )
        self.shop_buttons[ShopAction.COPY_SHOP].setVisible(shop)
        self.shop_buttons[ShopAction.COPY_SHOP].setToolTip(
            "Copy this shop as a shop of your own"
        )
        self.shop_buttons[ShopAction.NEW_MACHINE].setVisible(machines)
        self.shop_buttons[ShopAction.NEW_CATALOG].setVisible(
            catalogs and not locked
        )
        self.shop_buttons[ShopAction.NEW_CATALOG].setToolTip(
            "Add a vendor's catalog: its PDF, copied or linked"
        )
        if node is not None and machines:
            templates: bool = bool(
                controller_templates(shop_of(node.path) / "shop.toml")
            )
            usable: bool = templates and not locked
            self.shop_buttons[ShopAction.NEW_MACHINE].setEnabled(usable)
            self.shop_buttons[ShopAction.NEW_MACHINE].setToolTip(
                "Make a machine, with its own copy of a controller template"
                if usable
                else "This shop is read only"
                if locked
                else "First put a controller template in controllers/"
            )

    def show_new_button(self) -> None:
        """Show [New KIND] on a kind's outline (#G9): greyed, saying
        why, in a read only shop; hidden for an outline that declares
        no kind (an assembly's part)."""
        outline: Path | None = (
            self.node.path
            if self.node is not None and self.node.kind == OUTLINE
            else None
        )
        kind: str = (
            ""
            if outline is None
            else outline.name.removesuffix(OUTLINE_SUFFIX)
        )
        declared: bool = (
            outline is not None
            and (outline.parent / f"{kind}{KIND_SUFFIX}").is_file()
        )
        self.new_button.setVisible(declared)
        if outline is not None and declared:
            problem: str = self.new_tool_problem(outline)
            self.new_button.setText(f"New {kind.replace('_', ' ')}")
            narrow(self.new_button)
            self.new_button.setEnabled(not problem)
            self.new_button.setToolTip(
                problem or "Make one from this outline's defaults"
            )

    def show_source_button(self) -> None:
        """Show [Update Source] and [Remove Source] on a followed shop's
        root (#G8)."""
        shop: bool = self.node is not None and self.node.kind == SHOP
        followed: bool = (
            shop
            and self.node is not None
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

    @override
    def _show_edit_row(self) -> None:
        """Show [Edit TOML File] if it fits (#153), and the row's other
        buttons for what is shown; fields may be changed unless the
        shop is read only (#a27).

        [Edit TOML File] only for an item with a file to edit, never
        with a machine, the `machines/` summary or the guide; the row
        shows when any of its buttons does.
        """
        # An outline is changed in its [Edit] tab, never here (#758).
        self.edit_button.setVisible(
            self.node is not None
            and self.node.kind != OUTLINE
            and not self.machines
            and self.summary is None
            and edit_path(self.node) is not None
        )
        # A shop in the package is never changed (#683, #717).
        locked: bool = self.node is not None and is_read_only(self.node.path)
        if self.editing == locked:
            self.set_editing(not locked)
            return
        self.edit_button.setEnabled(not locked)
        self.edit_button.setToolTip(
            "The example shop is read only: [Copy Shop] makes one of your own"
            if locked
            else "Change this item's file in your own editor"
        )
        self.pages_button.setVisible(self.item.get("kind") == "catalog")
        self.show_path_line()
        self.show_role_line()
        self.show_origin()
        self.show_comparison()
        self.show_hide_button()
        self.show_source_button()
        self.show_new_button()
        self.show_action_buttons()
        self.copy_button.setVisible(
            self.node is not None
            and self.node.kind in (FILE, DIRECTORY, SHOP)
            and is_copyable(self.node.path)
        )
        self.show_page_copy_button()
        self.remove_button.setVisible(
            self.node is not None
            and self.node.kind == SHOP
            and self.node.path.parent.resolve() != EXAMPLE_SHOP.resolve()
        )

        # The row shows when any of its buttons does (Shops, a
        # `machines/` directory: no file to edit, #a40, #a54).
        self.show_edit_row_if_any()

    @override
    def show_page_copy_button(self) -> None:
        """Show [Copy to my shop] on a page we ship, greyed with why
        when it may not be copied (`T.d~8` #c89a)."""
        # A page of the library's copy stands for ours (`T.d~8` #S1).
        page: Path | None = self.shown_page()
        if page is not None:
            page = shipped_page(page)
        shipped: bool = page is not None and page.resolve().is_relative_to(
            SHIPPED_SHOP.resolve()
        )
        self.page_copy_button.setVisible(shipped)
        if page is None or not shipped:
            self.page_copy_name.hide()
            return

        # The name, offered afresh for each page (#D16).
        node: Path | None = None if self.node is None else self.node.path
        if self.page_copy_for != str(page):
            self.page_copy_for = str(page)
            offer: str = self.page_copy_offer(page, node)
            self.page_copy_name.setText(offer)
            self.page_copy_name.setVisible(bool(offer))
        whole: bool = not self.page_copy_name.isHidden()
        name: str = self.page_copy_name.text() if whole else ""

        # Greyed with why; the name red when it is the trouble.
        problem: str = (
            name_rule(name)
            if whole and not name
            else self.page_copy_problem(page, name)
        )
        self.page_copy_button.setEnabled(not problem)
        self.page_copy_button.setToolTip(
            problem
            or (
                "Copy this, with everything under it, into your shop"
                if whole
                else "Copy this page into your shop, to change it as you like"
            )
        )
        bad: bool = whole and bool(problem) and "name" in problem.casefold()
        self.page_copy_name.setStyleSheet(
            f"color: {colors().problem}" if bad else ""
        )
        self.page_copy_name.setToolTip(problem if bad else "The copy's name")

    @override
    def _press_copy_page(self) -> None:
        """Copy the page shown into the user's shop ([Copy to my
        shop])."""
        page: Path | None = self.shown_page()
        if page is not None:
            page = shipped_page(page)
            name: str = (
                ""
                if self.page_copy_name.isHidden()
                else self.page_copy_name.text()
            )
            self.copy_page(page, name)
            self.page_copy_for = ""
            self.show_page_copy_button()

    @override
    def build_outline(self) -> None:
        """Build the editor for `outline_path`, in the [Outline] tab's
        place (where its stand in waited, if it did)."""
        # The stand in's place, and whether it was open.
        path: Path | None = self.outline_path
        waiting: QWidget | None = self.outline_waiting
        self.outline_waiting = None
        place: int = -1 if waiting is None else self.tabs.indexOf(waiting)
        opened: bool = (
            waiting is not None and self.tabs.currentWidget() is waiting
        )
        if waiting is not None:
            self.tabs.removeTab(place)
            waiting.deleteLater()
        if path is None:
            return

        # The editor, by name: it imports `window`, which imports this
        # module (no cycle at load time).
        editors: ModuleType = importlib.import_module(
            f"{__package__}.outline_editor"
        )
        exposed: ModuleType = importlib.import_module(
            f"{__package__}.outline_exposed"
        )
        try:
            drawing: object = editors.drawing_from(path)
        except (OSError, ValueError) as error:
            self.say(f"{path.name}: {error}")
            return
        # A kind's outline opens on [Drawing], [Edit] greyed in a read
        # only shop (#755, #756); a tool's has a link to it (#757).
        editor: DimensionedEditor = editors.DimensionedEditor(
            drawing, path=path
        )
        editor.shop_history = self.history
        editor.set_read_only(is_read_only(path))
        editor.show_tab(editors.ViewTab.DRAWING)
        if self.node is not None and self.node.kind != OUTLINE:
            self.show_tool_values(editor)
            kind: str = path.name.removesuffix(OUTLINE_SUFFIX)

            # Function `open_outline()`:
            def open_outline() -> None:
                """Show the kind's outline (the window's, when clicked)."""
                self.open_path(str(path))

            editor.offer_outline(
                kind.replace("_", " ").capitalize(), open_outline
            )
        self.offer_users(editor, path)
        exposed.EDITORS.add(editor)
        self._outline = editor
        if place >= 0:
            self.tabs.insertTab(place, editor, "Outline")
        else:
            self.tabs.addTab(editor, "Outline")
        if opened:
            self.tabs.setCurrentWidget(editor)

    def offer_users(self, editor: "DimensionedEditor", path: Path) -> None:
        """Show which of the shop's assemblies use an outline, each
        opening in this window when clicked (`T.sa~6.11` #783h).

        Arguments:
        * `editor` (`DimensionedEditor`): The outline's editor.
        * `path` (`Path`): The outline file.
        """
        files: ModuleType = importlib.import_module(
            f"{__package__}.assembly_file"
        )
        users: list[Path] = files.used_by(path, shop_of(path))
        editor.offer_users(
            [(assembly_node(user).label(), str(user)) for user in users],
            self.open_path,
        )

        # Function `moved()`:
        def moved(new: Path) -> None:
            """Show the outline at its new place (the tree read again)."""
            self.open_path(str(new))

        editor.moved = moved

    def show_tool_values(self, editor: "DimensionedEditor") -> None:
        """Show this tool's values in its kind's outline (#735, #736).

        Arguments:
        * `editor` (`DimensionedEditor`): The kind's outline, in the
          [Outline] tab; it shows the tool's values beside the
          defaults, and writes only the tool's file.
        """
        defaults: dict[str, str] = {
            letter.letter: letter.default
            for letter in editor.drawing.letters
            if not letter.formula
        }

        # Function `value_problem()`:
        def value_problem(letter: str, text: str) -> str:
            """Say what is wrong with a value, as its default measures."""
            form: str = next(
                (
                    each
                    for each in ("length", "angle")
                    if not measurement_problem(
                        defaults.get(letter), UNITS[each]
                    )
                ),
                "length",
            )
            return measurement_problem(text.strip(), UNITS[form])

        # Function `save()`:
        def save(letter: str, text: str) -> str:
            """Write one letter's value into the tool's file."""
            problem: str = value_problem(letter, text)
            if problem or self.node is None:
                return problem
            changed: dict[str, object] = dict(self.item)
            changed[letter] = text.strip()
            path: Path = self.node.path
            title: str = self.title.text()
            with self.history.action(f"changed {letter} of {title}") as action:
                action.touch(path, path.with_suffix(".svg"))
                self.written = write_item(path, changed)
                self.item = changed
                self.show_missing()

                # Its diagram beside it, drawn for it (#737b).
                values[letter] = text.strip()
                if self.outline_path is not None:
                    editors: ModuleType = importlib.import_module(
                        f"{__package__}.outline_editor"
                    )
                    path.with_suffix(".svg").write_text(
                        editors.tool_svg(
                            self.outline_path,
                            values,
                            str(self.item.get("material", "")),
                        ),
                        encoding="utf-8",
                        newline="\n",
                    )
            return ""

        values: dict[str, str] = {
            letter: str(self.item[letter])
            for letter in defaults
            if letter in self.item
        }
        tool: ToolValues = ToolValues(
            values,
            defaults,
            save,
            value_problem,
            str(self.item.get("material", "")),
            self.node.path.stem if self.node is not None else "",
        )
        tool.editing = self.editing
        editor.show_tool(tool)

    def show_summary(self, node: Node) -> bool:
        """Show the `machines/` directory's summary, or an assembly
        file (`T.sa~6.11` #S6), when the item is one.

        Arguments:
        * `node` (`Node`): The item.

        Returns:
        * (`bool`): True when it was shown here.
        """
        if is_machines_directory(node):
            self.show_outline(None)
            self.title.setText(node.label())
            self.title.setStyleSheet("")
            self.summary = MachinesView(node, self.controls, self.open_machine)
            self.show_own(self.summary, "Machines")
            return True
        if node.kind == ASSEMBLY:
            self.show_assembly(node)
            return True
        if node.kind in (DOCUMENT, BOOK):
            self.show_document(node)
            return True
        return False

    @override
    def drop_outline(self) -> None:
        """Take the [Outline] tab and its editor away, if shown."""
        waiting: QWidget | None = self.outline_waiting
        if waiting is not None:
            self.tabs.removeTab(self.tabs.indexOf(waiting))
            waiting.deleteLater()
            self.outline_waiting = None
        built: DimensionedEditor | None = self._outline
        if built is not None:
            self.tabs.removeTab(self.tabs.indexOf(built))
            built.deleteLater()
            self._outline = None
        self.outline_path = None
        self.outline_item = None

    @override
    def show_fields_tab(self, node: Node) -> None:
        """Show [Fields] unless a node is only a page (the root, Shops,
        a directory of the Guide's pages): then [Page] alone, in front
        (`T.d~8` #e41).

        Arguments:
        * `node` (`Node`): The item shown.
        """
        index: int = self.tabs.indexOf(self.split)
        page_only: bool = self.page_view is not None and (
            node.kind == ROOT
            or (node.kind == DIRECTORY and shop_page_state(node.path) is None)
        )
        self.tabs.setTabVisible(index, not page_only)
        if page_only and self.page_view is not None:
            self.tabs.setCurrentWidget(self.page_view)

    @override
    def _show_node(self, node: Node, units: str) -> None:
        """Show an item (`show_node()` without its page)."""
        # The file holds what this panel just wrote: keep the rows,
        # and the cursor in them.  Another item may be changed at once
        # unless its shop is read only (no [Allow Changes], #a27).
        same: bool = self.node is not None and self.node.path == node.path
        previous: dict[str, object] = self.item if same else {}
        if not same:
            # A visit ends: an outline's saves stop merging (#a29).
            self.history.seal()
            self.editing = not is_read_only(node.path)
            self.show_follow_ups([])
            self.drop_pages()
            self.drop_page_edit()
            self.drop_note_edit()
        self.node = node
        self.units = units
        self._show_edit_row()
        if same and self.written and node.kind in (SHOP, FILE):
            try:
                if node.path.read_text(encoding="utf-8") == self.written:
                    return
            except (OSError, UnicodeDecodeError):
                pass
        self.written = ""
        self.drop_summary()
        self.missing.hide()
        self.copied.hide()

        # The `machines/` directory's summary, or an assembly's parts,
        # in place of the rest.
        self.hide_own_guide()
        if self.show_summary(node):
            return

        # The title, its tooltip the file's place in the shop (#733),
        # and the text.
        self.title.setText(node.label())
        self.title.setToolTip(shop_relative(node.path))
        self.title.setStyleSheet(
            f"color: {colors().problem}" if node.kind == ERROR else ""
        )
        self.text.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.NoWrap
            if node.kind in (SHOP, FILE)
            else QPlainTextEdit.LineWrapMode.WidgetWidth
        )
        self.item = {}
        self.rows = []
        self.outlined = False
        if node.kind in (SHOP, FILE) and node.path.suffix == ".toml":
            self.item = read_item(node.path)[0]
            self.rows = rows(self.item, units)

            # A tool's lettered sizes are changed in its [Outline] tab's
            # table (#735); here they show, with their letters, read
            # only (#b46).
            self.outlined = outline_of(node.path, self.item) is not None
        self._show_edit_row()
        self.show_outline_of(node)
        self.show_sketches(sketches(self.item) if self.rows else [])
        if not self.rows:
            self.fields.hide()
            self.text.show()
            self.text.setPlainText(item_text(node))
            return
        self.fill_rows()
        self.show_missing()
        self.text.hide()

        # A template changed outside the panel ([Edit]): follow it up
        # (#142).
        if previous and previous != self.item and is_template(node.path):
            self.show_follow_ups(follow_ups(node.path, previous, self.item))

        # Once laid out, move the lines in until they meet the rows.
        QTimer.singleShot(0, self.fit)

    def fill_rows(self) -> None:
        """Make a row per field: its key, its entry, its value shown."""
        grid_widget: QWidget = QWidget()
        grid: QGridLayout = QGridLayout(grid_widget)
        grid.setColumnStretch(2, 1)
        self.entries = {}
        self.shown = {}
        number: int
        row: Row
        for number, row in enumerate(self.rows):
            key: str = row.schema.key
            label: QLabel = field_label(row)
            entry: Entry
            if key == "notes":
                entry = QPlainTextEdit(row.text)
                entry.setFixedHeight(4 * entry.fontMetrics().height() + 12)
                entry.textChanged.connect(
                    functools.partial(self.notes_typed, key)
                )
                entry.installEventFilter(self)
            elif row.schema.form == "choice" and not row.schema.open:
                entry = self._choice_entry(row)
            else:
                entry = QLineEdit(row.text)
                entry.installEventFilter(self)
                entry.textEdited.connect(functools.partial(self.typed, key))
                entry.editingFinished.connect(
                    functools.partial(self.write, key)
                )
            in_outline: bool = self.outlined and bool(row.schema.short)
            read_only(entry, in_outline or not (row.editable and self.editing))
            entry.setToolTip(self.field_meaning(row))
            shown: QLabel = QLabel(row.shown)
            shown.setStyleSheet(f"color: {colors().quiet}")

            # Its ▶, which shows or hides how to fill it in, under it
            # (#149).
            about: QLabel = QLabel(field_help(row.schema))
            about.setTextFormat(Qt.TextFormat.MarkdownText)
            about.setWordWrap(True)
            about.hide()
            arrow: QToolButton = QToolButton()
            arrow.setArrowType(Qt.ArrowType.RightArrow)
            arrow.setAutoRaise(True)
            arrow.setToolTip("How to fill it in")
            arrow.setObjectName(f"{HELP_ARROW}{key}")
            arrow.clicked.connect(functools.partial(toggle_help, arrow, about))
            top: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignTop
            grid.addWidget(arrow, 2 * number, 0, top)
            grid.addWidget(label, 2 * number, 1, top)
            grid.addWidget(entry, 2 * number, 2)
            grid.addWidget(shown, 2 * number, 3, top)
            grid.addWidget(about, 2 * number + 1, 1, 1, 3)
            self.entries[key] = entry
            self.shown[key] = shown
            self.look(row)
        grid.setRowStretch(2 * len(self.rows), 1)
        self.fields.setWidget(grid_widget)
        self.fields.show()

    def row(self, key: str) -> Row:
        """Return a field's row.

        Arguments:
        * `key` (`str`): The field's key.

        Returns:
        * (`Row`): Its row.
        """
        return next(row for row in self.rows if row.schema.key == key)

    def look(self, row: Row) -> None:
        """Show a field's problem (light red), or its converted value.

        Arguments:
        * `row` (`Row`): The field.
        """
        entry: Entry = self.entries[row.schema.key]
        entry.setStyleSheet(bad_style() if row.problem else "")
        entry.setToolTip(row.problem or self.field_meaning(row))
        self.shown[row.schema.key].setText(row.shown)

    def _choice_entry(self, row: Row) -> QComboBox:
        """Make a closed choice's drop-down, written once picked (#148).

        Arguments:
        * `row` (`Row`): The field.

        Returns:
        * (`QComboBox`): The drop-down, on the row's value (blank
          when it has none or one not in the choices).
        """
        box: QComboBox = QComboBox()
        if row.text not in row.schema.choices:
            box.addItem(row.text, row.text)
        choice: str
        for choice in row.schema.choices:
            box.addItem(CHOICE_LABELS.get(choice, choice), choice)
        box.setCurrentIndex(box.findData(row.text))
        box.activated.connect(
            functools.partial(self._picked, row.schema.key, box)
        )
        return box

    @override
    def typed(self, key: str, text: str) -> None:
        """Check a field as it is typed (#15).

        Arguments:
        * `key` (`str`): The field's key.
        * `text` (`str`): Its text now.
        """
        row: Row = self.row(key)
        check(row, text, self.units)
        self.look(row)

    @override
    def write(self, key: str) -> None:
        """Write the file if a field's value is good and has changed.

        Arguments:
        * `key` (`str`): The field's key.
        """
        changed: dict[str, object] | None = with_value(
            self.item, self.row(key)
        )
        if changed is None or changed == self.item or self.node is None:
            return

        # A shop's name: its own in the tree (#a64).
        if key == "name" and self.node.kind == SHOP:
            clash: str = self.name_problem(
                str(changed.get("name", "")), self.node.path.parent
            )
            if clash:
                entry: Entry | None = self.entries.get(key)
                if entry is not None:
                    entry.setStyleSheet(bad_style())
                    entry.setToolTip(clash)
                self.say(clash)
                return

        # A controller's `vendor_version`: our reading of it too (#144).
        triple: Entry | None = self.entries.get("vendor_triple")
        if key == "vendor_version" and changed.get("kind") == "controller":
            changed["vendor_triple"] = vendor_triple(
                str(changed.get("vendor_version", ""))
            )
            if isinstance(triple, QLineEdit):
                triple.setText(str(changed["vendor_triple"]))
                self.row("vendor_triple").text = triple.text()

        # Written, for [Undo] (#G1); then what is still missing.
        title: str = self.title.text()
        with self.history.action(f"changed {key} of {title}") as action:
            action.touch(self.node.path)
            self.written = write_item(self.node.path, changed)
        old: dict[str, object] = self.item
        self.item = changed
        self.show_missing()

        # A template changed: follow it up, at once (#142).
        if is_template(self.node.path):
            self.show_follow_ups(follow_ups(self.node.path, old, changed))

    def show_missing(self) -> None:
        """Say which fields the item does not have yet, if any (#145)."""
        kind: object = self.item.get("kind")
        missing: list[str] = (
            not_initialized(self.item, kind)
            if isinstance(kind, str) and kind in KINDS
            else []
        )
        self.missing.setText(
            "Not initialized yet: " + ", ".join(missing) if missing else ""
        )
        self.missing.setVisible(bool(missing))
        copied: str = (
            copied_from(self.node.path, self.item)
            if self.node is not None
            else ""
        )
        self.copied.setText(copied)
        self.copied.setVisible(bool(copied))

    def show_follow_ups(self, found: list[FollowUp]) -> None:
        """Show what a template change means for its machines (#142).

        Arguments:
        * `found` (`list[FollowUp]`): What to show; none takes the
          list away.
        """
        layout: QLayout | None = self.inner.layout()
        assert isinstance(layout, QVBoxLayout)
        if self.follow_up is not None:
            layout.removeWidget(self.follow_up)
            self.follow_up.deleteLater()
            self.follow_up = None
        if found:
            self.follow_up = FollowUpView(found, self.say, self.history)
            layout.addWidget(self.follow_up)
