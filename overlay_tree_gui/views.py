"""Views of the tree: rules of selector and effect (`T.g~6` Details.md,
"Schemas and Views", #k26-#k37; they replace `T.d~8`'s filters).

The tree shows its files one to one; a view changes how they are
shown, never anything on disk.  A view is a `NAME.view.toml`:

```
format = "1.0"
name = "Hide Templates"
description = "A template's own files; its tools lifted into it."
on_at_first = false

[[rule]]
type = "template"     # what it picks: type, role, glob, section
effect = "lift"       # what it does
```

A rule's selectors (all given must match): `type` (the application's
`node_type()`), `role` (a file's role in its `SCHEMA.toml`), `glob`
(the node's file name, case ignored), `section` (a top section of the
tree, `"designs"`).  Its `effect`: `hide` (the node and all under it),
`lift` (the node goes, its children take its place), `reveal` (shown
whatever hides it), `highlight` (with a `colour`, a `mark`, or both),
`expand`, `collapse`.  Keys this program does not know are ignored
(a newer minor format).

The effects fall in channels; only effects in one channel conflict
(#k32).  Views are given in rank order, highest first (#k33): in each
channel the highest view that speaks wins, but `reveal` beats `hide`
and `lift` from any view (#k35); in one view the first rule matching
speaks for it; marks add up; the colour is the highest view's, the
next view's colour its underline.  A hidden node takes everything
under it (#k34); a directory the views leave with nothing shown is
not shown, but one already empty still is (#j06); a hidden node's
marks go to its nearest shown ancestor (#j14).  Every node says why
it looks as it does (`Look.reasons`, #k36).  No Qt here.
"""

import ast
import copy
import fnmatch
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Generic, Protocol, Self, TypeVar, assert_never

from . import application, expressions, formats, identity, schema

# A view file's name ends with this.
VIEW_SUFFIX: str = ".view.toml"

# The package's views (read only).
PACKAGE_VIEWS: Path = identity.current().views

# A directory's kind, as `gui.tree.Kind` spells it.
DIRECTORY: str = "directory"

# Why a node revealed from outside is shown (`apply()`'s `revealed`).
FOCUSED: str = "its tab is focused"


class Section(StrEnum):
    """A top section of the tree a rule may hide whole (`T.d~8` #j57).

    Attributes:
    * `DESIGNS`: The Designs section, and the line above it.
    """

    DESIGNS = "designs"


class State(StrEnum):
    """A node's state a rule may pick by (`T.g~6` #k28), as the
    window knows it.

    Attributes:
    * `NEW`: Not yet seen by the person looking.
    * `CHANGED`: Changed since it was seen.
    * `IMPORTANT`: It has an Important issue.
    * `ISSUES`: It has any issue.
    """

    NEW = "new"
    CHANGED = "changed"
    IMPORTANT = "important"
    ISSUES = "issues"


def no_states(_path: Path) -> frozenset[State]:
    """Return no states (the default for `apply()`).

    Arguments:
    * `_path` (`Path`): The node's path (unused).

    Returns:
    * (`frozenset[State]`): None.
    """
    return frozenset()


class Effect(StrEnum):
    """What a rule does to the nodes it picks (#k27).

    Attributes:
    * `HIDE`: The node goes, and everything under it.
    * `LIFT`: The node goes; its children take its place.
    * `REVEAL`: The node is shown, whatever hides it (#k35).
    * `HIGHLIGHT`: The node gets a colour, a mark, or both.
    * `EXPAND`: The node is shown open.
    * `COLLAPSE`: The node is shown closed.
    """

    HIDE = "hide"
    LIFT = "lift"
    REVEAL = "reveal"
    HIGHLIGHT = "highlight"
    EXPAND = "expand"
    COLLAPSE = "collapse"


class Channel(StrEnum):
    """The channels effects fall in: only effects in one conflict
    (#k32).

    Attributes:
    * `VISIBILITY`: Hide, lift, reveal.
    * `HIGHLIGHT`: Colours and marks.
    * `EXPANSION`: Expand, collapse.
    """

    VISIBILITY = "visibility"
    HIGHLIGHT = "highlight"
    EXPANSION = "expansion"


