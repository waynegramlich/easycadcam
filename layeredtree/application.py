"""The application's hooks into the GUI (`T.g~6` #j78, #j79).

The layered tree GUI never imports the application built on it
(`easycadcam`).  What is special to the application is asked of one
object, an `Application`, whose methods are the hooks.  Each has a
generic default, so that the GUI runs alone on a plain directory
tree.  The application subclasses it and names the subclass in its
`Identity` (`application = "MODULE:CLASS"`); `current()` loads it on
first use, since it imports the application's own code, which the
GUI's early start must not wait for.

The hooks are listed in `TASKS/1_GUI/Split_Hooks.md`.
"""

import importlib
from pathlib import Path
from typing import TYPE_CHECKING

from . import identity, schema
from .clone import editable_in_checkout
from .drawing.diagram_file import SUFFIX as DIAGRAM_SUFFIX
from .drawing.diagram_file import source_path
from .home import HOME_DIRECTORY
from .layers import Flavor, flavor_of
from .overlay.checks import Check, source_checks
from .push_lock import path_lock

# Only for their types: the tree and `page_states` import this module
# (`T.g~6` #k42: a circle when `page_states` is imported first).
if TYPE_CHECKING:
    from .gui.tree import Node
    from .page_states import PageState

# Where the sources followed from a URL are fetched: caches, never
# changed (`T.g~6` #G8).
SOURCES_DIRECTORY: Path = HOME_DIRECTORY / "sources"


