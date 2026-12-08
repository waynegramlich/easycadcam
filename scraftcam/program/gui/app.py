"""The GUI's model: everything its windows show, with no Qt in it.

Every window of the GUI draws from one `App`, and redraws when it
changes, so two windows showing the same thing always agree
(`T.g~6` #3).  Keeping Qt out of it lets the tests run with
no display.  It holds:

* The shop: the one shown last (`~/.scraftcam/settings.toml`), else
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
from typing import assert_never

from overlay_tree_gui import application, copies, sources
from overlay_tree_gui import names as dir_names
from overlay_tree_gui.docs_html import refresh_shop
from overlay_tree_gui.gui.tree import (
    DESIGN_LIMIT,
    SHOP,
    Node,
    ShopRole,
    design_tree,
    gather_hidden,
    guide_node,
    layer_node,
    notes_layer_node,
    notes_node,
    shop_tree,
    whole_tree,
)
from overlay_tree_gui.history import History, load_history, save_history
from overlay_tree_gui.issues import Checker
from overlay_tree_gui.layers import Layer, LayerKind, package_layers
from overlay_tree_gui.notes import (
    FOLLOWED,
    FOLLOWED_NOTES,
    INTERNAL_NAME,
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
from overlay_tree_gui.overlay.checks import Issue
from overlay_tree_gui.overlay.switches import (
    FIXED_COLORS,
    MINE,
    Switch,
    color_of,
)
from overlay_tree_gui.overlay.switches import shown as layer_shown
from overlay_tree_gui.page_locks import LOCKED_TREES
from overlay_tree_gui.seen import Fresh, Seen, seen_path
from overlay_tree_gui.settings import (
    Settings,
    SettingsError,
    make_shops_directory,
    read_settings,
    shops_directory,
    write_settings,
)
from overlay_tree_gui.tabs import Closed, Tabs

from .. import copying, doc_pages
from ..doc_pages import use_library
from ..item_dirs import INSTANCES, is_item_file, new_item_file
from ..page_copies import PageRoots, copies_home, package_roots
from ..shop_writer import item_file_text, item_text
from ..shops import (
    ALLOW_EDITS,
    CATALOG,
    CATALOG_PAGES,
    EXAMPLE_SHOP,
    FORMAT_VERSION,
    KIND_SUFFIX,
    OUTLINE_SUFFIX,
    SHOP_DIRECTORIES,
    SHOP_FILE,
    SOURCES_DIRECTORY,
    is_read_only,
    shop_of,
)

# Why a shop in the package is not changed (#683, #717).
READ_ONLY: str = (
    "the example shop is read only: [Copy Shop] makes one of your own"
)

# What the top line shows for a shop or a design that is missing.
NONE_NAME: str = "(none)"

# A shop's controller templates (#141).
CONTROLLERS: str = "controllers"

# The units a new shop may have (`T.d~8` #S11c).
UNITS: tuple[str, ...] = ("in", "mm")

# The library: the shipped example shop, read only, the first shop
# items are copied from (`T.d~8` #965, `T.g~6` #G3).
LIBRARY: Path = EXAMPLE_SHOP / SHOP_FILE

# The library's layer name, as its switch and its nodes show it.
LIBRARY_LAYER: str = "example_shop"

# The empty shop shown until the user has one: the first drop on it
# makes it (`T.d~8` #S7, #h35, #h41).
FIRST_SHOP: str = "Your_Shop_Please_Rename"

# The kinds of machine [New Machine] makes (#141), and each one's axes;
# the rest is left out, "not initialized yet" (#145).
NEW_MACHINE_KINDS: tuple[str, ...] = ("mill", "router")
NEW_AXES: dict[str, tuple[str, ...]] = {
    "mill": ("X", "Y", "Z"),
    "router": ("X", "Y", "Z"),
}
MACHINES: str = "machines"
CATALOGS: str = "catalogs"

# The version control systems the GUI suggests (#99), and the
# directory each keeps at the top of a repository.
VERSION_CONTROLS: tuple[tuple[str, str], ...] = (
    ("git", ".git"),
    ("hg", ".hg"),
)

# A catalog's `pages/` is never under version control (`T.c~6.3`
# #50, #58): the line that keeps it out, per ignore file, for any
# catalog wherever the shop is in the repository.
IGNORE_LINES: dict[str, str] = {
    ".git": "**/catalogs/*/*/pages/",
    ".hg": "re:(^|/)catalogs/[^/]+/[^/]+/pages/",
}
IGNORE_FILES: dict[str, str] = {".git": ".gitignore", ".hg": ".hgignore"}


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
      is already in a repository.
    """
    # Already in a repository: nothing to say.
    if in_repository(directory):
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


# Function `ignores_needed()`:
def ignores_needed(directory: Path) -> list[tuple[Path, str]]:
    """Return the ignore lines a shop's catalogs still need (#51).

    Arguments:
    * `directory` (`Path`): The shop's directory.

    Returns:
    * (`list[tuple[Path, str]]`): Each ignore file of the nearest
      repository (`.gitignore`, `.hgignore`) that lacks its line,
      with the line; `[]` outside a repository.
    """
    top: Path
    for top in (directory.resolve(), *directory.resolve().parents):
        found: list[str] = [
            marker for marker in IGNORE_LINES if (top / marker).exists()
        ]
        if found:
            needed: list[tuple[Path, str]] = []
            marker: str
            for marker in found:
                path: Path = top / IGNORE_FILES[marker]
                text: str = (
                    path.read_text(encoding="utf-8") if path.exists() else ""
                )
                if IGNORE_LINES[marker] not in text.splitlines():
                    needed.append((path, IGNORE_LINES[marker]))
            return needed
    return []


