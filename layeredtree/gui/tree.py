"""The GUI's tree: the shop's and the design's files, with no Qt in it.

One tree with two roots (`T.g~6` #121):

* The shop: its directory, `shop.toml` being the root itself.  Each
  directory below is a branch, and each `.toml` file one item (#19),
  shown by its `name` (else its file name) and "(file)"; S3 brings
  the real kinds (#119).  A tool is shown by its function and sizes,
  e.g. "End mill (1/2in 2-flute HSS)", and its directory's files sort
  by function, then size (#21).
* The design: a Python file, with the `.py` files and packages in its
  directory and below; or a package directory, with what is in it.
  A file with a top level `main()` is "(design)", any other
  "(python)" (#120).  Files are parsed, never imported, so none of
  the user's code runs.  At most `DESIGN_LIMIT` items (#126).

A file that does not read cleanly stays in the tree as "(error)",
with the problem and its line (#125).  Directories come first, then
files, each alphabetical (files by what they show), ignoring case
(#127).  Hidden directories
and `__pycache__` are skipped.
"""

import ast
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Final, assert_never

from .. import application, books, identity
from ..dir_order import first_names, ordered
from ..doc_check import CONTENTS
from ..drawing.diagram_file import DIAGRAMS, is_diagram
from ..filters import Catalog, Filter, View, shipped_page
from ..filters import Kind as FileKind
from ..layers import SOURCE_FILE
from ..schema import SCHEMA_FILE, Facts, facts, front_page
from ..seen import Fresh

# How wide a tooltip's lines are (characters).
ABOUT_WIDTH: int = 60

# The most items the design tree shows (#126).
DESIGN_LIMIT: int = 100


# Class `Kind`:
class Kind(StrEnum):
    """The kinds of items, one per member.

    An enumeration, so that `match node.kind:` ending in
    `assert_never()` lets `mypy` name every place a new kind is
    missed (`T.toasl~6.8` #761).  Its values are the words the tree
    shows, "NAME (KIND)".

    Attributes:
    * `SHOP`: The shop itself (`shop.toml`).
    * `DIRECTORY`: A directory.
    * `FILE`: A shop's `.toml` item.
    * `DESIGN`: A Python file with `main()`.
    * `PYTHON`: Another Python file.
    * `PACKAGE`: A Python package.
    * `ERROR`: A file that does not read cleanly.
    * `OUTLINE`: A kind's outline file, opened in the outline editor
      (`T.toasl~6.8` #615, #730).
    * `ASSEMBLY`: An assembly file, its parts and [Solid]
      (`T.sa~6.11` #S6).
    * `DOCUMENT`: A Markdown document, shown in the documents'
      viewer (`T.d~8` #S8, #934).
    * `BOOK`: A book: its `SUMMARY.md`, its chapters under it
      (`T.d~8` #S9, #954).
    * `HIDDEN`: The items hidden in a directory of a shop one copies
      from, gathered at its end (#G7, `T.d~8` #a30).
    * `ROOT`: The one root, everything under it (`T.d~8` #a53).
    * `OTHER`: Any other file in a shop (an `.svg`, an `.html`, a
      `.kind.toml`, an `_order.toml`), shown as it is: the tree is
      the files one to one (`T.d~8` #i99).
    * `RULE`: A line between the top sections (Layers, Filters,
      Designs), not an item: nothing to select (`T.d~8` #j55).
    """

    SHOP = "shop"
    DIRECTORY = "directory"
    FILE = "file"
    DESIGN = "design"
    PYTHON = "python"
    PACKAGE = "package"
    ERROR = "error"
    OUTLINE = "outline"
    ASSEMBLY = "assembly"
    DOCUMENT = "document"
    BOOK = "book"
    HIDDEN = "hidden"
    ROOT = "root"
    OTHER = "other"
    RULE = "rule"


# The kinds by their old names, as most code tests them.
SHOP: Final = Kind.SHOP
DIRECTORY: Final = Kind.DIRECTORY
FILE: Final = Kind.FILE
DESIGN: Final = Kind.DESIGN
PYTHON: Final = Kind.PYTHON
PACKAGE: Final = Kind.PACKAGE
ERROR: Final = Kind.ERROR
OUTLINE: Final = Kind.OUTLINE
ASSEMBLY: Final = Kind.ASSEMBLY
DOCUMENT: Final = Kind.DOCUMENT
BOOK: Final = Kind.BOOK
HIDDEN: Final = Kind.HIDDEN
ROOT: Final = Kind.ROOT
OTHER: Final = Kind.OTHER

# Directories never shown.
SKIPPED: tuple[str, ...] = ("__pycache__",)