# Class `Application`:
# One method per hook, by design (`Split_Hooks.md`).
# pylint: disable-next=too-many-public-methods
class Application:
    """The hooks, each with its generic default.

    Attributes:
    * (none): A subclass may keep what it likes.
    """

    def root_file(self) -> str:
        """Return the file marking a layer's root (#j79a).

        Returns:
        * (`str`): Its name (`shop.toml`); "" when any directory is
          a root.
        """
        return ""

    def flavors(self) -> tuple[str, ...]:
        """Return the flavors of source the application reads, besides
        `layeredtree`'s own (`guide`, `notes`; `T.was~7` #w44).

        Returns:
        * (`tuple[str, ...]`): Its own trees' flavor first; by default
          the application's name.
        """
        return (identity.current().name,)

    def read_only(self, path: Path) -> str:
        """Return why a file (or directory) may not be changed (#j79b).

        The default: a fetched source, or a layer the application
        ships, is read only, and so is a tree whose `git push` goes
        to a remote set `no_push` (`T.ge~4` #o71); but a shipped file
        in a git checkout, on the clone's own side, may be changed
        (#o66a).

        Arguments:
        * `path` (`Path`): The file or directory.

        Returns:
        * (`str`): The reason; "" when it may be changed.
        """
        where: Path = path.resolve()

        # A fetched source, then the shipped layers.
        if where.is_relative_to(SOURCES_DIRECTORY.resolve()):
            return "Read only: a followed source"

        # A tree whose `git push` goes nowhere (`T.ge~4` #o71).
        pushless: str = path_lock(where)
        if pushless:
            return pushless
        if editable_in_checkout(where, identity.current().checkout()):
            return ""
        shipped: identity.Shipped
        for shipped in identity.current().shipped:
            if where.is_relative_to(shipped.path.resolve()):
                return f"Read only: shipped with {identity.current().name}"
        return ""

    def node_type(self, path: Path, _siblings: frozenset[str]) -> str:
        """Return a node's type (#j79c): by default, what the schemas
        of its root say (`schema.facts()`, `T.g~6` #S3).

        Arguments:
        * `path` (`Path`): The node's file or directory.
        * `_siblings` (`frozenset[str]`): The names in its directory,
          itself included (a type may depend on its neighbours: a
          template's files are those beside its `instances/`).

        Returns:
        * (`str`): Its type, a name the schemas give (no type is named
          in code, `T.g~6` #k62); "" for none.
        """
        top: Path | None = self.schema_top(path)
        if top is None:
            return ""
        return schema.facts(path, top).type

    def attributes(self, path: Path) -> tuple[str, ...]:
        """Return what a node is like (#k63, #k64): the attributes its
        root's schemas give it, then those its item's own `.toml` adds.

        Arguments:
        * `path` (`Path`): The node's file or directory.

        Returns:
        * (`tuple[str, ...]`): Its attributes, each once, in order.
        """
        top: Path | None = self.schema_top(path)
        given: tuple[str, ...] = (
            () if top is None else schema.facts(path, top).attributes
        )
        own_file: Path | None = self.item_of(path) if path.is_dir() else path
        own: tuple[str, ...] = ()
        if own_file is not None:
            own = schema.own_attributes(self.item_data(own_file))[0]
        return tuple(dict.fromkeys((*given, *own)))

    def drawing_source(self, drawing: Path) -> Path | None:
        """Return the file a page's drawing was made from, which its
        editor opens ([Edit: WHAT], `T.ge~4` #o65a, #o78): by default
        a diagram's, `_diagrams/NAME.diagram.toml` beside `NAME.svg`
        (`T.ge~4` #s45a).

        Arguments:
        * `drawing` (`Path`): The drawing a page shows.

        Returns:
        * (`Path | None`): Its source; `None` when it has none (a
          drawing made elsewhere).
        """
        if drawing.suffix != ".svg":
            return None
        source: Path = source_path(drawing)
        return source if source.is_file() else None

    def drawing_kind(self, source: Path) -> str:
        """Return the word [Edit: WHAT] says for a drawing's source
        (`T.ge~4` #o78): "Diagram" for a diagram's, else "Drawing".

        Arguments:
        * `source` (`Path`): A source `drawing_source()` gave.

        Returns:
        * (`str`): One of `edit_words()`.
        """
        return "Diagram" if source.name.endswith(DIAGRAM_SUFFIX) else "Drawing"

    def edit_words(self) -> tuple[str, ...]:
        """Return every word `drawing_kind()` may give, so that [Edit:
        WHAT] is as wide for each and the bar never jumps (`T.ge~4`
        #o78).

        Returns:
        * (`tuple[str, ...]`): The words.
        """
        return ("Diagram", "Drawing")

    def item_data(self, _path: Path) -> dict[str, object]:
        """Return an item's values by name, for a view's `where`
        (`T.g~6` #S8): none by default.

        Arguments:
        * `_path` (`Path`): The node's file or directory.

        Returns:
        * (`dict[str, object]`): Its values; none for a node that is
          no item.
        """
        return {}

    def quantity(self, text: str) -> float | None:
        """Return a text's value as a quantity, so that a view's
        `where` compares it as one (`T.g~6` #S8): by default a plain
        number.

        Arguments:
        * `text` (`str`): The text.

        Returns:
        * (`float | None`): Its value; `None` when it is not one.
        """
        try:
            return float(text)
        except ValueError:
            return None

    def root_of(self, path: Path) -> Path | None:
        """Return the root a path is in: the nearest directory at or
        above it holding `root_file()` (`T.g~6` #S3).

        Arguments:
        * `path` (`Path`): A file or directory.

        Returns:
        * (`Path | None`): The root; `None` outside every root.
        """
        directory: Path
        for directory in (path, *path.parents):
            if (directory / self.root_file()).is_file():
                return directory
        return None

    def schema_top(self, path: Path) -> Path | None:
        """Return where a path's schemas start: its root, else the
        shipped layer it is in (a guide has no root file, but its
        schema marks it, `T.ge~4` #m92).

        Arguments:
        * `path` (`Path`): A file or directory.

        Returns:
        * (`Path | None`): The top; `None` outside every root and
          shipped layer.
        """
        top: Path | None = self.root_of(path)
        if top is not None:
            return top
        shipped: identity.Shipped
        for shipped in identity.current().shipped:
            if path.is_relative_to(shipped.path):
                return shipped.path
        return None

    def item_of(self, _directory: Path) -> Path | None:
        """Return the file an item directory is shown as (#j79d).

        Arguments:
        * `_directory` (`Path`): A directory in a layer.

        Returns:
        * (`Path | None`): Its own file (`NAME/NAME.toml`), whose node
          stands for the directory, its other files its children;
          `None` for a plain directory (the default).
        """
        return None

    def file_node(self, _path: Path) -> "Node | None":
        """Return the tree's node for a file (#j79d).

        Arguments:
        * `_path` (`Path`): A file in a layer.

        Returns:
        * (`Node | None`): The application's node (its label, order,
          tooltip, kind); `None` for the GUI's own (the default).
        """
        return None

    def page_state(self, _path: Path) -> "PageState | None":
        """Return what a node's document icon shows, when the
        application decides it (a shop node's page, #j79i).

        Arguments:
        * `_path` (`Path`): The node's file or directory.

        Returns:
        * (`PageState | None`): Its state; `None` for the GUI's own
          (the default).
        """
        return None

    def about_directory(self, _path: Path) -> str:
        """Return what a directory holds, for its tooltip (#j79d).

        Arguments:
        * `_path` (`Path`): The directory.

        Returns:
        * (`str`): The text; "" for none (the default).
        """
        return ""

    def checks(self) -> tuple[Check, ...]:
        """Return the application's checks, beside the generic (#j79e).

        Returns:
        * (`tuple[Check, ...]`): None by default.
        """
        return ()

    def copy_brings(self, _source: Path) -> list[Path]:
        """Return what a copy of `_source` brings along (#j79h).

        Arguments:
        * `_source` (`Path`): The file or directory copied.

        Returns:
        * (`list[Path]`): The other files it needs (a template, its
          `.kind.toml`); none by default.
        """
        return []

    def copy_problem(self, _source: Path, _target: Path) -> str:
        """Return why `_source` can not be copied to `_target` (#j79h).

        Arguments:
        * `_source` (`Path`): The file or directory copied.
        * `_target` (`Path`): Where it would go.

        Returns:
        * (`str`): The reason; "" when it may.
        """
        return ""

    def page_text(self, _path: Path) -> str:
        """Return a generated page for a node without one (#j79i).

        Arguments:
        * `_path` (`Path`): The node's file or directory.

        Returns:
        * (`str`): Markdown; "" for none.
        """
        return ""

    def regenerated(self, _page: Path, _top: Path, markdown: str) -> str:
        """Return a page's text with its generated part made again.

        Arguments:
        * `_page` (`Path`): The page (a `README.md`).
        * `_top` (`Path`): Its tree's top.
        * `markdown` (`str`): Its text.

        Returns:
        * (`str`): The new text; by default `markdown` unchanged.
        """
        return markdown

    def machine_name(self, _node: "Node") -> str:
        """Return the name of the machine a node is (#j79g).

        Arguments:
        * `_node` (`Node`): A tree node.

        Returns:
        * (`str`): The machine's name, as its controls are named
          (`MachineControl.name`); "" when the node is no machine (the
          default).
        """
        return ""

    def keep_shown(self, _node: "Node") -> bool:
        """Tell whether a running machine's tab stays in view (#j79g,
        `T.g~6` #b07a).

        Arguments:
        * `_node` (`Node`): The machine's node.

        Returns:
        * (`bool`): True (the default) to keep it shown.
        """
        return True

    def directory_text(self, _path: Path) -> str:
        """Return what a directory's panel says it holds (#j79d).

        Arguments:
        * `_path` (`Path`): The directory.

        Returns:
        * (`str`): The text; "" for the GUI's own (the default).
        """
        return ""

    def can_copy(self, path: Path) -> bool:
        """Tell whether a node dragged may be copied into a layer
        (#j79h).

        Arguments:
        * `path` (`Path`): The node's file or directory.

        Returns:
        * (`bool`): True when it may; by default anything in a tree
          (`layeredtree.copying`, `T.t~5` #S12).
        """
        return self.root_of(path) is not None

    def make_page(self, _path: Path) -> Path | None:
        """Write a node's own page, made from what it holds, unless it
        has one (#j79i).

        Arguments:
        * `_path` (`Path`): The node's file.

        Returns:
        * (`Path | None`): The page; `None` when the application makes
          none (the default).

        Raises:
        * `OSError`: If it can not be written.
        """
        return None

    def root_word(self) -> str:
        """Return the word for one of the user's own trees, as the
        GUI's text names it (#j90): "[Add Tree]", "(source tree)".

        Returns:
        * (`str`): Lower case, singular; `"tree"` by default.
        """
        return "tree"

    def start_guide(self) -> tuple[str, ...]:
        """Return the points shown under the top line's tree name at a
        first start (#139, #j90), each a paragraph.

        Returns:
        * (`tuple[str, ...]`): The points, numbered.
        """
        return (
            "1. Click a tree item: it opens in a tab of its own.",
            (
                "2. A click on a tab opens and focuses it; on the focused "
                "tab, closes it."
            ),
        )

    def units(self, _root: Path | None) -> str:
        """Return the units a layer prefers, for its panels.

        Arguments:
        * `_root` (`Path | None`): Its root file, if any.

        Returns:
        * (`str`): `"in"` (the default) or `"mm"`.
        """
        return "in"

    def panel_made(self, _window: object, _panel: object) -> None:
        """Wire the application's own callbacks into a window's new
        panel (#j79f); nothing by default.

        Arguments:
        * `_window` (`object`): The window (`Window`).
        * `_panel` (`object`): Its new panel (`Panel`).
        """

    def closing(self) -> None:
        """Close what the application keeps open beside the windows,
        as the program ends (#j79g); nothing by default."""

    def open_dialog(self, _name: str, _window: object) -> bool:
        """Open one of the application's dialogs in a window
        ([New Machine]: `new_machine`).

        Arguments:
        * `_name` (`str`): Which.
        * `_window` (`object`): The window (`Window`).

        Returns:
        * (`bool`): True when it was opened; none by default.
        """
        return False

    def copy_ignores(self) -> tuple[str, ...]:
        """Return the file names a copied layer leaves behind (shell
        patterns); none by default.

        Returns:
        * (`tuple[str, ...]`): The patterns.
        """
        return ()

    def use_library(self, _directory: Path) -> None:
        """Show the library's pages from a directory (`T.d~8` #S1);
        nothing by default.

        Arguments:
        * `_directory` (`Path`): The directory.
        """

    def play_tutorial(self, _window: object, _page: Path) -> bool:
        """Play a tutorial in a new tab of a window (`T.d~8` #D12).

        Arguments:
        * `_window` (`object`): The window (`Window`).
        * `_page` (`Path`): The tutorial (`NAME.steps.md`), loaded.

        Returns:
        * (`bool`): True when it plays; nothing plays by default.
        """
        return False

    def make_panel(self, _number: int) -> object:
        """Return a new panel of the application's own kind (#j79f).

        Arguments:
        * `_number` (`int`): Its number (from 1), until it shows an
          item.

        Returns:
        * (`object`): The panel, a subclass of the GUI's `Panel`
          showing the application's nodes; `None` for the GUI's own
          (the default).
        """
        return None

    def exposed_modules(self) -> tuple[str, ...]:
        """Return the application's modules of MCP calls (#j79k).

        Returns:
        * (`tuple[str, ...]`): Their dotted names, imported (so their
          calls registered) with the GUI's own; none by default.
        """
        return ()

    def default_settings(self) -> dict[str, object]:
        """Return the application's keys in the settings file (#j79j).

        Returns:
        * (`dict[str, object]`): Their first values; none by default.
        """
        return {}


