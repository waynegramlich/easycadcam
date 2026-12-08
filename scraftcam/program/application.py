"""scraftcam's hooks into the overlay tree GUI (`T.g~6` #j78, #j79).

`scraftcam/__init__.py` names `ScraftcamApplication` in its
`Identity`; the GUI loads it on first use (`application.current()`),
so this module may import the shop code.
"""

import tomllib
from enum import StrEnum
from functools import partial
from pathlib import Path
from typing import assert_never

from overlay_tree_gui.application import Application
from overlay_tree_gui.gui.tree import Node, shop_relative
from overlay_tree_gui.overlay.checks import Check
from overlay_tree_gui.overrides import override
from overlay_tree_gui.page_states import PageState

from . import copying, doc_pages, shop_checks, shops
from .gui import tree_looks
from .gui.fields import shop_units
from .gui.machines import machine_item
from .item_dirs import (
    INSTANCES,
    NOT_ITEMS,
    is_item_file,
    item_file,
    item_place,
)
from .model import Length

# What a template directory holds of its own, besides `instances/`
# (`T.d~8` #j05): its outlines and their drawings, assembly,
# declaration and page.
TEMPLATE_SUFFIXES: tuple[str, ...] = (*NOT_ITEMS, ".outline.svg")
TEMPLATE_PAGES: tuple[str, ...] = ("README.md", "README.html")


class NodeType(StrEnum):
    """The node types filters may name by `node_type` (`T.d~8` #j05).

    Attributes:
    * `TEMPLATE`: A template directory's own files (outlines, their
      drawings, assembly, `.kind.toml`, `README`) and its
      `instances/`.
    * `INSTANCE`: A tool: an item in a template's `instances/`.
    """

    TEMPLATE = "template"
    INSTANCE = "instance"


# Function `is_node_type()`:
def is_node_type(
    node_type: NodeType, path: Path, siblings: frozenset[str]
) -> bool:
    """Tell whether a node is of a type.

    Arguments:
    * `node_type` (`NodeType`): The type.
    * `path` (`Path`): The node's file or directory.
    * `siblings` (`frozenset[str]`): The names in its directory.

    Returns:
    * (`bool`): Whether it is.
    """
    name: str = path.name
    match node_type:
        case NodeType.TEMPLATE:
            # In a template directory: one holding `instances/`, an
            # outline, an assembly or a `.kind.toml` (#L2).
            in_template: bool = any(
                each == INSTANCES or each.endswith(NOT_ITEMS)
                for each in siblings
            )
            return in_template and (
                name == INSTANCES
                or name.endswith(TEMPLATE_SUFFIXES)
                or name in TEMPLATE_PAGES
            )
        case NodeType.INSTANCE:
            return is_item_file(path) and path.parent.parent.name == (
                INSTANCES
            )
        case _:
            assert_never(node_type)


# Function `guessed_type()`:
def guessed_type(path: Path, siblings: frozenset[str]) -> str:
    """Return a node's type as worked out from its name and its
    neighbours: what a shop with no `SCHEMA.toml` gets (`T.g~6` #S3).

    Arguments:
    * `path` (`Path`): The node's file or directory.
    * `siblings` (`frozenset[str]`): The names in its directory.

    Returns:
    * (`str`): A `NodeType`, or "".
    """
    each: NodeType
    for each in NodeType:
        if is_node_type(each, path, siblings):
            return str(each)
    return ""