# Class `Node`:
# Each attribute is one fact it holds; grouping them would not read better.
@dataclass(slots=True)
class Node:  # pylint: disable=too-many-instance-attributes
    """One item of the tree.

    Attributes:
    * `name` (`str`): What the tree shows, before its kind.
    * `kind` (`Kind`): What it is.
    * `path` (`Path`): Its file or directory.
    * `error` (`str`): Why it does not read cleanly, or "".
    * `children` (`list[Node]`): The items under it.
    * `about` (`str`): What it is, for its tooltip (#80), or "".
    * `order` (`tuple[str, float]`): Where it sorts among its
      directory's files: by `name`, or a tool's by function, then
      size (#21).
    * `shown` (`str`): What the tree shows in place of "NAME (KIND)",
      or "" (a tool's label already says what it is).
    * `fresh` (`Fresh`): Whether it is New or Changed to the person
      looking, in a shop they copy from (#G6).
    * `page` (`Path | None`): Its page, for an item whose path is no
      file's (the root, Shops; `T.d~8` #L6), else `None`.
    * `tool` (`bool`): Whether it is a tool, which keeps `order`
      even when its directory's `_order.toml` names it (`T.d~8`
      #c83a).
    * `layer` (`str`): The layer it comes from, when not one's own: it
      shows grey, read only (`T.d~8` #i17); `""` for one's own.
    * `switch` (`str`): For a layer's top node, the layer's name: the
      node has a checkbox showing it (`T.d~8` #i49, #i58); `""` for
      every other node.
    * `view_name` (`str`): For a node under Views with a box (a
      view, a filter, a mark), its name (`T.g~6` #S5); `""` for every
      other node.
    * `view_on` (`bool`): For such a node, whether its box is ticked.
    * `box` (`str`): For such a node, what its box switches (a
      `Box`); `""` for every other node.
    * `fresh_hidden` (`list[Fresh]`): The New or Changed marks of the
      nodes a filter hides whose nearest shown ancestor this is,
      counted on it (`T.d~8` #j14, #j18).
    * `word` (`str`): The word in "NAME (WORD)" its schema gives (its
      label, else a file's role, `T.g~6` #S4); "" for the kind's.

    Constructor:
    * `Node(name, kind, path, error)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    kind: Kind = field(init=True)
    path: Path = field(init=True)
    error: str = field(init=True, default="")

    # Remaining attributes (alphabetized):
    about: str = field(init=False, default="")
    children: list["Node"] = field(init=False, default_factory=list)
    view_name: str = field(init=False, default="")
    view_on: bool = field(init=False, default=False)
    box: str = field(init=False, default="")
    fresh: Fresh = field(init=False, default=Fresh.SEEN)
    fresh_hidden: list[Fresh] = field(init=False, default_factory=list)
    layer: str = field(init=False, default="")
    order: tuple[str, float] = field(init=False, default=("", 0.0))
    page: Path | None = field(init=False, default=None)
    shown: str = field(init=False, default="")
    switch: str = field(init=False, default="")
    tool: bool = field(init=False, default=False)
    word: str = field(init=False, default="")

    def __post_init__(self) -> None:
        """Sort by name, until told otherwise."""
        self.order = (self.name.lower(), 0.0)

    def label(self) -> str:
        """Return what the tree shows (#73).

        Returns:
        * (`str`): "NAME (WORD)", or `shown`: WORD its schema's
          (`word`, `T.g~6` #S4), else its kind; a directory, the
          shop's root included, is "(directory)", or "(folder)" on
          Windows (#147), "(empty directory)" when nothing under it
          is shown (#a58).
        """
        if self.kind == Kind.RULE:
            return ""  # A line between sections, no words (#j55).
        if self.path == TREE_PATH:
            return self.shown  # Its counts are its own (#m08).
        kind: str = self.word or self.kind.value
        if self.kind in (SHOP, DIRECTORY) and not self.word:
            kind = "folder" if sys.platform == "win32" else "directory"

        # A directory with nothing the tree shows says so (#a58).
        if self.kind == DIRECTORY and not self.children:
            kind = f"empty {kind}"
        text: str = self.shown or f"{self.name} ({kind})"

        # New or Changed: its mark is the "New and Changed" view's
        # (`T.g~6` #S7; #997); a branch says how many under it are
        # (#G6).
        if self.children or self.fresh_hidden:
            new: int = self.fresh_count(Fresh.NEW)
            changed: int = self.fresh_count(Fresh.CHANGED)
            counts: list[str] = [
                f"{count} {word}"
                for count, word in ((new, "new"), (changed, "changed"))
                if count
            ]
            if counts:
                text = f"{text} ({', '.join(counts)})"
        return text

    def fresh_count(self, fresh: Fresh | None = None) -> int:
        """Return how many items under this one are New or Changed.

        Arguments:
        * `fresh` (`Fresh | None`): Only those New, or only those
          Changed; `None` for both.

        Returns:
        * (`int`): The count, this one left out; none under the
          hidden items (#G7).
        """
        if self.kind == HIDDEN:
            return 0
        return sum(
            (
                child.fresh != Fresh.SEEN
                if fresh is None
                else child.fresh == fresh
            )
            + child.fresh_count(fresh)
            for child in self.children
        ) + sum(
            # Those of hidden nodes, counted here (`T.d~8` #j18).
            1
            for each in self.fresh_hidden
            if (each == fresh if fresh is not None else each != Fresh.SEEN)
        )

    def walk(self) -> list["Node"]:
        """Return this item and every item under it, in the tree's
        order.

        Returns:
        * (`list[Node]`): Depth first, this one first.
        """
        found: list[Node] = [self]
        for child in self.children:
            found.extend(child.walk())
        return found

    def count(self) -> int:
        """Return how many items this is, with all under it.

        Returns:
        * (`int`): 1 plus the count of each child.
        """
        return 1 + sum(child.count() for child in self.children)


# Function `toml_problem()`:
def toml_problem(path: Path) -> str:
    """Say why a TOML file does not read cleanly.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): E.g. "syntax error: Invalid value (at line 2,
      column 8)", or "" when it reads cleanly.
    """
    try:
        with path.open("rb") as file:
            tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        return f"syntax error: {error}"
    except OSError as error:
        return f"can not be read: {error}"
    return ""


# Function `python_module()`:
def python_module(path: Path) -> tuple[ast.Module | None, str]:
    """Parse a Python file, without running it.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`tuple[ast.Module | None, str]`): Its tree and "", or None and
      e.g. "syntax error at line 3: invalid syntax".
    """
    try:
        source: str = path.read_text(encoding="utf-8")
        return ast.parse(source, filename=str(path)), ""
    except SyntaxError as error:
        return None, f"syntax error at line {error.lineno}: {error.msg}"
    except (OSError, UnicodeDecodeError, ValueError) as error:
        return None, f"can not be read: {error}"


# Function `has_main()`:
def has_main(module: ast.Module) -> bool:
    """Tell whether a module defines `main()` at its top level.

    Arguments:
    * `module` (`ast.Module`): The parsed module.

    Returns:
    * (`bool`): True when it does.
    """
    return any(
        isinstance(statement, ast.FunctionDef) and statement.name == "main"
        for statement in module.body
    )


# Function `docstring()`:
def docstring(path: Path) -> str:
    """Return a Python file's or package's top docstring (#74).

    Arguments:
    * `path` (`Path`): A `.py` file, or a package directory (its
      `__init__.py`).

    Returns:
    * (`str`): The docstring, "(no docstring)", or the problem.
    """
    if path.is_dir():
        path = path / "__init__.py"
    module: ast.Module | None
    problem: str
    module, problem = python_module(path)
    if module is None:
        return problem
    return ast.get_docstring(module) or "(no docstring)"


# Function `shown()`:
def shown(path: Path) -> bool:
    """Tell whether a directory entry belongs in the tree at all.

    Arguments:
    * `path` (`Path`): The entry.

    Returns:
    * (`bool`): False for hidden entries and `SKIPPED` directories.
    """
    return not path.name.startswith(".") and path.name not in SKIPPED


# Function `entries()`:
def entries(directory: Path) -> list[Path]:
    """List a directory in the documents' order (`T.d~8` #c70).

    Arguments:
    * `directory` (`Path`): The directory.

    Returns:
    * (`list[Path]`): Its shown entries: those its `_order.toml`
      names first, then directories, then files, each alphabetical,
      ignoring case (#127, `dir_order`); empty if it can not be
      read.
    """
    try:
        return [path for path in ordered(directory).entries if shown(path)]
    except OSError:
        return []


# Function `document_node()`:
def document_node(path: Path) -> Node:
    """Make a Markdown document's item (`T.d~8` #S8, #934).

    Arguments:
    * `path` (`Path`): The `.md` file.

    Returns:
    * (`Node`): Its item, sorted by its file's name.
    """
    node: Node = Node(path.stem, DOCUMENT, path)
    node.order = (path.name.lower(), 0.0)
    return node


# Function `other_node()`:
def other_node(path: Path) -> Node:
    """Make the item of a file that is no shop item, document or
    outline (`T.d~8` #i99): shown by its file name.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`Node`): Its item, sorted by its file's name.
    """
    node: Node = Node(path.name, OTHER, path)
    node.order = (path.name.lower(), 0.0)
    return node


# Function `book_node()`:
def book_node(contents: Path) -> Node:
    """Make a book's item, its chapters under it (`T.d~8` #S9).

    Arguments:
    * `contents` (`Path`): The book's `SUMMARY.md`.

    Returns:
    * (`Node`): Its item, shown by the book's title.
    """
    node: Node = Node(contents.parent.name, BOOK, contents)
    node.shown = books.title(contents)
    node.order = (node.shown.lower(), 0.0)
    node.children = [
        chapter_node(chapter) for chapter in books.chapters(contents)
    ]
    return node


# Function `chapter_node()`:
def chapter_node(chapter: books.Chapter) -> Node:
    """Make a book chapter's item, the chapters nested under it under
    it (`T.d~8` #S9).

    Arguments:
    * `chapter` (`books.Chapter`): The chapter.

    Returns:
    * (`Node`): Its item, shown by the title the contents give it; a
      chapter that is a book of its own is that book's item.
    """
    if chapter.path.name == CONTENTS:
        return book_node(chapter.path)
    node: Node = document_node(chapter.path)
    node.shown = chapter.title
    node.children = [chapter_node(child) for child in chapter.children]
    return node


# Function `shop_relative()`:
def shop_relative(path: Path) -> str:
    """Return a shop file's path from its shop's top, for tooltips.

    Arguments:
    * `path` (`Path`): A file or directory in a shop.

    Returns:
    * (`str`): Such as `tools/drill/drill.mechdraw.toml`; the whole
      path when no `shop.toml` is above it.
    """
    top: Path | None = application.root_above(path)
    return str(path) if top is None else path.relative_to(top).as_posix()


# Function `toml_node()`:
def toml_node(path: Path) -> Node:
    """Make a shop file's item: its `name`, else its file name.

    A tool is shown by its function and sizes (`shops.tool_label()`,
    #21), and sorts by them.

    Arguments:
    * `path` (`Path`): A `.toml` file.

    Returns:
    * (`Node`): A `FILE`, or an `ERROR` saying why.
    """
    problem: str = toml_problem(path)
    if problem:
        return Node(path.name, ERROR, path, problem)
    with path.open("rb") as file:
        item: dict[str, object] = tomllib.load(file)
    name: object = item.get("name", "")
    node: Node = Node(
        (
            " ".join(name.split())
            if isinstance(name, str) and name.strip()
            else path.stem
        ),
        FILE,
        path,
    )
    return node


# Function `edit_path()`:
def edit_path(node: Node) -> Path | None:
    """Return the file [Edit] opens for an item, if any (#122).

    Python files, a package's `__init__.py`, a shop item's `.toml`
    (#148), and any file that does not read cleanly (it must be fixed
    by hand, #18).

    Arguments:
    * `node` (`Node`): The item.

    Returns:
    * (`Path | None`): The file, or None when there is none to edit.
    """
    if node.kind in (DESIGN, PYTHON) or (
        node.kind in (ERROR, SHOP, FILE, OUTLINE) and node.path.is_file()
    ):
        return node.path
    init: Path = node.path / "__init__.py"
    if node.kind == PACKAGE and init.is_file():
        return init
    return None


# A directory's own page (`T.d~8` #L3).
README: str = "README.md"

# The Guide's top node (it was the one root's, `T.d~8` #a53, #i23),
# the holder of the top nodes (never shown, #i03) and Private Notes'
# node (#i02), by paths that are no file's.
ROOT_PATH: Path = Path(f"/({identity.current().name})")
TOP_PATH: Path = Path("/(top)")
NOTES_PATH: Path = Path("/(private notes)")
VIEWS_PATH: Path = Path("/(views)")
MARKS_PATH: Path = VIEWS_PATH / "(marks)"
IMPORTANT_PATH: Path = VIEWS_PATH / "(important)"


class Box(StrEnum):
    """What a box under Views switches (`T.g~6` #S5).

    Attributes:
    * `VIEW`: Which view is active: one click chooses it.
    * `FILTER`: Whether one of the active view's filters runs, in
      this window.
    * `MARK`: Whether a mark is on.
    * `IMPORTANT`: Whether nodes with Important issues are always
      shown (#k35).
    """

    VIEW = "view"
    FILTER = "filter"
    MARK = "mark"
    IMPORTANT = "important"


# The top sections (`T.d~8` #j54-#j57; `T.g~6` #m06-#m10): Layers,
# a switch per layer; Tree, the enabled layers' content; Designs,
# holding each open design; the lines between them.
LAYERS_PATH: Path = Path("/(sources)")
TREE_PATH: Path = Path("/(tree)")
DESIGNS_PATH: Path = Path("/(designs)")
RULE_PATH: Path = Path("/(rule)")


# Function `switches_node()`:
def switches_node(layers: list[Node], enabled: list[bool]) -> Node:
    """Return the "Sources" top node, `Sources (N of M enabled)`: a row
    per source with its box and its label, nothing under them (`T.g~6`
    #m06, #m10; the layers' content is under Tree).

    Arguments:
    * `layers` (`list[Node]`): The layers' top nodes, in order.
    * `enabled` (`list[bool]`): Whether each is switched on.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node("Sources", DIRECTORY, LAYERS_PATH)
    node.shown = f"Sources ({sum(enabled)} of {len(layers)} enabled)"
    node.about = (
        "Every source, each with its box: your shops and notes, and "
        "those followed.  What the enabled ones hold is under Tree."
    )
    layer: Node
    for layer in layers:
        row: Node = Node(
            layer.name, Kind.OTHER, LAYERS_PATH / (layer.switch or layer.name)
        )
        row.shown = layer.shown
        row.switch = layer.switch
        row.about = layer.about
        row.layer = layer.layer
        node.children.append(row)
    return node


# Function `tree_label()`:
def tree_label(modified: int, visible: int, total: int) -> str:
    """Return the "Tree" top node's label (`T.g~6` #m07, #m08).

    Arguments:
    * `modified` (`int`): How many nodes under it are New or Changed.
    * `visible` (`int`): How many of its lines are shown.
    * `total` (`int`): How many nodes the active view lets it show.

    Returns:
    * (`str`): `Tree (root) (M modified; V visible; T total)`.
    """
    return (
        f"Tree (root) ({modified} modified; {visible} visible; {total} total)"
    )


# Function `tree_node()`:
def tree_node(layers: list[Node]) -> Node:
    """Return the "Tree" top node, holding the enabled layers' top
    nodes, each its own, never mixed (`T.g~6` #m06a, `T.d~8` #j45).
    Its label's visible count is the tree view's to fill in
    (`TreeView.count_tree()`); here it is 0.

    Arguments:
    * `layers` (`list[Node]`): The enabled layers' top nodes, in
      order.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node("Tree", DIRECTORY, TREE_PATH)
    node.children = layers
    node.shown = tree_label(node.fresh_count(), 0, tree_total(node))
    node.about = (
        "What the enabled sources hold, as the active view shows it: "
        "modified is New or Changed, visible the lines shown, total "
        "every node the view shows with all opened."
    )
    return node


# Function `tree_total()`:
def tree_total(node: Node) -> int:
    """Return how many nodes are under a node, at any depth: what the
    active view would show with every node opened (`T.g~6` #m07).

    Arguments:
    * `node` (`Node`): The node (the Tree's, its own not counted).

    Returns:
    * (`int`): The count.
    """
    return sum(1 + tree_total(child) for child in node.children)


# Function `designs_node()`:
def designs_node(designs: list[Node]) -> Node:
    """Return the "Designs" top node, holding each open design;
    `Designs (none)` with none (`T.d~8` #j56).

    Arguments:
    * `designs` (`list[Node]`): The open designs' roots.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node("Designs", DIRECTORY, DESIGNS_PATH)
    node.shown = "Designs (designs)" if designs else "Designs (none)"
    node.about = "The designs open: Python files that make parts."
    node.children = designs
    return node


# Function `rule_node()`:
def rule_node(number: int) -> Node:
    """Return a line between two top sections (`T.d~8` #j55).

    Arguments:
    * `number` (`int`): Which line, from 1 (each has its own path).

    Returns:
    * (`Node`): The node, of kind `RULE`.
    """
    return Node("", Kind.RULE, RULE_PATH / str(number))


# Function `whole_tree()`:
def whole_tree(layers: list[Node], design: Node | None) -> Node:
    """Return the holder of the top nodes (`T.d~8` #i49-#i55): every
    layer's node, in order, each with its box, then the design when
    there is one.  The holder is never shown.

    Arguments:
    * `layers` (`list[Node]`): The layers' top nodes, in order.
    * `design` (`Node | None`): The design's root, if any.

    Returns:
    * (`Node`): The holder.
    """
    top: Node = Node("(top)", DIRECTORY, TOP_PATH)
    top.children.extend(layers)
    if design is not None:
        top.children.append(design)
    return top


# Function `boxed()`:
def boxed(name: str, path: Path, box: Box, on: bool, about: str) -> Node:
    """Return a node under Views with a box (`T.g~6` #S5).

    Arguments:
    * `name` (`str`): What it is called, and its box's name.
    * `path` (`Path`): Its file (a view's, a filter's, a mark's), or
      a path that is no file's.
    * `box` (`Box`): What its box switches.
    * `on` (`bool`): Whether its box is ticked.
    * `about` (`str`): Its tooltip.

    Returns:
    * (`Node`): The node; its page is its directory's `README.md` when
      it has a directory of its own.
    """
    node: Node = Node(name, OTHER, path)
    node.shown = name
    node.about = about
    node.view_name = name
    node.view_on = on
    node.box = str(box)
    if path.name.startswith(path.parent.name + "."):
        node.page = path.parent / README  # Its own directory.
    return node


# Function `filter_node()`:
def filter_node(each: Filter, on: bool, idle: bool) -> Node:
    """Return one of the active view's filters, with its box.

    Arguments:
    * `each` (`Filter`): The filter.
    * `on` (`bool`): Whether it runs, in this window.
    * `idle` (`bool`): Whether it runs and picked no node in the
      shops shown (#k50): its label says so.

    Returns:
    * (`Node`): The node.
    """
    node: Node = boxed(
        each.name,
        each.path,
        Box.FILTER,
        on,
        f"{each.verb.capitalize()}: {each.description}",
    )
    if idle:
        node.shown = f"{each.name} (picks nothing here)"
        node.about += (
            "\n\nIt picks no node in the shops shown: perhaps it picks "
            "only what a shop of yours will hold."
        )
    return node


# Function `views_node()`:
def views_node(
    catalog: Catalog,
    *,
    active: str,
    filters: list[tuple[Filter, bool, bool]],
    marks_on: set[str],
    important: bool,
) -> Node:
    """Return the "Views" top node, `Views (NAME)` (`T.g~6` #S5,
    #k57): a child per view, the active one's box ticked and its
    filters under it, each with its box, in this window's order; then
    "Marks", a box per mark (#k59); then the switch showing the nodes
    with Important issues always (#k35).

    Arguments:
    * `catalog` (`Catalog`): Every view, filter and mark.
    * `active` (`str`): The active view's name.
    * `filters` (`list[tuple[Filter, bool, bool]]`): The active
      view's filters, in this window's order, each with whether it
      runs, and whether it runs and picked no node in the shops shown
      (#k50).
    * `marks_on` (`set[str]`): The marks on.
    * `important` (`bool`): Whether nodes with Important issues are
      always shown.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node("Views", DIRECTORY, VIEWS_PATH)
    node.shown = f"Views ({active})"
    node.page = shipped_page(FileKind.VIEWS)
    node.about = (
        "Click a view to see the tree its way, in this window.  Under "
        "the active view, untick a filter to leave it out, or drag it "
        "onto another to run it just before that one."
    )
    view: View
    for view in catalog.views:
        child: Node = boxed(
            view.name,
            view.path,
            Box.VIEW,
            view.name == active,
            view.description,
        )
        if view.name == active:
            child.children = [
                filter_node(each, on, idle) for each, on, idle in filters
            ]
        node.children.append(child)

    # The marks, and the Important issues' switch.
    marks: Node = Node("Marks", DIRECTORY, MARKS_PATH)
    on_count: int = sum(each.name in marks_on for each in catalog.marks)
    marks.shown = f"Marks ({on_count} of {len(catalog.marks)} on)"
    marks.page = shipped_page(FileKind.MARKS)
    marks.about = "Tick a mark to see the nodes it picks, whatever the view."
    marks.children = [
        boxed(
            each.name,
            each.picks.path,
            Box.MARK,
            each.name in marks_on,
            each.picks.description,
        )
        for each in catalog.marks
    ]
    node.children.append(marks)
    node.children.append(
        boxed(
            "Always show Important issues",
            IMPORTANT_PATH,
            Box.IMPORTANT,
            important,
            "Ticked, a node with an Important issue is shown, with the "
            "way to it, whatever the view hides.",
        )
    )
    return node


# Function `carry_fresh()`:
def carry_fresh(
    whole: Node, filtered: Node, marks_to: dict[Path, Path]
) -> None:
    """Count the New or Changed marks of the nodes a filter hides on
    their nearest shown ancestors (`T.d~8` #j14, #j18).

    Arguments:
    * `whole` (`Node`): The tree before filtering.
    * `filtered` (`Node`): Its filtered copy; changed.
    * `marks_to` (`dict[Path, Path]`): Each hidden node's nearest
      shown ancestor (`filters.Filtered.marks_to`).
    """
    # The shown nodes by path; each list made anew, never the one a
    # copied node shares with the tree before filtering.
    by_path: dict[Path, Node] = {}
    waiting: list[Node] = [filtered]
    while waiting:
        node: Node = waiting.pop()
        node.fresh_hidden = []
        by_path[node.path] = node
        waiting.extend(node.children)
    waiting = [whole]
    while waiting:
        hidden: Node = waiting.pop()
        waiting.extend(hidden.children)
        target: Path | None = marks_to.get(hidden.path)
        if target is None or hidden.fresh == Fresh.SEEN:
            continue
        holder: Node | None = by_path.get(target)
        if holder is not None:
            holder.fresh_hidden.append(hidden.fresh)


# Function `guide_node()`:
def guide_node(
    root_page: Path | None = None, documents: Path | None = None
) -> Node:
    """Return the Guide's node: its page the Guide's front page, its
    pages under it (`T.d~8` #i23).

    Arguments:
    * `root_page` (`Path | None`): The Guide's front page; `None`
      for the package's (`books.ROOT_PAGE`, read when called: tests
      move it).  The page the Guide's schema names (`front`) comes
      first (`T.ge~4` #o23a).
    * `documents` (`Path | None`): The Guide's directory; `None` for
      the package's (`books.DOCS`).

    Returns:
    * (`Node`): The node.
    """
    where: Path = books.DOCS if documents is None else documents
    page: Path = front_page(where) or (
        books.ROOT_PAGE if root_page is None else root_page
    )
    book: Node = Node("Guide", ROOT, ROOT_PATH)
    book.shown = "Guide"
    book.about = f"How {identity.current().name} works, and its examples."
    book.page = page if page.is_file() else None
    if (where / README).is_file():
        book.children.extend(pages_node(where).children)
    return book


class LayerState(StrEnum):
    """Why a layer's top node shows nothing under it, said in its
    label (`T.d~8` #j62, #j63: the tree has no surprises).

    Attributes:
    * `OFF`: Its box is unticked.
    * `EMPTY`: It holds nothing yet.
    * `FILTERED`: The filters ticked hide all it holds.
    """

    OFF = "off"
    EMPTY = "empty"
    FILTERED = "all hidden by the view"


# Function `state_tip()`:
def state_tip(state: LayerState) -> str:
    """Return what to do about a layer's state, for its tooltip.

    Arguments:
    * `state` (`LayerState`): The state.

    Returns:
    * (`str`): The words.
    """
    match state:
        case LayerState.OFF:
            return "Switched off: tick its box to show it."
        case LayerState.EMPTY:
            return "Nothing here yet."
        case LayerState.FILTERED:
            return (
                "The active view hides all it holds: choose another view "
                "under Views, or untick one of its filters."
            )
        case _:
            assert_never(state)


# Function `mark_layer()`:
def mark_layer(node: Node, state: LayerState) -> None:
    """Say a source's state in its label, `NAME (source TYPE, STATE)`,
    and what to do in its tooltip (`T.d~8` #j62).

    Arguments:
    * `node` (`Node`): The layer's top node; changed.
    * `state` (`LayerState`): Why nothing shows under it.
    """
    label: str = node.shown
    if label.endswith(")"):
        node.shown = f"{label[:-1]}, {state})"
    node.about = state_tip(state)


# Function `layer_label()`:
def layer_label(name: str, types: list[str], *, editable: bool = False) -> str:
    """Return a source's top node's label, `NAME (source TYPE)`
    (`T.d~8` #j50): TYPE its first node's, with a `?` when its first
    nodes are not all of one type; `, editable` when the GUI may
    change what it holds (`T.ge~4` #o66a).

    Arguments:
    * `name` (`str`): The layer's name.
    * `types` (`list[str]`): Its first nodes' types, in order.
    * `editable` (`bool`): Whether its files may be changed.

    Returns:
    * (`str`): The label; `NAME (source)` with no nodes.
    """
    mixed: str = "?" if len(set(types)) > 1 else ""
    kind: str = f"source {types[0]}{mixed}" if types else "source"
    return f"{name} ({kind}{', editable' if editable else ''})"


# Function `layer_node()`:
# Its four switches are keyword-only, which pylint counts all the same.
def layer_node(  # pylint: disable=too-many-arguments
    node: Node,
    name: str,
    types: list[str],
    *,
    switched_on: bool,
    title: str = "",
    editable: bool = False,
) -> Node:
    """Make a node a layer's top node, with its box (`T.d~8` #i50,
    #i56) and its label `NAME (source TYPE)` (#j50): switched off, a
    bare node of its name, nothing under it.

    Arguments:
    * `node` (`Node`): The layer's node.
    * `name` (`str`): The layer's name, its switch.
    * `types` (`list[str]`): Its first nodes' types (`layer_label()`).
    * `switched_on` (`bool`): Whether the layer is switched on.
    * `title` (`str`): What the label names it, when not `name` (a
      shop's own name, from its `shop.toml`).
    * `editable` (`bool`): Whether its files may be changed, said in
      its label (`T.ge~4` #o66a).

    Returns:
    * (`Node`): The node, or its bare copy.
    """
    if not switched_on:
        bare: Node = Node(node.name, node.kind, node.path, node.error)
        bare.about = node.about
        bare.layer = node.layer
        node = bare
    node.shown = layer_label(title or name, types, editable=editable)
    node.switch = name

    # Nothing under it: why (`T.d~8` #j62).
    if not switched_on:
        mark_layer(node, LayerState.OFF)
    elif not node.children:
        mark_layer(node, LayerState.EMPTY)
    return node


# Function `missing_node()`:
def missing_node(name: str, path: Path, why: str) -> Node:
    """Return the top node of a source listed but not there
    (`T.was~7` #w33): no box, nothing under it, its label saying so
    and its hover text why and what to do.

    Arguments:
    * `name` (`str`): The source's name.
    * `path` (`Path`): Where it was looked for.
    * `why` (`str`): Why it is missing, and what to do.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node(name, ERROR, path, why)
    node.shown = f"{name} (source missing)"
    node.about = why
    return node


# Function `notes_layer_node()`:
def notes_layer_node(title: str, tree: Path, about: str) -> Node:
    """Return a notes layer's node: a child per page it notes
    (`T.d~8` #i68).

    Arguments:
    * `title` (`str`): What the tree shows.
    * `tree` (`Path`): The layer's notes tree.
    * `about` (`str`): Its tooltip.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node(title, DIRECTORY, tree)
    node.shown = title
    node.about = about
    node.layer = title
    if tree.is_dir():
        node.children = mirror_children(tree, title)
    return node


# Function `mirror_children()`:
def mirror_children(directory: Path, layer: str) -> list[Node]:
    """Return a notes tree's nodes under a directory as the tree they
    note (`T.d~8` #j49, #j53): a directory with notes under it is a
    node, opening its own `README.md` notes when it has them; any
    other notes file is a node of its name.

    Arguments:
    * `directory` (`Path`): The directory in the notes tree.
    * `layer` (`str`): The notes layer's name.

    Returns:
    * (`list[Node]`): Its nodes, directories first, by name.
    """

    # Directories first, then files, each by name.
    def place(each: Path) -> tuple[bool, str]:
        return each.is_file(), each.name

    found: list[Node] = []
    listed: list[Path] = sorted(directory.iterdir(), key=place)
    entry: Path
    for entry in listed:
        child: Node
        if entry.is_dir():
            if not any(entry.rglob("*.md")):
                continue
            readme: Path = entry / README
            child = Node(
                entry.name,
                DIRECTORY,
                readme if readme.is_file() else entry,
            )
            child.children = mirror_children(entry, layer)
        elif entry.suffix == ".md" and entry.name != README:
            child = Node(entry.name, DOCUMENT, entry)
        else:
            continue
        child.shown = entry.name
        child.layer = layer
        found.append(child)
    return found


# Function `notes_node()`:
def notes_node(tree: Path, orphans: set[Path]) -> Node:
    """Return Private Notes' node: one's notes tree as the tree it
    notes (`T.d~8` #i02, #j49), an orphan's node (its page gone)
    marked.

    Arguments:
    * `tree` (`Path`): One's notes tree.
    * `orphans` (`set[Path]`): The notes files whose page is gone.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node("Private Notes", DIRECTORY, NOTES_PATH)
    node.shown = "Private Notes"
    node.about = "Your own notes, by the page they are on."
    if tree.is_dir():
        node.children = mirror_children(tree, "")
    each: Node
    for each in node.walk():
        if each.path in orphans:
            each.shown = f"{each.shown} (orphaned)"
    return node


# Function `pages_node()`:
def pages_node(directory: Path) -> Node:
    """Make a directory of pages' item: its `README.md` its page, its
    other pages and directories of pages under it, in their order
    (`T.d~8` #L6, #c69).

    Arguments:
    * `directory` (`Path`): The directory, holding a `README.md`.

    Returns:
    * (`Node`): Its item, shown by its page's title.
    """
    node: Node = Node(directory.name, DIRECTORY, directory)
    node.shown = books.title(directory / README)
    entry: Path
    for entry in ordered(directory).entries:
        if entry.is_dir() and (entry / README).is_file():
            node.children.append(pages_node(entry))
        elif entry.suffix == ".md" and entry.name not in (README, CONTENTS):
            page: Node = document_node(entry)
            page.shown = books.title(entry)
            node.children.append(page)
    return node


# Function `gather_hidden()`:
def gather_hidden(node: Node, hidden: Callable[[Path], bool]) -> None:
    """Move each directory's hidden items into one closed "N hidden"
    item at its end (#G7, `T.d~8` #a30), all the way down.

    Arguments:
    * `node` (`Node`): The item to start at (a shop's root).
    * `hidden` (`Callable[[Path], bool]`): Whether an item is hidden.
    """
    kept: list[Node] = []
    gone: list[Node] = []
    for child in node.children:
        gather_hidden(child, hidden)
        if child.kind != DIRECTORY and hidden(child.path):
            gone.append(child)
        else:
            kept.append(child)
    if gone:
        group: Node = Node(
            f"{len(gone)} hidden", HIDDEN, node.path / "(hidden)"
        )
        group.shown = group.name
        group.about = "Hidden here: [Unhide] in an item's panel shows it."
        group.children = gone
        kept.append(group)
    node.children = kept


# Function `shop_tree()`:
def shop_tree(
    shop: Path,
    role: "ShopRole | None" = None,
) -> Node:
    """Read a shop's tree.

    Arguments:
    * `shop` (`Path`): Its `shop.toml`.
    * `role` (`ShopRole | None`): The user's own shop (`HOME`,
      the default) or the library (`T.d~8` #S11a).

    Returns:
    * (`Node`): The root (the shop itself, from `shop.toml`, its role
      in its label), with its directories and `.toml` files under
      it.
    """
    # The library's label says when it is read only (not when
    # `.allow_edits` lets a developer edit it).
    root: Node = toml_node(shop)
    root.kind = ERROR if root.error else SHOP
    root.children = shop_children(shop.parent, skip=shop)
    shop_role: ShopRole = ShopRole.HOME if role is None else role
    if not root.error:
        locked: str = (
            ", read only"
            if shop_role in (ShopRole.LIBRARY, ShopRole.SOURCE)
            and application.current().read_only(shop)
            else ""
        )
        root.shown = f"{root.name} ({shop_role.value}{locked})"

    return root


class ShopRole(StrEnum):
    """What a shop is to the user (`T.d~8` #S11a).

    Its values are the words its root's label ends with.

    Attributes:
    * `HOME`: The user's own shop, the one they edit.
    * `LIBRARY`: The shipped example shop, read only, whose items
      are copied (#G3); "read only" is added, unless `.allow_edits`
      lets a developer edit it.
    * `SOURCE`: A shop followed from a URL (#G8), read only.
    """

    HOME = "shop"
    LIBRARY = "library"
    SOURCE = "source"


# Function `all_entries()`:
def all_entries(directory: Path) -> list[Path]:
    """List a shop directory's entries for the tree, one to one
    (`T.d~8` #i99): `entries()`, then what it leaves out but hidden
    files (`_order.toml`, editors' backups), by name.

    Arguments:
    * `directory` (`Path`): The directory.

    Returns:
    * (`list[Path]`): Its shown entries.
    """
    listed: list[Path] = entries(directory)
    try:
        named: list[tuple[str, Path]] = sorted(
            (path.name.lower(), path)
            for path in directory.iterdir()
            if shown(path) and path not in set(listed)
        )
        rest: list[Path] = [path for _name, path in named]
    except OSError:
        rest = []
    return listed + rest


# Function `shop_children()`:
def shop_children(directory: Path, skip: Path | None = None) -> list[Node]:
    """Read the items in one of the shop's directories.

    Arguments:
    * `directory` (`Path`): The directory.
    * `skip` (`Path | None`): A file not to list (`shop.toml`).

    Returns:
    * (`list[Node]`): Its entries, every one (`T.d~8` #i99).
    """
    children: list[Node] = []
    homes: dict[int, Path] = {}  # An item's node: its directory.
    first: list[str] = first_names(directory)[0]
    path: Path
    for path in all_entries(directory):
        # Every entry is shown, one to one (`T.d~8` #i99, #j08): what
        # is not wanted is hidden by a filter, in the view only.
        if path == skip:
            continue
        own: Path | None = (
            application.current().item_of(path) if path.is_dir() else None
        )
        made: Node | None = (
            None if path.is_dir() else application.current().file_node(path)
        )
        if path.is_dir() and (path / CONTENTS).is_file():
            children.append(book_node(path / CONTENTS))
        elif own is not None:
            # An item is a directory, shown as its `.toml` (`T.d~8`
            # #L1); its other files are its children (#i99).
            item: Node = application.current().file_node(own) or toml_node(own)
            item.children = shop_children(path, skip=own)
            homes[id(item)] = path
            children.append(item)
        elif path.is_dir() and path.name == DIAGRAMS:
            children.append(diagrams_node(path))
        elif path.is_dir():
            branch: Node = Node(path.name, DIRECTORY, path)
            branch.about = application.current().about_directory(path)
            branch.children = shop_children(path)
            children.append(branch)
        elif made is not None:
            children.append(made)
        elif (
            path.suffix == ".toml"
            and not path.name.startswith("_")
            and path.name not in (SCHEMA_FILE, SOURCE_FILE)  # Framework's.
        ):
            children.append(toml_node(path))
        elif path.suffix == ".md":
            children.append(document_node(path))
        else:
            children.append(other_node(path))

    # The words the schemas give (`T.g~6` #S4).
    give_words(directory, children, homes)

    # Those `_order.toml` names first (an item by its directory's
    # name, `T.d~8` #L1), but tools (#c83a); then
    # directories (as `entries()` gives them); then the files by what
    # they show.
    named: list[Node] = [
        child
        for name in first
        for child in children
        if homes.get(id(child), child.path).name == name and not child.tool
    ]
    taken: set[int] = {id(child) for child in named}
    rest: list[Node] = [child for child in children if id(child) not in taken]
    directories: list[Node] = [
        child for child in rest if child.kind == DIRECTORY
    ]
    files: list[Node] = [child for child in rest if child.kind != DIRECTORY]
    return named + directories + sorted(files, key=node_order)


# Function `diagrams_node()`:
def diagrams_node(directory: Path) -> Node:
    """Return a node's `_diagrams/` directory as "Diagrams (N)", N its
    diagrams (`T.ge~4` #m60, #m61, #s45a): each `NAME.diagram.toml`,
    drawn in the diagram editor, its `NAME.svg` beside the pages.

    Arguments:
    * `directory` (`Path`): The `_diagrams/` directory.

    Returns:
    * (`Node`): The node, its entries its children.
    """
    node: Node = Node(directory.name, DIRECTORY, directory)
    node.children = shop_children(directory)
    count: int = sum(1 for child in node.children if is_diagram(child.path))
    node.shown = f"Diagrams ({count})"
    node.about = (
        "The diagrams of the node above: each one's [Diagram] tab draws "
        "it; its .svg, beside the pages, is what they show "
        "(![text](NAME.svg))."
    )
    return node


# Function `give_words()`:
def give_words(
    directory: Path, children: list[Node], homes: dict[int, Path]
) -> None:
    """Give a directory's nodes the words their schemas give: a
    label, else a file's role (`Node.word`, `T.g~6` #S4).

    Arguments:
    * `directory` (`Path`): The directory.
    * `children` (`list[Node]`): Its nodes.
    * `homes` (`dict[int, Path]`): An item's node's directory, by the
      node's `id()`: the item's facts are its directory's.
    """
    top: Path | None = application.current().schema_top(directory)
    if top is None:
        return
    child: Node
    for child in children:
        found: Facts = facts(homes.get(id(child), child.path), top)
        child.word = found.label or found.role


# Function `node_order()`:
def node_order(node: Node) -> tuple[str, float]:
    """Return where a file's item sorts (`Node.order`)."""
    return node.order


# Function `python_node()`:
def python_node(path: Path) -> Node:
    """Make a Python file's item: "(design)" when it has `main()`.

    Arguments:
    * `path` (`Path`): A `.py` file.

    Returns:
    * (`Node`): A `DESIGN`, a `PYTHON`, or an `ERROR` saying why.
    """
    module: ast.Module | None
    problem: str
    module, problem = python_module(path)
    if module is None:
        return Node(path.stem, ERROR, path, problem)
    return Node(path.stem, DESIGN if has_main(module) else PYTHON, path)


# Class `DesignReader`:
@dataclass(slots=True)
class DesignReader:
    """Reads a design's tree, stopping at `limit` items (#126).

    Attributes:
    * `limit` (`int`): The most items read.
    * `count` (`int`): How many have been read.
    * `clipped` (`bool`): True when some were left out.

    Constructor:
    * `DesignReader(limit)`
    """

    # Constructor arguments:
    limit: int = field(init=True)

    # Remaining attributes (alphabetized):
    clipped: bool = field(init=False, default=False)
    count: int = field(init=False, default=0)

    def room(self) -> bool:
        """Count one more item, if there is room for it.

        Returns:
        * (`bool`): True when it may be added.
        """
        if self.count >= self.limit:
            self.clipped = True
            return False
        self.count += 1
        return True

    def children(
        self, directory: Path, skip: Path | None = None
    ) -> list[Node]:
        """Read the Python files and packages in a directory.

        Arguments:
        * `directory` (`Path`): The directory.
        * `skip` (`Path | None`): A file not to list (the design).

        Returns:
        * (`list[Node]`): Its packages, directories holding Python,
          and `.py` files.
        """
        found: list[Node] = []
        path: Path
        for path in entries(directory):
            if path.is_dir():
                kind: Kind = (
                    PACKAGE if (path / "__init__.py").is_file() else DIRECTORY
                )
                if not self.room():
                    break
                branch: Node = Node(path.name, kind, path)
                branch.children = self.children(path)
                if branch.children or kind == PACKAGE:
                    found.append(branch)
                else:
                    self.count -= 1
            elif path.suffix == ".py" and path != skip:
                if not self.room():
                    break
                found.append(python_node(path))
        return found


# Function `design_tree()`:
def design_tree(design: Path, limit: int = DESIGN_LIMIT) -> tuple[Node, bool]:
    """Read a design's tree.

    Arguments:
    * `design` (`Path`): A Python file, or a package directory.
    * `limit` (`int`): The most items read (#126).

    Returns:
    * (`tuple[Node, bool]`): The root (the design itself), with the
      Python under it; and True when items were left out.
    """
    reader: DesignReader = DesignReader(limit)
    root: Node
    if design.is_dir():
        root = Node(design.name, PACKAGE, design)
        root.children = reader.children(design)
    else:
        root = python_node(design)
        root.children = reader.children(design.parent, skip=design)
    return root, reader.clipped
