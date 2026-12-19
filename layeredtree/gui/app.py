"""The GUI's model: everything its windows show, with no Qt in it.

Every window of the GUI draws from one `App`, and redraws when it
changes, so two windows showing the same thing always agree
(`T.g~6` #3).  Keeping Qt out of it lets the tests run with
no display.  It holds:

* The shop: the one shown last (`~/.easycadcam/workspaces/default.toml`), else
  the example shop, or one opened with `open_shop()` (`T.toasl~6.8`
  #704, #705), and the shop's name (#100).
* The design: a Python file, or a package directory, and its name.
* The machines running, which decide when [Stop All] shows (#2) and
  when a window may not close (#67).
* The messages, the latest one shown on the top line (#95).
* The tree of the shop's and the design's files (`tree.py`), read
  again by `reload_tree()` whenever they change.

With no shop, a new one can be made from a few answers (#97, #98,
#104): its name, its units, and the kinds of machines it has, which
`new_shop_text()` writes with the shop writer (`shop_writer.py`).
"""

import dataclasses
import json
import re
import shutil
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from .. import application, copying, identity, sources
from .. import names as dir_names
from ..application import SOURCES_DIRECTORY
from ..books import PageRoots, package_roots
from ..copies import COPIES
from ..copying import tree_title
from ..docs_html import refresh_shop
from ..gui.tree import (
    DESIGN_LIMIT,
    README,
    ROOT_PATH,
    SHOP,
    Node,
    ShopRole,
    design_tree,
    gather_hidden,
    guide_node,
    layer_node,
    missing_node,
    notes_layer_node,
    notes_node,
    pages_node,
    shop_tree,
    whole_tree,
)
from ..history import History, load_history, save_history
from ..issues import Checker
from ..layers import Flavor, Layer, Mode, name_problem, package_layers
from ..notes import (
    FOLLOWED,
    INTERNAL_NAME,
    PACKAGE_NOTES,
    home_layers,
    internal_tree,
    issues_trees,
    notes_file,
    page_paths,
    reserved_shop_name,
    show_layer,
    use_followed,
    use_notes,
)
from ..overlay.checks import Issue
from ..overlay.switches import (
    FIXED_COLORS,
    MINE,
    Switch,
    color_of,
)
from ..overlay.switches import shown as layer_shown
from ..page_locks import LOCKED_TREES, page_lock
from ..push_lock import forget as forget_pushes
from ..seen import Fresh, Seen, seen_path
from ..tabs import Closed, Tabs
from ..workspace import (
    Workspace,
    WorkspaceError,
    copies_home,
    make_shops_directory,
    read_workspace,
    shops_directory,
    write_workspace,
)

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# Why a shop in the package is not changed (#683, #717).
READ_ONLY: str = (
    "the example shop is read only: [Copy Shop] makes one of your own"
)

# What the top line shows for a shop or a design that is missing.
NONE_NAME: str = "(none)"

# The library: the shipped example shop, read only, the first shop
# items are copied from (`T.d~8` #965, `T.g~6` #G3).
LIBRARY: Path = identity.current().library

# The library's layer name, as its switch and its nodes show it.
LIBRARY_LAYER: str = "example_shop"

# The empty shop shown until the user has one: the first drop on it
# makes it (`T.d~8` #S7, #h35, #h41).
FIRST_SHOP: str = "Your_Shop_Please_Rename"

# The version control systems the GUI suggests (#99), and the
# directory each keeps at the top of a repository.
VERSION_CONTROLS: tuple[tuple[str, str], ...] = (
    ("git", ".git"),
    ("hg", ".hg"),
)


# Class `Message`:
@dataclass(frozen=True, slots=True)
class Message:
    """One message for the top line.

    Attributes:
    * `text` (`str`): What it says, one line.
    * `problem` (`bool`): True for a problem (shown in red).

    Constructor:
    * `Message(text, problem)`
    """

    # Constructor arguments:
    text: str = field(init=True)
    problem: bool = field(init=True)


# Function `layer_editable()`:
def layer_editable(node: Node) -> bool:
    """Tell whether the GUI may change a layer's files, said in its
    label (`T.ge~4` #o66a): one's own shops and notes, and a shipped
    one in its author's checkout; never the issues, Internal or what
    is followed.

    Arguments:
    * `node` (`Node`): The layer's top node.

    Returns:
    * (`bool`): True when its pages' [Edit] is not greyed.
    """
    # The Guide's node is no directory: its pages are.
    where: Path = (
        identity.current().guide if node.path == ROOT_PATH else node.path
    )
    return where.exists() and page_lock(where) == ""


# Function `shop_name()`:
def shop_name(shop: Path) -> str:
    """Return a shop's name: its `name`, or its directory's name.

    Arguments:
    * `shop` (`Path`): The shop's `shop.toml`.

    Returns:
    * (`str`): The name to show.

    Raises:
    * `OSError`: If the file can not be read.
    * `tomllib.TOMLDecodeError`: If it does not read as TOML.
    """
    with shop.open("rb") as file:
        table: dict[str, object] = tomllib.load(file)
    name: object = table.get("name", "")
    if isinstance(name, str) and name.strip():
        return name.strip()
    return shop.resolve().parent.name


# Function `design_name()`:
def design_name(design: Path) -> str:
    """Return a design's name: its file's, less `.py`, or its package's.

    Arguments:
    * `design` (`Path`): A Python file, or a package directory.

    Returns:
    * (`str`): The name to show.
    """
    if design.is_dir():
        return design.resolve().name
    return design.stem


# Function `in_repository()`:
def in_repository(directory: Path) -> bool:
    """Tell whether a directory is inside a `git` or `hg` repository.

    Arguments:
    * `directory` (`Path`): The directory.

    Returns:
    * (`bool`): True when it, or a parent, holds `.git` or `.hg`.
    """
    top: Path
    for top in (directory.resolve(), *directory.resolve().parents):
        marker: str
        for _command, marker in VERSION_CONTROLS:
            if (top / marker).exists():
                return True
    return False


# Function `version_control_hint()`:
def version_control_hint(directory: Path) -> str:
    """Suggest version control for a shop, when it has none (#107).

    Arguments:
    * `directory` (`Path`): The shop's directory.

    Returns:
    * (`str`): One line suggesting `git` or `hg`, or "" when the shop
      is already in a repository or shipped with the program.
    """
    # Already in a repository, or shipped with the program (the
    # example, in an installed package or a zipapp's copy, `T.pr~6`
    # #S6): nothing to say.
    if in_repository(directory) or any(
        directory.resolve().is_relative_to(shipped.path.resolve())
        for shipped in identity.current().shipped
    ):
        return ""

    # Not installed at all, or installed and not used yet.
    installed: list[str] = [
        command
        for command, _marker in VERSION_CONTROLS
        if shutil.which(command)
    ]
    if not installed:
        return (
            "No version control is installed; "
            "install git or hg to keep the shop's history."
        )
    return (
        f"The shop is not under version control; "
        f"e.g. `{installed[0]} init` in {directory}."
    )


# Function `copy_problem()`:
def copy_problem(directory: str, name: str) -> str:
    """Say what is wrong with where [Copy Shop] would put a copy (#710).

    The copy goes in `directory/name`, which must be empty or not
    there yet, and makeable.

    Arguments:
    * `directory` (`str`): The directory that holds shops (`~` is
      the home directory).
    * `name` (`str`): The copy's name, also its directory's.

    Returns:
    * (`str`): The problem, or "" when there is none.
    """
    # The name, as every name a user gives, unlike any other there
    # but in case, as on Windows (`T.d~8` #D16, #d71); a directory.
    target: Path = Path(directory).expanduser() / name
    taken: list[str] = (
        dir_names.taken_in(target.parent)
        if directory.strip() and not target.exists()
        else []
    )
    bad: str = dir_names.problem(name, taken) or reserved_shop_name(name)
    if bad:
        return bad
    if not directory.strip():
        return "the copy needs a directory"

    # The place: empty or not there, under something makeable.
    if target.is_file():
        return f"{target} is a file"
    if target.is_dir() and any(target.iterdir()):
        return f"{target} is not empty"
    above: Path = target
    while not above.exists():
        above = above.parent
    if not above.is_dir():
        return f"{above} is not a directory"
    return ""


# Function `file_name()`:
def file_name(name: str) -> str:
    """Return the file an item of a name is kept in.

    Arguments:
    * `name` (`str`): E.g. "Shop lathe".

    Returns:
    * (`str`): E.g. `shop_lathe.toml`.
    """
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + ".toml"


# The most copied files named on the top line; more are counted.
COPIES_NAMED: int = 4


# Function `dropped()`:
def dropped(path: Path) -> tuple[Path, Path]:
    """Return what a drag carries: its shop's directory, and the item
    relative to it: an item's `.toml`, a directory, or `.` for a
    whole shop (its `shop.toml` dragged, #a65).

    Arguments:
    * `path` (`Path`): The dragged item's path.

    Returns:
    * (`tuple[Path, Path]`): The shop's directory and the item.
    """
    source: Path = application.root_of(path).resolve()
    if (
        path.name == application.current().root_file()
        and path.resolve().parent == source
    ):
        return source, Path(".")
    return source, path.resolve().relative_to(source)


# Function `hide_in()`:
def hide_in(source: sources.Source, key: str, hidden: bool) -> sources.Source:
    """Return a source's entry with an item hidden, or shown again.

    Arguments:
    * `source` (`sources.Source`): The entry.
    * `key` (`str`): The item's path in the followed shop.
    * `hidden` (`bool`): True to hide it.

    Returns:
    * (`sources.Source`): The entry, its `hidden` sorted.
    """
    kept: set[str] = set(source.hidden)
    if hidden:
        kept.add(key)
    else:
        kept.discard(key)
    return dataclasses.replace(source, hidden=tuple(sorted(kept)))


