"""Filtered views of the tree (`T.d~8` #i99-#j15).

The tree shows a shop's files one to one; a filter hides nodes in the
view only, never changing anything on disk.  A filter is a
`NAME.filter.toml`:

```
format = "1.0"
name = "Hide Templates"
description = "A template's own files; its tools lifted into it."
ticked_at_first = false

[[hide]]
node_type = "template"
children = "lift"
```

Each `[[hide]]` table names what it hides, by `node_type`, by
`glob`, or a whole top `section` of the tree (`"designs"`, #j57; one
of them), and what becomes of the children of a node it hides:
`"lift"` puts them in its place, `"prune"` hides them too (a
section's are pruned, `children` not needed).
Keys this program does not know are ignored (a newer minor format).

`apply()` hides; a directory that a filter leaves with nothing
shown is not shown, but one that was already empty still is (#j06).
No Qt here.
"""

import copy
import fnmatch
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Generic, Protocol, Self, TypeVar, assert_never

from overlay_tree_gui import formats

from .item_dirs import INSTANCES, NOT_ITEMS, is_item_file

# A filter file's name ends with this.
FILTER_SUFFIX: str = ".filter.toml"

# The package's filters (read only).
PACKAGE_FILTERS: Path = Path(__file__).resolve().parents[1] / (
    "layers/filters"
)

# What a template directory holds of its own, besides `instances/`
# (#j05): its outlines and their drawings, assembly, declaration and
# page.
TEMPLATE_SUFFIXES: tuple[str, ...] = (*NOT_ITEMS, ".outline.svg")
TEMPLATE_PAGES: tuple[str, ...] = ("README.md", "README.html")

# A directory's kind, as `gui.tree.Kind` spells it.
DIRECTORY: str = "directory"


class NodeType(StrEnum):
    """What a `[[hide]]` table may name by `node_type` (#j05).

    Attributes:
    * `TEMPLATE`: A template directory's own files (outlines, their
      drawings, assembly, `.kind.toml`, `README`) and its
      `instances/`.
    * `INSTANCE`: A tool: an item in a template's `instances/`.
    """

    TEMPLATE = "template"
    INSTANCE = "instance"


class Section(StrEnum):
    """A top section of the tree a `[[hide]]` table may hide whole
    (`T.d~8` #j57).

    Attributes:
    * `DESIGNS`: The Designs section, and the line above it.
    """

    DESIGNS = "designs"


class Children(StrEnum):
    """What becomes of the children of a node a filter hides.

    Attributes:
    * `LIFT`: They take its place.
    * `PRUNE`: They are hidden with it.
    """

    LIFT = "lift"
    PRUNE = "prune"


class FilterError(ValueError):
    """A filter file that can not be read: the message names it."""


# Class `Hide`:
@dataclass(frozen=True, slots=True)
class Hide:
    """One `[[hide]]` table: what it hides, and its children's fate.

    Attributes:
    * `node_type` (`NodeType | None`): The type of node it hides, or
      `None` when it hides by `glob`.
    * `glob` (`str`): The file names it hides (`*.kind.toml`),
      ignoring case, or `""` when it hides by `node_type`.
    * `children` (`Children`): What becomes of a hidden node's
      children.
    * `section` (`Section | None`): The top section it hides whole,
      or `None` (#j57).

    Constructor:
    * `Hide(node_type, glob, children, section=None)`
    """

    # Constructor arguments:
    node_type: NodeType | None = field(init=True)
    glob: str = field(init=True)
    children: Children = field(init=True)
    section: Section | None = field(init=True, default=None)

    def __post_init__(self) -> None:
        """Check that exactly one of `node_type`, `glob` and `section`
        is given.

        Raises:
        * `ValueError`: When more or fewer are.
        """
        given: int = sum(
            (
                self.node_type is not None,
                bool(self.glob),
                self.section is not None,
            )
        )
        if given != 1:
            raise ValueError("give one of node_type, glob and section")