# The one application (a list, so that it is set without `global`).
_APPLICATION: list[Application] = []


# Function `current()`:
def current() -> Application:
    """Return the application's hooks, loading them on first use.

    Returns:
    * (`Application`): The class `Identity.application` names, or
      the generic one when it names none.

    Raises:
    * `TypeError`: When the class named is not an `Application`.
    """
    # Loaded once.
    if _APPLICATION:
        return _APPLICATION[0]
    named: str = identity.current().application
    made: Application = Application()
    if named:
        module_name: str
        class_name: str
        module_name, _, class_name = named.partition(":")
        made_class: object = getattr(
            importlib.import_module(module_name), class_name
        )
        if not (
            isinstance(made_class, type)
            and issubclass(made_class, Application)
        ):
            raise TypeError(f"{named} is not an `Application`.")
        made = made_class()
    _APPLICATION[:] = [made]
    return made


# Function `use()`:
def use(application: Application | None) -> None:
    """Set the hooks directly (tests), or forget them (`None`).

    Arguments:
    * `application` (`Application | None`):
      The hooks, or `None` to load them again on next use.
    """
    _APPLICATION[:] = [] if application is None else [application]


# Function `all_checks()`:
def all_checks() -> tuple[Check, ...]:
    """Return the checks every source gets besides the generic ones:
    its `SOURCE.toml`'s (`T.was~7`), then the application's own.

    Returns:
    * (`tuple[Check, ...]`): The checks.
    """
    return (source_checks(current().flavors()), *current().checks())