# Class `ScraftcamApplication`:
# One method per hook, by design (`Split_Hooks.md`).
# pylint: disable-next=too-many-public-methods
class ScraftcamApplication(Application):
    """The hooks for shops: `shop.toml`, templates and instances.

    Attributes:
    * (none)
    """

    @override
    def root_file(self) -> str:
        """Return `shop.toml`, which marks a shop's root."""
        return shops.SHOP_FILE

    @override
    def root_word(self) -> str:
        """Return `"shop"`: the user's own trees are shops (#j90)."""
        return "shop"

    @override
    def start_guide(self) -> tuple[str, ...]:
        """Return the points shown at a first start (#139, #j90)."""
        return (
            "1. Click a tree item: it opens in a tab of its own.",
            (
                "2. A click on a tab opens and focuses it; on the focused "
                "tab, closes it."
            ),
            (
                "3. A shop may have several machines from the same vendor "
                "that are running the same controller software.  To simplify "
                "things, the vendor CNC controller software can be "
                "configured once here."
            ),
            (
                "4. [Stop All] is always shown, and stops every CNC machine "
                "at once."
            ),
        )

    @override
    def read_only(self, path: Path) -> str:
        """Return why a shop's file may not be changed ("" if it may).

        Arguments:
        * `path` (`Path`): The file or directory.

        Returns:
        * (`str`): The reason, from `shops.is_read_only()`.
        """
        if shops.is_read_only(path):
            return (
                "Read only: a page shipped with scraftcam or a followed source"
            )
        return ""

    @override
    def item_data(self, path: Path) -> dict[str, object]:
        """Return an item's `.toml` values, for a view's `where`
        (`T.g~6` #S8); none for a file that is no item, or unreadable.
        """
        if not is_item_file(path):
            return {}
        try:
            with path.open("rb") as file:
                return tomllib.load(file)
        except (OSError, tomllib.TOMLDecodeError):
            return {}

    @override
    def quantity(self, text: str) -> float | None:
        """Return a length (`1/4 in`, `6 mm`) in millimetres, or a
        plain number, for a view's `where` (`T.g~6` #S8)."""
        try:
            return Length.parse(text).mm()
        except ValueError:
            return super().quantity(text)

    @override
    def item_of(self, directory: Path) -> Path | None:
        """Return an item directory's own `.toml` (`T.d~8` #L1)."""
        return item_file(directory)

    @override
    def file_node(self, path: Path) -> Node | None:
        """Return a shop file's node (`tree_looks.shop_file_node()`)."""
        return tree_looks.shop_file_node(path)

    @override
    def page_state(self, path: Path) -> PageState | None:
        """Return a shop node's page state (`doc_pages`)."""
        return doc_pages.shop_page_state(path)

    @override
    def about_directory(self, path: Path) -> str:
        """Return what a shop directory holds (#80)."""
        return tree_looks.about_directory(path)

    @override
    def checks(self) -> tuple[Check, ...]:
        """Return the shops' checks (`shop_checks.CHECKS`)."""
        return shop_checks.CHECKS

    @override
    def regenerated(self, page: Path, top: Path, markdown: str) -> str:
        """Return a shop page's text with its kinds' part made again
        (`doc_pages.with_kinds()`)."""
        return doc_pages.with_kinds(page, top, markdown)

    @override
    def default_settings(self) -> dict[str, object]:
        """Return the outline `--drive-editor` drives by default."""
        return {
            "drive_file": str(
                shops.EXAMPLE_SHOP / "tools/end_mill/end_mill.outline.toml"
            )
        }

    @override
    def machine_name(self, node: Node) -> str:
        """Return a machine file's machine name, when it is in a
        shop's `machines/`; else ""."""
        place: Path = item_place(node.path)
        if (
            place.name != "machines"
            or not (place.parent / shops.SHOP_FILE).is_file()
        ):
            return ""
        return machine_item(node).name

    @override
    def keep_shown(self, node: Node) -> bool:
        """Tell whether its controller keeps a running machine's tab
        in view (`keep_shown_while_running`)."""
        return machine_item(node).keep_shown

    @override
    def directory_text(self, path: Path) -> str:
        """Return a shop directory's explanation (`EXPLANATIONS`)."""
        return tree_looks.EXPLANATIONS.get(shop_relative(path), "")

    @override
    def can_copy(self, path: Path) -> bool:
        """Tell whether an item may be copied into another shop
        (`copying.is_copyable()`)."""
        return copying.is_copyable(path)

    @override
    def make_page(self, path: Path) -> Path | None:
        """Write an item's own page (`doc_pages.make_item_page()`)."""
        return doc_pages.make_item_page(path)

    @override
    def units(self, root: Path | None) -> str:
        """Return the units a shop prefers (`fields.shop_units()`)."""
        return shop_units(root)

    @override
    def panel_made(self, window: object, panel: object) -> None:
        """Give a shop panel its [Open Pages] (`catalog_windows`)."""
        # Imported when a panel is made: they need Qt.
        # pylint: disable=import-outside-toplevel
        from overlay_tree_gui.gui.views import Panel
        from overlay_tree_gui.gui.window import Window

        from .gui.catalog_windows import open_pages

        # pylint: enable=import-outside-toplevel
        if isinstance(window, Window) and isinstance(panel, Panel):
            panel.open_pages = partial(open_pages, window, panel)

    @override
    def closing(self) -> None:
        """Close every catalog's `catxtract` window, saving its page."""
        # pylint: disable-next=import-outside-toplevel
        from .gui.catalog_windows import close_catalogs

        close_catalogs()

    @override
    def open_dialog(self, name: str, window: object) -> bool:
        """Open [New Machine] or [New Catalog] (`shop_dialogs`)."""
        # Imported when asked for: they need Qt.
        # pylint: disable=import-outside-toplevel
        from overlay_tree_gui.gui.window import Window

        from .gui import shop_dialogs

        # pylint: enable=import-outside-toplevel
        return isinstance(window, Window) and shop_dialogs.open_dialog(
            name, window
        )

    @override
    def copy_ignores(self) -> tuple[str, ...]:
        """Leave `.allow_edits` behind: a copy is the user's (#717)."""
        return (shops.ALLOW_EDITS,)

    @override
    def use_library(self, directory: Path) -> None:
        """Show the library's pages from `directory`
        (`doc_pages.use_library()`)."""
        doc_pages.use_library(directory)

    @override
    def play_tutorial(self, window: object, page: Path) -> bool:
        """Play a tutorial in the outline editor (`OutlinePanel`)."""
        # Imported when asked for: the outline editor is heavy, and
        # brings the gestures a recording's steps name.
        # pylint: disable=import-outside-toplevel
        from overlay_tree_gui.gui.window import Window

        from .gui.outline_panel import OutlinePanel

        # pylint: enable=import-outside-toplevel
        if not isinstance(window, Window):
            return False
        OutlinePanel(None, page, None, False, False).open(window)
        return True

    @override
    def make_panel(self, number: int) -> object:
        """Return a shop panel (`ShopPanel`, #j88)."""
        # Imported when the first panel is made: it needs Qt.
        # pylint: disable-next=import-outside-toplevel
        from .gui.shop_panel import ShopPanel

        return ShopPanel(number)

    @override
    def exposed_modules(self) -> tuple[str, ...]:
        """Return scraftcam's own MCP calls' module (`shop_exposed`)."""
        return ("scraftcam.program.gui.shop_exposed",)

    @override
    def node_types(self) -> tuple[str, ...]:
        """Return the node types filters may name."""
        return tuple(NodeType)

    @override
    def node_type(self, path: Path, siblings: frozenset[str]) -> str:
        """Return a node's type, or "" for none.

        Arguments:
        * `path` (`Path`): The node's file or directory.
        * `siblings` (`frozenset[str]`): The names in its directory.

        Returns:
        * (`str`): A `NodeType`, or "".
        """
        # The shop's schemas first; guessed where they say nothing
        # (shops made before they were shipped, `T.g~6` #S3).
        found: str = super().node_type(path, siblings)
        return found or guessed_type(path, siblings)
