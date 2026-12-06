"""The Browsing tab: other shops beside your own (`T.d~8` #S6).

[Browse], on the tree's top line, opens one tab, "(Browsing)", like
any tab (#h49a, #h73).  It shows one tree: the shop compared with
(the user's shop shown, #h67c), and mixed into it every other shop
layer (the library, the shops followed): a node only they have
shows with its layer's name, `NAME (layer)`; a file that differs
from the shop's shows beside it as `NAME.N (layer)`; an identical
one is not shown again (#h27, #h67b, #h67d).  A node is dragged from
it onto a shop as from the tree, and lands at its own relative path
with what it needs (`copying.copy_item()`, #h39, #h40).
"""

import copy
from pathlib import Path

from ..layers import digest
from ..packages import require
from .tree import DIRECTORY, SHOP, Node

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtGui import QBrush, QColor  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QVBoxLayout,
    QWidget,
)

from .views import TreeView  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The tab's node, a name in parentheses: never a file's.
BROWSING_TAB: str = "(Browsing)"

# Other layers' items are grey, read only (`T.d~8` #h67d, #h78): a mid
# grey, readable on light and dark.
OTHER_LAYER_COLOR: str = "#8a8a8a"


# Function `base_of()`:
def base_of(root: Node) -> Path:
    """Return the directory a shop's root stands for.

    Arguments:
    * `root` (`Node`): A shop's root (its `shop.toml`, or its
      directory).

    Returns:
    * (`Path`): The shop's directory.
    """
    return root.path.parent if root.path.suffix == ".toml" else root.path


# Function `relative()`:
def relative(node: Node, base: Path) -> str:
    """Return a node's key: its path in its shop, case ignored (#h47).

    Arguments:
    * `node` (`Node`): The node.
    * `base` (`Path`): Its shop's directory.

    Returns:
    * (`str`): The key ("" for a node outside the shop).
    """
    try:
        return node.path.relative_to(base).as_posix().casefold()
    except ValueError:
        return ""


# Function `marked()`:
def marked(node: Node, layer: str, suffix: str = "") -> Node:
    """Return a copy of a node, and all under it, labelled with its
    layer's name (#h67d).

    Arguments:
    * `node` (`Node`): The node.
    * `layer` (`str`): Its layer's name.
    * `suffix` (`str`): Added to its name (`.1` beside a file that
      differs).

    Returns:
    * (`Node`): The copy.
    """
    made: Node = copy.deepcopy(node)
    for each in made.walk():
        shown: str = each.label()
        if each is made and suffix:
            # After the name when the label shows it, else at its end
            # (a tool's label is made from its sizes).
            shown = (
                shown.replace(each.name, f"{each.name}{suffix}", 1)
                if each.name in shown
                else f"{shown}{suffix}"
            )
        each.shown = f"{shown} ({layer})"
    return made


# Function `same_file()`:
def same_file(one: Path, other: Path) -> bool:
    """Return whether two files hold the same bytes.

    Arguments:
    * `one` (`Path`): A file.
    * `other` (`Path`): Another.

    Returns:
    * (`bool`): True when both are files with the same hash.
    """
    try:
        return (
            one.is_file()
            and other.is_file()
            and (digest(one) == digest(other))
        )
    except OSError:
        return False


# Function `merge()`:
def merge(
    into: Node, into_base: Path, other: Node, other_base: Path, layer: str
) -> None:
    """Mix one layer's nodes into a tree, in place.

    Arguments:
    * `into` (`Node`): The tree's node (a copy: changed).
    * `into_base` (`Path`): Its shop's directory.
    * `other` (`Node`): The layer's node at the same place.
    * `other_base` (`Path`): The layer's shop's directory.
    * `layer` (`str`): The layer's name.
    """
    child: Node
    for child in other.children:
        key: str = relative(child, other_base)
        match: Node | None = next(
            (
                each
                for each in into.children
                if relative(each, into_base) == key and key
            ),
            None,
        )
        if match is None:
            into.children.append(marked(child, layer))
        elif child.kind in (DIRECTORY, SHOP) or child.children:
            merge(match, into_base, child, other_base, layer)
        elif not same_file(child.path, match.path):
            count: int = sum(
                1
                for each in into.children
                if each.name.startswith(f"{match.name}.")
            )
            into.children.append(marked(child, layer, f".{count + 1}"))


# Function `browsed()`:
def browsed(own: Node | None, others: list[tuple[str, Node]]) -> list[Node]:
    """Return the Browsing tree's roots: the shop compared with, the
    other layers mixed in (#h67b), then each layer's root alone, for
    its buttons; without a shop, the layers side by side.

    Arguments:
    * `own` (`Node | None`): The user's shop's root, if any.
    * `others` (`list[tuple[str, Node]]`): Each other layer's name
      and root, highest first.

    Returns:
    * (`list[Node]`): The roots.
    """
    if own is None:
        return [marked(root, name) for name, root in others]
    mixed: Node = copy.deepcopy(own)
    name: str
    root: Node
    for name, root in others:
        merge(mixed, base_of(own), root, base_of(root), name)

    # Each layer's root too, with nothing under it: where its own
    # buttons are ([Update Source], [Copy Shop]).
    handles: list[Node] = []
    for name, root in others:
        handle: Node = copy.copy(root)
        handle.children = []
        handle.shown = f"{root.label()} ({name})"
        handles.append(handle)
    return [mixed, *handles]


# Class `BrowseView`:
class BrowseView(QWidget):
    """The Browsing tab's view: what it is compared with, and its tree.

    Attributes:
    * `add_button` (`QPushButton`): [Add Source]: follow a shop or a
      notes layer (`T.d~8` #h81).
    * `compared` (`QLabel`): "Compared with: SHOP".
    * `tree` (`TreeView`): The merged tree.
    """

    def __init__(self) -> None:
        """Make the view, empty."""
        super().__init__()
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        line: QHBoxLayout = QHBoxLayout()
        self.add_button: QPushButton = QPushButton("Add Source")
        self.add_button.setToolTip(
            "Follow a shop or someone's notes: an archive, a GitHub, git "
            "or hg repository, or a directory"
        )
        line.addWidget(self.add_button)
        line.addStretch(1)
        layout.addLayout(line)
        self.compared: QLabel = QLabel()
        self.compared.setObjectName("browseCompared")
        layout.addWidget(self.compared)
        self.tree: TreeView = TreeView()
        self.tree.setObjectName("browseTree")
        layout.addWidget(self.tree, 1)

    def fill(
        self, own: Node | None, others: list[tuple[str, Node]], version: int
    ) -> None:
        """Show the shop compared with and the other layers.

        Arguments:
        * `own` (`Node | None`): The user's shop's root, if any.
        * `others` (`list[tuple[str, Node]]`): Each other layer.
        * `version` (`int`): The model's tree version.
        """
        self.compared.setText(
            "Compared with: "
            + ("no shop of yours yet" if own is None else own.label())
        )
        self.tree.fill(browsed(own, others), version)

        # Other layers' items grey (#h67d, #h78).
        endings: tuple[str, ...] = tuple(f"({name})" for name, _ in others)
        grey: QBrush = QBrush(QColor(OTHER_LAYER_COLOR))
        found: QTreeWidgetItemIterator = QTreeWidgetItemIterator(self.tree)
        while found.value() is not None:
            item: QTreeWidgetItem = found.value()
            if item.text(0).endswith(endings):
                item.setForeground(0, grey)
            found += 1