# Function `add_ignores()`:
def add_ignores(needed: list[tuple[Path, str]]) -> None:
    """Add ignore lines at the end of their files (#51).

    Arguments:
    * `needed` (`list[tuple[Path, str]]`): From `ignores_needed()`.

    Raises:
    * `OSError`: If a file can not be written.
    """
    path: Path
    line: str
    for path, line in needed:
        text: str = path.read_text(encoding="utf-8") if path.exists() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        text += f"# Catalog PDFs and their pages (scraftcam).\n{line}\n"
        path.write_text(text, encoding="utf-8", newline="\n")


# Function `pdf_pages()`:
def pdf_pages(pdf: Path) -> int:
    """Return how many pages a PDF has.

    Arguments:
    * `pdf` (`Path`): The PDF.

    Returns:
    * (`int`): Its page count.

    Raises:
    * `ValueError`: If it can not be read as a PDF.
    """
    # Imported here: it fetches the PDF packages on first use.
    from ..catalog.pdf import Document  # pylint: disable=import-outside-toplevel

    # The PDF libraries raise their own errors, of no common class.
    try:
        return len(Document(pdf))
    except Exception as error:
        raise ValueError(f"{pdf} can not be read as a PDF: {error}") from error


# Function `new_catalog_text()`:
def new_catalog_text(vendor: str, edition: str, pdf: str, pages: int) -> str:
    """Write a new catalog's `catalog.toml` (`T.c~6.3` #61).

    Arguments:
    * `vendor` (`str`): Who publishes it (not empty).
    * `edition` (`str`): Which edition (not empty).
    * `pdf` (`str`): The PDF's file name, in `pages/`.
    * `pages` (`int`): How many pages it has.

    Returns:
    * (`str`): The file's text.

    Raises:
    * `ValueError`: If the vendor or edition is empty.
    """
    vendor = " ".join(vendor.split())
    edition = " ".join(edition.split())
    if not vendor or not edition:
        raise ValueError("the catalog needs a vendor and an edition")
    return item_text(
        {
            "name": f"{vendor} {edition}",
            "kind": "catalog",
            "language": "English",
            "format": FORMAT_VERSION,
            "vendor": vendor,
            "edition": edition,
            "pdf": pdf,
            "pages": pages,
        }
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


# Function `controller_templates()`:
def controller_templates(shop: Path) -> dict[str, Path]:
    """Return a shop's controller templates (#141).

    Arguments:
    * `shop` (`Path`): Its `shop.toml`.

    Returns:
    * (`dict[str, Path]`): Each template's file, by its name; a file
      that does not read, or is not a controller, is left out.
    """
    templates: dict[str, Path] = {}
    path: Path
    for path in sorted(
        (shop.parent / CONTROLLERS).glob("*/*.toml"), key=Path.as_posix
    ):
        if not is_item_file(path):
            continue
        try:
            with path.open("rb") as file:
                item: dict[str, object] = tomllib.load(file)
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if item.get("kind") == "controller" and "name" in item:
            templates[str(item["name"])] = path
    return templates


# Function `file_name()`:
def file_name(name: str) -> str:
    """Return the file an item of a name is kept in.

    Arguments:
    * `name` (`str`): E.g. "Shop lathe".

    Returns:
    * (`str`): E.g. `shop_lathe.toml`.
    """
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + ".toml"


# Function `outline_defaults()`:
def outline_defaults(outline: Path) -> dict[str, object]:
    """Return a kind's outline's defaults for the letters a tool keeps
    (those with a `key`), by letter.

    Arguments:
    * `outline` (`Path`): The kind's `KIND.outline.toml`.

    Returns:
    * (`dict[str, object]`): Each kept letter's default.

    Raises:
    * `ValueError`: When the outline can not be read.
    """
    try:
        drawing: dict[str, object] = tomllib.loads(
            outline.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(f"{outline}: {error}") from error
    letters: object = drawing.get("letters", {})
    values: dict[str, object] = {}
    if isinstance(letters, dict):
        for letter, entry in letters.items():
            if (
                isinstance(entry, dict)
                and "key" in entry
                and isinstance(entry.get("default"), str)
            ):
                values[str(letter)] = entry["default"]
    return values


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
    source: Path = shop_of(path).resolve()
    if path.name == SHOP_FILE and path.resolve().parent == source:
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


# Function `next_unique_id()`:
def next_unique_id(shop: Path) -> int:
    """Return a `unique_id` no tool in a shop has yet: one more than
    the largest.

    Arguments:
    * `shop` (`Path`): The shop's directory.

    Returns:
    * (`int`): The number.
    """
    largest: int = 0
    for path in (shop / "tools").rglob("*.toml"):
        try:
            data: dict[str, object] = tomllib.loads(
                path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            continue
        number: object = data.get("unique_id")
        if isinstance(number, int):
            largest = max(largest, number)
    return largest + 1


# Function `new_machine_text()`:
def new_machine_text(name: str, kind: str, template: dict[str, object]) -> str:
    """Write a new machine's file, with its own copy of a controller.

    Only what is known: its kind, its axes' letters, and a copy of the
    controller template, naming it (`template`, #141); the rest is left
    out, "not initialized yet" (#145).

    Arguments:
    * `name` (`str`): The machine's name (not empty).
    * `kind` (`str`): One of `NEW_MACHINE_KINDS`.
    * `template` (`dict[str, object]`): The controller template, as
      read.

    Returns:
    * (`str`): The file's text.

    Raises:
    * `ValueError`: If the name is empty or the kind unknown.
    """
    # The answers.
    if not name.strip():
        raise ValueError("the machine needs a name")
    if kind not in NEW_MACHINE_KINDS:
        raise ValueError(
            f"a new machine is one of {', '.join(NEW_MACHINE_KINDS)}"
        )

    # The machine's own controller: the template's, less its header.
    controller: dict[str, object] = {
        key: value
        for key, value in template.items()
        if key not in ("kind", "language", "format", "template")
    }
    controller["template"] = template.get("name", "")
    return item_text(
        {
            "name": " ".join(name.split()),
            "kind": "machine",
            "language": "English",
            "format": FORMAT_VERSION,
            "machine": kind,
            "axes": [{"letter": letter} for letter in NEW_AXES[kind]],
            "controller": controller,
        }
    )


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
    * `settings` (`Path | None`): The settings file that
      `open_shop()` remembers the shop in (#704); `None` (a test's)
      remembers nothing.
    * `shop_title` (`str`): The shop's name, or `NONE_NAME`.
    * `history` (`History`): The GUI's one History of changes, for
      [Undo] and [Redo] (`T.g~6` #G1).
    * `keep_layout` (`bool`): True to save the windows' layout in
      `~/.scraftcam/layouts/` (#186, #187); a GUI run's, never a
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
      settings, each its own root, in order (`T.g~6` #G2).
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
      (`~/.scraftcam/seen/` for a GUI run), `None` for memory only
      (tests, `--headless`).
    * `shop_root` (`Node | None`): The shop's tree, if any.
    * `tree_version` (`int`): Counts the times the trees were read,
      so windows rebuild their trees only when it changes.
    * `revealed` (`str`): The path last copied in, for the windows'
      trees to show (`T.d~8` #D15).
    * `reveal_version` (`int`): Counts the reveals, so each is shown
      once.
    * `tabs` (`Tabs`): Every window's tabs, kept to the rules of
      `overlay_tree_gui.tabs` (`T.g~6` #G11).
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
    settings: Path | None = field(init=False, default=None)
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
            self.say(f"No {SHOP_FILE} found here or above.", problem=True)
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
        * `SettingsError`: If the settings file can not be read.
        * `OSError`: If the settings file can not be written.
        """
        # The shop's file.
        file: Path = shop / SHOP_FILE if shop.is_dir() else shop
        if file.name != SHOP_FILE or not file.is_file():
            raise ValueError(f"no {SHOP_FILE} at {shop}")
        self.use_shop(file)

        # Remembered for the next start, unless it is a test's model.
        # and shown in the tree from now on (#G2).
        if remember and self.settings is not None:
            old: Settings = read_settings(self.settings)
            place: Path = file.parent.resolve()
            write_settings(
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
                self.settings,
            )
            self.reload_tree()
        return file.resolve()

    def copy_shop(self, name: str, *, shop: Path | None = None) -> Path:
        """Copy the shop shown into the user's shops, as `name`, and
        show the copy.

        [Copy Shop] (#709, #710): the copy leaves `.allow_edits` out
        (#717), takes `name` as its name, goes in `~/scraftcam/shops/`
        (`T.d~8` #L5, #d35a), and is remembered as the last.

        Arguments:
        * `name` (`str`): The copy's name, also its directory's.

        * `shop` (`Path | None`): The shop's `shop.toml`, `None` for
          the one shown first (#G2: the action's own shop).

        Returns:
        * (`Path`): The copy's `shop.toml`.

        Raises:
        * `ValueError`: With no shop, or a problem (`copy_problem()`).
        * `SettingsError`: If the settings file can not be read.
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
            ignore=shutil.ignore_patterns(ALLOW_EDITS),
        )
        file: Path = target / SHOP_FILE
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
        # The shop shown is gone (an [Undo]): the next listed, else
        # the library (#G2).
        if self.shop is not None and not self.shop.is_file():
            rest: list[Path] = self.listed_shops()
            self.shop = (rest[0] / SHOP_FILE if rest else LIBRARY).resolve()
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

        # The shops followed from URLs, already fetched (#G8).
        self.source_roots = []
        self.source_urls = {}
        for source in self.followed():
            cache: Path | None = sources.shop_in(
                sources.cache_of(source.url, self.sources_directory)
            )
            if cache is None or cache.resolve() in self.source_urls:
                continue
            root: Node = shop_tree(cache / SHOP_FILE, ShopRole.SOURCE)
            root.shown = f"{source.name} (source, read only)"
            self.source_urls[cache.resolve()] = source.url
            self.source_names[cache.resolve()] = source.name
            self.flag_fresh(root)
            self.source_roots.append(root)

        self.follow_notes_layers()

        # The library's New and Changed items (#G6).
        if self.library_root is not None:
            self.flag_fresh(self.library_root)
        elif self.shop_root is not None and self.shop == LIBRARY.resolve():
            self.flag_fresh(self.shop_root)

        # The other shops in the settings, each its own root (#G2).
        self.other_roots = [
            shop_tree(place / SHOP_FILE, ShopRole.HOME)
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
        use_library(roots.library)
        use_notes(
            None if self.settings is None else copies_home(self.settings),
            self.history,
            [
                root.path.parent
                for root in (self.shop_root, *self.other_roots)
                if root is not None
            ],
            self.settings,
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
        if self.settings is None:
            return
        home: Path = copies_home(self.settings)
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
        if self.settings is None:
            return []
        try:
            listed: tuple[Path, ...] = read_settings(self.settings).shops
        except SettingsError as error:
            self.messages.append(Message(str(error), True))
            return []
        library: Path = LIBRARY.parent.resolve()
        return [
            place.resolve()
            for place in listed
            if (place / SHOP_FILE).is_file() and place.resolve() != library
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
            if root is not None and not is_read_only(root.path)
        ]

    def checked_layers(self, home: Path) -> list[Layer]:
        """Return every layer the checker checks: one's own shops and
        notes (written), then the followed shops and notes and the
        package's (read only), each once.

        Arguments:
        * `home` (`Path`): The user's `~/scraftcam`.

        Returns:
        * (`list[Layer]`): The layers, highest first.
        """
        found: list[Layer] = [
            Layer(place.name, place, LayerKind.SHOP, writable=True)
            for place in self.own_places()
        ]
        # One's notes; not Internal, which the checker writes (#j51).
        found.append(
            Layer("notes", notes_file(home), LayerKind.NOTES, writable=True)
        )
        found += [
            Layer(
                self.source_names.get(root.path.parent.resolve(), "source"),
                root.path.parent,
                LayerKind.SHOP,
                writable=False,
            )
            for root in self.source_roots
        ]
        found += [
            Layer(name, tree, LayerKind.NOTES, writable=False)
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
        if self.settings is None:
            return []
        home: Path = copies_home(self.settings)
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
            Layer(name, tree, LayerKind.NOTES, writable=False)
            for name, tree in home_layers(home)
        ]
        layer: Layer
        for layer in layers:
            name: str = MINE if layer.name == "notes" else layer.name
            url: str = self.source_urls.get(layer.root.resolve(), "")
            color: str
            if layer.kind == LayerKind.NOTES and name in followed_names:
                color = color_of(name, followed_names.index(name))
            else:
                color = color_of(name, place)
                place += name not in FIXED_COLORS
            found.append(Switch(name, layer.kind, layer.root, color, url))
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
        if self.settings is None:
            return
        home: Path = copies_home(self.settings)
        if self.checker is None or self.checker.home != home:
            self.checker = Checker(home, application.current().checks())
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
            if path.name == SHOP_FILE or path.stem == path.parent.name:
                index.setdefault(path.parent, str(node.path))
        found: dict[str, list[Issue]] = {}
        place: Path
        issue: Issue
        for place, issue in self.issue_places:
            # An issue's mark only while its layer is on (`T.d~8` #j48).
            if not layer_shown(str(issue.severity)):
                continue
            where: Path
            for where in (place, *place.parents):
                if where in index:
                    found.setdefault(index[where], []).append(issue)
                    break
        return found

    def followed(self) -> list[sources.Source]:
        """Return the sources one's own shops follow, each once.

        Returns:
        * (`list[sources.Source]`): In the shops' order; a
          `sources.toml` that does not read is said, and skipped.
        """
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
        """Return the list of notes layers followed, at the notes
        tree's root (`T.d~8` #h80), if notes are kept.

        Returns:
        * (`Path | None`): `NOTES/_followed_notes.toml`, or `None`.
        """
        if self.settings is None:
            return None
        return notes_file(copies_home(self.settings)) / FOLLOWED_NOTES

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
        (a shop) or the notes tree's `_followed_notes.toml` (notes,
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
            about = "The notes layers you follow"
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
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(
                    sources.sources_text(
                        [*listed, sources.Source(name, url, (), kind)],
                        key,
                        about,
                    ),
                    encoding="utf-8",
                    newline="\n",
                )
        self.reload_tree()
        self.say(f"Following {name}.")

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
            lists.append((notes_list, "notes", "The notes layers you follow"))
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
                file.write_text(
                    sources.sources_text(kept, key, about),
                    encoding="utf-8",
                    newline="\n",
                )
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
        """Return what was seen of a shop, read again when kept in a
        file (an [Undo] may have changed it).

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
        if (
            kept is None
            or kept.file != file
            or (file is not None and file.is_file())
        ):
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
        example shop, scraftcam's notes.  A layer switched off is its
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
            None if self.settings is None else copies_home(self.settings)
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
        for name, tree in FOLLOWED[1:]:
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
        found.append(("guide", guide_node(roots.root_page, roots.documents)))
        library: Node | None = (
            self.shop_root if library_shown else self.library_root
        )
        if library is not None:
            library.shown = library.shown or "Example Shop"
            found.append((LIBRARY_LAYER, library))
        package_name: str
        package_tree: Path
        package_name, package_tree = FOLLOWED[0]
        found.append(
            (
                package_name,
                notes_layer_node(
                    f"{package_name} notes",
                    package_tree,
                    "The notes shipped with scraftcam.",
                ),
            )
        )
        layers: list[Node] = [
            layer_node(
                node,
                name,
                layer_types(name, node),
                switched_on=layer_shown(name),
                # A shop by its own name (`shop.toml`'s).
                title=node.name if node.path.name == SHOP_FILE else "",
            )
            for name, node in found
        ]
        first: Node | None = self.first_shop()
        return layers if first is None else [first, *layers]

    def private_notes(self) -> Node | None:
        """Return Private Notes' node: a child per page with one's own
        notes, orphans marked (`T.d~8` #i02); `None` without settings
        or with one's notes switched off.

        Returns:
        * (`Node | None`): The node.
        """
        if self.settings is None:
            return None
        home: Path = copies_home(self.settings)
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
        self.seen_of(shop_of(node.path)).look([node.path])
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
        place: Path = shop_of(path).resolve()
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
        place: Path = shop_of(path).resolve()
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
            by_shop.setdefault(shop_of(item.path), []).append(item.path)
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
            (place, copying.drop_problem(item, source, place))
            for place in self.shop_places()
            if place.resolve() != source.resolve()
        ]

    def copy_status(self, path: Path) -> tuple[str, bool]:
        """Return how a copied item stands, in plain words, and whether
        [Update] may be pressed (#G5, #983).

        Arguments:
        * `path` (`Path`): The item's `.toml`.

        Returns:
        * (`tuple[str, bool]`): The line for its panel ("" when it was
          not copied), and True when [Update] may be pressed.
        """
        # A copy of our pages (`T.d~8` #S2); a page outside every shop
        # (`docs/`) otherwise was never copied.
        state: copies.CopyState
        origin: copies.Origin | None
        place: Path = shop_of(path)
        if not path.resolve().is_relative_to(place.resolve()):
            return "", False
        state, origin = copying.item_state(path, place)
        if origin is None:
            return "", False
        source: str = origin.from_shop
        line: str
        match state:
            case copies.CopyState.NOT_COPIED:
                line = ""
            case copies.CopyState.SAME:
                line = f"Same as in {source} (copied {origin.date})."
            case copies.CopyState.UPDATE:
                line = f"{source} has a newer one: [Update] takes it."
            case copies.CopyState.EDITED:
                line = f"Edited here since copied from {source}; kept."
            case copies.CopyState.BOTH:
                line = f"Changed here and in {source}: never written over."
            case copies.CopyState.LOST:
                line = (
                    f"Its original in {source} ({origin.from_place}) is "
                    "not there any more."
                )
            case _:
                assert_never(state)
        return line, state == copies.CopyState.UPDATE

    def copy_comparison(
        self, path: Path
    ) -> tuple[list[tuple[str, str, bool]], bool]:
        """Return a copied item's file beside its original, when the
        original changed (#a33).

        Arguments:
        * `path` (`Path`): The item's `.toml`.

        Returns:
        * (`tuple[list[tuple[str, str, bool]], bool]`): The rows (none
          when there is nothing to compare), and True when it changed
          here too ([Take Theirs], [Keep Mine]).
        """
        place: Path = shop_of(path)
        state: copies.CopyState = copying.item_state(path, place)[0]
        if state not in (copies.CopyState.UPDATE, copies.CopyState.BOTH):
            return [], False
        pairs: list[tuple[Path, copies.Origin]] = copying.differing(
            path, place
        )
        if not pairs:
            return [], False
        file: Path
        origin: copies.Origin
        file, origin = pairs[0]
        there: Path = Path(origin.from_place) / origin.from_path
        try:
            rows: list[tuple[str, str, bool]] = copies.side_by_side(
                file.read_text(encoding="utf-8") if file.is_file() else "",
                there.read_text(encoding="utf-8"),
            )
        except (OSError, UnicodeDecodeError):
            rows = []
        return rows, state == copies.CopyState.BOTH

    def settle_copy(self, path: Path, *, theirs: bool) -> None:
        """Settle a copy changed both here and there ([Take Theirs] or
        [Keep Mine], #a33); [Undo] reverses either.

        Arguments:
        * `path` (`Path`): The item's `.toml`.
        * `theirs` (`bool`): True to take theirs, False to keep mine.
        """
        place: Path = shop_of(path)
        files: list[Path] = [
            file for file, _ in copying.differing(path, place)
        ]
        word: str = "took theirs for" if theirs else "kept mine for"
        with self.history.action(
            f"{word} {path.name.split('.')[0]}"
        ) as action:
            action.touch(*files, place / copies.COPIES)
            if theirs:
                copying.take_theirs(path, place)
            else:
                copying.keep_mine(path, place)
        self.reload_tree()

    def own_shop(self) -> Path | None:
        """Return the directory of the user's shop, if one is open.

        Returns:
        * (`Path | None`): it; `None` with no shop.
        """
        return None if self.shop is None else self.shop.parent

    def page_copy_problem(self, page: Path, name: str = "") -> str:
        """Return why [Copy to my shop] may not copy a page ("" when
        it may, `T.d~8` #c89a, #D16).

        Arguments:
        * `page` (`Path`): A page we ship.
        * `name` (`str`): The copy's name; "" copies the page alone.

        Returns:
        * (`str`): why not, for the greyed button's tooltip.
        """
        return doc_pages.copy_problem(page, self.own_shop(), name)

    def page_copy_name(self, page: Path, node: Path | None) -> str:
        """Return the name offered for a copy of a page's object: its
        own, or the next free one (#D16, #D17).

        Arguments:
        * `page` (`Path`): A page we ship.
        * `node` (`Path | None`): The tree node showing it.

        Returns:
        * (`str`): the name; "" for a page copied alone: one shown
          for a node of the user's own shop, or of no object.
        """
        shop: Path | None = self.own_shop()
        if shop is None:
            return ""
        if node is not None and node.resolve().is_relative_to(shop.resolve()):
            return ""
        return doc_pages.copy_name(page, shop)

    def copy_page(self, page: Path, name: str = "") -> None:
        """Copy a page we ship, with the object it belongs to, into the
        user's shop ([Copy to my shop], #c89a, #D17); [Undo] takes it
        away again, and the tree shows where it went (#D15).

        Arguments:
        * `page` (`Path`): The page, in `doc_pages.SHIPPED_SHOP`.
        * `name` (`str`): The copy's name; "" copies the page alone.
        """
        shop: Path | None = self.own_shop()
        if shop is None:
            self.say("No shop of your own is open.", problem=True)
            return
        targets: list[Path] = [
            target for _, target in doc_pages.copy_files(page, shop, name)
        ]
        # The page alone, or the object under its name.
        top: Path = targets[0]
        if name:
            top = doc_pages.copy_place(page, shop).parent.parent / name
        try:
            label: str = top.name if name else f"{top.parent.name}'s page"
            with self.history.action(f"copied {label}") as action:
                action.touch(
                    *targets,
                    *([top] if name else []),
                    shop / copies.COPIES,
                )
                doc_pages.copy_page(page, shop, name=name)
        except (OSError, ValueError) as error:
            self.say(f"Not copied: {error}", problem=True)
            return
        self.reload_tree()
        self.say(
            f"Copied to {top.relative_to(shop).as_posix()}: your shop's now, "
            "yours to change."
        )
        self.reveal(top if name else top.parent)

    def reveal(self, path: Path) -> None:
        """Have every window's tree show where something landed (#D15).

        Arguments:
        * `path` (`Path`): The file or directory.
        """
        self.revealed = str(path)
        self.reveal_version += 1
        self.changed()

    def update_copy(self, path: Path) -> None:
        """Take the newer files of a copied item ([Update], #G5); only
        those not changed here, and [Undo] puts them back.

        Arguments:
        * `path` (`Path`): The item's `.toml`.
        """
        place: Path = shop_of(path)
        with self.history.action(
            f"updated {path.name.split('.')[0]}"
        ) as action:
            action.touch(
                *copying.update_files(path, place), place / copies.COPIES
            )
            written: list[Path] = copying.update_item(path, place)
        self.reload_tree()
        self.say(
            f"Updated {', '.join(file.name for file in written)}."
            if written
            else f"{path.name} has nothing to update."
        )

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
        return copying.drop_problem(item, source, target)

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
        if target.name == FIRST_SHOP and not (target / SHOP_FILE).exists():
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
        title: str = copying.shop_title(target)
        copied: list[Path] = []
        with self.history.action(
            f"copied {len(paths)} items into {title}"
        ) as action:
            for path in paths:
                source, item = dropped(path)
                action.touch(
                    *copying.copy_targets(item, source, target),
                    target / copies.COPIES,
                )
            for path in paths:
                source, item = dropped(path)
                if copying.drop_problem(item, source, target):
                    continue  # Already here, the same.
                copied.extend(copying.copy_item(item, source, target))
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
        title: str = copying.shop_title(target)
        what: str = (
            copying.shop_title(source)
            if item == Path(".")
            else path.name.split(".")[0]
        )
        with self.history.action(f"copied {what} into {title}") as action:
            action.touch(
                *copying.copy_targets(item, source, target),
                target / copies.COPIES,
            )
            copied: list[Path] = copying.copy_item(item, source, target)
        self.reload_tree()
        names: str = (
            ", ".join(file.name for file in copied)
            if len(copied) <= COPIES_NAMED
            else f"{len(copied)} files"
        )
        self.say(f"Copied {names} into {title}.")

    def name_problem(self, name: str, place: Path | None = None) -> str:
        """Return why a shop may not have a name: another shop in the
        tree has it, case ignored (#a64); "" when it may.

        Arguments:
        * `name` (`str`): The name.
        * `place` (`Path | None`): The shop's own directory, left out
          (renaming a shop to its own name is fine).

        Returns:
        * (`str`): The reason, or "".
        """
        wanted: str = name.strip().casefold()
        for other in self.shop_places():
            if place is not None and other.resolve() == place.resolve():
                continue
            if copying.shop_title(other).casefold() == wanted:
                return f"a shop named {name.strip()} is already in the tree"
        return ""

    def add_shop(self, place: Path) -> None:
        """Add a shop that is there to the tree ([Add Shop], #G2),
        after the others; the first shop is shown first.

        Arguments:
        * `place` (`Path`): The shop's directory.

        Raises:
        * `ValueError`: If it has no `shop.toml`.
        * `SettingsError`: If the settings file can not be read.
        * `OSError`: If it can not be written.
        """
        file: Path = place / SHOP_FILE
        if not file.is_file():
            raise ValueError(f"no {SHOP_FILE} at {place}")
        clash: str = self.name_problem(copying.shop_title(place), place)
        if clash and place.resolve() not in self.shop_places():
            raise ValueError(clash)
        if self.settings is None or self.shop is None:
            self.open_shop(file)
            return
        old: Settings = read_settings(self.settings)
        resolved: Path = place.resolve()
        if resolved in (*old.shops, self.shop.parent):
            self.say(f"{place.name} is already in the tree.")
            return
        with self.history.action(f"added shop {place.name}") as action:
            action.touch(self.settings)
            write_settings(
                dataclasses.replace(old, shops=(*old.shops, resolved)),
                self.settings,
            )
        self.reload_tree()
        self.say(f"Added {place.name} to the tree.")

    def remove_shop(self, place: Path) -> None:
        """Take a shop out of the tree, leaving its files ([Remove from
        Tree], #G2); the History can bring it back.

        Arguments:
        * `place` (`Path`): The shop's directory.

        Raises:
        * `SettingsError`: If the settings file can not be read.
        * `OSError`: If it can not be written.
        """
        if self.settings is None:
            return
        old: Settings = read_settings(self.settings)
        kept: tuple[Path, ...] = tuple(
            listed
            for listed in old.shops
            if listed.resolve() != place.resolve()
        )
        with self.history.action(
            f"removed shop {place.name} from the tree"
        ) as action:
            action.touch(self.settings)
            write_settings(dataclasses.replace(old, shops=kept), self.settings)

        # The shop shown first goes: the next one listed, else the
        # library.
        if self.shop is not None and self.shop.parent == place.resolve():
            rest: list[Path] = self.listed_shops()
            self.use_shop(rest[0] / SHOP_FILE if rest else LIBRARY)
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
        * (`Path`): `~/scraftcam/shops/` (its home that of the
          settings file).

        Raises:
        * `ValueError`: With no settings file (no home for shops).
        * `OSError`: If it can not be made.
        """
        if self.settings is None:
            raise ValueError("there is no settings file, so no shops place")
        return make_shops_directory(self.settings).resolve()

    def first_shop(self) -> Node | None:
        """Return the empty shop shown until the user has one, its
        place `~/scraftcam/shops/Your_Shop_Please_Rename/` (`T.d~8`
        #S7, #h41); `None` once they have a shop (or no settings).

        Returns:
        * (`Node | None`): Its node, nothing under it.
        """
        if (
            self.settings is None
            or self.shop is None
            or self.shop.resolve() != LIBRARY.resolve()
        ):
            return None
        place: Path = shops_directory(self.settings) / FIRST_SHOP
        node: Node = Node(FIRST_SHOP, SHOP, place / SHOP_FILE)
        node.shown = f"{FIRST_SHOP} (drag things here)"
        node.about = (
            "Your shop, not made yet: drag things here from the "
            "other shops, and it is made, where you choose."
        )
        return node

    def new_shop(
        self, name: str, units: str, holder: Path | None = None
    ) -> Path:
        """Make an empty shop in `~/scraftcam/shops/` (`T.d~8` #L5),
        named `name`, and show it first,
        ready for items copied in ([Add Shop] with a new name, #G2;
        `T.d~8` #S11c, #964); [Undo] takes it away.

        Arguments:
        * `name` (`str`): The shop's name, also its directory's.
        * `units` (`str`): Its units, `"in"` or `"mm"`.
        * `holder` (`Path | None`): Where it goes; `None` for the
          user's shops (`~/scraftcam/shops/`).

        Returns:
        * (`Path`): Its `shop.toml`.

        Raises:
        * `ValueError`: On a problem with the place or the units.
        * `SettingsError`: If the settings file can not be read.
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
        if units not in UNITS:
            raise ValueError(f"units must be one of {', '.join(UNITS)}")

        # Its directories, and a `shop.toml` naming it.
        target: Path = holder / name
        file: Path = target / SHOP_FILE
        with self.history.action(f"made shop {name}") as action:
            # [Undo] takes the shop and its place in the settings away
            # (#G2).
            action.touch(target)
            if self.settings is not None:
                action.touch(self.settings)
            relative: str
            for relative, _ in SHOP_DIRECTORIES:
                (target / relative).mkdir(parents=True, exist_ok=True)
            file.write_text(
                f"name = {json.dumps(name)}\n"
                'kind = "shop"\n'
                'language = "English"\n'
                'format = "1.0"\n'
                f"units = {json.dumps(units)}\n",
                encoding="utf-8",
                newline="\n",
            )

            # Shown, and remembered as the last.
            self.open_shop(file)
        self.say(
            f"Made {target}.  Drag the library's items your shop has into it."
        )
        return file

    def new_tool_problem(self, outline: Path) -> str:
        """Return why [New] may not make a tool from a kind's outline
        ("" when it may, #G9, `T.d~8` #961).

        Arguments:
        * `outline` (`Path`): The kind's `KIND.outline.toml`.

        Returns:
        * (`str`): The reason, for [New]'s tooltip.
        """
        kind: str = outline.name.removesuffix(OUTLINE_SUFFIX)
        if is_read_only(outline):
            return (
                "This shop is read only: copy the outline into a shop of "
                "your own, then make tools there"
            )
        if not (outline.parent / f"{kind}{KIND_SUFFIX}").is_file():
            return f"There is no {kind}{KIND_SUFFIX} declaring the {kind} kind"
        return ""

    def new_tool(self, outline: Path) -> Path:
        """Make a tool of a kind from its outline's defaults ([New],
        #G9): named "New KIND", its letters' defaults, the next free
        `unique_id`; [Undo] takes it away.

        Arguments:
        * `outline` (`Path`): The kind's `KIND.outline.toml`.

        Returns:
        * (`Path`): The new tool's file.

        Raises:
        * `ValueError`: When it may not (`new_tool_problem()`).
        * `OSError`: When it can not be written.
        """
        problem: str = self.new_tool_problem(outline)
        if problem:
            raise ValueError(problem)
        kind: str = outline.name.removesuffix(OUTLINE_SUFFIX)

        # Its letters' defaults, under the keys the shop files use.
        values: dict[str, object] = outline_defaults(outline)

        # A name and file not yet used, the next free `unique_id`.
        shop: Path = shop_of(outline)
        name: str = f"New {kind.replace('_', ' ')}"
        tools: Path = outline.parent / INSTANCES
        path: Path = new_item_file(tools, file_name(name))
        number: int = 2
        while path.parent.exists():
            name = f"New {kind.replace('_', ' ')} {number}"
            path = new_item_file(tools, file_name(name))
            number += 1
        item: dict[str, object] = {
            "name": name,
            "kind": kind,
            "language": "English",
            "format": FORMAT_VERSION,
            "unique_id": next_unique_id(shop),
            **values,
        }
        with self.history.action(f"made {name}") as action:
            action.touch(path.parent)
            path.parent.mkdir(parents=True)
            path.write_text(
                item_file_text(item, path), encoding="utf-8", newline="\n"
            )
        self.created.add(str(path.resolve()))
        self.reload_tree()
        self.say(f"Made {path.name}: fill in its fields.")
        return path

    def new_machine(
        self,
        name: str,
        kind: str,
        template: str,
        *,
        shop: Path | None = None,
    ) -> Path:
        """Make a new machine from a controller template, and show it.

        Arguments:
        * `name` (`str`): The machine's name.
        * `kind` (`str`): One of `NEW_MACHINE_KINDS`.
        * `template` (`str`): The controller template's name.

        * `shop` (`Path | None`): The shop's `shop.toml`, `None` for
          the one shown first (#G2: the action's own shop).

        Returns:
        * (`Path`): The new machine's file.

        Raises:
        * `ValueError`: With no shop, a read only one, no such
          template, an answer not allowed, or a machine there already.
        * `OSError`: If it can not be written.
        """
        shop = self.shop if shop is None else shop
        if shop is None:
            raise ValueError("there is no shop")
        if is_read_only(shop):
            raise ValueError(READ_ONLY)
        templates: dict[str, Path] = controller_templates(shop)
        if template not in templates:
            raise ValueError(f'no controller template "{template}"')
        with templates[template].open("rb") as file:
            copied: dict[str, object] = tomllib.load(file)
        text: str = new_machine_text(name, kind, copied)
        directory: Path = shop.parent / MACHINES
        path: Path = new_item_file(directory, file_name(name))
        if path.parent.exists():
            raise ValueError(f"{path.parent} already exists")
        with self.history.action(f"made machine {name}") as action:
            action.touch(path.parent)
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        self.created.add(str(path.resolve()))
        self.reload_tree()
        self.say(f"Created {path}.")
        return path.resolve()

    # Three of its six arguments are keyword-only already.
    def new_catalog(  # pylint: disable=too-many-arguments
        self,
        vendor: str,
        edition: str,
        pdf: Path,
        *,
        link: bool,
        pages: int,
        shop: Path | None = None,
    ) -> Path:
        """Make a new catalog, its PDF copied or linked into `pages/`.

        Arguments:
        * `vendor` (`str`): Who publishes it.
        * `edition` (`str`): Which edition.
        * `pdf` (`Path`): The catalog's PDF.
        * `link` (`bool`): True to link to the PDF, False to copy it.
        * `pages` (`int`): How many pages it has (`pdf_pages()`).

        * `shop` (`Path | None`): The shop's `shop.toml`, `None` for
          the one shown first (#G2: the action's own shop).

        Returns:
        * (`Path`): The new `catalog.toml`.

        Raises:
        * `ValueError`: With no shop, a read only one, an empty
          answer, no such PDF, or a catalog there already.
        * `OSError`: If it can not be written.
        """
        shop = self.shop if shop is None else shop
        if shop is None:
            raise ValueError("there is no shop")
        if is_read_only(shop):
            raise ValueError(READ_ONLY)
        if not pdf.is_file():
            raise ValueError(f"{pdf} is not a file")
        text: str = new_catalog_text(vendor, edition, pdf.name, pages)
        directory: Path = (
            shop.parent
            / CATALOGS
            / Path(file_name(vendor)).stem
            / Path(file_name(edition)).stem
        )
        path: Path = directory / CATALOG
        if path.exists():
            raise ValueError(f"{path} already exists")
        with self.history.action(
            f"made catalog {directory.parent.name} {directory.name}"
        ) as action:
            action.touch(directory)
            (directory / CATALOG_PAGES).mkdir(parents=True, exist_ok=True)
            placed: Path = directory / CATALOG_PAGES / pdf.name
            if link:
                placed.symlink_to(pdf.resolve())
            else:
                shutil.copyfile(pdf, placed)
            path.write_text(text, encoding="utf-8", newline="\n")
        self.created.add(str(path.resolve()))
        self.reload_tree()
        self.say(f"Created {path}.")
        return path.resolve()

    def keep_history(self, directory: Path) -> None:
        """Read the History kept from the last run, and keep it from now
        on (#991): a GUI run's, never a test's or `--headless`.

        Arguments:
        * `directory` (`Path`): Where it is kept
          (`~/.scraftcam/history/`).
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
        * (`str`): "scraftcam: SHOP (DESIGN)".
        """
        return f"scraftcam: {self.shop_title} ({self.design_title()})"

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


# Function `layer_types()`:
def layer_types(name: str, node: Node) -> list[str]:
    """Return the types of a layer's first nodes, for its label
    (`T.d~8` #j50): a shop's layer is its shop, the Guide pages, every
    other layer notes.

    Arguments:
    * `name` (`str`): The layer's name.
    * `node` (`Node`): Its top node.

    Returns:
    * (`list[str]`): The types, in order.
    """
    if node.path.name == SHOP_FILE:
        return [SHOP.value]
    if name == "guide":
        return ["pages"]
    return [LayerKind.NOTES.value]
