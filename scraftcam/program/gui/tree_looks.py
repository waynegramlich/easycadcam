"""How the tree shows a shop's files (`T.g~6` #j79d): items by their
`name`, tools by their function and sizes, outlines and assemblies
first in their directories, and tooltips from the kinds' summaries.
`ScraftcamApplication` gives these to the GUI's tree.
"""

import textwrap
import tomllib
from pathlib import Path

from overlay_tree_gui.gui.tree import (
    ABOUT_WIDTH,
    ASSEMBLY,
    OUTLINE,
    Node,
    other_node,
    shop_relative,
    toml_node,
)

from ..item_dirs import INSTANCES, TEMPLATED, is_own_file
from ..shops import (
    ASSEMBLY_SUFFIX,
    KIND_SUFFIX,
    KINDS,
    OUTLINE_SUFFIX,
    SHOP_DIRECTORIES,
    tool_label,
    tool_order,
)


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


# Function `shop_file_node()`:
def shop_file_node(path: Path) -> Node | None:
    """Return the tree's node for a shop's file, or `None` for the
    GUI's own.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`Node | None`): An outline's or an assembly's node, first in
      its directory; a `.kind.toml`'s, as an other file; an item's,
      a tool shown by its function and sizes (`shops.tool_label()`,
      #21) and sorted by them, with its kind's tooltip (#80).
    """
    name: str = path.name
    if name.endswith(OUTLINE_SUFFIX):
        return outline_node(path)
    if name.endswith(ASSEMBLY_SUFFIX):
        return assembly_node(path)
    if name.endswith(KIND_SUFFIX):
        return other_node(path)
    if path.suffix != ".toml" or is_own_file(path):
        return None  # Our own: `_order.toml`, `SCHEMA.toml` (#S3).
    node: Node = toml_node(path)
    if node.error:
        return node
    with path.open("rb") as file:
        item: dict[str, object] = tomllib.load(file)
    label: str = tool_label(item)
    if label:
        node.shown = label
        node.order = tool_order(item)
        node.tool = True
    node.about = about_item(item)
    return node