# Class `App`:
# The model holds everything every window shows; its public methods
# are the GUI's actions, which every window calls on the one model.
@dataclass(slots=True)
class App:  # pylint: disable=too-many-instance-attributes,too-many-public-methods
    """Everything the GUI's windows show, shared by all of them.

    Each window calls `listen()` once, and redraws from the `App`
    whenever its function is called.

    Attributes:
    * `shop` (`Path | None`): The shop's `shop.toml`, if any.
    * `design` (`Path | None`): The design, if any.
    * `listeners` (`list[Callable[[], None]]`): The functions called
      on each change.
    * `created` (`set[str]`): The paths of the items made this
      session, which open with editing enabled (#140).
    * `messages` (`list[Message]`): Every message, oldest first.
    * `program` (`str`): The NC program run (`--program`), or "".
    * `running` (`set[str]`): The names of the machines running.
    * `workspace` (`Path | None`): The workspace file that
      `open_shop()` remembers the shop in (#704); `None` (a test's)
      remembers nothing.
    * `shop_title` (`str`): The shop's name, or `NONE_NAME`.
    * `history` (`History`): The GUI's one History of changes, for
      [Undo] and [Redo] (`T.g~6` #G1).
    * `keep_layout` (`bool`): True to save the windows' layout in
      `~/.easycadcam/layouts/` (#186, #187); a GUI run's, never a
      test's or the headless show's.
    * `design_root` (`Node | None`): The design's tree, if any.
    * `issue_places` (`list[tuple[Path, Issue]]`): The last check's
      issues, each with its file or directory (`T.d~8` #S6).
    * `checker` (`Checker | None`): Checks the layers and writes the
      issues layers at each reload (`T.d~8` #S3); `None` until the
      first, or with no settings (a test's).
    * `library_root` (`Node | None`): The library's tree, when the
      shop is not the library itself (`T.d~8` #S11a).
    * `root` (`Node | None`): The one root, everything under it
      (`T.d~8` #a53); `None` until the trees are first read.
    * `other_roots` (`list[Node]`): The other shops listed in the
      workspace, each its own root, in order (`T.g~6` #G2).
    * `missing` (`list[Node]`): The sources listed but not there, each
      a top node saying why (`T.was~7` #w33).
    * `source_roots` (`list[Node]`): The shops followed from URLs,
      each its own read only root (#G8).
    * `source_names` (`dict[Path, str]`): Each followed shop's name,
      by its directory in the cache.
    * `source_urls` (`dict[Path, str]`): Each followed shop's URL, by
      its directory in the cache.
    * `sources_directory` (`Path`): Where followed shops are fetched
      (tests give their own).
    * `seen` (`dict[Path, Seen]`): What was seen of each shop one
      copies from, by its directory (#G6).
    * `fetch_at_start` (`bool`): True to fetch missing followed shops
      once the windows are open (a GUI run's, #a46).
    * `seen_directory` (`Path | None`): Where that is kept
      (`~/.easycadcam/seen/` for a GUI run), `None` for memory only
      (tests, `--headless`).
    * `shop_root` (`Node | None`): The shop's tree, if any.
    * `tree_version` (`int`): Counts the times the trees were read,
      so windows rebuild their trees only when it changes.
    * `revealed` (`str`): The path last copied in, for the windows'
      trees to show (`T.d~8` #D15).
    * `reveal_version` (`int`): Counts the reveals, so each is shown
      once.
    * `tabs` (`Tabs`): Every window's tabs, kept to the rules of
      `layeredtree.tabs` (`T.g~6` #G11).
    * `closed_tabs` (`dict[str, Closed]`): The tabs closed because
      their items went, by item, to open again if they come back
      (`follow_tabs()`, #G14).

    Constructor:
    * `App(shop, design)`
    """

    # Constructor arguments:
    shop: Path | None = field(init=True)
    design: Path | None = field(init=True)

    # Remaining attributes (alphabetized):
    created: set[str] = field(init=False, default_factory=set)
    history: History = field(init=False, default_factory=History)
    keep_layout: bool = field(init=False, default=False)
    listeners: list[Callable[[], None]] = field(
        init=False, default_factory=list
    )
    messages: list[Message] = field(init=False, default_factory=list)
    program: str = field(init=False, default="")
    running: set[str] = field(init=False, default_factory=set)
    workspace: Path | None = field(init=False, default=None)
    shop_title: str = field(init=False, default=NONE_NAME)
    tabs: Tabs = field(init=False, default_factory=Tabs)
    closed_tabs: dict[str, Closed] = field(init=False, default_factory=dict)
    checker: Checker | None = field(init=False, default=None)
    issue_places: list[tuple[Path, Issue]] = field(
        init=False, default_factory=list
    )

    # The trees (alphabetized):
    design_root: Node | None = field(init=False, default=None)
    library_root: Node | None = field(init=False, default=None)
    missing: list[Node] = field(init=False, default_factory=list)
    other_roots: list[Node] = field(init=False, default_factory=list)
    root: Node | None = field(init=False, default=None)
    seen: dict[Path, Seen] = field(init=False, default_factory=dict)
    source_roots: list[Node] = field(init=False, default_factory=list)
    source_urls: dict[Path, str] = field(init=False, default_factory=dict)
    source_names: dict[Path, str] = field(init=False, default_factory=dict)
    sources_directory: Path = field(init=False, default=SOURCES_DIRECTORY)
    seen_directory: Path | None = field(init=False, default=None)
    fetch_at_start: bool = field(init=False, default=False)
    shop_root: Node | None = field(init=False, default=None)
    tree_version: int = field(init=False, default=0)
    revealed: str = field(init=False, default="")
    reveal_version: int = field(init=False, default=0)

    # The units a new tree may have, the first the default; none for
    # an application without units (`T.t~5` #q15).
    UNITS_CHOICES: ClassVar[tuple[str, ...]] = ()

    def __post_init__(self) -> None:
        """Read the shop's name and the trees; say what is missing."""
        # A change that worked clears a problem still on the top line
        # (the user, tour 3); then every window redraws (#G1).
        self.history.listen(self.clear_problem)
        self.history.listen(self.changed)

        # Absolute paths, so the tree's items are found by them.
        if self.design is not None:
            self.design = self.design.resolve()
        if self.shop is None:
            self.reload_tree()
            self.say(
                f"No {application.current().root_file()} found here or above.",
                problem=True,
            )
        else:
            self.use_shop(self.shop)
        self.refresh_pages()

    def refresh_pages(self) -> list[Path]:
        """Write the out-of-date `.html` of one's own shops' pages
        (`T.d~8` #c65); a problem is said on the top line.

        Returns:
        * (`list[Path]`): The `.html` files written.
        """
        written: list[Path] = []
        place: Path
        for place in self.own_places():
            try:
                written.extend(refresh_shop(place))
            except (OSError, UnicodeDecodeError) as error:
                self.say(f"Pages not made again: {error}", problem=True)
        return written

    def use_shop(self, shop: Path, done: str = "") -> None:
        """Show a shop: its name, or the problem reading it.

        Arguments:
        * `shop` (`Path`): Its `shop.toml`.
        * `done` (`str`): What was done, to say before the version
          control hint (e.g. "Created ...").
        """
        self.shop = shop.resolve()
        self.reload_tree()
        try:
            self.shop_title = shop_name(shop)
        except (OSError, tomllib.TOMLDecodeError) as error:
            self.shop_title = NONE_NAME
            self.say(f"{shop}: {error}", problem=True)
            return
        text: str = " ".join(
            part for part in (done, version_control_hint(shop.parent)) if part
        )
        if text:
            self.say(text)
        else:
            self.changed()

    def open_shop(self, shop: Path, *, remember: bool = True) -> Path:
        """Show another shop, and remember it as the last (#704).

        Arguments:
        * `shop` (`Path`): Its directory or its `shop.toml`.
        * `remember` (`bool`): False to leave the settings alone (a
          test's or the demo's, #718).

        Returns:
        * (`Path`): Its `shop.toml`.

        Raises:
        * `ValueError`: If it has no `shop.toml`.
        * `WorkspaceError`: If the settings file can not be read.
        * `OSError`: If the settings file can not be written.
        """
        # The shop's file.
        file: Path = (
            shop / application.current().root_file() if shop.is_dir() else shop
        )
        if (
            file.name != application.current().root_file()
            or not file.is_file()
        ):
            raise ValueError(
                f"no {application.current().root_file()} at {shop}"
            )
        self.use_shop(file)

        # Remembered for the next start, unless it is a test's model.
        # and shown in the tree from now on (#G2).
        if remember and self.workspace is not None:
            old: Workspace = read_workspace(self.workspace)
            place: Path = file.parent.resolve()
            write_workspace(
                dataclasses.replace(
                    old,
                    last_shop=place,
                    shops=(
                        old.shops
                        if place in old.shops
                        or place == LIBRARY.parent.resolve()
                        else (*old.shops, place)
                    ),
                ),
                self.workspace,
            )
            self.reload_tree()
        return file.resolve()

    def copy_shop(self, name: str, *, shop: Path | None = None) -> Path:
        """Copy the shop shown into the user's shops, as `name`, and
        show the copy.

        [Copy Shop] (#709, #710): the copy leaves `.allow_edits` out
        (#717), takes `name` as its name, goes in `~/easycadcam/shops/`
        (`T.d~8` #L5, #d35a), and is remembered as the last.

        Arguments:
        * `name` (`str`): The copy's name, also its directory's.

        * `shop` (`Path | None`): The shop's `shop.toml`, `None` for
          the one shown first (#G2: the action's own shop).

        Returns:
        * (`Path`): The copy's `shop.toml`.

        Raises:
        * `ValueError`: With no shop, or a problem (`copy_problem()`).
        * `WorkspaceError`: If the settings file can not be read.
        * `OSError`: If it can not be written.
        """
        shop = self.shop if shop is None else shop
        if shop is None:
            raise ValueError("there is no shop to copy")
        holder: Path = self.shops_place()
        problem: str = copy_problem(str(holder), name) or self.name_problem(
            name
        )
        if problem:
            raise ValueError(problem)

        # The copy, named (its first `name =` line), never unlocked.
        target: Path = holder / name
        if target.is_dir():
            target.rmdir()  # Empty: `copy_problem()` said so.
        shutil.copytree(
            shop.parent,
            target,
            ignore=shutil.ignore_patterns(
                *application.current().copy_ignores()
            ),
        )
        file: Path = target / application.current().root_file()
        text: str = file.read_text(encoding="utf-8")
        file.write_text(
            re.sub(
                r"^name = .*$",
                f"name = {json.dumps(name)}",
                text,
                count=1,
                flags=re.MULTILINE,
            ),
            encoding="utf-8",
            newline="\n",
        )

        # Shown, and remembered as the last.
        self.open_shop(file)
        self.say(
            " ".join(
                part
                for part in (
                    f"Copied to {target}.",
                    version_control_hint(target),
                )
                if part
            )
        )
        return file

    def reload_tree(self) -> None:
        """Read the shop's and the design's trees again."""
        # Their repositories asked again whether they push (`T.ge~4`
        # #o71).
        forget_pushes()
        # The shop shown is gone (an [Undo]): the next listed, else
        # the library (#G2).
        if self.shop is not None and not self.shop.is_file():
            rest: list[Path] = self.listed_shops()
            self.shop = (
                rest[0] / application.current().root_file()
                if rest
                else LIBRARY
            ).resolve()
            self.shop_title = shop_name(self.shop)
        # The shop's, then the library's when it is another (#S11a);
        # with no shop of the user's own, the library is shown alone.
        self.shop_root = None
        self.library_root = None
        if self.shop is not None and self.shop.resolve() == LIBRARY.resolve():
            self.shop_root = shop_tree(self.shop, ShopRole.LIBRARY)
        elif self.shop is not None:
            self.shop_root = shop_tree(self.shop, ShopRole.HOME)
            if LIBRARY.is_file():
                self.library_root = shop_tree(LIBRARY, ShopRole.LIBRARY)

        self.read_followed()
        self.follow_notes_layers()

        # The library's New and Changed items (#G6).
        if self.library_root is not None:
            self.flag_fresh(self.library_root)
        elif self.shop_root is not None and self.shop == LIBRARY.resolve():
            self.flag_fresh(self.shop_root)

        # The other shops in the settings, each its own root (#G2).
        self.other_roots = [
            shop_tree(place / application.current().root_file(), ShopRole.HOME)
            for place in self.listed_shops()
            if self.shop is None or place != self.shop.parent
        ]

        # The design's, or why there is none.
        self.design_root = None
        if self.design is not None and not self.design.exists():
            self.say(f"No design at {self.design}.", problem=True)
        elif self.design is not None:
            clipped: bool
            self.design_root, clipped = design_tree(self.design)
            if clipped:
                self.say(
                    f"The design's directory has more than {DESIGN_LIMIT} "
                    "Python files; only the first are shown.  Give the "
                    "design a directory of its own."
                )
        # Everything under the one root (#a53), its pages the user's
        # copies or the package's (`T.d~8` #S1).
        roots: PageRoots = self.page_roots()
        application.current().use_library(roots.library)
        use_notes(
            None if self.workspace is None else copies_home(self.workspace),
            self.history,
            [
                root.path.parent
                for root in (self.shop_root, *self.other_roots)
                if root is not None
            ],
            self.workspace,
        )
        self.check_layers()
        self.lock_trees()

        # Every layer a top node with its box, nothing mixed (`T.d~8`
        # #i49-#i55); then the design.
        self.root = whole_tree(self.top_layers(roots), self.design_root)
        self.tree_version += 1
        self.follow_tabs()
        self.changed()

    def lock_trees(self) -> None:
        """Name the notes trees whose pages the GUI does not change,
        and why: the issues, Internal, the followed notes (`T.d~8`
        #j46); their [Edit] is greyed."""
        LOCKED_TREES.clear()
        name: str
        tree: Path
        for name, tree in FOLLOWED:
            LOCKED_TREES[tree] = f"Read only: {name}'s notes, followed"
        if self.workspace is None:
            return
        home: Path = copies_home(self.workspace)
        for name, tree in issues_trees(home):
            LOCKED_TREES[tree] = (
                f"Read only: the {name} issues, written by the checker"
            )
        LOCKED_TREES[internal_tree(home)] = (
            "Read only: Claude's findings, written by the checker"
        )

    def follow_tabs(self) -> None:
        """Keep the tabs to the tree just read (`T.g~6` #b12, #G14).

        A tab whose item has gone (and whose file is not on disk)
        closes, its place remembered; when the item comes back (an
        [Undo] of its removal) its tab opens again where it was, and a
        [Redo] closes it again.  Tabs named in parentheses (a machine
        with no file, an outline opened at start) are never closed.
        """
        if self.root is None:
            return
        nodes: set[str] = {str(node.path) for node in self.root.walk()}
        for node in [
            tab.node
            for holder in self.tabs.windows
            for tab in holder.tabs
            if not tab.is_tree()
            and not tab.node.startswith("(")
            and tab.node not in nodes
            and not Path(tab.node).exists()
        ]:
            closed: Closed | None = self.tabs.node_gone(node)
            if closed is not None:
                self.closed_tabs[node] = closed
        for node in [node for node in self.closed_tabs if node in nodes]:
            back: Closed = self.closed_tabs.pop(node)
            if self.tabs.windows and self.tabs.find(node) is None:
                self.tabs.node_back(back, fallback=0)

    def listed_shops(self) -> list[Path]:
        """Return the shops the settings list, that are still there.

        Returns:
        * (`list[Path]`): Their directories, resolved, in order; never
          the library's.  None without a settings file (a test's).
        """
        if self.workspace is None:
            return []
        try:
            listed: tuple[Path, ...] = read_workspace(self.workspace).shops
        except WorkspaceError as error:
            self.messages.append(Message(str(error), True))
            return []
        library: Path = LIBRARY.parent.resolve()
        return [
            place.resolve()
            for place in listed
            if (place / application.current().root_file()).is_file()
            and place.resolve() != library
        ]

    def read_followed(self) -> None:
        """Read the shops followed, already fetched (#G8), and say which
        sources are missing: one's own shops gone, followed ones not
        fetched (`T.was~7` #w33)."""
        # One's own shops listed but gone (`T.was~7` #w33).
        self.missing = [
            missing_node(
                place.name,
                place,
                f"Not found at {place}: moved, renamed, or on a drive not "
                "mounted.  Put it back, or take it out of the tree with "
                "[Remove Shop].",
            )
            for place in self.missing_shops()
        ]

        # The shops followed from URLs, already fetched (#G8); one not
        # fetched is said (#w33).
        self.source_roots = []
        self.source_urls = {}
        for source in self.followed():
            cached: Path = sources.cache_of(source.url, self.sources_directory)
            cache: Path | None = sources.shop_in(cached)
            if cache is None:
                self.missing.append(
                    missing_node(
                        source.name,
                        cached,
                        f"Not fetched from {source.url}: no network, or "
                        "not there.  Its ▾ has Update to fetch it again.",
                    )
                )
                continue
            if cache.resolve() in self.source_urls:
                continue
            root: Node = shop_tree(
                cache / application.current().root_file(), ShopRole.SOURCE
            )
            root.shown = f"{source.name} (source, read only)"
            self.source_urls[cache.resolve()] = source.url
            self.source_names[cache.resolve()] = source.name
            self.flag_fresh(root)
            self.source_roots.append(root)

    def missing_shops(self) -> list[Path]:
        """Return one's own shops the workspace lists that are gone
        (`T.was~7` #w33).

        Returns:
        * (`list[Path]`): Their directories, in order; none without a
          workspace, or one that does not read (said by
          `listed_shops()`).
        """
        if self.workspace is None:
            return []
        try:
            listed: tuple[Path, ...] = read_workspace(self.workspace).shops
        except WorkspaceError:
            return []
        return [
            place
            for place in listed
            if not (place / application.current().root_file()).is_file()
        ]

    def own_places(self) -> list[Path]:
        """Return the directories of the shops of one's own in the tree.

        Returns:
        * (`list[Path]`): The first shop's, then the others'.
        """
        roots: list[Node | None] = [self.shop_root, *self.other_roots]
        return [
            root.path.parent
            for root in roots
            if root is not None
            and not application.current().read_only(root.path)
        ]

    def checked_layers(self, home: Path) -> list[Layer]:
        """Return every layer the checker checks: one's own shops and
        notes (written), then the followed shops and notes and the
        package's (read only), each once.

        Arguments:
        * `home` (`Path`): The user's `~/easycadcam`.

        Returns:
        * (`list[Layer]`): The layers, highest first.
        """
        found: list[Layer] = [
            Layer(
                place.name, place, application.tree_flavor(), Mode.READ_WRITE
            )
            for place in self.own_places()
        ]
        # One's notes; not Internal, which the checker writes (#j51).
        found.append(
            Layer("notes", notes_file(home), Flavor.NOTES, Mode.READ_WRITE)
        )
        found += [
            Layer(
                self.source_names.get(root.path.parent.resolve(), "source"),
                root.path.parent,
                application.tree_flavor(),
                Mode.READ_ONLY,
            )
            for root in self.source_roots
        ]
        found += [
            Layer(name, tree, Flavor.NOTES, Mode.READ_ONLY)
            for name, tree in FOLLOWED
        ]
        found += package_layers()

        # Each root once, each name once.
        kept: list[Layer] = []
        layer: Layer
        for layer in found:
            if layer.root.resolve() in {
                other.root.resolve() for other in kept
            } or layer.name in {other.name for other in kept}:
                continue
            kept.append(layer)
        return kept

    def switches(self) -> list[Switch]:
        """Return a switch per layer, in the row's order (`T.d~8`
        #i15, #i16): one's own shops, one's own notes, the issues,
        Internal, the followed shops and notes, the package's.

        Returns:
        * (`list[Switch]`): Each layer's switch; none without
          settings (a test's), whose notes are not kept.
        """
        if self.workspace is None:
            return []
        home: Path = copies_home(self.workspace)
        followed_names: list[str] = [name for name, _ in FOLLOWED]
        found: list[Switch] = []
        place: int = len(followed_names)

        # The issues layers after one's own notes; they are not
        # checked themselves.
        layers: list[Layer] = self.checked_layers(home)
        mine: int = next(
            (at for at, layer in enumerate(layers) if layer.name == "notes"),
            0,
        )
        layers[mine + 1 : mine + 1] = [
            Layer(name, tree, Flavor.NOTES, Mode.READ_ONLY)
            for name, tree in home_layers(home)
        ]
        layer: Layer
        for layer in layers:
            name: str = MINE if layer.name == "notes" else layer.name
            url: str = self.source_urls.get(layer.root.resolve(), "")
            color: str
            if layer.notes and name in followed_names:
                color = color_of(name, followed_names.index(name))
            else:
                color = color_of(name, place)
                place += name not in FIXED_COLORS
            found.append(Switch(name, layer.flavor, layer.root, color, url))
        return found

    def switch_layer(self, name: str, on: bool) -> None:
        """Switch a layer on or off, kept in the settings (`T.d~8`
        #i16); the pages and the tree are shown again.

        Arguments:
        * `name` (`str`): The layer's name.
        * `on` (`bool`): True to switch it on.
        """
        try:
            show_layer(name, on)
        except OSError as error:
            self.say(f"Not kept: {error}", problem=True)
        self.reload_tree()  # The tree holds what is on (#i17).

    def check_layers(self) -> None:
        """Check every layer and write the issues layers (`T.d~8` #i04,
        #S3); a problem doing it is said on the top line (#i21).  With
        no settings (a test's), nothing is checked."""
        if self.workspace is None:
            return
        home: Path = copies_home(self.workspace)
        if self.checker is None or self.checker.home != home:
            self.checker = Checker(home, application.all_checks())
        layers: list[Layer] = self.checked_layers(home)
        problem: str = self.checker.run(layers)
        roots: dict[str, Path] = {layer.name: layer.root for layer in layers}
        self.issue_places = [
            ((roots[issue.layer] / issue.path).resolve(), issue)
            for issue in self.checker.last
            if issue.layer in roots
        ]
        if problem:
            self.say(problem, problem=True)

    def layer_roots(self) -> dict[str, Path]:
        """Return each layer's directory by its name, as the tree
        shows the layers (`T.ge~4` #u38h, `tree_paths`): a layer whose
        top node is no file's (the Guide's) by its pages' directory.

        Returns:
        * (`dict[str, Path]`): The directories.
        """
        roots: dict[str, Path] = {}
        if self.root is None:
            return roots
        node: Node
        for node in self.root.walk():
            if not node.switch or node.switch in roots:
                continue
            if not str(node.path).startswith("/("):
                roots[node.switch] = node.path
                continue
            parents: set[Path] = {child.path.parent for child in node.children}
            if len(parents) == 1:
                roots[node.switch] = parents.pop()
        return roots

    def node_issues(self) -> dict[str, list[Issue]]:
        """Return the issues on each tree node (`T.d~8` #i08): an
        issue's file or directory, else the nearest node above it (an
        item's directory is its file's node; a shop's its
        `shop.toml`'s).

        Returns:
        * (`dict[str, list[Issue]]`): By node path; none for a node
          with none.
        """
        if self.root is None or not self.issue_places:
            return {}

        # Each node by its path, and its directory's when it stands for
        # one (`NAME/NAME.toml`, `shop.toml`).
        index: dict[Path, str] = {}
        node: Node
        for node in self.root.walk():
            path: Path = node.path.resolve()
            index.setdefault(path, str(node.path))
            if (
                path.name == application.current().root_file()
                or path.stem == path.parent.name
            ):
                index.setdefault(path.parent, str(node.path))

        # A layer whose top node is no file's (the Guide's), by its
        # pages' directory (`T.d~3` #u95).
        roots: dict[str, Path] = self.layer_roots()
        for node in self.root.walk():
            if node.switch in roots:
                index.setdefault(roots[node.switch].resolve(), str(node.path))
        found: dict[str, list[Issue]] = {}
        place: Path
        issue: Issue
        for place, issue in self.issue_places:
            # An issue's mark only while its layer is on (`T.d~8` #j48),
            # but for a nag, asked for (`T.d~3` #u95).
            if not issue.nag and not layer_shown(str(issue.severity)):
                continue
            where: Path
            for where in (place, *place.parents):
                if where in index:
                    found.setdefault(index[where], []).append(issue)
                    break
        return found

    def followed(self) -> list[sources.Source]:
        """Return the sources one's own shops follow, each once: those
        one chose to follow (`T.was~7` #w69); all, without a workspace
        (a test's model).

        Returns:
        * (`list[sources.Source]`): In the shops' order; a
          `sources.toml` that does not read is said, and skipped.
        """
        chosen: set[str] | None = None
        if self.workspace is not None:
            try:
                chosen = set(read_workspace(self.workspace).follow)
            except WorkspaceError as error:
                self.messages.append(Message(str(error), True))
                chosen = set()
        found: list[sources.Source] = []
        for place in self.own_places():
            try:
                listed: list[sources.Source] = sources.read_sources(place)
            except sources.SourcesError as error:
                self.messages.append(Message(str(error), True))
                continue
            found.extend(
                source
                for source in listed
                if source.url not in {kept.url for kept in found}
                and (chosen is None or source.url in chosen)
            )
        return found

    def follow_notes_layers(self) -> None:
        """Follow the notes layers listed, already fetched (`T.d~8`
        #h79); one not fetched, or no notes layer, is passed over."""
        followed: list[tuple[str, Path]] = []
        source: sources.Source
        for source in self.followed_notes():
            found: tuple[Path, str, str] | None = sources.layer_in(
                sources.cache_of(source.url, self.sources_directory)
            )
            if found is None or found[1] != "notes":
                continue
            followed.append((source.name, found[0]))
            self.source_urls[found[0].resolve()] = source.url
        use_followed(followed)

    def followed_notes_file(self) -> Path | None:
        """Return the file listing the notes sources followed, its
        `[[notes]]` tables: the workspace's (`T.was~7` #w57).

        Returns:
        * (`Path | None`): The workspace file, or `None` for none.
        """
        return self.workspace

    def write_list(
        self, file: Path, key: str, listed: list[sources.Source], about: str
    ) -> None:
        """Write a list of sources followed: a shop's `sources.toml`,
        or the workspace's `[[notes]]` (`T.was~7` #w57), the rest of
        the workspace kept.

        Arguments:
        * `file` (`Path`): The file.
        * `key` (`str`): Its tables' name.
        * `listed` (`list[sources.Source]`): The sources, in order.
        * `about` (`str`): What the list is, for its first line.

        Raises:
        * `WorkspaceError`: If the workspace can not be read.
        * `OSError`: If the file can not be written.
        """
        if file == self.workspace:
            write_workspace(
                dataclasses.replace(
                    read_workspace(file), followed_notes=tuple(listed)
                ),
                file,
            )
            return
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(
            sources.sources_text(listed, key, about),
            encoding="utf-8",
            newline="\n",
        )

    def followed_notes(self) -> list[sources.Source]:
        """Return the notes layers followed (#h79, #h80).

        Returns:
        * (`list[sources.Source]`): In the list's order; a list that
          does not read is said, and none followed.
        """
        file: Path | None = self.followed_notes_file()
        if file is None:
            return []
        try:
            return sources.read_source_list(file, "notes")
        except sources.SourcesError as error:
            self.messages.append(Message(str(error), True))
            return []

    def source_of(self, url: str) -> sources.Source | None:
        """Return a followed source's entry, shop or notes, by URL.

        Arguments:
        * `url` (`str`): Its URL.

        Returns:
        * (`sources.Source | None`): Its entry, `None` for none.
        """
        return next(
            (
                source
                for source in (*self.followed(), *self.followed_notes())
                if source.url == url
            ),
            None,
        )

    def following(self, url: str) -> list[tuple[Path, sources.Source]]:
        """Return one's own shops that follow a URL, with their entry.

        Arguments:
        * `url` (`str`): The followed shop's URL.

        Returns:
        * (`list[tuple[Path, sources.Source]]`): Each shop's directory
          and its `sources.toml` entry; one that does not read is left
          out (`followed()` says so).
        """
        found: list[tuple[Path, sources.Source]] = []
        for place in self.own_places():
            try:
                listed: list[sources.Source] = sources.read_sources(place)
            except sources.SourcesError:
                continue
            found.extend(
                (place, source) for source in listed if source.url == url
            )
        return found

    def add_source(
        self, place: Path | None, name: str, url: str, kind: str = ""
    ) -> None:
        """Follow a shop or a notes layer ([Add Source], #G8, `T.d~8`
        #h79): fetched now, then named in the shop's `sources.toml`
        (a shop) or the workspace's `[[notes]]` (notes,
        #h80); [Undo] takes it out, the fetched copy stays cached.

        Arguments:
        * `place` (`Path | None`): One's own shop that follows a shop
          (`None` before there is one: notes only).
        * `name` (`str`): What it is called ("" for its own name).
        * `url` (`str`): An archive, a GitHub, git or hg repository, or
          a local directory (`sources.fetch()`).
        * `kind` (`str`): How it is fetched (`sources.FetchKind`), ""
          to guess (#h86).

        Raises:
        * `SourcesError`: When it can not be fetched, or the list read.
        """
        url = url.strip()

        # A directory or file named once, however typed (#a62).
        if "://" not in url:
            url = str(Path(url).expanduser().resolve())
        sources.fetch(url, self.sources_directory, kind)
        found: tuple[Path, str, str] | None = sources.layer_in(
            sources.cache_of(url, self.sources_directory)
        )
        layer: str = "shop" if found is None else found[1]
        name = (
            name.strip()
            or (found[2] if found is not None else "")
            or Path(url.rstrip("/")).stem
        )

        # Kept in the list for its kind.
        file: Path | None
        key: str
        about: str
        if layer == "notes":
            file, key = self.followed_notes_file(), "notes"
            about = "The notes sources you follow"
        elif place is None:
            raise sources.SourcesError(
                f"{url} is a shop: make your own shop first, to follow it"
            )
        else:
            file, key = place / sources.SOURCES_FILE, "sources"
            about = "The shops this shop copies from"
        if file is None:
            raise sources.SourcesError("notes are not kept here")
        listed: list[sources.Source] = sources.read_source_list(file, key)
        if url not in {source.url for source in listed}:
            with self.history.action(f"followed {name}") as action:
                action.touch(file)
                self.write_list(
                    file,
                    key,
                    [*listed, sources.Source(name, url, (), kind)],
                    about,
                )
                # One's own choice: decided (`T.was~7` #w69).
                if key == "sources" and self.workspace is not None:
                    action.touch(self.workspace)
                    self.keep_decision(url, follow=True)
        self.reload_tree()
        self.say(f"Following {name}.")

    def keep_decision(self, url: str, *, follow: bool) -> None:
        """Keep in the workspace whether a shop one's shops list is
        followed (`T.was~7` #w69).

        Arguments:
        * `url` (`str`): Its URL.
        * `follow` (`bool`): True to follow it.

        Raises:
        * `WorkspaceError`: If the workspace can not be read.
        * `OSError`: If it can not be written.
        """
        if self.workspace is None:
            return
        kept: Workspace = read_workspace(self.workspace)
        yes: tuple[str, ...] = tuple(u for u in kept.follow if u != url)
        no: tuple[str, ...] = tuple(u for u in kept.do_not_follow if u != url)
        write_workspace(
            dataclasses.replace(
                kept,
                follow=(*yes, url) if follow else yes,
                do_not_follow=no if follow else (*no, url),
            ),
            self.workspace,
        )

    def decide_source(self, url: str, *, follow: bool) -> None:
        """Follow a shop one's shops list, or not ([Follow], [Don't
        follow], `T.was~7` #w69); [Undo] asks again.

        Arguments:
        * `url` (`str`): Its URL.
        * `follow` (`bool`): True to follow it.

        Raises:
        * `WorkspaceError`: If the workspace can not be read.
        * `OSError`: If it can not be written.
        """
        if self.workspace is None:
            return
        name: str = next(
            (
                source.name
                for _, source in self.undecided()
                if source.url == url
            ),
            url,
        )
        word: str = "followed" if follow else "chose not to follow"
        with self.history.action(f"{word} {name}") as action:
            action.touch(self.workspace)
            self.keep_decision(url, follow=follow)
        self.reload_tree()
        self.say(f"Following {name}." if follow else f"Not following {name}.")

    def undecided(self) -> list[tuple[Path, sources.Source]]:
        """Return the shops one's shops list (`sources.toml`) that one
        has not yet chosen to follow or not (`T.was~7` #w69).

        Returns:
        * (`list[tuple[Path, sources.Source]]`): Each with the shop
          listing it, each once; none without a workspace.
        """
        if self.workspace is None:
            return []
        try:
            kept: Workspace = read_workspace(self.workspace)
        except WorkspaceError:
            return []
        decided: set[str] = {*kept.follow, *kept.do_not_follow}
        found: list[tuple[Path, sources.Source]] = []
        for place in self.own_places():
            try:
                listed: list[sources.Source] = sources.read_sources(place)
            except sources.SourcesError:
                continue  # Said by `followed()`.
            source: sources.Source
            for source in listed:
                if source.url not in decided:
                    decided.add(source.url)  # Each once.
                    found.append((place, source))
        return found

    def rename_source(self, url: str, name: str) -> None:
        """Give a followed source another name, in every list naming
        it; its switch follows it, and its notes, kept by its
        directory, stay (`T.was~7` #w55); [Undo] puts the old back.

        Arguments:
        * `url` (`str`): Its URL.
        * `name` (`str`): The new name.

        Raises:
        * `ValueError`: When the name is bad or another source's.
        * `SourcesError`: When a list can not be read.
        * `WorkspaceError`: If the workspace can not be read.
        """
        name = name.strip()
        problem: str = name_problem(name)
        if problem:
            raise ValueError(problem)
        others: list[Switch] = [
            switch for switch in self.switches() if switch.url != url
        ]
        if name.casefold() in {each.name.casefold() for each in others}:
            raise ValueError(f"another source is called {name}")
        old: str = ""
        lists: list[tuple[Path, str, str]] = [
            (
                place / sources.SOURCES_FILE,
                "sources",
                "The shops this shop copies from",
            )
            for place in self.own_places()
        ]
        if self.workspace is not None:
            lists.append((self.workspace, "notes", "The notes you follow"))
        with self.history.action(f"renamed a source to {name}") as action:
            file: Path
            key: str
            about: str
            for file, key, about in lists:
                listed: list[sources.Source] = sources.read_source_list(
                    file, key
                )
                if url not in {source.url for source in listed}:
                    continue
                old = old or next(
                    source.name for source in listed if source.url == url
                )
                action.touch(file)
                self.write_list(
                    file,
                    key,
                    [
                        dataclasses.replace(source, name=name)
                        if source.url == url
                        else source
                        for source in listed
                    ],
                    about,
                )

            # Its switch follows it.
            if old and self.workspace is not None:
                kept: Workspace = read_workspace(self.workspace)
                if old in kept.hidden_layers:
                    write_workspace(
                        dataclasses.replace(
                            kept,
                            hidden_layers=tuple(
                                name if each == old else each
                                for each in kept.hidden_layers
                            ),
                        ),
                        self.workspace,
                    )
                    show_layer(old, True)
                    show_layer(name, False)
        self.reload_tree()
        self.say(f"Renamed {old or url} to {name}.")

    def remove_source(self, url: str) -> None:
        """Stop following a source ([Remove Source], `T.d~8` #h81):
        taken out of every list naming it; [Undo] puts it back.

        Arguments:
        * `url` (`str`): Its URL.

        Raises:
        * `SourcesError`: When a list can not be read.
        """
        lists: list[tuple[Path, str, str]] = [
            (
                place / sources.SOURCES_FILE,
                "sources",
                "The shops this shop copies from",
            )
            for place in self.own_places()
        ]
        notes_list: Path | None = self.followed_notes_file()
        if notes_list is not None:
            lists.append((notes_list, "notes", "The notes sources you follow"))
        name: str = url
        with self.history.action(f"stopped following {url}") as action:
            file: Path
            key: str
            about: str
            for file, key, about in lists:
                listed: list[sources.Source] = sources.read_source_list(
                    file, key
                )
                kept: list[sources.Source] = [
                    source for source in listed if source.url != url
                ]
                if kept == listed:
                    continue
                name = next(
                    source.name for source in listed if source.url == url
                )
                action.touch(file)
                self.write_list(file, key, kept, about)
        self.reload_tree()
        self.say(f"No longer following {name}.")

    def update_source(self, place: Path) -> None:
        """Fetch a followed shop again ([Update Source], #G8); what
        changed is then flagged New or Changed.

        Arguments:
        * `place` (`Path`): Its directory in the cache.

        Raises:
        * `SourcesError`: When it can not be fetched.
        """
        url: str | None = self.source_urls.get(place.resolve())
        if url is None:
            return
        entry: sources.Source | None = self.source_of(url)
        sources.fetch(
            url, self.sources_directory, "" if entry is None else entry.kind
        )
        self.reload_tree()
        self.say(f"Updated {place.name} from {url}.")

    def seen_of(self, place: Path) -> Seen:
        """Return what was seen of a shop, read again whenever it is
        kept in a file: an [Undo] may have changed the file, or taken
        it away (#o106: the record cached before then stayed).

        Arguments:
        * `place` (`Path`): The shop's directory.

        Returns:
        * (`Seen`): What was seen.
        """
        key: Path = place.resolve()
        file: Path | None = (
            None
            if self.seen_directory is None
            else seen_path(key, self.seen_directory)
        )
        kept: Seen | None = self.seen.get(key)
        if kept is None or kept.file != file or file is not None:
            self.seen[key] = Seen(key, file)
        return self.seen[key]

    def flag_fresh(self, root: Node) -> None:
        """Flag a followed shop's New and Changed items; the first
        sight is the baseline, nothing New (#999).

        Arguments:
        * `root` (`Node`): The shop's root.
        """
        # The shop's own files: not the Guide's pages under its root.
        place: Path = root.path.parent.resolve()
        seen: Seen = self.seen_of(place)
        nodes: list[Node] = [
            node
            for node in root.walk()
            if node.path.is_file()
            and node.path.resolve().is_relative_to(place)
        ]
        if seen.baseline:
            seen.look([node.path for node in nodes])
        for node in nodes:
            node.fresh = seen.fresh(node.path)

        # Its hidden items gathered at the end of each directory (#G7).
        gather_hidden(root, self.is_hidden)

    def shop_layers(self) -> tuple[list[Node], list[tuple[str, Node]]]:
        """Return the shop layers switched on (`T.d~8` #i16, #i17):
        one's own shops' roots, and each other shop layer's name and
        root (the library, then the shops followed), highest first.

        Returns:
        * (`tuple[list[Node], list[tuple[str, Node]]]`): One's own,
          and the others.
        """
        library_shown: bool = (
            self.shop is not None and self.shop.resolve() == LIBRARY.resolve()
        )
        owns: list[Node] = [
            root
            for root in (
                None if library_shown else self.shop_root,
                *self.other_roots,
            )
            if root is not None and layer_shown(root.path.parent.name)
        ]
        others: list[tuple[str, Node]] = []
        library: Node | None = (
            self.shop_root if library_shown else self.library_root
        )
        if library is not None:
            others.append((LIBRARY_LAYER, library))
        source: Node
        for source in self.source_roots:
            place: Path = source.path.parent.resolve()
            others.append((self.source_names.get(place, place.name), source))
        return owns, [
            (name, root) for name, root in others if layer_shown(name)
        ]

    def top_layers(self, roots: PageRoots) -> list[Node]:
        """Return every layer's top node, in order, each with its box
        (`T.d~8` #i49-#i55): one's shops, Private Notes, Important,
        Other, the followed shops and notes, Internal, the Guide, the
        example shop, easycadcam's notes.  A layer switched off is its
        name alone (#i56); before the user has a shop, the empty one
        leads, with no box (#i27).

        Arguments:
        * `roots` (`PageRoots`): Where the Guide is read from.

        Returns:
        * (`list[Node]`): The top nodes, in order.
        """
        # One's shops, each its own layer.
        library_shown: bool = (
            self.shop is not None and self.shop.resolve() == LIBRARY.resolve()
        )
        found: list[tuple[str, Node]] = [
            (root.path.parent.name, root)
            for root in (
                None if library_shown else self.shop_root,
                *self.other_roots,
            )
            if root is not None
        ]

        # One's notes and the issues, when notes are kept.
        home: Path | None = (
            None if self.workspace is None else copies_home(self.workspace)
        )
        mine: Node | None = self.private_notes()
        if mine is not None:
            found.append((MINE, mine))
        name: str
        tree: Path
        if home is not None:
            for name, tree in issues_trees(home):
                found.append(
                    (name, notes_layer_node(name, tree, f"{name} issues."))
                )

        # The followed shops and notes, Internal.
        source: Node
        for source in self.source_roots:
            place: Path = source.path.parent.resolve()
            found.append((self.source_names.get(place, place.name), source))
        for name, tree in FOLLOWED[len(PACKAGE_NOTES) :]:
            found.append(
                (name, notes_layer_node(name, tree, f"{name}'s notes."))
            )
        if home is not None:
            found.append(
                (
                    INTERNAL_NAME,
                    notes_layer_node(
                        INTERNAL_NAME,
                        internal_tree(home),
                        "Claude's findings.",
                    ),
                )
            )

        # The package's: the Guide, the example shop, its notes.
        found.extend(self.package_layers(roots, library_shown))

        # Each a layer node, with its box; the missing sources after
        # one's own shops, with none (`T.was~7` #w33).
        layers: list[Node] = [
            layer_node(
                node,
                name,
                layer_types(name, node),
                switched_on=layer_shown(name),
                # A shop by its own name (`shop.toml`'s).
                title=node.name
                if node.path.name == application.current().root_file()
                else "",
                editable=layer_editable(node),
            )
            for name, node in found
        ]
        owned: int = len(
            [
                root
                for root in (
                    None if library_shown else self.shop_root,
                    *self.other_roots,
                )
                if root is not None
            ]
        )
        layers[owned:owned] = self.missing
        first: Node | None = self.first_shop()
        return layers if first is None else [first, *layers]

    def package_layers(
        self, roots: PageRoots, library_shown: bool
    ) -> list[tuple[str, Node]]:
        """Return the package's layers, each by its name, in order: the
        Guide, the GUI's own pages, the example shop, the notes shipped
        with the application (split from `top_layers()`, `T.pr~6`
        #u06).

        Arguments:
        * `roots` (`PageRoots`): Where the Guide is read from.
        * `library_shown` (`bool`): True when one's shop is the
          example, shown here rather than among one's shops.

        Returns:
        * (`list[tuple[str, Node]]`): Each layer's name and top node.
        """
        # The Guide.
        found: list[tuple[str, Node]] = [
            ("guide", guide_node(roots.root_page, roots.documents))
        ]

        # Other shipped pages: the GUI's own (`T.g~6` #S8).
        shipped: identity.Shipped
        for shipped in identity.current().shipped:
            if (
                not application.shipped_notes_source(shipped)
                and shipped.path != identity.current().guide
                and shipped.path != identity.current().library.parent
            ):
                pages: Node = pages_node(shipped.path)
                pages.page = shipped.path / README
                found.append((shipped.name, pages))
        library: Node | None = (
            self.shop_root if library_shown else self.library_root
        )
        if library is not None:
            library.shown = library.shown or (
                f"Example {application.current().root_word().title()}"
            )
            found.append((LIBRARY_LAYER, library))
        package_name: str
        package_tree: Path
        for package_name, package_tree in PACKAGE_NOTES:
            found.append(
                (
                    package_name,
                    notes_layer_node(
                        f"{package_name} notes",
                        package_tree,
                        f"The notes shipped with {APP}.",
                    ),
                )
            )
        return found

    def private_notes(self) -> Node | None:
        """Return Private Notes' node: a child per page with one's own
        notes, orphans marked (`T.d~8` #i02); `None` without settings
        or with one's notes switched off.

        Returns:
        * (`Node | None`): The node.
        """
        if self.workspace is None:
            return None
        home: Path = copies_home(self.workspace)
        tree: Path = notes_file(home)
        orphans: set[Path] = set()
        if tree.is_dir():
            file: Path
            for file in tree.rglob("*.md"):
                key: str = file.relative_to(tree).as_posix()
                if not any(page.is_file() for page in page_paths(key, home)):
                    orphans.add(file)
        return notes_node(tree, orphans)

    def look_at(self, node: Node) -> bool:
        """Mark an item seen, now that it is shown (#G6).

        Arguments:
        * `node` (`Node`): The item.

        Returns:
        * (`bool`): True when it was New or Changed.
        """
        if node.fresh == Fresh.SEEN:
            return False
        self.seen_of(application.root_of(node.path)).look([node.path])
        node.fresh = Fresh.SEEN
        return True

    def can_hide(self, path: Path) -> bool:
        """Return whether an item may be hidden: one in the library,
        a shop one copies from (#G7, `T.d~8` #a32).

        Arguments:
        * `path` (`Path`): The item's file.

        Returns:
        * (`bool`): True for a file in the library.
        """
        where: Path = path.resolve()
        return path.is_file() and (
            where.is_relative_to(LIBRARY.parent.resolve())
            or where.is_relative_to(self.sources_directory.resolve())
        )

    def is_hidden(self, path: Path) -> bool:
        """Return whether an item is hidden.

        Arguments:
        * `path` (`Path`): The item's file.

        Returns:
        * (`bool`): True when hidden.
        """
        if not self.can_hide(path):
            return False
        place: Path = application.root_of(path).resolve()
        url: str | None = self.source_urls.get(place)
        if url is None:
            return self.seen_of(place).is_hidden(path)

        # A followed shop's: in the `sources.toml` that follows it.
        key: str = path.resolve().relative_to(place).as_posix()
        return any(key in source.hidden for _, source in self.following(url))

    def set_hidden(self, path: Path, hidden: bool) -> None:
        """Hide an item ([Hide]) or show it again ([Unhide]), #G7;
        [Undo] reverses either.

        Arguments:
        * `path` (`Path`): The item's file, in the library.
        * `hidden` (`bool`): True to hide it.
        """
        if not self.can_hide(path):
            return
        place: Path = application.root_of(path).resolve()
        url: str | None = self.source_urls.get(place)
        word: str = "hid" if hidden else "showed again"
        with self.history.action(
            f"{word} {path.name.split('.')[0]}"
        ) as action:
            if url is None:
                # The library's: per computer, with what was seen.
                seen: Seen = self.seen_of(place)
                if seen.file is not None:
                    action.touch(seen.file)
                seen.set_hidden(path, hidden)
            else:
                # A followed shop's: in each `sources.toml` following
                # it, shared through `git` or `hg` (#a31).
                key: str = path.resolve().relative_to(place).as_posix()
                for owner, _ in self.following(url):
                    file: Path = owner / sources.SOURCES_FILE
                    action.touch(file)
                    file.write_text(
                        sources.sources_text(
                            [
                                hide_in(source, key, hidden)
                                if source.url == url
                                else source
                                for source in sources.read_sources(owner)
                            ]
                        ),
                        encoding="utf-8",
                        newline="\n",
                    )
        self.reload_tree()

    def clear_new(self, node: Node) -> None:
        """Mark every item at and under one seen ([Clear New], #G6);
        [Undo] brings the marks back.

        Arguments:
        * `node` (`Node`): The item.
        """
        fresh: list[Node] = [
            item for item in node.walk() if item.fresh != Fresh.SEEN
        ]
        if not fresh:
            return

        # Each item by its own shop: the one tree mixes several
        # (`T.d~8` #i17).
        by_shop: dict[Path, list[Path]] = {}
        item: Node
        for item in fresh:
            by_shop.setdefault(application.root_of(item.path), []).append(
                item.path
            )
        with self.history.action(f"cleared New under {node.name}") as action:
            place: Path
            paths: list[Path]
            for place, paths in by_shop.items():
                seen: Seen = self.seen_of(place)
                if seen.file is not None:
                    action.touch(seen.file)
                seen.look(paths)
        self.reload_tree()

    def shop_places(self) -> list[Path]:
        """Return the directories of every shop in the tree, the
        library's last.

        Returns:
        * (`list[Path]`): The first shop's, the others', the library's.
        """
        roots: list[Node | None] = [
            self.shop_root,
            *self.other_roots,
            *self.source_roots,
            self.library_root,
        ]
        return [root.path.parent for root in roots if root is not None]

    def own_shop(self) -> Path | None:
        """Return the directory of the user's shop, if one is open.

        Returns:
        * (`Path | None`): it; `None` with no shop.
        """
        return None if self.shop is None else self.shop.parent

    def reveal(self, path: Path) -> None:
        """Have every window's tree show where something landed (#D15).

        Arguments:
        * `path` (`Path`): The file or directory.
        """
        self.revealed = str(path)
        self.reveal_version += 1
        self.changed()

    def drops_problem(self, paths: list[Path], target: Path) -> str:
        """Return why several items may not be dropped on a shop ("" if
        they may), all or nothing (#a66, #a69).

        Arguments:
        * `paths` (`list[Path]`): The items dragged.
        * `target` (`Path`): The To shop's directory.

        Returns:
        * (`str`): The first refusal, named, or "".
        """
        # The empty first shop takes anything: it is made at the drop
        # (`T.d~8` #S7).
        if (
            target.name == FIRST_SHOP
            and not (target / application.current().root_file()).exists()
        ):
            return ""
        same: str = "Already here, the same."
        problems: list[tuple[Path, str]] = [
            (path, self.drop_problem(path, target)) for path in paths
        ]
        refused: list[tuple[Path, str]] = [
            (path, problem)
            for path, problem in problems
            if problem and problem != same
        ]
        if refused and len(paths) > 1:
            return f"{refused[0][0].name}: {refused[0][1]}"
        if refused:
            return refused[0][1]
        if problems and all(problem == same for _, problem in problems):
            return same
        return ""

    def remove_shop(self, place: Path) -> None:
        """Take a shop out of the tree, leaving its files ([Remove from
        Tree], #G2); the History can bring it back.

        Arguments:
        * `place` (`Path`): The shop's directory.

        Raises:
        * `WorkspaceError`: If the settings file can not be read.
        * `OSError`: If it can not be written.
        """
        if self.workspace is None:
            return
        old: Workspace = read_workspace(self.workspace)
        kept: tuple[Path, ...] = tuple(
            listed
            for listed in old.shops
            if listed.resolve() != place.resolve()
        )
        with self.history.action(
            f"removed shop {place.name} from the tree"
        ) as action:
            action.touch(self.workspace)
            write_workspace(
                dataclasses.replace(old, shops=kept), self.workspace
            )

        # The shop shown first goes: the next one listed, else the
        # library.
        if self.shop is not None and self.shop.parent == place.resolve():
            rest: list[Path] = self.listed_shops()
            self.use_shop(
                rest[0] / application.current().root_file()
                if rest
                else LIBRARY
            )
        else:
            self.reload_tree()
        self.say(f"Removed {place.name} from the tree; its files are kept.")

    def page_roots(self) -> PageRoots:
        """Return where the pages shown are read from: the package's
        own (`T.d~8` #h51).

        Returns:
        * (`PageRoots`): The Guide and the example shop.
        """
        return package_roots()

    def shops_place(self) -> Path:
        """Return the directory of the user's own shops, made with its
        page if need be (`T.d~8` #L5, #d35a).

        Returns:
        * (`Path`): `~/easycadcam/shops/` (its home that of the
          settings file).

        Raises:
        * `ValueError`: With no settings file (no home for shops).
        * `OSError`: If it can not be made.
        """
        if self.workspace is None:
            raise ValueError("there is no workspace file, so no shops place")
        return make_shops_directory(self.workspace).resolve()

    def first_shop(self) -> Node | None:
        """Return the empty shop shown until the user has one, its
        place `~/easycadcam/shops/Your_Shop_Please_Rename/` (`T.d~8`
        #S7, #h41); `None` once they have a shop (or no settings).

        Returns:
        * (`Node | None`): Its node, nothing under it.
        """
        if (
            self.workspace is None
            or self.shop is None
            or self.shop.resolve() != LIBRARY.resolve()
        ):
            return None
        place: Path = shops_directory(self.workspace) / FIRST_SHOP
        node: Node = Node(
            FIRST_SHOP, SHOP, place / application.current().root_file()
        )
        node.shown = f"{FIRST_SHOP} (drag things here)"
        node.about = (
            "Your shop, not made yet: drag things here from the "
            "other shops, and it is made, where you choose."
        )
        return node

    def keep_history(self, directory: Path) -> None:
        """Read the History kept from the last run, and keep it from now
        on (#991): a GUI run's, never a test's or `--headless`.

        Arguments:
        * `directory` (`Path`): Where it is kept
          (`~/.easycadcam/history/`).
        """
        load_history(self.history, directory)

        # Function `keep()`:
        def keep() -> None:
            """Keep the History after each change; a failure is said."""
            try:
                save_history(self.history, directory)
            except OSError as error:
                self.say(f"History not kept: {error}", problem=True)

        self.history.listen(keep)
        self.changed()

    def listen(self, function: Callable[[], None]) -> None:
        """Call `function` after every change from now on.

        Arguments:
        * `function` (`Callable[[], None]`): Typically a window's
          redraw.
        """
        self.listeners.append(function)

    def forget(self, function: Callable[[], None]) -> None:
        """Stop calling `function` (its window has closed).

        Arguments:
        * `function` (`Callable[[], None]`): A function given to
          `listen()`.
        """
        if function in self.listeners:
            self.listeners.remove(function)

    def changed(self) -> None:
        """Tell every listener that something changed."""
        function: Callable[[], None]
        for function in list(self.listeners):
            function()

    def clear_problem(self) -> None:
        """Clear the top line when it still shows a problem, now that a
        change has worked (or been undone or redone)."""
        if self.messages and self.messages[-1].problem:
            self.messages.append(Message("", False))

    def say(self, text: str, *, problem: bool = False) -> None:
        """Add a message for the top line.

        Arguments:
        * `text` (`str`): The message; white space runs become one
          space, so it fits on one line.
        * `problem` (`bool`): True for a problem (shown in red).
        """
        self.messages.append(Message(" ".join(text.split()), problem))
        self.changed()

    def latest(self) -> Message:
        """Return the latest message.

        Returns:
        * (`Message`): The latest message, or an empty one.
        """
        return self.messages[-1] if self.messages else Message("", False)

    def design_title(self) -> str:
        """Return the design's name for the top line.

        Returns:
        * (`str`): The design's name, or `NONE_NAME`.
        """
        return NONE_NAME if self.design is None else design_name(self.design)

    def title(self) -> str:
        """Return the window's title (#109).

        Returns:
        * (`str`): "NAME: SHOP (DESIGN)", `NAME` the application's.
        """
        return f"{APP}: {self.shop_title} ({self.design_title()})"

    def start_machine(self, name: str) -> None:
        """Note that a machine is running.

        Arguments:
        * `name` (`str`): The machine's name, e.g. "shop mill".
        """
        self.running.add(name)
        self.changed()

    def stop_machine(self, name: str) -> None:
        """Note that a machine has stopped.

        Arguments:
        * `name` (`str`): The machine's name.
        """
        self.running.discard(name)
        self.changed()

    def stop_all(self) -> None:
        """Stop every machine ([Stop All])."""
        self.running.clear()
        self.say("Stopped all machines.")

    def any_running(self) -> bool:
        """Tell whether [Stop All] is active: any machine runs (#100).

        Returns:
        * (`bool`): True while at least one machine runs.
        """
        return bool(self.running)

    def close_refusal(self, controls: set[str]) -> str:
        """Say why a window may not close, if it may not (#67).

        Arguments:
        * `controls` (`set[str]`): The machines the window controls.

        Returns:
        * (`str`): E.g. "Stop the shop mill first", or "" when the
          window may close.
        """
        busy: list[str] = sorted(controls & self.running)
        if not busy:
            return ""
        return f"Stop the {' and the '.join(busy)} first"

    # The shops' actions (`shop_app.ShopApp`, #j89): none in a plain
    # model.

    def copy_status(self, _path: Path) -> tuple[str, bool]:
        """The shop model's (`ShopApp`, #j89)."""
        return ("", False)

    def copy_comparison(
        self, _path: Path
    ) -> tuple[list[tuple[str, str, bool]], bool]:
        """The shop model's (`ShopApp`, #j89)."""
        return ([], False)

    def settle_copy(self, _path: Path, *, theirs: bool) -> None:
        """The shop model's (`ShopApp`, #j89)."""
        del theirs  # Keyword arguments keep their names.

    def page_copy_problem(self, _page: Path, _name: str = "") -> str:
        """The shop model's (`ShopApp`, #j89)."""
        return ""

    def page_copy_name(self, _page: Path, _node: Path | None) -> str:
        """The shop model's (`ShopApp`, #j89)."""
        return ""

    def copy_page(self, _page: Path, _name: str = "") -> None:
        """The shop model's (`ShopApp`, #j89)."""

    def update_copy(self, _path: Path) -> None:
        """The shop model's (`ShopApp`, #j89)."""

    def copy_targets(self, path: Path) -> list[tuple[Path, str]]:
        """Return each other shop an item could be copied into, with
        why it may not be ("" when it may), for [Copy to] (#G3).

        Arguments:
        * `path` (`Path`): The item's `.toml`.

        Returns:
        * (`list[tuple[Path, str]]`): Each shop's directory and its
          problem, the item's own shop left out.
        """
        source: Path
        item: Path
        source, item = dropped(path)
        return [
            (place, self.files_problem(item, source, place))
            for place in self.shop_places()
            if place.resolve() != source.resolve()
        ]

    def drop_problem(self, path: Path, target: Path) -> str:
        """Return why an item may not be dropped into a shop ("" when
        it may, #a11).

        Arguments:
        * `path` (`Path`): The item's `.toml`.
        * `target` (`Path`): The To shop's directory.

        Returns:
        * (`str`): The reason, for the drop's tooltip.
        """
        source: Path
        item: Path
        source, item = dropped(path)
        return self.files_problem(item, source, target)

    def copy_items(self, paths: list[Path], target: Path) -> None:
        """Copy several items into a shop as one change (#a69): items
        already there, the same, are left.

        Arguments:
        * `paths` (`list[Path]`): The items dragged.
        * `target` (`Path`): The To shop's directory.

        Raises:
        * `ValueError`: When the drop is refused (`drops_problem()`).
        * `OSError`: When a file can not be copied.
        """
        if len(paths) == 1:
            self.copy_item(paths[0], target)
            return
        problem: str = self.drops_problem(paths, target)
        if problem:
            raise ValueError(problem)
        title: str = tree_title(target)
        copied: list[Path] = []
        with self.history.action(
            f"copied {len(paths)} items into {title}"
        ) as action:
            for path in paths:
                source, item = dropped(path)
                action.touch(
                    *self.files_written(item, source, target),
                    target / COPIES,
                )
            for path in paths:
                source, item = dropped(path)
                if self.files_problem(item, source, target):
                    continue  # Already here, the same.
                copied.extend(self.copy_files(item, source, target))
        self.reload_tree()
        names: str = (
            ", ".join(file.name for file in copied)
            if len(copied) <= COPIES_NAMED
            else f"{len(copied)} files"
        )
        self.say(f"Copied {names} into {title}.")

    def copy_item(self, path: Path, target: Path) -> None:
        """Copy an item, with what it needs, into another shop (a drop,
        or [Copy to], #G3); [Undo] takes the copy away.

        Arguments:
        * `path` (`Path`): The item's `.toml`, in its shop.
        * `target` (`Path`): The To shop's directory.

        Raises:
        * `ValueError`: When the copy is refused (`drop_problem()`).
        * `OSError`: When a file can not be copied.
        """
        source: Path
        item: Path
        source, item = dropped(path)
        title: str = tree_title(target)
        what: str = (
            tree_title(source)
            if item == Path(".")
            else path.name.split(".")[0]
        )
        with self.history.action(f"copied {what} into {title}") as action:
            action.touch(
                *self.files_written(item, source, target),
                target / COPIES,
            )
            copied: list[Path] = self.copy_files(item, source, target)
        self.reload_tree()
        names: str = (
            ", ".join(file.name for file in copied)
            if len(copied) <= COPIES_NAMED
            else f"{len(copied)} files"
        )
        self.say(f"Copied {names} into {title}.")

    def files_problem(self, item: Path, source: Path, target: Path) -> str:
        """Return why `item` may not be dropped into a tree ("" if it
        may); `ShopApp` adds templates and kinds (`T.t~5` #S12).

        Arguments:
        * `item` (`Path`): The item, relative to its tree.
        * `source` (`Path`): Its tree's directory.
        * `target` (`Path`): The To tree's directory.

        Returns:
        * (`str`): The reason.
        """
        return copying.files_problem(item, source, target)

    def files_written(
        self, item: Path, source: Path, target: Path
    ) -> list[Path]:
        """Return every file a drop may write in the To tree, for
        [Undo] (`T.t~5` #S12).

        Arguments:
        * `item` (`Path`): The item, relative to its tree.
        * `source` (`Path`): Its tree's directory.
        * `target` (`Path`): The To tree's directory.

        Returns:
        * (`list[Path]`): The files, in the To tree.
        """
        return copying.written(item, source, target)

    def copy_files(self, item: Path, source: Path, target: Path) -> list[Path]:
        """Copy an item into a tree, recording where each file came
        from (`T.t~5` #S12).

        Arguments:
        * `item` (`Path`): The item, relative to its tree.
        * `source` (`Path`): Its tree's directory.
        * `target` (`Path`): The To tree's directory.

        Returns:
        * (`list[Path]`): The files written, relative to the To tree.

        Raises:
        * `ValueError`: When the drop is refused.
        * `OSError`: When a file can not be copied.
        """
        return copying.copy_files(item, source, target)

    def name_problem(self, _name: str, _place: Path | None = None) -> str:
        """The shop model's (`ShopApp`, #j89)."""
        return ""

    def add_shop(self, _place: Path) -> None:
        """The shop model's (`ShopApp`, #j89)."""

    def new_shop(
        self, name: str, units: str, holder: Path | None = None
    ) -> Path:
        """Make an empty tree in the user's trees, named `name`, and
        show it first, ready for items copied in ([Add Tree] with a
        new name, #G2; `T.t~5` #S11); [Undo] takes it away.

        Arguments:
        * `name` (`str`): The tree's name, also its directory's.
        * `units` (`str`): Its units, one of `UNITS_CHOICES` ("" for
          the first); ignored when the application has none.
        * `holder` (`Path | None`): Where it goes; `None` for the
          user's trees (`shops_place()`).

        Returns:
        * (`Path`): Its root file.

        Raises:
        * `ValueError`: On a problem with the place or the units.
        * `WorkspaceError`: If the settings file can not be read.
        * `OSError`: If it can not be written.
        """
        # The place, as [Copy Shop] checks it, and the units.
        if holder is None:
            holder = self.shops_place()
        problem: str = copy_problem(str(holder), name) or self.name_problem(
            name
        )
        if problem:
            raise ValueError(problem.replace("the copy", "the shop"))
        choices: tuple[str, ...] = self.UNITS_CHOICES
        units = units or (choices[0] if choices else "")
        if choices and units not in choices:
            raise ValueError(f"units must be one of {', '.join(choices)}")

        # Its directory and starting files.
        target: Path = holder / name
        file: Path = target / application.current().root_file()
        with self.history.action(f"made shop {name}") as action:
            # [Undo] takes the tree and its place in the settings
            # away (#G2).
            action.touch(target)
            if self.workspace is not None:
                action.touch(self.workspace)
            target.mkdir(parents=True, exist_ok=True)
            self.fill_new_tree(target, name, units)

            # Shown, and remembered as the last.
            self.open_shop(file)
        self.say(
            f"Made {target}.  Drag the library's items your shop has into it."
        )
        return file

    def fill_new_tree(self, target: Path, name: str, _units: str) -> None:
        """Write a new tree's starting files: its root file, naming it
        (an application adds its own, `ShopApp`'s directories and
        units).

        Arguments:
        * `target` (`Path`): The tree's directory, made.
        * `name` (`str`): Its name.
        * `_units` (`str`): Its units ("" for none).

        Raises:
        * `OSError`: If it can not be written.
        """
        (target / application.current().root_file()).write_text(
            f'format = "1.0"\nname = {json.dumps(name)}\n',
            encoding="utf-8",
            newline="\n",
        )

    def new_tool_problem(self, _outline: Path) -> str:
        """The shop model's (`ShopApp`, #j89)."""
        return ""

    def new_tool(self, _outline: Path) -> Path:
        """The shop model's (`ShopApp`, #j89)."""
        raise NotImplementedError("new_tool: only a `ShopApp` does this")

    def new_machine(
        self,
        _name: str,
        _kind: str,
        _template: str,
        *,
        shop: Path | None = None,
    ) -> Path:
        """The shop model's (`ShopApp`, #j89)."""
        del shop  # Keyword arguments keep their names.
        raise NotImplementedError("new_machine: only a `ShopApp` does this")

    def new_catalog(  # pylint: disable=too-many-arguments
        self,
        _vendor: str,
        _edition: str,
        _pdf: Path,
        *,
        link: bool,
        pages: int,
        shop: Path | None = None,
    ) -> Path:
        """The shop model's (`ShopApp`, #j89)."""
        del link, pages, shop  # Keyword arguments keep their names.
        raise NotImplementedError("new_catalog: only a `ShopApp` does this")


# Function `layer_types()`:
def layer_types(name: str, node: Node) -> list[str]:
    """Return the types of a layer's first nodes, for its label
    (`T.d~8` #j50): a shop's layer is its shop, the Guide and the
    other shipped pages pages, every other layer notes.

    Arguments:
    * `name` (`str`): The layer's name.
    * `node` (`Node`): Its top node.

    Returns:
    * (`list[str]`): The types, in order.
    """
    if node.path.name == application.current().root_file():
        return [application.current().root_word()]  # #j90.
    if name == "guide" or any(
        shipped.name == name and not application.shipped_notes_source(shipped)
        for shipped in identity.current().shipped
    ):
        return ["pages"]  # The Guide, the GUI's own pages (#S8).
    return [Flavor.NOTES.value]