# Class `Filter`:
@dataclass(frozen=True, slots=True)
class Filter:
    """A filter: a name and what it hides.

    Attributes:
    * `name` (`str`): Its name, as its box shows it.
    * `description` (`str`): What it hides, in words.
    * `ticked_at_first` (`bool`): Whether its box is ticked at the
      first start (#j11).
    * `hides` (`tuple[Hide, ...]`): Its `[[hide]]` tables, in order.
    * `path` (`Path`): Its file.

    Constructor:
    * `Filter(name, description, ticked_at_first, hides, path)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    description: str = field(init=True)
    ticked_at_first: bool = field(init=True)
    hides: tuple[Hide, ...] = field(init=True)
    path: Path = field(init=True)


# Function `read_filter()`:
def read_filter(path: Path) -> Filter:
    """Read a filter file.

    Arguments:
    * `path` (`Path`): The `NAME.filter.toml`.

    Returns:
    * (`Filter`): The filter.

    Raises:
    * `FilterError`: When it can not be read, naming the file and why.
    """
    try:
        with path.open("rb") as file:
            data: dict[str, object] = tomllib.load(file)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise FilterError(f"{path}: {error}") from error
    problem: str = formats.problem(data)
    if problem:
        raise FilterError(f"{path}: {problem}")

    # The name, description and first tick.
    name: object = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise FilterError(f"{path}: no name")
    description: object = data.get("description", "")
    if not isinstance(description, str):
        raise FilterError(f"{path}: description is not a string")
    ticked: object = data.get("ticked_at_first", False)
    if not isinstance(ticked, bool):
        raise FilterError(f"{path}: ticked_at_first is not true or false")

    # The `[[hide]]` tables.
    tables: object = data.get("hide", [])
    if not isinstance(tables, list) or not tables:
        raise FilterError(f"{path}: no [[hide]] tables")
    hides: list[Hide] = []
    index: int
    table: object
    for index, table in enumerate(tables, start=1):
        try:
            hides.append(read_hide(table))
        except (TypeError, ValueError) as error:
            raise FilterError(f"{path}: [[hide]] {index}: {error}") from error
    return Filter(
        name.strip(), description.strip(), ticked, tuple(hides), path
    )


# Function `read_hide()`:
def read_hide(table: object) -> Hide:
    """Read one `[[hide]]` table.

    Arguments:
    * `table` (`object`): The table, as read.

    Returns:
    * (`Hide`): What it hides.

    Raises:
    * `TypeError`: When it is not a table, or `glob` not a string.
    * `ValueError`: When a value is wrong.
    """
    if not isinstance(table, dict):
        raise TypeError("not a table")
    node_type: object = table.get("node_type")
    glob: object = table.get("glob", "")
    section: object = table.get("section")
    if section is not None and section not in set(Section):
        raise ValueError(
            f"section {section!r} is not one of {', '.join(Section)}"
        )

    # A whole section's children go with it.
    children: object = table.get(
        "children", Children.PRUNE if section is not None else None
    )
    if node_type is not None and node_type not in set(NodeType):
        raise ValueError(
            f"node_type {node_type!r} is not one of {', '.join(NodeType)}"
        )
    if not isinstance(glob, str):
        raise TypeError("glob is not a string")
    if children not in set(Children):
        raise ValueError(
            f"children {children!r} is not one of {', '.join(Children)}"
        )
    return Hide(
        None if node_type is None else NodeType(str(node_type)),
        glob,
        Children(str(children)),
        None if section is None else Section(str(section)),
    )


# Function `hidden_sections()`:
def hidden_sections(filters: Sequence[Filter]) -> set[Section]:
    """Return the top sections the filters hide whole (#j57).

    Arguments:
    * `filters` (`Sequence[Filter]`): The filters ticked.

    Returns:
    * (`set[Section]`): The sections.
    """
    return {
        hide.section
        for each in filters
        for hide in each.hides
        if hide.section is not None
    }


# Function `read_filters()`:
def read_filters(directory: Path = PACKAGE_FILTERS) -> list[Filter]:
    """Read a directory's filters, each in a directory of its own
    (`hide_pages/hide_pages.filter.toml`, its `README.md` beside it,
    `T.d~8` #j60), or loose; in the order of their paths.

    Arguments:
    * `directory` (`Path`): Where the filters are.

    Returns:
    * (`list[Filter]`): The filters; none when it is not there.

    Raises:
    * `FilterError`: When one can not be read.
    """
    if not directory.is_dir():
        return []
    found: list[Path] = [
        *directory.glob(f"*{FILTER_SUFFIX}"),
        *directory.glob(f"*/*{FILTER_SUFFIX}"),
    ]
    return [read_filter(path) for path in sorted(found)]


class FilterNode(Protocol):
    """What `apply()` needs of a tree's node (`gui.tree.Node` is one).

    Attributes:
    * `children` (`list[Self]`): The nodes under it.
    """

    children: list[Self]

    @property
    def path(self) -> Path:
        """Return its file or directory."""

    @property
    def kind(self) -> str:
        """Return its kind (`"directory"` for a directory)."""


# Any kind of node `apply()` is given.
N = TypeVar("N", bound=FilterNode)


# Class `Filtered`:
@dataclass(slots=True)
class Filtered(Generic[N]):
    """A tree as the filters leave it.

    Attributes:
    * `root` (`N`): The filtered copy of the tree (the root is never
      hidden).
    * `hidden_by` (`dict[Path, str]`): Each hidden node's path, and
      the name of the first filter hiding it (#j13).
    * `marks_to` (`dict[Path, Path]`): Each hidden node's path, and
      its nearest shown ancestor's, which carries its marks (#j14).

    Constructor:
    * `Filtered(root)`
    """

    # Constructor arguments:
    root: N = field(init=True)

    # Remaining attributes (alphabetized):
    hidden_by: dict[Path, str] = field(init=False, default_factory=dict)
    marks_to: dict[Path, Path] = field(init=False, default_factory=dict)


# Function `apply()`:
def apply(root: N, filters: Sequence[Filter]) -> Filtered[N]:
    """Hide what the filters hide, in a copy of the tree.

    Arguments:
    * `root` (`N`): The tree; it is not changed.
    * `filters` (`Sequence[Filter]`): The filters ticked.

    Returns:
    * (`Filtered[N]`): The copy, and where each hidden node went.
    """
    filtered: Filtered[N] = Filtered(copy.copy(root))
    filtered.root.children = _children(root, root.path, filters, filtered)
    return filtered


# Function `_children()`:
def _children(
    node: N,
    shown: Path,
    filters: Sequence[Filter],
    filtered: Filtered[N],
) -> list[N]:
    """Return a node's children as the filters leave them.

    Arguments:
    * `node` (`N`): The node.
    * `shown` (`Path`): The nearest shown node's path, at or above it.
    * `filters` (`Sequence[Filter]`): The filters ticked.
    * `filtered` (`Filtered[N]`): Where the hidden nodes are recorded.

    Returns:
    * (`list[N]`): The copies of the children kept, lifted ones in
      their hidden parent's place.
    """
    template: bool = is_template(node)
    kept: list[N] = []
    child: N
    for child in node.children:
        hide: Hide | None
        name: str
        hide, name = _hidden(child, filters, in_template=template)
        if hide is None:
            # Shown: its own children filtered, unless a directory it
            # leaves with nothing shown (#j06).
            twin: N = copy.copy(child)
            twin.children = _children(child, child.path, filters, filtered)
            if (
                child.children
                and not twin.children
                and (child.kind == DIRECTORY)
            ):
                _record(child, shown, _by(child, filtered), filtered)
                continue
            kept.append(twin)
            continue
        filtered.hidden_by[child.path] = name
        filtered.marks_to[child.path] = shown
        match hide.children:
            case Children.LIFT:
                kept += _children(child, shown, filters, filtered)
            case Children.PRUNE:
                _prune(child, shown, name, filtered)
            case _:
                assert_never(hide.children)
    return kept


# Function `_by()`:
def _by(node: N, filtered: Filtered[N]) -> str:
    """Return the filter that emptied a directory: the one hiding its
    first hidden descendant.

    Arguments:
    * `node` (`N`): The directory.
    * `filtered` (`Filtered[N]`): The hidden nodes so far.

    Returns:
    * (`str`): The filter's name, or `""`.
    """
    child: N
    for child in node.children:
        if child.path in filtered.hidden_by:
            return filtered.hidden_by[child.path]
        name: str = _by(child, filtered)
        if name:
            return name
    return ""


# Function `_record()`:
def _record(node: N, shown: Path, name: str, filtered: Filtered[N]) -> None:
    """Record a node hidden, and everything under it sent to `shown`.

    Arguments:
    * `node` (`N`): The node.
    * `shown` (`Path`): Its nearest shown ancestor's path.
    * `name` (`str`): The filter hiding it.
    * `filtered` (`Filtered[N]`): Where it is recorded.
    """
    filtered.hidden_by.setdefault(node.path, name)
    filtered.marks_to[node.path] = shown
    _prune(node, shown, name, filtered)


# Function `_prune()`:
def _prune(node: N, shown: Path, name: str, filtered: Filtered[N]) -> None:
    """Record everything under a hidden node hidden with it.

    Arguments:
    * `node` (`N`): The hidden node.
    * `shown` (`Path`): Its nearest shown ancestor's path.
    * `name` (`str`): The filter hiding it.
    * `filtered` (`Filtered[N]`): Where they are recorded.
    """
    child: N
    for child in node.children:
        filtered.hidden_by.setdefault(child.path, name)
        filtered.marks_to[child.path] = shown
        _prune(child, shown, name, filtered)


# Function `_hidden()`:
def _hidden(
    node: FilterNode, filters: Sequence[Filter], *, in_template: bool
) -> tuple[Hide | None, str]:
    """Return the first `[[hide]]` hiding a node, and its filter's name.

    Arguments:
    * `node` (`FilterNode`): The node.
    * `filters` (`Sequence[Filter]`): The filters ticked.
    * `in_template` (`bool`): Whether its parent is a template
      directory.

    Returns:
    * (`tuple[Hide | None, str]`): The table and the filter's name,
      or `(None, "")` when it is shown.
    """
    each: Filter
    hide: Hide
    for each in filters:
        for hide in each.hides:
            if matches(hide, node, in_template=in_template):
                return hide, each.name
    return None, ""


# Function `matches()`:
def matches(hide: Hide, node: FilterNode, *, in_template: bool) -> bool:
    """Tell whether a `[[hide]]` table hides a node.

    Arguments:
    * `hide` (`Hide`): The table.
    * `node` (`FilterNode`): The node.
    * `in_template` (`bool`): Whether its parent is a template
      directory.

    Returns:
    * (`bool`): Whether it is hidden.
    """
    name: str = node.path.name
    if hide.section is not None:
        return False  # A section, not a node (#j57).
    if hide.node_type is None:
        return fnmatch.fnmatchcase(name.lower(), hide.glob.lower())
    match hide.node_type:
        case NodeType.TEMPLATE:
            return in_template and (
                name == INSTANCES
                or name.endswith(TEMPLATE_SUFFIXES)
                or name in TEMPLATE_PAGES
            )
        case NodeType.INSTANCE:
            return (
                is_item_file(node.path)
                and node.path.parent.parent.name == INSTANCES
            )
        case _:
            assert_never(hide.node_type)


# Function `is_template()`:
def is_template(node: FilterNode) -> bool:
    """Tell whether a node is a template directory: one holding
    `instances/`, an outline, an assembly or a `.kind.toml` (#L2).

    Arguments:
    * `node` (`FilterNode`): The node.

    Returns:
    * (`bool`): Whether it is.
    """
    return node.kind == DIRECTORY and any(
        child.path.name == INSTANCES or child.path.name.endswith(NOT_ITEMS)
        for child in node.children
    )
