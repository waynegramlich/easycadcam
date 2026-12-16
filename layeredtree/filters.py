"""Filters and views of the tree (`T.g~6` Details.md, "Schemas,
Filters and Views", #k51-#k64; they replace the rules of `views.py`).

A filter picks nodes and says one verb about them (#k55), in a
`NAME.filter.toml`:

```toml
format = "1.0"
name = "Show tools"
description = "Every tool, each with the directories leading to it."
verb = "show"             # show, hide or keep
attribute = "tool"        # what it picks
lift = ["instances"]      # framework directories lifted away
```

* **Show**: what it picks is shown.
* **Hide**: what it picks is hidden.
* **Keep**: of what is shown so far, only what it picks stays.

It picks by `attribute` (a node carrying it), `type`, `role`, `glob`
(the file name, case ignored; one with `/` the path's last names,
`_diagrams/*.toml`), `state` (new, changed, important,
issues), `where` (a read only expression over an item's values,
`expressions`), `section` (a top section, `designs`), or `drawing`
(`true`: a diagram's drawing, `NAME.svg` or `NAME.dark.svg` with its
source in `_diagrams/`, `T.ge~4` #u32).  Each but `where` and
`drawing` may be one name or a list (any of them); every selector given
must match, and a filter giving none picks every node.  What it picks
it picks with everything under it.  The names are the schemas' data,
never the code's (#k62).

A view is a named, ordered list of filters, `NAME.view.toml`:

```toml
format = "1.0"
name = "Shopping"
description = "Every tool kind and tool not yet looked at."
filters = ["Show tool kinds", "Show tools", "Keep New and Changed"]
```

The filters run top to bottom; the last one that speaks of a node
decides (#k55).  A node no filter shows is hidden; a view with no Show
filter starts from everything shown.  The directories leading to a
shown node are shown as its framework, nothing else of them, and a
framework directory named in a filter's `lift` is lifted away, its
children in its place (#k56).  A directory that had children, none
left, is hidden too, unless a Show picked it (#j06).  Nodes revealed
from outside (the focused tab's node, a node with an Important issue,
#k35) are shown whatever the filters say.  A hidden node's marks go to
its nearest shown ancestor (#k34).  Every node says why it is shown or
hidden (`Filtered.reasons`).  No Qt here.
"""

import ast
import copy
import fnmatch
import re
import tomllib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Protocol, Self, assert_never

from . import application, expressions, formats, identity, schema

# The files' names end with these.
FILTER_SUFFIX: str = ".filter.toml"
VIEW_SUFFIX: str = ".view.toml"
MARK_SUFFIX: str = ".mark.toml"

# A directory's kind, as `gui.tree.Kind` spells it.
DIRECTORY: str = "directory"

# The selectors that may be one name or a list of them.
LISTED: tuple[str, ...] = (
    "attribute",
    "type",
    "role",
    "glob",
    "state",
    "section",
)

# The keys a filter and a view may hold.
FILTER_KEYS: frozenset[str] = frozenset(
    {
        formats.KEY,
        "name",
        "description",
        "verb",
        "where",
        "lift",
        "drawing",
        *LISTED,
    }
)
VIEW_KEYS: frozenset[str] = frozenset(
    {formats.KEY, "name", "description", "filters"}
)
MARK_KEYS: frozenset[str] = (FILTER_KEYS - {"verb", "lift", "section"}) | {
    "on_at_first",
    "mark",
    "colour",
}


class Verb(StrEnum):
    """What a filter says of the nodes it picks (#k55).

    Attributes:
    * `SHOW`: They are shown.
    * `HIDE`: They are hidden.
    * `KEEP`: Of what is shown so far, only they stay.
    """

    SHOW = "show"
    HIDE = "hide"
    KEEP = "keep"


class Section(StrEnum):
    """A top section of the tree a filter may pick whole (`T.d~8`
    #j57).

    Attributes:
    * `DESIGNS`: The Designs section, and the line above it.
    """

    DESIGNS = "designs"


