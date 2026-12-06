"""One tree: the layers switched on, mixed (`T.d~8` #i17, #i20, #S5).

The switches decide what the tree holds.  The other shop layers (the
library, the shops followed) are mixed into the user's shop last
clicked: a node only they have shows grey with its layer's short
name, `drill (Pat)`; a file that differs from the shop's shows beside
it the same way; an identical one is not shown again (#h27, #i20.1).
Before the user has a shop, each other shop is its own top node
beside `Your_Shop_Please_Rename` (#i27).  A grey node is dragged onto
a shop as any node is, and lands at its own relative path with what
it needs (`copying.copy_item()`, #h39, #h40).

No Qt here.
"""

import copy
import re
from pathlib import Path

from ..layers import digest
from .tree import DIRECTORY, SHOP, Node

# What separates a layer name's words.
WORDS: re.Pattern[str] = re.compile(r"[\s_]+")


# Function `short_names()`:
def short_names(names: list[str]) -> dict[str, str]:
    """Return each layer's name as its nodes show it: its first word
    when no other layer's starts the same, else the whole name
    (`T.d~8` #i20.1).

    Arguments:
    * `names` (`list[str]`): The layers' names.

    Returns:
    * (`dict[str, str]`): Each name's short form.
    """

    def first(name: str) -> str:
        """Return a name's first word."""
        return WORDS.split(name.strip())[0] or name

    firsts: list[str] = [first(name).casefold() for name in names]
    return {
        name: first(name)
        if firsts.count(first(name).casefold()) == 1
        else name
        for name in names
    }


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
def marked(node: Node, layer: str, short: str, *, every: bool = True) -> Node:
    """Return a copy of a node, and all under it, from another layer:
    grey, labelled with the layer's short name (#h67d, #i20.1).

    Arguments:
    * `node` (`Node`): The node.
    * `layer` (`str`): Its layer's name.
    * `short` (`str`): The name as shown.
    * `every` (`bool`): True to label every node (mixed into a shop),
      False for the copy's top only (a layer on its own).

    Returns:
    * (`Node`): The copy.
    """
    made: Node = copy.deepcopy(node)
    each: Node
    for each in made.walk():
        if every or each is made:
            each.shown = f"{each.label()} ({short})"
        each.layer = layer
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
def merge(  # pylint: disable=too-many-arguments
    into: Node,
    into_base: Path,
    other: Node,
    other_base: Path,
    *,
    layer: str,
    short: str,
) -> None:
    """Mix one layer's nodes into a tree, in place.

    Arguments:
    * `into` (`Node`): The tree's node (a copy: changed).
    * `into_base` (`Path`): Its shop's directory.
    * `other` (`Node`): The layer's node at the same place.
    * `other_base` (`Path`): The layer's shop's directory.
    * `layer` (`str`): The layer's name.
    * `short` (`str`): The layer's name as shown.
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
            into.children.append(marked(child, layer, short))
        elif child.kind in (DIRECTORY, SHOP) or child.children:
            merge(
                match,
                into_base,
                child,
                other_base,
                layer=layer,
                short=short,
            )
        elif not same_file(child.path, match.path):
            into.children.append(marked(child, layer, short))


# Function `one_tree()`:
def one_tree(
    owns: list[Node],
    target: Path | None,
    others: list[tuple[str, Node]],
    first: Node | None = None,
) -> list[Node]:
    """Return the shops' top nodes: one's own, the others mixed into
    the one last clicked; or, before one has a shop, the empty one
    and each other shop on its own (`T.d~8` #i17, #i27).

    Arguments:
    * `owns` (`list[Node]`): One's own shops' roots switched on.
    * `target` (`Path | None`): The shop last clicked (its
      directory); `None` (or one not shown) for the first.
    * `others` (`list[tuple[str, Node]]`): Each other shop layer
      switched on: its name and root, highest first.
    * `first` (`Node | None`): `Your_Shop_Please_Rename`, while the
      user has no shop.

    Returns:
    * (`list[Node]`): The top nodes, in order.
    """
    shorts: dict[str, str] = short_names([name for name, _ in others])
    name: str
    root: Node
    if first is not None or not owns:
        alone: list[Node] = [
            marked(root, name, shorts[name], every=False)
            for name, root in others
        ]
        return [first, *alone] if first is not None else alone
    bases: list[Path] = [base_of(own).resolve() for own in owns]
    at: int = 0
    if target is not None and target.resolve() in bases:
        at = bases.index(target.resolve())
    mixed: Node = copy.deepcopy(owns[at])
    for name, root in others:
        merge(
            mixed,
            base_of(owns[at]),
            root,
            base_of(root),
            layer=name,
            short=shorts[name],
        )
    return [*owns[:at], mixed, *owns[at + 1 :]]
