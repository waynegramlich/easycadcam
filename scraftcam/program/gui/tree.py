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
import textwrap
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Final, assert_never

from overlay_tree_gui import books
from overlay_tree_gui.dir_order import first_names, ordered
from overlay_tree_gui.doc_check import CONTENTS
from overlay_tree_gui.filters import FILTER_SUFFIX, PACKAGE_FILTERS, Filter
from overlay_tree_gui.seen import Fresh

from ..item_dirs import INSTANCES, TEMPLATED, item_file, item_home
from ..page_copies import PageRoots, package_roots
from ..shops import (
    ASSEMBLY_SUFFIX,
    KIND_SUFFIX,
    KINDS,
    OUTLINE_SUFFIX,
    SHOP_DIRECTORIES,
    SHOP_FILE,
    is_read_only,
    tool_label,
    tool_order,
)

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
    * `filter_name` (`str`): For a filter's node, the filter's name:
      the node has a checkbox ticking it (`T.d~8` #j07); `""` for
      every other node.
    * `filter_on` (`bool`): For a filter's node, whether it is ticked.
    * `fresh_hidden` (`list[Fresh]`): The New or Changed marks of the
      nodes a filter hides whose nearest shown ancestor this is,
      counted on it (`T.d~8` #j14, #j18).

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
    filter_name: str = field(init=False, default="")
    filter_on: bool = field(init=False, default=False)
    fresh: Fresh = field(init=False, default=Fresh.SEEN)
    fresh_hidden: list[Fresh] = field(init=False, default_factory=list)
    layer: str = field(init=False, default="")
    order: tuple[str, float] = field(init=False, default=("", 0.0))
    page: Path | None = field(init=False, default=None)
    shown: str = field(init=False, default="")
    switch: str = field(init=False, default="")
    tool: bool = field(init=False, default=False)

    def __post_init__(self) -> None:
        """Sort by name, until told otherwise."""
        self.order = (self.name.lower(), 0.0)

    def label(self) -> str:
        """Return what the tree shows (#73).

        Returns:
        * (`str`): "NAME (KIND)", or `shown`; a directory, the
          shop's root included, is "(directory)", or "(folder)" on
          Windows (#147), "(empty directory)" when nothing under it
          is shown (#a58).
        """
        if self.kind == Kind.RULE:
            return ""  # A line between sections, no words (#j55).
        kind: str = self.kind.value
        if self.kind in (SHOP, DIRECTORY):
            kind = "folder" if sys.platform == "win32" else "directory"

        # A directory with nothing the tree shows says so (#a58).
        if self.kind == DIRECTORY and not self.children:
            kind = f"empty {kind}"
        text: str = self.shown or f"{self.name} ({kind})"

        # New or Changed: a mark, not color alone (#997); a branch
        # says how many under it are (#G6).
        if self.fresh != Fresh.SEEN:
            text = f"● {text}"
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


# Function `assembly_node()`:
def assembly_node(path: Path) -> Node:
    """Make an assembly file's item: "Z setter assembly" (`T.sa~6.11`
    #S6), first in its directory.

    Arguments:
    * `path` (`Path`): The `KIND.assembly.toml`.

    Returns:
    * (`Node`): Its item.
    """
    kind: str = path.name.removesuffix(ASSEMBLY_SUFFIX)
    node: Node = Node(kind, ASSEMBLY, path)
    node.shown = f"{kind.replace('_', ' ').capitalize()} assembly"
    node.order = ("", -1.0)
    return node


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


# Function `outline_node()`:
def outline_node(path: Path) -> Node:
    """Make a kind's outline file's item: "Drill outline" (#731).

    It sorts first in its directory, before the kind's tools.

    Arguments:
    * `path` (`Path`): The `KIND.outline.toml`.

    Returns:
    * (`Node`): Its item.
    """
    kind: str = path.name.removesuffix(OUTLINE_SUFFIX)
    node: Node = Node(kind, OUTLINE, path)
    node.shown = f"{kind.replace('_', ' ').capitalize()} outline"
    node.order = ("", 0.0)
    return node


# Function `shop_relative()`:
def shop_relative(path: Path) -> str:
    """Return a shop file's path from its shop's top, for tooltips.

    Arguments:
    * `path` (`Path`): A file or directory in a shop.

    Returns:
    * (`str`): Such as `tools/drill/drill.outline.toml`; the whole
      path when no `shop.toml` is above it.
    """
    parent: Path
    for parent in path.parents:
        if (parent / SHOP_FILE).is_file():
            return path.relative_to(parent).as_posix()
    return str(path)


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
    label: str = tool_label(item)
    if label:
        node.shown = label
        node.order = tool_order(item)
        node.tool = True
    node.about = about_item(item)
    return node


# Function `about_item()`:
def about_item(item: dict[str, object]) -> str:
    """Return what a shop item is, for its tooltip (#80).

    Arguments:
    * `item` (`dict[str, object]`): Its file, as read.

    Returns:
    * (`str`): Its kind's first sentence, then its own `description`
      (if any), wrapped; "" for an item of no known kind.
    """
    kind: object = item.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        return ""
    lines: list[str] = [_first_sentence(KINDS[kind].summary)]
    description: object = item.get("description")
    if isinstance(description, str) and description.strip():
        lines.append(description.strip())
    return _wrapped(lines)


# What a shop directory's panel says it holds (`T.g~6`
# #150); the tree's ▶ lists what is in it.  `controllers` is the
# user's; the rest are Claude's drafts, for the user to revise.
EXPLANATIONS: dict[str, str] = {
    "catalogs": (
        "Vendors' catalogs, one directory per vendor and edition (for "
        "example shars/2026/), so that each tool or material bought can "
        "name the catalog page it came from.  A catalog's PDF and its "
        "marked pages are in its pages/, never under version control; "
        "[New Catalog] adds one."
    ),
    "controllers": (
        "A controller is the software that runs a CNC machine: it "
        "reads G-code and moves the axes (for example LinuxCNC, GRBL "
        "or Mach4).  Several machines often run the same controller, "
        "such as a mill and a router that both run LinuxCNC.\n\n"
        "Each file here describes one controller once: the G-code it "
        "reads and how it changes tools.  [New Machine] copies one of "
        "these into each new machine, so every machine has everything "
        "it needs and can be adjusted on its own.  If you change a "
        "controller here, its panel lists the machines that use it "
        "and offers to update them.\n\n"
        "Describing a controller once, rather than in every machine, "
        "saves typing and keeps the machines consistent as the shop "
        "grows."
    ),
    "tools": (
        "The cutting tools on hand: end mills, drills, chamfer mills "
        "and the like, one file per tool.  Each says what kind of "
        "tool it is, its sizes (the letters match its sketch), what "
        "it is made of, and where it is kept.\n\n"
        "scraftcam chooses tools for a job from this list, so a tool "
        "that is not here is never used.  Speeds and feeds come from "
        "`stock/materials/` and `tools/materials/`, unless a tool gives "
        "its own."
    ),
    "tooling": (
        "What holds the work on a machine: tooling (grid) plates "
        "today, vises, parallels and clamps to come.  One file per "
        "piece.  scraftcam uses their sizes to set the part up and to "
        "keep the tool out of them."
    ),
    "stock": (
        "The stock parts are cut from: its materials today, its "
        "shapes and sizes to come."
    ),
    "stock/materials": (
        "The materials parts are made from (for example 6061 "
        "aluminum), with the cutting data for each: how fast a tool "
        "may cut it.  scraftcam works out each tool's spindle speed "
        "and feed from these."
    ),
    "tools/materials": (
        "What the tools are made of (for example HSS or carbide), "
        "and how much faster than HSS each may cut.  A tool names "
        "its material; the speed it cuts at is scaled by it."
    ),
}


# Function `about_directory()`:
def about_directory(path: Path) -> str:
    """Return what a shop directory holds, for its tooltip (#80).

    The first of: the shop's own key that names it (`tools`: "The
    tools on hand, ..."); the first kind `SHOP_DIRECTORIES` gives it;
    the kind of an outline file in it, as `tools/drill/`; the kind
    of the directory above, as `tooling/grid_plate/`; its
    `EXPLANATIONS` (`stock/`) (#749).

    Arguments:
    * `path` (`Path`): The directory.

    Returns:
    * (`str`): What it holds, wrapped; "" for one none of these
      names.
    """
    name: str = shop_relative(path)
    for schema in KINDS["shop"].fields:
        if f"files in `{name}/`" in schema.meaning:
            return _wrapped([schema.meaning])
    held: dict[str, tuple[str, ...]] = dict(SHOP_DIRECTORIES)
    kinds: tuple[str, ...] = held.get(name, ())
    if kinds:
        return _wrapped([_first_sentence(KINDS[kinds[0]].summary)])

    # A template, named for its kind (`T.d~8` #L2): its outline, and
    # its tools in `instances/`.
    if path.parent.name in TEMPLATED and path.name in KINDS:
        outline: Path = path / f"{path.name}{OUTLINE_SUFFIX}"
        made: str = f", made from {outline.name}" if outline.is_file() else ""
        return _wrapped(
            [
                _first_sentence(KINDS[path.name].summary),
                f"One directory per tool, in {INSTANCES}/{made}.",
            ]
        )
    explained: str = EXPLANATIONS.get(name, "")
    return _wrapped([_first_sentence(explained)]) if explained else ""


# Function `_first_sentence()`:
def _first_sentence(text: str) -> str:
    """Return a text's first sentence.

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`str`): Up to and including its first `.` that ends a
      sentence (or all of it).
    """
    end: int = text.find(".  ")
    return text if end < 0 else text[: end + 1]


# Function `_wrapped()`:
def _wrapped(lines: list[str]) -> str:
    """Return lines for a tooltip: no Markdown back quotes, wrapped.

    Arguments:
    * `lines` (`list[str]`): The paragraphs.

    Returns:
    * (`str`): Each one wrapped at `ABOUT_WIDTH`, a line apart.
    """
    return "\n".join(
        textwrap.fill(line.replace("`", ""), ABOUT_WIDTH) for line in lines
    )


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
ROOT_PATH: Path = Path("/(scraftcam)")
TOP_PATH: Path = Path("/(top)")
NOTES_PATH: Path = Path("/(private notes)")
FILTERS_PATH: Path = Path("/(filters)")

# The top sections (`T.d~8` #j54-#j57): Layers, holding every layer;
# Designs, holding each open design; the lines between them.
LAYERS_PATH: Path = Path("/(layers)")
DESIGNS_PATH: Path = Path("/(designs)")
RULE_PATH: Path = Path("/(rule)")


# Function `layers_node()`:
def layers_node(layers: list[Node]) -> Node:
    """Return the "Layers" top node, `Layers (layers)`, holding every
    layer's top node (`T.d~8` #j54).

    Arguments:
    * `layers` (`list[Node]`): The layers' top nodes, in order.

    Returns:
    * (`Node`): The node.
    """
    node: Node = Node("Layers", DIRECTORY, LAYERS_PATH)
    node.shown = "Layers (layers)"
    node.about = "Every layer: your shops and notes, and those followed."
    node.children = layers
    return node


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


# Function `filters_node()`:
def filters_node(filters: list[Filter], ticked: set[str]) -> Node:
    """Return the "Filters" top node, `Filters (N of M on)`: a child
    per filter, with its box (`T.d~8` #j07, #j47, #j66).

    Arguments:
    * `filters` (`list[Filter]`): Every filter, in order.
    * `ticked` (`set[str]`): The names of those ticked.

    Returns:
    * (`Node`): The node; a filter's opens its `.filter.toml`.
    """
    node: Node = Node("Filters", DIRECTORY, FILTERS_PATH)

    # Not a layer (`T.d~8` #j47); how many are on, so that what they
    # hide is never a mystery (#j66).
    on: int = sum(each.name in ticked for each in filters)
    node.shown = f"Filters ({on} of {len(filters)} on)"

    # Its page, and each filter's, for the Preview (#j58, #j60).
    node.page = PACKAGE_FILTERS / README
    node.about = "Tick a filter to hide what it names, in this window."
    each: Filter
    for each in filters:
        child: Node = Node(each.name, OTHER, each.path)
        child.shown = each.name
        child.about = each.description
        child.filter_name = each.name
        child.filter_on = each.name in ticked
        if each.path.name == each.path.parent.name + FILTER_SUFFIX:
            child.page = each.path.parent / README  # Its own directory.
        node.children.append(child)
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
def guide_node(roots: PageRoots | None = None) -> Node:
    """Return the Guide's node: its page the Guide's front page, its
    pages under it (`T.d~8` #i23).

    Arguments:
    * `roots` (`PageRoots | None`): Where the root page and the
      Guide are read from: the user's copies, or `None` for the
      package's (`T.d~8` #S1).

    Returns:
    * (`Node`): The node.
    """
    if roots is None:
        roots = package_roots()
    book: Node = Node("Guide", ROOT, ROOT_PATH)
    book.shown = "Guide"
    book.about = "How scraftcam works, and its examples."
    book.page = roots.root_page if roots.root_page.is_file() else None
    documents: Path = roots.documents
    if (documents / README).is_file():
        book.children.extend(pages_node(documents).children)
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
    FILTERED = "all filtered out"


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
            return "The filters ticked hide all it holds: untick one."
        case _:
            assert_never(state)


# Function `mark_layer()`:
def mark_layer(node: Node, state: LayerState) -> None:
    """Say a layer's state in its label, `NAME (layer TYPE, STATE)`,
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
def layer_label(name: str, types: list[str]) -> str:
    """Return a layer's top node's label, `NAME (layer TYPE)`
    (`T.d~8` #j50): TYPE its first node's, with a `?` when its first
    nodes are not all of one type.

    Arguments:
    * `name` (`str`): The layer's name.
    * `types` (`list[str]`): Its first nodes' types, in order.

    Returns:
    * (`str`): The label; `NAME (layer)` with no nodes.
    """
    if not types:
        return f"{name} (layer)"
    mixed: str = "?" if len(set(types)) > 1 else ""
    return f"{name} (layer {types[0]}{mixed})"


# Function `layer_node()`:
def layer_node(
    node: Node,
    name: str,
    types: list[str],
    *,
    switched_on: bool,
    title: str = "",
) -> Node:
    """Make a node a layer's top node, with its box (`T.d~8` #i50,
    #i56) and its label `NAME (layer TYPE)` (#j50): switched off, a
    bare node of its name, nothing under it.

    Arguments:
    * `node` (`Node`): The layer's node.
    * `name` (`str`): The layer's name, its switch.
    * `types` (`list[str]`): Its first nodes' types (`layer_label()`).
    * `switched_on` (`bool`): Whether the layer is switched on.
    * `title` (`str`): What the label names it, when not `name` (a
      shop's own name, from its `shop.toml`).

    Returns:
    * (`Node`): The node, or its bare copy.
    """
    if not switched_on:
        bare: Node = Node(node.name, node.kind, node.path, node.error)
        bare.about = node.about
        bare.layer = node.layer
        node = bare
    node.shown = layer_label(title or name, types)
    node.switch = name

    # Nothing under it: why (`T.d~8` #j62).
    if not switched_on:
        mark_layer(node, LayerState.OFF)
    elif not node.children:
        mark_layer(node, LayerState.EMPTY)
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
            and is_read_only(shop)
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
    first: list[str] = first_names(directory)[0]
    path: Path
    for path in all_entries(directory):
        # Every entry is shown, one to one (`T.d~8` #i99, #j08): what
        # is not wanted is hidden by a filter, in the view only.
        if path == skip:
            continue
        own: Path | None = item_file(path) if path.is_dir() else None
        if path.is_dir() and (path / CONTENTS).is_file():
            children.append(book_node(path / CONTENTS))
        elif own is not None:
            # An item is a directory, shown as its `.toml` (`T.d~8`
            # #L1); its other files are its children (#i99).
            item: Node = toml_node(own)
            item.children = shop_children(path, skip=own)
            children.append(item)
        elif path.is_dir():
            branch: Node = Node(path.name, DIRECTORY, path)
            branch.about = about_directory(path)
            branch.children = shop_children(path)
            children.append(branch)
        elif path.name.endswith(OUTLINE_SUFFIX):
            children.append(outline_node(path))
        elif path.name.endswith(ASSEMBLY_SUFFIX):
            children.append(assembly_node(path))
        elif (
            path.suffix == ".toml"
            and not path.name.endswith(KIND_SUFFIX)
            and not path.name.startswith("_")
        ):
            children.append(toml_node(path))
        elif path.suffix == ".md":
            children.append(document_node(path))
        else:
            children.append(other_node(path))

    # Those `_order.toml` names first (an item by its directory's
    # name, `T.d~8` #L1), but tools (#c83a); then
    # directories (as `entries()` gives them); then the files by what
    # they show.
    named: list[Node] = [
        child
        for name in first
        for child in children
        if item_home(child.path).name == name and not child.tool
    ]
    taken: set[int] = {id(child) for child in named}
    rest: list[Node] = [child for child in children if id(child) not in taken]
    directories: list[Node] = [
        child for child in rest if child.kind == DIRECTORY
    ]
    files: list[Node] = [child for child in rest if child.kind != DIRECTORY]
    return named + directories + sorted(files, key=node_order)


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