# Function `shipped_notes_source()`:
def shipped_notes_source(shipped: identity.Shipped) -> bool:
    """Return whether a shipped source is notes.

    Arguments:
    * `shipped` (`identity.Shipped`): The source.

    Returns:
    * (`bool`): True for a notes source.
    """
    return flavor_of(shipped.path) == Flavor.NOTES


# Function `tree_flavor()`:
def tree_flavor() -> str:
    """Return the flavor of the application's own trees (`T.was~7`
    #w44): the first of `Application.flavors()`.

    Returns:
    * (`str`): Its name (`easycadcam`).
    """
    return current().flavors()[0]


# Function `worded()`:
def worded(text: str) -> str:
    """Return a label of the GUI's in the application's word for its
    trees (#j90): "Copy Shop" becomes "Copy Tree" by default.

    Arguments:
    * `text` (`str`): The label, saying "shop" or "Shop".

    Returns:
    * (`str`): The label.
    """
    word: str = current().root_word()
    return text.replace("Shop", word.title()).replace("shop", word)


# Function `is_root()`:
def is_root(directory: Path) -> bool:
    """Tell whether a directory is a layer's root: it holds the
    application's `root_file()` (#j79a).

    Arguments:
    * `directory` (`Path`): The directory.

    Returns:
    * (`bool`): True when it holds the root file; always False when
      the application names none.
    """
    name: str = current().root_file()
    return bool(name) and (directory / name).is_file()