def channel_of(effect: Effect) -> Channel:
    """Return the channel an effect falls in.

    Arguments:
    * `effect` (`Effect`): The effect.

    Returns:
    * (`Channel`): Its channel.
    """
    match effect:
        case Effect.HIDE | Effect.LIFT | Effect.REVEAL:
            return Channel.VISIBILITY
        case Effect.HIGHLIGHT:
            return Channel.HIGHLIGHT
        case Effect.EXPAND | Effect.COLLAPSE:
            return Channel.EXPANSION
        case _:
            assert_never(effect)


class ViewError(ValueError):
    """A view file that can not be read: the message names it."""


# Class `Rule`:
# Each attribute is one key of its table; grouping them would not read
# better.
@dataclass(frozen=True, slots=True)
class Rule:  # pylint: disable=too-many-instance-attributes
    """One `[[rule]]` table: what it picks, and what it does.

    Attributes:
    * `effect` (`Effect`): What it does.
    * `type` (`str`): The node type it picks, one of the application's
      `node_types()`; "" for any.
    * `role` (`str`): The file role it picks (`schema.Role`); "" for
      any.
    * `glob` (`str`): The file names it picks, case ignored; "" for
      any.
    * `section` (`Section | None`): The top section it hides whole,
      or `None` (#j57).
    * `state` (`str`): The node state it picks (a `State`); "" for
      any.
    * `where` (`str`): An expression the item's values must meet
      (`expressions`, #k29); "" for any.
    * `colour` (`str`): A highlight's colour (a Qt colour name or
      `#rrggbb`); "" for none.
    * `mark` (`str`): A highlight's mark, a few characters; "" for
      none.

    Constructor:
    * `Rule(effect, type="", role="", glob="", section=None,
      colour="", mark="", state="", where="")`
    """

    # Constructor arguments:
    effect: Effect = field(init=True)
    type: str = field(init=True, default="")
    role: str = field(init=True, default="")
    glob: str = field(init=True, default="")
    section: Section | None = field(init=True, default=None)
    colour: str = field(init=True, default="")
    mark: str = field(init=True, default="")
    state: str = field(init=True, default="")
    where: str = field(init=True, default="")

    def __post_init__(self) -> None:
        """Check that it picks something, a section alone and only to
        hide it, and that a highlight shows something.

        Raises:
        * `ValueError`: When it does not.
        """
        if not (
            self.type
            or self.role
            or self.glob
            or self.section
            or self.state
            or self.where
        ):
            raise ValueError(
                "give one of type, role, glob, state, where, section"
            )
        if self.where:
            parsed(self.where)  # Refused here, when it is read.
        picks: tuple[str, ...] = (
            self.type,
            self.role,
            self.glob,
            self.state,
            self.where,
        )
        if self.section is not None and (
            any(picks) or self.effect != Effect.HIDE
        ):
            raise ValueError("a section is given alone, to hide")
        if self.effect == Effect.HIGHLIGHT and not (self.colour or self.mark):
            raise ValueError("a highlight gives a colour or a mark")