class State(StrEnum):
    """A node's state a filter may pick by (`T.g~6` #k28), as the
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


class Fate(StrEnum):
    """What becomes of a node in the filtered tree.

    Attributes:
    * `SHOWN`: Shown, as the filters say (or revealed).
    * `FRAMEWORK`: Shown only as the way to a shown node (#k56).
    * `LIFTED`: Framework lifted away: its children take its place.
    * `HIDDEN`: Hidden, with everything under it not shown otherwise.
    """

    SHOWN = "shown"
    FRAMEWORK = "framework"
    LIFTED = "lifted"
    HIDDEN = "hidden"


class FilterError(ValueError):
    """A filter or view that can not be read or used: the message
    names it."""


# Class `Filter`:
# Each attribute is one key of its file; grouping them would not read
# better.
@dataclass(frozen=True, slots=True)
class Filter:  # pylint: disable=too-many-instance-attributes
    """A filter: what it picks, and its verb.

    Attributes:
    * `name` (`str`): Its name, as views list it.
    * `description` (`str`): What it does, in words.
    * `verb` (`Verb`): What it says of what it picks.
    * `attribute` (`tuple[str, ...]`): The attributes it picks by
      (any of them); none for any.
    * `type` (`tuple[str, ...]`): The node types it picks; none for
      any.
    * `role` (`tuple[str, ...]`): The file roles it picks
      (`schema.Role`); none for any.
    * `glob` (`tuple[str, ...]`): The file names it picks, case
      ignored; none for any.
    * `state` (`tuple[State, ...]`): The states it picks; none for
      any.
    * `where` (`str`): An expression over an item's values; "" for
      any.
    * `section` (`tuple[Section, ...]`): The top sections it picks
      whole; none: it picks nodes.
    * `lift` (`tuple[str, ...]`): The names (globs) of framework
      directories lifted away.
    * `path` (`Path`): Its file.
    * `drawing` (`bool`): True to pick only diagrams' drawings
      (`is_drawing()`, `T.ge~4` #u32).

    Constructor:
    * `Filter(name, description, verb, attribute, type, role, glob,
      state, where, section, lift, path, drawing)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    description: str = field(init=True)
    verb: Verb = field(init=True)
    attribute: tuple[str, ...] = field(init=True, default=())
    type: tuple[str, ...] = field(init=True, default=())
    role: tuple[str, ...] = field(init=True, default=())
    glob: tuple[str, ...] = field(init=True, default=())
    state: tuple[State, ...] = field(init=True, default=())
    where: str = field(init=True, default="")
    section: tuple[Section, ...] = field(init=True, default=())
    lift: tuple[str, ...] = field(init=True, default=())
    path: Path = field(init=True, default=Path())
    drawing: bool = field(init=True, default=False)


# Class `View`:
@dataclass(frozen=True, slots=True)
class View:
    """A view: a named, ordered list of filters (#k57).

    Attributes:
    * `name` (`str`): Its name.
    * `description` (`str`): What it shows, in words.
    * `filters` (`tuple[str, ...]`): Its filters' names, in order.
    * `path` (`Path`): Its file.

    Constructor:
    * `View(name, description, filters, path)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    description: str = field(init=True)
    filters: tuple[str, ...] = field(init=True)
    path: Path = field(init=True, default=Path())


# Function `_load()`:
def _load(path: Path, keys: frozenset[str]) -> dict[str, object]:
    """Read a filter's or view's file, checking its format and keys.

    Arguments:
    * `path` (`Path`): The file.
    * `keys` (`frozenset[str]`): The keys it may hold.

    Returns:
    * (`dict[str, object]`): It, as read.

    Raises:
    * `FilterError`: When it can not be read, is of a format we can not
      read, or holds a key we do not know (a misspelled selector would
      pick too much); a newer minor format's keys are ignored.
    """
    try:
        with path.open("rb") as file:
            data: dict[str, object] = tomllib.load(file)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise FilterError(f"{path}: {error}") from error
    problem: str = formats.problem(data)
    if problem:
        raise FilterError(f"{path}: {problem}")
    if formats.may_write(data):
        unknown: list[str] = sorted(set(data) - keys)
        if unknown:
            raise FilterError(f"{path}: unknown key `{unknown[0]}`")
    return data


# Function `_text()`:
def _text(data: Mapping[str, object], key: str, path: Path) -> str:
    """Return a file's text value ("" when absent).

    Arguments:
    * `data` (`Mapping[str, object]`): The file, as read.
    * `key` (`str`): The key.
    * `path` (`Path`): The file, for the message.

    Returns:
    * (`str`): The text, stripped.

    Raises:
    * `FilterError`: When it is not text.
    """
    value: object = data.get(key, "")
    if not isinstance(value, str):
        raise FilterError(f"{path}: `{key}` is not text")
    return value.strip()


# Function `_flag()`:
def _flag(data: Mapping[str, object], key: str, path: Path) -> bool:
    """Return a file's true or false value (false when absent).

    Arguments:
    * `data` (`Mapping[str, object]`): The file, as read.
    * `key` (`str`): The key.
    * `path` (`Path`): The file, for the message.

    Returns:
    * (`bool`): The value.

    Raises:
    * `FilterError`: When it is not `true` or `false`.
    """
    value: object = data.get(key, False)
    if not isinstance(value, bool):
        raise FilterError(f"{path}: `{key}` is not true or false")
    return value


# Function `_names()`:
def _names(
    data: Mapping[str, object], key: str, path: Path
) -> tuple[str, ...]:
    """Return a value given as one name or a list of them.

    Arguments:
    * `data` (`Mapping[str, object]`): The file, as read.
    * `key` (`str`): The key.
    * `path` (`Path`): The file, for the message.

    Returns:
    * (`tuple[str, ...]`): The names; none when absent.

    Raises:
    * `FilterError`: When it is neither a name nor a list of names.
    """
    value: object = data.get(key, [])
    names: list[object] = value if isinstance(value, list) else [value]
    if not all(isinstance(name, str) and name.strip() for name in names):
        raise FilterError(f"{path}: `{key}` is not a name or list of names")
    return tuple(str(name).strip() for name in names)


# Function `_choices()`:
def _choices[E: StrEnum](
    names: tuple[str, ...], kind: type[E], key: str, path: Path
) -> tuple[E, ...]:
    """Return names as the values of an enumeration.

    Arguments:
    * `names` (`tuple[str, ...]`): The names.
    * `kind` (`type[E]`): The enumeration.
    * `key` (`str`): The key, for the message.
    * `path` (`Path`): The file, for the message.

    Returns:
    * (`tuple[E, ...]`): The values.

    Raises:
    * `FilterError`: When a name is not one of them.
    """
    allowed: set[str] = {str(each) for each in kind}
    name: str
    for name in names:
        if name not in allowed:
            raise FilterError(
                f"{path}: {key} {name!r} is not one of "
                + ", ".join(sorted(allowed))
            )
    return tuple(kind(name) for name in names)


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
    data: dict[str, object] = _load(path, FILTER_KEYS)
    verbs: tuple[Verb, ...] = _choices(
        (_text(data, "verb", path),), Verb, "verb", path
    )
    return _filter_of(data, verbs[0], path)


# Function `_filter_of()`:
def _filter_of(data: dict[str, object], verb: Verb, path: Path) -> Filter:
    """Return a filter (or a mark's picking) from its file's data.

    Arguments:
    * `data` (`dict[str, object]`): The file, as read.
    * `verb` (`Verb`): Its verb.
    * `path` (`Path`): The file.

    Returns:
    * (`Filter`): The filter.

    Raises:
    * `FilterError`: When a value is wrong, naming the file and why.
    """
    name: str = _text(data, "name", path)
    if not name:
        raise FilterError(f"{path}: no name")
    where: str = _text(data, "where", path)
    if where:
        try:
            parsed(where)
        except ValueError as error:
            raise FilterError(f"{path}: where: {error}") from error
    _choices(_names(data, "role", path), schema.Role, "role", path)
    return Filter(
        name,
        _text(data, "description", path),
        verb,
        _names(data, "attribute", path),
        _names(data, "type", path),
        _names(data, "role", path),
        _names(data, "glob", path),
        _choices(_names(data, "state", path), State, "state", path),
        where,
        _choices(_names(data, "section", path), Section, "section", path),
        _names(data, "lift", path),
        path,
        _flag(data, "drawing", path),
    )


# Function `read_view()`:
def read_view(path: Path) -> View:
    """Read a view file.

    Arguments:
    * `path` (`Path`): The `NAME.view.toml`.

    Returns:
    * (`View`): The view.

    Raises:
    * `FilterError`: When it can not be read, naming the file and why.
    """
    data: dict[str, object] = _load(path, VIEW_KEYS)
    name: str = _text(data, "name", path)
    if not name:
        raise FilterError(f"{path}: no name")
    value: object = data.get("filters", [])
    if not isinstance(value, list) or not all(
        isinstance(each, str) and each.strip() for each in value
    ):
        raise FilterError(f"{path}: `filters` is not a list of names")
    return View(
        name,
        _text(data, "description", path),
        tuple(str(each).strip() for each in value),
        path,
    )


# Class `Mark`:
@dataclass(frozen=True, slots=True)
class Mark:
    """A mark: a switch of its own, beside the views (#k59), putting a
    sign before, or a colour behind, the nodes it picks.

    Attributes:
    * `picks` (`Filter`): What it picks, as a filter (its name and
      description the mark's).
    * `mark` (`str`): The sign before each node; "" for none.
    * `colour` (`str`): The colour behind each node; "" for none.
    * `on_at_first` (`bool`): Whether it is on at the first start.

    Constructor:
    * `Mark(picks, mark, colour, on_at_first)`
    """

    # Constructor arguments:
    picks: Filter = field(init=True)
    mark: str = field(init=True)
    colour: str = field(init=True)
    on_at_first: bool = field(init=True)

    @property
    def name(self) -> str:
        """Return its name."""
        return self.picks.name


# Function `read_mark()`:
def read_mark(path: Path) -> Mark:
    """Read a mark file: a filter's selectors, its `mark` and
    `colour` (one at least), and `on_at_first`.

    Arguments:
    * `path` (`Path`): The `NAME.mark.toml`.

    Returns:
    * (`Mark`): The mark.

    Raises:
    * `FilterError`: When it can not be read, naming the file and why.
    """
    data: dict[str, object] = _load(path, MARK_KEYS)
    sign: str = _text(data, "mark", path)
    colour: str = _text(data, "colour", path)
    if not sign and not colour:
        raise FilterError(f"{path}: neither a `mark` nor a `colour`")
    first: object = data.get("on_at_first", False)
    if not isinstance(first, bool):
        raise FilterError(f"{path}: `on_at_first` is not true or false")
    return Mark(_filter_of(data, Verb.SHOW, path), sign, colour, first)


# Function `_read_all()`:
def _read_all[T: (Filter, View, Mark)](
    directories: Sequence[Path], suffix: str, reader: Callable[[Path], T]
) -> list[T]:
    """Read the files of some directories, each loose or in a
    directory of its own (`show_tools/show_tools.filter.toml`, its
    `README.md` beside it); a later directory's file of the same name
    replaces an earlier one's.

    Arguments:
    * `directories` (`Sequence[Path]`): Where they are, in order.
    * `suffix` (`str`): Their files' suffix.
    * `reader` (`Callable[[Path], T]`): Reads one.

    Returns:
    * (`list[T]`): Them, by name, in the order first met.
    """
    found: dict[str, T] = {}
    directory: Path
    for directory in directories:
        if directory == Path() or not directory.is_dir():
            continue  # `Path()`: the application ships none.
        paths: list[Path] = sorted(
            [*directory.glob(f"*{suffix}"), *directory.glob(f"*/*{suffix}")]
        )
        path: Path
        for path in paths:
            each: T = reader(path)
            found[each.name] = each
    return list(found.values())


# Function `read_filters()`:
def read_filters(directories: Sequence[Path]) -> list[Filter]:
    """Read the filters of some directories (`_read_all()`).

    Arguments:
    * `directories` (`Sequence[Path]`): Where they are, in order.

    Returns:
    * (`list[Filter]`): The filters.

    Raises:
    * `FilterError`: When one can not be read.
    """
    return _read_all(directories, FILTER_SUFFIX, read_filter)


# Function `read_views()`:
def read_views(directories: Sequence[Path]) -> list[View]:
    """Read the views of some directories (`_read_all()`).

    Arguments:
    * `directories` (`Sequence[Path]`): Where they are, in order.

    Returns:
    * (`list[View]`): The views.

    Raises:
    * `FilterError`: When one can not be read.
    """
    return _read_all(directories, VIEW_SUFFIX, read_view)


# Function `read_marks()`:
def read_marks(directories: Sequence[Path]) -> list[Mark]:
    """Read the marks of some directories (`_read_all()`).

    Arguments:
    * `directories` (`Sequence[Path]`): Where they are, in order.

    Returns:
    * (`list[Mark]`): The marks.

    Raises:
    * `FilterError`: When one can not be read.
    """
    return _read_all(directories, MARK_SUFFIX, read_mark)


# The view a window shows at the first start (#k57; `T.ge~4` #m92).
DOCUMENTATION: str = "Documentation"
FIRST_VIEW: str = DOCUMENTATION


class Kind(StrEnum):
    """The kinds of file this module reads, each its own directory in
    the package and in the user's home (`~/NAME/views/`, #k58).

    Attributes:
    * `VIEWS`: Views.
    * `FILTERS`: Filters.
    * `MARKS`: Marks.
    """

    VIEWS = "views"
    FILTERS = "filters"
    MARKS = "marks"


# The views and filters every application gets (`T.ge~4` #m97):
# `layeredtree/shipped/KIND/`.
BASE: Path = Path(__file__).resolve().parent / "shipped"


# Function `places()`:
def places(kind: Kind) -> list[Path]:
    """Return where a kind's files are: `layeredtree`'s, then the
    application's (both shipped, read only), then the user's own;
    a later one's same names win (`T.ge~4` #m97).

    Arguments:
    * `kind` (`Kind`): The kind.

    Returns:
    * (`list[Path]`): The directories (the application's `Path()`
      when it ships none).
    """
    shipped: Path
    match kind:
        case Kind.VIEWS:
            shipped = identity.current().views
        case Kind.FILTERS:
            shipped = identity.current().filters
        case Kind.MARKS:
            shipped = identity.current().marks
        case _:
            assert_never(kind)
    return [
        BASE / str(kind),
        shipped,
        identity.current().user_directory() / str(kind),
    ]


# Function `shipped_places()`:
def shipped_places(kind: Kind) -> list[Path]:
    """Return the shipped directories of a kind's files that exist:
    `layeredtree`'s, then the application's.

    Arguments:
    * `kind` (`Kind`): The kind.

    Returns:
    * (`list[Path]`): The directories, perhaps none.
    """
    return [
        place
        for place in places(kind)[:-1]
        if place != Path() and place.is_dir()
    ]


# Function `shipped_page()`:
def shipped_page(kind: Kind) -> Path:
    """Return the page about a kind's shipped files: the application's
    `README.md` when it ships some, else `layeredtree`'s.

    Arguments:
    * `kind` (`Kind`): The kind.

    Returns:
    * (`Path`): The page (perhaps missing, when none ships any).
    """
    found: list[Path] = shipped_places(kind)
    return (found[-1] if found else BASE / str(kind)) / "README.md"


# The suffix of each kind's files.
SUFFIXES: dict[Kind, str] = {
    Kind.VIEWS: VIEW_SUFFIX,
    Kind.FILTERS: FILTER_SUFFIX,
    Kind.MARKS: MARK_SUFFIX,
}

# A file's `name = "..."` line.
NAME_LINE: re.Pattern[str] = re.compile(r'^name\s*=\s*".*"\s*$', re.MULTILINE)


# Function `shipped_kind()`:
def shipped_kind(path: Path) -> Kind | None:
    """Return the kind of a view, filter or mark file shipped with the
    application: read only, copied to change (`T.g~6` #k58).

    Arguments:
    * `path` (`Path`): A file.

    Returns:
    * (`Kind | None`): Its kind; `None` for any other file.
    """
    kind: Kind
    for kind in Kind:
        shipped: Path
        for shipped in shipped_places(kind):
            if path.name.endswith(
                SUFFIXES[kind]
            ) and path.resolve().is_relative_to(shipped.resolve()):
                return kind
    return None


# Function `slug()`:
def slug(name: str) -> str:
    """Return a name as a file name: lower case, `_` between words.

    Arguments:
    * `name` (`str`): The name ("My Tidy").

    Returns:
    * (`str`): Its file name ("my_tidy"); "" when nothing is left.
    """
    return "_".join(re.findall(r"[a-z0-9]+", name.lower()))


# Function `mine_place()`:
def mine_place(path: Path, name: str) -> Path:
    """Return where a copy of a shipped file goes, under its new name:
    `~/NAME/KIND/SLUG/SLUG.SUFFIX`.

    Arguments:
    * `path` (`Path`): The shipped file.
    * `name` (`str`): The copy's name.

    Returns:
    * (`Path`): The copy's file.

    Raises:
    * `ValueError`: When the file is not a shipped view, filter or
      mark.
    """
    kind: Kind | None = shipped_kind(path)
    if kind is None:
        raise ValueError(f"{path.name} is not a shipped view, filter or mark")
    words: str = slug(name)
    return places(kind)[-1] / words / f"{words}{SUFFIXES[kind]}"


# Function `copy_problem()`:
def copy_problem(path: Path, name: str, catalog: "Catalog") -> str:
    """Return why a shipped file may not be copied to the user's own
    under a name ("" when it may: [Copy to Mine], `T.g~6` #k58).

    Arguments:
    * `path` (`Path`): The shipped file.
    * `name` (`str`): The copy's name.
    * `catalog` (`Catalog`): Every view, filter and mark known.

    Returns:
    * (`str`): Why not, for the greyed button's tooltip.
    """
    kind: Kind | None = shipped_kind(path)
    if kind is None:
        return "Only a shipped view, filter or mark is copied"
    if not slug(name):
        return "Give the copy a name"
    taken: tuple[str, ...]
    match kind:
        case Kind.VIEWS:
            taken = tuple(each.name for each in catalog.views)
        case Kind.FILTERS:
            taken = tuple(each.name for each in catalog.filters)
        case Kind.MARKS:
            taken = tuple(each.name for each in catalog.marks)
        case _:
            assert_never(kind)
    if name.strip() in taken:
        return f"There is already one named {name.strip()!r}"
    if mine_place(path, name).parent.exists():
        return f"{mine_place(path, name).parent} is already there"
    return ""


# Function `copy_to_mine()`:
def copy_to_mine(path: Path, name: str) -> Path:
    """Copy a shipped view, filter or mark to the user's own, under a
    new name, with its page ([Copy to Mine], `T.g~6` #k58): the copy
    is the user's to change, and wins over nothing (its name is new).

    Arguments:
    * `path` (`Path`): The shipped file.
    * `name` (`str`): The copy's name (`copy_problem()` checked it).

    Returns:
    * (`Path`): The copy's file.

    Raises:
    * `ValueError`: When the file is not a shipped one.
    * `OSError`: When it can not be written.
    """
    target: Path = mine_place(path, name)
    target.parent.mkdir(parents=True)
    text: str = path.read_text(encoding="utf-8")
    quoted: str = name.strip().replace("\\", "\\\\").replace('"', '\\"')
    target.write_text(
        f"# Copied from {path.name} (shipped) by [Copy to Mine].\n"
        + NAME_LINE.sub(f'name = "{quoted}"', text, count=1),
        encoding="utf-8",
    )
    page: Path = path.parent / "README.md"
    if page.is_file() and path.parent.name == path.name.split(".")[0]:
        (target.parent / "README.md").write_text(
            f"<!-- Copied from the shipped {page.parent.name}/README.md by "
            "[Copy to Mine]; yours to change. -->\n\n"
            + page.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    return target


# Class `Catalog`:
@dataclass(frozen=True, slots=True)
class Catalog:
    """Every view, filter and mark known.

    Attributes:
    * `views` (`tuple[View, ...]`): The views.
    * `filters` (`tuple[Filter, ...]`): The filters.
    * `marks` (`tuple[Mark, ...]`): The marks.

    Constructor:
    * `Catalog(views, filters, marks)`
    """

    # Constructor arguments:
    views: tuple[View, ...] = field(init=True, default=())
    filters: tuple[Filter, ...] = field(init=True, default=())
    marks: tuple[Mark, ...] = field(init=True, default=())

    def view(self, name: str) -> View | None:
        """Return a view by name.

        Arguments:
        * `name` (`str`): Its name.

        Returns:
        * (`View | None`): It; `None` when none has it.
        """
        return next((each for each in self.views if each.name == name), None)


# Function `read_catalog()`:
def read_catalog() -> Catalog:
    """Read every view, filter and mark (`places()`), checking that
    each view's filters are known.

    Returns:
    * (`Catalog`): Them.

    Raises:
    * `FilterError`: When one can not be read, or a view names a
      filter not known.
    """
    catalog: Catalog = Catalog(
        tuple(read_views(places(Kind.VIEWS))),
        tuple(read_filters(places(Kind.FILTERS))),
        tuple(read_marks(places(Kind.MARKS))),
    )
    view: View
    for view in catalog.views:
        resolve(view, catalog.filters)
    return catalog


# Function `resolve()`:
def resolve(view: View, filters: Sequence[Filter]) -> tuple[Filter, ...]:
    """Return a view's filters, in its order.

    Arguments:
    * `view` (`View`): The view.
    * `filters` (`Sequence[Filter]`): Every filter known.

    Returns:
    * (`tuple[Filter, ...]`): Its filters.

    Raises:
    * `FilterError`: When it names a filter not known.
    """
    by_name: dict[str, Filter] = {each.name: each for each in filters}
    missing: list[str] = [name for name in view.filters if name not in by_name]
    if missing:
        raise FilterError(
            f"{view.path}: view {view.name!r} names no filter {missing[0]!r}"
        )
    return tuple(by_name[name] for name in view.filters)


# Function `hidden_sections()`:
def hidden_sections(filters: Sequence[Filter]) -> set[Section]:
    """Return the top sections the filters hide whole (#j57): in
    order, a Show of a section shows it, a Hide hides it, a Keep hides
    every other.

    Arguments:
    * `filters` (`Sequence[Filter]`): A view's filters, in order.

    Returns:
    * (`set[Section]`): The sections hidden.
    """
    hidden: set[Section] = set()
    each: Filter
    for each in filters:
        if not each.section:
            continue
        named: set[Section] = set(each.section)
        match each.verb:
            case Verb.SHOW:
                hidden -= named
            case Verb.HIDE:
                hidden |= named
            case Verb.KEEP:
                hidden |= set(Section) - named
            case _:
                assert_never(each.verb)
    return hidden


# Class `NodeFacts`:
@dataclass(frozen=True, slots=True)
class NodeFacts:
    """What filters pick a node by.

    Attributes:
    * `type` (`str`): Its type; "" for none.
    * `role` (`str`): A file's role; "" for none.
    * `attributes` (`tuple[str, ...]`): What it is like.
    * `data` (`Callable[[], dict[str, object]]`): Its item's values,
      read when a `where` asks.

    Constructor:
    * `NodeFacts(type, role, attributes, data)`
    """

    # Constructor arguments:
    type: str = field(init=True, default="")
    role: str = field(init=True, default="")
    attributes: tuple[str, ...] = field(init=True, default=())
    data: Callable[[], dict[str, object]] = field(init=True, default=dict)


# Function `described()`:
def described(path: Path) -> NodeFacts:
    """Return a node's facts as the application and its schemas give
    them (the default for `apply()`).

    Arguments:
    * `path` (`Path`): The node's file or directory.

    Returns:
    * (`NodeFacts`): Its facts.
    """
    hook: application.Application = application.current()
    top: Path | None = hook.schema_top(path)
    found: schema.Facts = (
        schema.NO_FACTS if top is None else schema.facts(path, top)
    )

    def data() -> dict[str, object]:
        """Return the item's values."""
        return hook.item_data(path)

    return NodeFacts(found.type, found.role, hook.attributes(path), data)


# Function `no_states()`:
def no_states(_path: Path) -> frozenset[State]:
    """Return no states (the default for `apply()`).

    Arguments:
    * `_path` (`Path`): The node's path (unused).

    Returns:
    * (`frozenset[State]`): None.
    """
    return frozenset()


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


# Class `Filtered`:
@dataclass(slots=True)
class Filtered[N: "FilterNode"]:
    """A tree as a view's filters leave it.

    Attributes:
    * `root` (`N`): The copy of the tree (the root is never hidden).
    * `fates` (`dict[Path, Fate]`): Each node's fate.
    * `reasons` (`dict[Path, str]`): Why each node is shown or hidden,
      in words, for its tooltip (#k36).
    * `hidden_by` (`dict[Path, str]`): Each hidden node's path, and
      the filter hiding it ("" for none: shown by no filter) (#j13).
    * `marks_to` (`dict[Path, Path]`): Each node not shown, and its
      nearest shown ancestor's path, which carries its marks (#j14).
    * `used` (`set[str]`): The filters that picked a node (#k50).
    * `revealed_only` (`set[Path]`): The nodes revealed that the
      filters alone would hide: a new focused tab means filling
      again.

    Constructor:
    * `Filtered(root)`
    """

    # Constructor arguments:
    root: N = field(init=True)

    # Remaining attributes (alphabetized):
    fates: dict[Path, Fate] = field(init=False, default_factory=dict)
    hidden_by: dict[Path, str] = field(init=False, default_factory=dict)
    marks_to: dict[Path, Path] = field(init=False, default_factory=dict)
    reasons: dict[Path, str] = field(init=False, default_factory=dict)
    revealed_only: set[Path] = field(init=False, default_factory=set)
    used: set[str] = field(init=False, default_factory=set)


# Class `_Run`:
# Its attributes are one run's state; grouping them would not read
# better.
@dataclass(slots=True)
class _Run:  # pylint: disable=too-many-instance-attributes
    """One `apply()`: the filters, how nodes are described, and what
    is worked out.

    Attributes:
    * `filters` (`tuple[Filter, ...]`): The filters picking nodes, in
      order.
    * `describe` (`Callable[[Path], NodeFacts]`): A node's facts.
    * `states` (`Callable[[Path], frozenset[State]]`): A node's
      states.
    * `revealed` (`Mapping[Path, str]`): The nodes shown whatever the
      filters say, and why.
    * `lifts` (`tuple[tuple[str, str], ...]`): Each lift glob, and its
      filter's name.
    * `shows` (`bool`): Whether any filter shows: if none does,
      everything starts shown.
    * `by` (`dict[Path, str]`): The filter that decided each node.
    * `fates` (`dict[Path, Fate]`): Each node's fate.
    * `reasons` (`dict[Path, str]`): Why, for each node.
    * `used` (`set[str]`): The filters that picked a node.
    * `revealed_only` (`set[Path]`): The nodes revealed that the
      filters alone would hide.

    Constructor:
    * `_Run(filters, describe, states, revealed)`
    """

    # Constructor arguments:
    filters: tuple[Filter, ...] = field(init=True)
    describe: Callable[[Path], NodeFacts] = field(init=True)
    states: Callable[[Path], frozenset[State]] = field(init=True)
    revealed: Mapping[Path, str] = field(init=True)

    # Remaining attributes (alphabetized):
    by: dict[Path, str] = field(init=False, default_factory=dict)
    fates: dict[Path, Fate] = field(init=False, default_factory=dict)
    lifts: tuple[tuple[str, str], ...] = field(init=False, default=())
    reasons: dict[Path, str] = field(init=False, default_factory=dict)
    revealed_only: set[Path] = field(init=False, default_factory=set)
    shows: bool = field(init=False, default=False)
    used: set[str] = field(init=False, default_factory=set)

    def __post_init__(self) -> None:
        """Note the lifts, and whether any filter shows."""
        self.lifts = tuple(
            (glob, each.name) for each in self.filters for glob in each.lift
        )
        self.shows = any(each.verb == Verb.SHOW for each in self.filters)

    def picked(self, path: Path) -> frozenset[int]:
        """Return the filters (by place) that pick a node itself.

        Arguments:
        * `path` (`Path`): The node's file or directory.

        Returns:
        * (`frozenset[int]`): Their places.
        """
        facts: NodeFacts | None = None
        states: frozenset[State] | None = None
        found: set[int] = set()
        index: int
        each: Filter
        for index, each in enumerate(self.filters):
            if each.state:
                states = self.states(path) if states is None else states
                if not set(each.state) & states:
                    continue
            if each.glob and not any(
                glob_matches(glob, path) for glob in each.glob
            ):
                continue
            if each.drawing and not is_drawing(path):
                continue
            if each.attribute or each.type or each.role or each.where:
                facts = self.describe(path) if facts is None else facts
                if not _picks(each, path, facts):
                    continue
            found.add(index)
            self.used.add(each.name)
        return frozenset(found)

    def verdict(self, path: Path, picked: frozenset[int]) -> bool:
        """Decide whether a node is shown by the filters (the last to
        speak deciding), noting why.

        Arguments:
        * `path` (`Path`): The node's file or directory.
        * `picked` (`frozenset[int]`): The filters picking it or a node
          above it.

        Returns:
        * (`bool`): True when shown.
        """
        shown: bool = not self.shows
        why: str = (
            "shown: no filter of the view shows, so all is"
            if shown
            else "hidden: no filter shows it"
        )
        by: str = ""
        index: int
        each: Filter
        for index, each in enumerate(self.filters):
            match each.verb:
                case Verb.SHOW if index in picked:
                    shown, by, why = True, each.name, f"shown by {each.name}"
                case Verb.HIDE if index in picked:
                    shown, by, why = False, each.name, f"hidden by {each.name}"
                case Verb.KEEP if shown and index in picked:
                    by, why = each.name, f"kept by {each.name}"
                case Verb.KEEP if shown:
                    shown, by = False, each.name
                    why = f"hidden by {each.name}: it does not pick it"
                case Verb.SHOW | Verb.HIDE | Verb.KEEP:
                    pass
                case _:
                    assert_never(each.verb)
        if path in self.revealed:
            if not shown:
                self.revealed_only.add(path)
            shown, why = True, f"shown: {self.revealed[path]}"
        self.by[path] = by
        self.reasons[path] = why
        return shown

    def lift(self, path: Path) -> str:
        """Return the filter lifting a framework node, "" for none.

        Arguments:
        * `path` (`Path`): The node's file or directory.

        Returns:
        * (`str`): The filter's name.
        """
        glob: str
        name: str
        for glob, name in self.lifts:
            if fnmatch.fnmatchcase(path.name.lower(), glob.lower()):
                return name
        return ""

    def decide(self, node: FilterNode, inherited: frozenset[int]) -> bool:
        """Decide the fate of a node and everything under it.

        Arguments:
        * `node` (`FilterNode`): The node.
        * `inherited` (`frozenset[int]`): The filters picking a node
          above it.

        Returns:
        * (`bool`): True when it, or something under it, is shown.
        """
        own: frozenset[int] = self.picked(node.path)
        picked: frozenset[int] = inherited | own
        shown: bool = self.verdict(node.path, picked)
        below: bool = False
        child: FilterNode
        for child in node.children:
            below = self.decide(child, picked) or below
        path: Path = node.path
        shows_itself: bool = path in self.revealed or any(
            self.filters[index].verb == Verb.SHOW for index in own
        )
        if (
            shown
            and node.kind == DIRECTORY
            and node.children
            and not below
            and not shows_itself
        ):
            # Emptied by the filters (#j06).
            self.fates[path] = Fate.HIDDEN
            self.by[path] = _first_hider(node, self.by, self.fates)
            self.reasons[path] = "hidden: everything in it is filtered out" + (
                f" (by {self.by[path]})" if self.by[path] else ""
            )
            return False
        if shown:
            self.fates[path] = Fate.SHOWN
        elif below:
            lifter: str = self.lift(path)
            if lifter:
                self.fates[path] = Fate.LIFTED
                self.by[path] = lifter
                self.reasons[path] = f"lifted by {lifter}: only framework"
            else:
                self.fates[path] = Fate.FRAMEWORK
                self.reasons[path] = (
                    "shown as the way to what is shown; " + self.reasons[path]
                )
        else:
            self.fates[path] = Fate.HIDDEN
        return shown or below


# Function `is_drawing()`:
def is_drawing(path: Path) -> bool:
    """Tell whether a file is a diagram's drawing (`T.ge~4` #u32):
    `NAME.svg` or `NAME.dark.svg` whose source,
    `_diagrams/NAME.diagram.toml`, is beside it (as
    `drawing.diagram_file`'s names, which need the application at
    import).

    Arguments:
    * `path` (`Path`): The node's file.

    Returns:
    * (`bool`): Whether it is one.
    """
    if path.suffix != ".svg":
        return False
    name: str = path.name.removesuffix(".svg").removesuffix(".dark")
    return (path.parent / "_diagrams" / f"{name}.diagram.toml").is_file()


# Function `glob_matches()`:
def glob_matches(glob: str, path: Path) -> bool:
    """Tell whether a filter's glob picks a path, case ignored: its
    file name, or, for a glob with `/`, as many of its last names
    (`_diagrams/*.toml`, `T.ge~4` #m91).

    Arguments:
    * `glob` (`str`): The glob.
    * `path` (`Path`): The node's file or directory.

    Returns:
    * (`bool`): Whether it matches.
    """
    count: int = glob.count("/") + 1
    tail: str = "/".join(path.parts[-count:])
    return fnmatch.fnmatchcase(tail.lower(), glob.lower())


# Function `layer_keeper()`:
def layer_keeper(
    top: Path,
    filters: Sequence[Filter],
    *,
    describe: Callable[[Path], NodeFacts] = described,
) -> str:
    """Return the Keep filter that hides a layer which is not a shop,
    whole (`T.ge~4` #m92): its contents are never filtered (the Guide,
    the notes), but a Keep picking by what a node is (its attribute,
    type or role) keeps only the layers whose top it picks.

    Arguments:
    * `top` (`Path`): The layer's top directory.
    * `filters` (`Sequence[Filter]`): The view's filters, in order.
    * `describe` (`Callable[[Path], NodeFacts]`): A path's facts.

    Returns:
    * (`str`): The first such Keep not picking it; "" when it stays.
    """
    # (`_picks()` looks only at what a node is: a Keep by state or
    # file name picks every top.)
    keeps: tuple[Filter, ...] = tuple(
        each for each in filters if each.verb == Verb.KEEP and not each.section
    )
    if not keeps:
        return ""
    facts: NodeFacts = describe(top)
    each: Filter
    for each in keeps:
        if not _picks(each, top, facts):
            return each.name
    return ""


# Function `idle_filters()`:
def idle_filters(
    filters: Sequence[Filter],
    paths: Iterable[Path],
    *,
    describe: Callable[[Path], NodeFacts] = described,
    states: Callable[[Path], frozenset[State]] = no_states,
) -> list[str]:
    """Return the filters picking none of some paths (#k50): a hint,
    since some pick only what a user's shop holds.  Filters picking
    sections are left out.

    Arguments:
    * `filters` (`Sequence[Filter]`): The filters.
    * `paths` (`Iterable[Path]`): The files and directories.
    * `describe` (`Callable[[Path], NodeFacts]`): A path's facts.
    * `states` (`Callable[[Path], frozenset[State]]`): A path's
      states.

    Returns:
    * (`list[str]`): Their names, in order.
    """
    run: _Run = _Run(
        tuple(each for each in filters if not each.section),
        describe,
        states,
        {},
    )
    path: Path
    for path in paths:
        run.picked(path)
        if len(run.used) == len(run.filters):
            break
    return [each.name for each in run.filters if each.name not in run.used]


# Function `_picks()`:
def _picks(each: Filter, path: Path, facts: NodeFacts) -> bool:
    """Tell whether a filter's attribute, type, role and `where` pick a
    node.

    Arguments:
    * `each` (`Filter`): The filter.
    * `path` (`Path`): The node's file or directory.
    * `facts` (`NodeFacts`): Its facts.

    Returns:
    * (`bool`): Whether they all do.
    """
    if each.attribute and not set(each.attribute) & set(facts.attributes):
        return False
    if each.type and facts.type not in each.type:
        return False
    if each.role and facts.role not in each.role:
        return False
    if each.where:
        hook: application.Application = application.current()
        data: dict[str, object] = {**facts.data(), "file": path.name}
        return expressions.evaluate(parsed(each.where), data, hook.quantity)
    return True


# Function `_first_hider()`:
def _first_hider(
    node: FilterNode, by: Mapping[Path, str], fates: Mapping[Path, Fate]
) -> str:
    """Return the filter hiding a node's first hidden descendant.

    Arguments:
    * `node` (`FilterNode`): The node.
    * `by` (`Mapping[Path, str]`): The filter deciding each node.
    * `fates` (`Mapping[Path, Fate]`): Each node's fate.

    Returns:
    * (`str`): Its name; "" for none.
    """
    child: FilterNode
    for child in node.children:
        if fates.get(child.path) == Fate.HIDDEN and by.get(child.path):
            return by[child.path]
        name: str = _first_hider(child, by, fates)
        if name:
            return name
    return ""


# Function `apply()`:
def apply[N: "FilterNode"](
    root: N,
    filters: Sequence[Filter],
    *,
    describe: Callable[[Path], NodeFacts] = described,
    states: Callable[[Path], frozenset[State]] = no_states,
    revealed: Mapping[Path, str] | None = None,
) -> Filtered[N]:
    """Show a tree as a view's filters say, in a copy.

    Arguments:
    * `root` (`N`): The tree; it is not changed, nor is its root ever
      hidden.
    * `filters` (`Sequence[Filter]`): The view's filters, in order;
      those picking sections are left to `hidden_sections()`.
    * `describe` (`Callable[[Path], NodeFacts]`): A node's facts
      (`described()`; tests give their own).
    * `states` (`Callable[[Path], frozenset[State]]`): A node's
      states, by its path, for filters picking by `state`.
    * `revealed` (`Mapping[Path, str] | None`): Nodes shown whatever
      the filters say, and why (the focused tab's node, a node with
      an Important issue, #k35).

    Returns:
    * (`Filtered[N]`): The copy, and each node's fate and reason.
    """
    run: _Run = _Run(
        tuple(each for each in filters if not each.section),
        describe,
        states,
        revealed or {},
    )
    child: FilterNode
    for child in root.children:
        run.decide(child, frozenset())
    filtered: Filtered[N] = Filtered(copy.copy(root))
    filtered.root.children = _built(root, root.path, run, filtered)
    filtered.fates = run.fates
    filtered.reasons = run.reasons
    filtered.used = run.used
    filtered.revealed_only = run.revealed_only
    return filtered


# Function `_built()`:
def _built[N: "FilterNode"](
    node: N, anchor: Path, run: _Run, filtered: Filtered[N]
) -> list[N]:
    """Return a node's children as the filters leave them.

    Arguments:
    * `node` (`N`): The node.
    * `anchor` (`Path`): The nearest shown node's path, at or above
      it.
    * `run` (`_Run`): The fates worked out.
    * `filtered` (`Filtered[N]`): Where hidden nodes are noted.

    Returns:
    * (`list[N]`): The copies of the children kept, lifted ones'
      children in their place.
    """
    kept: list[N] = []
    child: N
    for child in node.children:
        fate: Fate = run.fates[child.path]
        match fate:
            case Fate.SHOWN | Fate.FRAMEWORK:
                twin: N = copy.copy(child)
                twin.children = _built(child, child.path, run, filtered)
                kept.append(twin)
            case Fate.LIFTED:
                filtered.hidden_by[child.path] = run.by[child.path]
                filtered.marks_to[child.path] = anchor
                kept += _built(child, anchor, run, filtered)
            case Fate.HIDDEN:
                _hide(child, anchor, run, filtered)
            case _:
                assert_never(fate)
    return kept


# Function `_hide()`:
def _hide[N: "FilterNode"](
    node: N, anchor: Path, run: _Run, filtered: Filtered[N]
) -> None:
    """Note a hidden node, and everything under it, as hidden (#k34):
    each by its own filter when one hid it, else by the node's.

    Arguments:
    * `node` (`N`): The hidden node.
    * `anchor` (`Path`): Its nearest shown ancestor's path.
    * `run` (`_Run`): The fates worked out.
    * `filtered` (`Filtered[N]`): Where they are noted.
    """
    filtered.hidden_by[node.path] = run.by[node.path]
    filtered.marks_to[node.path] = anchor
    child: N
    for child in node.children:
        if not run.by.get(child.path):
            run.by[child.path] = run.by[node.path]
        _hide(child, anchor, run, filtered)


# Class `Look`:
@dataclass(slots=True)
class Look:
    """How the marks show one node, and why (#k59).

    Attributes (alphabetized):
    * `colour` (`str`): The first mark's colour; "" for none.
    * `marks` (`list[str]`): Its signs, each once, in the marks' order.
    * `reasons` (`list[str]`): Why, one line each.
    * `underline` (`str`): The next mark's colour, as an underline; ""
      for none.

    Constructor:
    * `Look()`
    """

    # Remaining attributes (alphabetized):
    colour: str = field(init=False, default="")
    marks: list[str] = field(init=False, default_factory=list)
    reasons: list[str] = field(init=False, default_factory=list)
    underline: str = field(init=False, default="")

    def add(self, mark: Mark, carried: bool) -> None:
        """Add a mark's sign and colour, saying why.

        Arguments:
        * `mark` (`Mark`): The mark.
        * `carried` (`bool`): True when it is a hidden node's, carried
          up to this one.
        """
        how: str = "under it, hidden" if carried else "it"
        if mark.mark and mark.mark not in self.marks:
            self.marks.append(mark.mark)
        if mark.colour and not self.colour:
            self.colour = mark.colour
        elif mark.colour and mark.colour != self.colour and not self.underline:
            self.underline = mark.colour
        reason: str = f"{mark.mark or mark.colour}: {mark.name} picks {how}"
        if reason not in self.reasons:
            self.reasons.append(reason)


# Function `looks()`:
def looks(
    root: FilterNode,
    marks: Sequence[Mark],
    marks_to: Mapping[Path, Path],
    *,
    describe: Callable[[Path], NodeFacts] = described,
    states: Callable[[Path], frozenset[State]] = no_states,
) -> dict[Path, Look]:
    """Return how the marks on show each node of a tree: a hidden
    node's marks on its nearest shown ancestor (#k34).

    Arguments:
    * `root` (`FilterNode`): The whole tree, before filtering.
    * `marks` (`Sequence[Mark]`): The marks on, in order.
    * `marks_to` (`Mapping[Path, Path]`): Each hidden node's nearest
      shown ancestor (`Filtered.marks_to`).
    * `describe` (`Callable[[Path], NodeFacts]`): A node's facts.
    * `states` (`Callable[[Path], frozenset[State]]`): A node's
      states.

    Returns:
    * (`dict[Path, Look]`): The looks of the nodes marked.
    """
    if not marks:
        return {}
    run: _Run = _Run(tuple(each.picks for each in marks), describe, states, {})

    # Which marks each shown node gets, and whether from below.
    given: dict[Path, set[tuple[int, bool]]] = {}
    waiting: list[FilterNode] = list(root.children)
    while waiting:
        node: FilterNode = waiting.pop(0)
        waiting.extend(node.children)
        shown: Path = marks_to.get(node.path, node.path)
        index: int
        for index in run.picked(node.path):
            given.setdefault(shown, set()).add((index, shown != node.path))

    # Each node's look, in the marks' order.
    return {path: _look(marks, marked) for path, marked in given.items()}


# Function `_look()`:
def _look(marks: Sequence[Mark], marked: set[tuple[int, bool]]) -> Look:
    """Return a node's look from the marks it gets.

    Arguments:
    * `marks` (`Sequence[Mark]`): The marks on, in order.
    * `marked` (`set[tuple[int, bool]]`): Each mark it gets (by
      place), and whether from a hidden node below.

    Returns:
    * (`Look`): Its look, in the marks' order.
    """
    look: Look = Look()
    index: int
    carried: bool
    for index, carried in sorted(marked):
        look.add(marks[index], carried)
    return look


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