# Function `root_above()`:
def root_above(path: Path) -> Path | None:
    """Return the nearest root at or above `path` (a file is never a
    root, so a file's is at or above its directory).

    Arguments:
    * `path` (`Path`): A file or directory in a layer.

    Returns:
    * (`Path | None`): The root's directory, or `None`.
    """
    directory: Path
    for directory in (path, *path.parents):
        if is_root(directory):
            return directory
    return None


# Function `shipped_roots()`:
def shipped_roots() -> list[Path]:
    """Return the shipped trees that are roots (the example shop).

    Returns:
    * (`list[Path]`): Their directories, in the identity's order.
    """
    return [
        shipped.path
        for shipped in identity.current().shipped
        if not shipped_notes_source(shipped) and is_root(shipped.path)
    ]


# Function `shipped_notes()`:
def shipped_notes() -> list[Path]:
    """Return the shipped notes layers' directories.

    Returns:
    * (`list[Path]`): Them, in the identity's order.
    """
    return [
        shipped.path
        for shipped in identity.current().shipped
        if shipped_notes_source(shipped)
    ]


# Function `root_of()`:
def root_of(path: Path) -> Path:
    """Return the root a path is in, at or above it, resolved; else
    the first shipped root (the library).

    Arguments:
    * `path` (`Path`): A file or directory.

    Returns:
    * (`Path`): The root's directory.
    """
    found: Path | None = root_above(path.resolve())
    if found is not None:
        return found
    roots: list[Path] = shipped_roots()
    return roots[0] if roots else path.resolve().parent