# Class `View`:
@dataclass(frozen=True, slots=True)
class View:
    """A view: a name and its rules.

    Attributes:
    * `name` (`str`): Its name, as its box shows it.
    * `description` (`str`): What it does, in words.
    * `on_at_first` (`bool`): Whether it is on at the first start
      (#j11, #k39).
    * `rules` (`tuple[Rule, ...]`): Its `[[rule]]` tables, in order.
    * `path` (`Path`): Its file.

    Constructor:
    * `View(name, description, on_at_first, rules, path)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    description: str = field(init=True)
    on_at_first: bool = field(init=True)
    rules: tuple[Rule, ...] = field(init=True)
    path: Path = field(init=True)


# Function `read_view()`:
def read_view(path: Path) -> View:
    """Read a view file.

    Arguments:
    * `path` (`Path`): The `NAME.view.toml`.

    Returns:
    * (`View`): The view.

    Raises:
    * `ViewError`: When it can not be read, naming the file and why.
    """
    try:
        with path.open("rb") as file:
            data: dict[str, object] = tomllib.load(file)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ViewError(f"{path}: {error}") from error
    problem: str = formats.problem(data)
    if problem:
        raise ViewError(f"{path}: {problem}")

    # The name, description and first state.
    name: object = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ViewError(f"{path}: no name")
    description: object = data.get("description", "")
    if not isinstance(description, str):
        raise ViewError(f"{path}: description is not a string")
    first: object = data.get("on_at_first", False)
    if not isinstance(first, bool):
        raise ViewError(f"{path}: on_at_first is not true or false")

    # The `[[rule]]` tables.
    tables: object = data.get("rule", [])
    if not isinstance(tables, list) or not tables:
        raise ViewError(f"{path}: no [[rule]] tables")
    rules: list[Rule] = []
    index: int
    table: object
    for index, table in enumerate(tables, start=1):
        try:
            rules.append(read_rule(table))
        except (TypeError, ValueError) as error:
            raise ViewError(f"{path}: [[rule]] {index}: {error}") from error
    return View(name.strip(), description.strip(), first, tuple(rules), path)


# Function `read_rule()`:
def read_rule(table: object) -> Rule:
    """Read one `[[rule]]` table.

    Arguments:
    * `table` (`object`): The table, as read.

    Returns:
    * (`Rule`): The rule.

    Raises:
    * `TypeError`: When it is not a table, or a value not a string.
    * `ValueError`: When a value is wrong.
    """
    if not isinstance(table, dict):
        raise TypeError("not a table")
    text: dict[str, str] = {}
    key: str
    for key in (
        "effect",
        "type",
        "role",
        "glob",
        "section",
        "colour",
        "mark",
        "state",
        "where",
    ):
        value: object = table.get(key, "")
        if not isinstance(value, str):
            raise TypeError(f"{key} is not a string")
        text[key] = value

    # Each value one the program knows.
    if text["effect"] not in set(Effect):
        raise ValueError(
            f"effect {text['effect']!r} is not one of {', '.join(Effect)}"
        )
    known: tuple[str, ...] = application.current().node_types()
    if text["type"] and text["type"] not in known:
        raise ValueError(
            f"type {text['type']!r} is not one of "
            f"{', '.join(known) or '(none)'}"
        )
    if text["role"] and text["role"] not in set(schema.Role):
        raise ValueError(
            f"role {text['role']!r} is not one of {', '.join(schema.Role)}"
        )
    if text["state"] and text["state"] not in set(State):
        raise ValueError(
            f"state {text['state']!r} is not one of {', '.join(State)}"
        )
    if text["section"] and text["section"] not in set(Section):
        raise ValueError(
            f"section {text['section']!r} is not one of {', '.join(Section)}"
        )
    return Rule(
        Effect(text["effect"]),
        text["type"],
        text["role"],
        text["glob"],
        Section(text["section"]) if text["section"] else None,
        text["colour"],
        text["mark"],
        text["state"],
        text["where"],
    )


# Function `hidden_sections()`:
def hidden_sections(views: Sequence[View]) -> set[Section]:
    """Return the top sections the views hide whole (#j57).

    Arguments:
    * `views` (`Sequence[View]`): The views on.

    Returns:
    * (`set[Section]`): The sections.
    """
    return {
        rule.section
        for each in views
        for rule in each.rules
        if rule.section is not None
    }


# Function `read_views()`:
def read_views(directory: Path = PACKAGE_VIEWS) -> list[View]:
    """Read a directory's views, each in a directory of its own
    (`hide_pages/hide_pages.view.toml`, its `README.md` beside it,
    `T.d~8` #j60, #k40), or loose; in the order of their paths.

    Arguments:
    * `directory` (`Path`): Where the views are.

    Returns:
    * (`list[View]`): The views; none when it is not there.

    Raises:
    * `ViewError`: When one can not be read.
    """
    if directory == Path() or not directory.is_dir():
        return []  # `Path()`: the application ships none.
    found: list[Path] = [
        *directory.glob(f"*{VIEW_SUFFIX}"),
        *directory.glob(f"*/*{VIEW_SUFFIX}"),
    ]
    return [read_view(path) for path in sorted(found)]


class ViewNode(Protocol):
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
N = TypeVar("N", bound=ViewNode)


# Class `Look`:
@dataclass(slots=True)
class Look:
    """How the views show one node, and why (#k36).

    Attributes (alphabetized):
    * `colour` (`str`): Its highlight colour; "" for none.
    * `expanded` (`bool | None`): Shown open (`True`), closed
      (`False`), or as the tree likes (`None`).
    * `marks` (`list[str]`): Its marks, highest view first.
    * `reasons` (`list[str]`): Why it looks as it does, one line each.
    * `underline` (`str`): The next view's colour, as an underline;
      "" for none.

    Constructor:
    * `Look()`
    """

    # Remaining attributes (alphabetized):
    colour: str = field(init=False, default="")
    expanded: bool | None = field(init=False, default=None)
    marks: list[str] = field(init=False, default_factory=list)
    reasons: list[str] = field(init=False, default_factory=list)
    underline: str = field(init=False, default="")


# Class `Viewed`:
@dataclass(slots=True)
class Viewed(Generic[N]):
    """A tree as the views leave it.

    Attributes:
    * `root` (`N`): The copy of the tree (the root is never hidden).
    * `hidden_by` (`dict[Path, str]`): Each hidden node's path, and
      the name of the view hiding it (#j13).
    * `marks_to` (`dict[Path, Path]`): Each hidden node's path, and
      its nearest shown ancestor's, which carries its marks (#j14).
    * `looks` (`dict[Path, Look]`): Each node's look, when a view
      speaks of it.
    * `used` (`set[tuple[str, int]]`): Each rule that picked a node,
      as its view's name and its place, from 0 (#k36).
    * `focus_kept` (`bool`): Whether a node is shown only because it
      is, or holds, the node revealed from outside: a view would
      hide it otherwise.

    Constructor:
    * `Viewed(root)`
    """

    # Constructor arguments:
    root: N = field(init=True)

    # Remaining attributes (alphabetized):
    hidden_by: dict[Path, str] = field(init=False, default_factory=dict)
    looks: dict[Path, Look] = field(init=False, default_factory=dict)
    marks_to: dict[Path, Path] = field(init=False, default_factory=dict)
    used: set[tuple[str, int]] = field(init=False, default_factory=set)
    focus_kept: bool = field(init=False, default=False)


# Function `apply()`:
def apply(
    root: N,
    views: Sequence[View],
    states: Callable[[Path], frozenset[State]] = no_states,
    revealed: frozenset[Path] = frozenset(),
) -> Viewed[N]:
    """Show a tree as the views say, in a copy.

    Arguments:
    * `root` (`N`): The tree; it is not changed.
    * `views` (`Sequence[View]`): The views on, highest rank first.
    * `states` (`Callable[[Path], frozenset[State]]`): A node's
      states, by its path, for rules picking by `state`.
    * `revealed` (`frozenset[Path]`): Nodes shown whatever hides them,
      as a view's reveal does: the node of the tab focused (#k35).

    Returns:
    * (`Viewed[N]`): The copy, each node's look, and where each hidden
      node went.
    """
    seen: _Seen = _Seen(views, states, revealed)
    _survey(root, seen)
    viewed: Viewed[N] = Viewed(copy.copy(root))
    viewed.root.children = _children(root, root.path, seen, viewed)
    viewed.used = seen.used
    return viewed


# Function `idle_rules()`:
def idle_rules(
    views: Sequence[View], viewed: Sequence[Viewed[N]]
) -> list[str]:
    """Return the rules that picked no node in any of these trees, each
    as "VIEW: rule N" (from 1): most likely a mistake (#k36).

    Arguments:
    * `views` (`Sequence[View]`): The views applied.
    * `viewed` (`Sequence[Viewed[N]]`): The trees they were applied
      to.

    Returns:
    * (`list[str]`): The idle rules, in the views' order.
    """
    used: set[tuple[str, int]] = set()
    each: Viewed[N]
    for each in viewed:
        used |= each.used
    return [
        f"{view.name}: rule {index + 1}"
        for view in views
        for index, rule in enumerate(view.rules)
        if rule.section is None and (view.name, index) not in used
    ]


# Class `_Seen`:
@dataclass(slots=True)
class _Seen:
    """What the views say of every node, worked out before the tree
    is made (`apply()`).

    Attributes:
    * `views` (`Sequence[View]`): The views on, highest first.
    * `states` (`Callable[[Path], frozenset[State]]`): A node's
      states.
    * `revealed` (`frozenset[Path]`): The nodes revealed from outside.
    * `said` (`dict[Path, dict[Channel, list[tuple[str, Rule]]]]`):
      What each view says of each node, by channel.
    * `holding` (`dict[Path, str]`): Each node shown because it is, or
      holds, a node revealed, and why.
    * `used` (`set[tuple[str, int]]`): The rules that picked a node.

    Constructor:
    * `_Seen(views, states, revealed)`
    """

    # Constructor arguments:
    views: Sequence[View] = field(init=True)
    states: Callable[[Path], frozenset[State]] = field(init=True)
    revealed: frozenset[Path] = field(init=True)

    # Remaining attributes (alphabetized):
    holding: dict[Path, str] = field(init=False, default_factory=dict)
    used: set[tuple[str, int]] = field(init=False, default_factory=set)
    said: dict[Path, dict[Channel, list[tuple[str, Rule]]]] = field(
        init=False, default_factory=dict
    )


# Function `_survey()`:
def _survey(node: ViewNode, seen: _Seen) -> str:
    """Work out what the views say of every node under one, and which
    are, or hold, a node revealed (#k35).

    Arguments:
    * `node` (`ViewNode`): The node.
    * `seen` (`_Seen`): Where it is kept.

    Returns:
    * (`str`): Why something at or under the node is revealed; "" for
      nothing.
    """
    siblings: frozenset[str] = frozenset(
        child.path.name for child in node.children
    )
    why: str = ""
    child: ViewNode
    for child in node.children:
        said: dict[Channel, list[tuple[str, Rule]]] = _said(
            child, seen, siblings
        )
        seen.said[child.path] = said
        revealing: list[str] = [
            name
            for name, rule in said.get(Channel.VISIBILITY, [])
            if rule.effect == Effect.REVEAL
        ]
        own: str = (
            FOCUSED
            if child.path in seen.revealed
            else f"{revealing[0]} reveals it"
            if revealing
            else ""
        )
        below: str = _survey(child, seen)
        reason: str = own or (f"it holds a node: {below}" if below else "")
        if reason:
            seen.holding[child.path] = reason
            why = why or own or below
    return why


# Function `_children()`:
def _children(node: N, shown: Path, seen: _Seen, viewed: Viewed[N]) -> list[N]:
    """Return a node's children as the views leave them.

    Arguments:
    * `node` (`N`): The node.
    * `shown` (`Path`): The nearest shown node's path, at or above it.
    * `seen` (`_Seen`): What the views say of each node.
    * `viewed` (`Viewed[N]`): Where looks and hidden nodes go.

    Returns:
    * (`list[N]`): The copies of the children kept, lifted ones in
      their hidden parent's place.
    """
    kept: list[N] = []
    child: N
    for child in node.children:
        said: dict[Channel, list[tuple[str, Rule]]] = seen.said[child.path]
        holding: str = seen.holding.get(child.path, "")
        look: Look = _look(said, holding)
        if look.reasons:
            viewed.looks[child.path] = look
        winner: tuple[str, Rule] | None = _visibility(said)
        if holding:
            viewed.focus_kept |= winner is not None and FOCUSED in holding
            winner = None
        if winner is None:
            # Shown: its own children viewed, unless a directory they
            # leave with nothing shown (#j06).
            twin: N = copy.copy(child)
            twin.children = _children(child, child.path, seen, viewed)
            if (
                child.children
                and not twin.children
                and child.kind == DIRECTORY
            ):
                _record(child, shown, _by(child, viewed), viewed)
                continue
            kept.append(twin)
            continue
        name: str
        rule: Rule
        name, rule = winner
        viewed.hidden_by[child.path] = name
        viewed.marks_to[child.path] = shown
        if rule.effect == Effect.LIFT:
            kept += _children(child, shown, seen, viewed)
        else:
            _prune(child, shown, name, viewed)
    return kept


# Function `_said()`:
def _said(
    node: ViewNode, seen: _Seen, siblings: frozenset[str]
) -> dict[Channel, list[tuple[str, Rule]]]:
    """Return what each view says of a node, by channel, highest view
    first: in each view, the first rule matching in each channel.

    Arguments:
    * `node` (`ViewNode`): The node.
    * `seen` (`_Seen`): The views, and the node's states.
    * `siblings` (`frozenset[str]`): The names in its directory,
      itself included.

    Returns:
    * (`dict[Channel, list[tuple[str, Rule]]]`): Per channel, each
      view's name and rule.
    """
    said: dict[Channel, list[tuple[str, Rule]]] = {}
    states: frozenset[State] | None = None
    each: View
    for each in seen.views:
        spoken: set[Channel] = set()
        index: int
        rule: Rule
        for index, rule in enumerate(each.rules):
            channel: Channel = channel_of(rule.effect)
            if channel in spoken or not matches(rule, node, siblings):
                continue
            if rule.state:
                states = seen.states(node.path) if states is None else states
                if State(rule.state) not in states:
                    continue
            seen.used.add((each.name, index))
            spoken.add(channel)
            said.setdefault(channel, []).append((each.name, rule))
    return said


# Function `_visibility()`:
def _visibility(
    said: dict[Channel, list[tuple[str, Rule]]],
) -> tuple[str, Rule] | None:
    """Return the view and rule hiding or lifting a node, or `None`
    when it is shown: the highest view speaking wins, but a reveal
    from any view beats them (#k33, #k35).

    Arguments:
    * `said` (`dict[Channel, list[tuple[str, Rule]]]`): What the
      views say of it.

    Returns:
    * (`tuple[str, Rule] | None`): The winner, `None` when shown.
    """
    spoken: list[tuple[str, Rule]] = said.get(Channel.VISIBILITY, [])
    if not spoken or any(rule.effect == Effect.REVEAL for _, rule in spoken):
        return None
    return spoken[0]


# Function `_look()`:
def _look(said: dict[Channel, list[tuple[str, Rule]]], holding: str) -> Look:
    """Return a node's look from what the views say, with the reasons.

    Arguments:
    * `said` (`dict[Channel, list[tuple[str, Rule]]]`): What the
      views say of it.
    * `holding` (`str`): Why it is shown as, or above, a node revealed;
      "" when it is not.

    Returns:
    * (`Look`): Its look.
    """
    look: Look = Look()

    # Visibility: the winner, and who lost to it.
    spoken: list[tuple[str, Rule]] = said.get(Channel.VISIBILITY, [])
    revealed: list[str] = [
        name for name, rule in spoken if rule.effect == Effect.REVEAL
    ]
    name: str
    rule: Rule
    if revealed:
        look.reasons.append(f"shown by {revealed[0]}")
        look.reasons += [
            f"{name} would {rule.effect} it, but {revealed[0]} reveals it"
            for name, rule in spoken
            if rule.effect != Effect.REVEAL
        ]
    elif holding:
        look.reasons.append(f"shown: {holding}")
        look.reasons += [
            f"{name} would {rule.effect} it" for name, rule in spoken
        ]
    elif spoken:
        name, rule = spoken[0]
        look.reasons.append(f"{_done(rule.effect)} by {name}")
        look.reasons += [
            f"{other} would {each.effect} it, but ranks lower"
            for other, each in spoken[1:]
        ]

    # Highlights: the first colour, the next as an underline; marks
    # add up.
    colours: list[tuple[str, str]] = [
        (name, rule.colour)
        for name, rule in said.get(Channel.HIGHLIGHT, [])
        if rule.colour
    ]
    if colours:
        look.colour = colours[0][1]
        look.reasons.append(f"coloured by {colours[0][0]}")
    if len(colours) > 1:
        look.underline = colours[1][1]
        look.reasons.append(f"underlined by {colours[1][0]}")
    for name, rule in said.get(Channel.HIGHLIGHT, []):
        if rule.mark and rule.mark not in look.marks:
            look.marks.append(rule.mark)
            look.reasons.append(f"marked {rule.mark} by {name}")

    # Expansion: the highest view speaking.
    expansion: list[tuple[str, Rule]] = said.get(Channel.EXPANSION, [])
    if expansion:
        name, rule = expansion[0]
        look.expanded = rule.effect == Effect.EXPAND
        look.reasons.append(f"{_done(rule.effect)} by {name}")
    return look


# Function `_done()`:
def _done(effect: Effect) -> str:
    """Return an effect as done ("hidden", "lifted").

    Arguments:
    * `effect` (`Effect`): The effect.

    Returns:
    * (`str`): The word.
    """
    match effect:
        case Effect.HIDE:
            return "hidden"
        case Effect.LIFT:
            return "lifted"
        case Effect.REVEAL:
            return "shown"
        case Effect.HIGHLIGHT:
            return "highlighted"
        case Effect.EXPAND:
            return "opened"
        case Effect.COLLAPSE:
            return "closed"
        case _:
            assert_never(effect)


# Function `_by()`:
def _by(node: N, viewed: Viewed[N]) -> str:
    """Return the view that emptied a directory: the one hiding its
    first hidden descendant.

    Arguments:
    * `node` (`N`): The directory.
    * `viewed` (`Viewed[N]`): The hidden nodes so far.

    Returns:
    * (`str`): The view's name, or `""`.
    """
    child: N
    for child in node.children:
        if child.path in viewed.hidden_by:
            return viewed.hidden_by[child.path]
        name: str = _by(child, viewed)
        if name:
            return name
    return ""


# Function `_record()`:
def _record(node: N, shown: Path, name: str, viewed: Viewed[N]) -> None:
    """Record a node hidden, and everything under it sent to `shown`.

    Arguments:
    * `node` (`N`): The node.
    * `shown` (`Path`): Its nearest shown ancestor's path.
    * `name` (`str`): The view hiding it.
    * `viewed` (`Viewed[N]`): Where it is recorded.
    """
    viewed.hidden_by.setdefault(node.path, name)
    viewed.marks_to[node.path] = shown
    _prune(node, shown, name, viewed)


# Function `_prune()`:
def _prune(node: N, shown: Path, name: str, viewed: Viewed[N]) -> None:
    """Record everything under a hidden node hidden with it (#k34).

    Arguments:
    * `node` (`N`): The hidden node.
    * `shown` (`Path`): Its nearest shown ancestor's path.
    * `name` (`str`): The view hiding it.
    * `viewed` (`Viewed[N]`): Where they are recorded.
    """
    child: N
    for child in node.children:
        viewed.hidden_by.setdefault(child.path, name)
        viewed.marks_to[child.path] = shown
        _prune(child, shown, name, viewed)


# Function `matches()`:
def matches(rule: Rule, node: ViewNode, siblings: frozenset[str]) -> bool:
    """Tell whether a rule picks a node: every selector it gives.

    Arguments:
    * `rule` (`Rule`): The rule.
    * `node` (`ViewNode`): The node.
    * `siblings` (`frozenset[str]`): The names in its directory,
      itself included.

    Returns:
    * (`bool`): Whether it is picked.
    """
    if rule.section is not None:
        return False  # A section, not a node (#j57).
    if rule.glob and not fnmatch.fnmatchcase(
        node.path.name.lower(), rule.glob.lower()
    ):
        return False
    hook: application.Application = application.current()
    if rule.type and hook.node_type(node.path, siblings) != rule.type:
        return False
    if rule.role:
        top: Path | None = hook.root_of(node.path)
        if top is None or schema.facts(node.path, top).role != rule.role:
            return False
    if rule.where:
        data: dict[str, object] = {
            **hook.item_data(node.path),
            "file": node.path.name,
        }
        return expressions.evaluate(parsed(rule.where), data, hook.quantity)
    return True


# Function `parsed()`:
@lru_cache(maxsize=256)
def parsed(where: str) -> ast.expr:
    """Return a `where`, parsed once (`expressions.parse()`).

    Arguments:
    * `where` (`str`): The expression.

    Returns:
    * (`ast.expr`): Its tree.

    Raises:
    * `ValueError`: When it is refused.
    """
    return expressions.parse(where)
