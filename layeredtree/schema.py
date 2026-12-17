"""What the tree's directories and files are: `SCHEMA.toml` (`T.g~6`
Details.md, "Schemas and Views", #k21-#k40).

A directory's `SCHEMA.toml` says what things are, never what to show:
its own `type` and `label`, the order of its children (`order`, as
`_order.toml`'s `first`), its `attributes`, and rules for what is
under it, each a `[[child]]` table:

```toml
format = "1.0"
type = "families"
label = "tool kinds"
order = ["materials"]

[[child]]
glob = "*/"                  # every directory just under it
type = "family"
label = "tool kind"

[[child]]
glob = "*/*.svg"             # their drawings
role = "drawing"

[[child]]
glob = "*/instances/*/"      # each tool
type = "instance"
attributes = ["instance", "cutter"]
```

A `glob` is a path below the schema's directory, matched one segment
at a time (`*`, `?`, `[abc]`); it ends `/` to match directories only.
A path's facts are found from the layer's top down: in one file a
later rule wins over an earlier one, key by key (a key given as ""
clears it); a deeper
`SCHEMA.toml` wins over a higher one; a directory's own `type` and
`label` win over every rule naming it.  A node has one type, but any
number of `attributes` (what it is like, #k63): every rule matching
it, and its own schema, add to them, never take any away.  An
item's own `.toml` may add some too (`attributes = ["favourite"]`,
format "1.1", #k64; `own_attributes()`).  Problems are listed, never
raised: the checker reports them.

The schema at a collection's top may say how complete its pages must
be (`T.d~3` #u93, #u97), a key left out being false:

```toml
[contents]
enable = true              # false: this whole table is off
missing_only = true        # list only what the page does not link to
nag_unlinked = true        # a child its parent's page never links to
nag_missing_readme = true  # a directory with pages but no README.md
nag_stub = true            # a page with a title and nothing else
```
"""

import fnmatch
import os
import tomllib
from dataclasses import dataclass, field, fields
from enum import StrEnum
from functools import lru_cache
from pathlib import Path, PurePosixPath

from . import formats, identity

# The file, in each directory that has one.
SCHEMA_FILE: str = "SCHEMA.toml"


class Role(StrEnum):
    """What a file is for, as a schema says (`T.g~6` #k26).

    Attributes:
    * `PAGE`: A page about its directory (`README.md`).
    * `OUTLINE`: An outline, drawn in the outline editor.
    * `DRAWING`: A drawing (`.svg`), made from an outline.
    * `DATA`: An item's own values (an instance's `.toml`).
    * `DECLARATION`: What a kind's items hold (`.kind.toml`).
    * `ASSEMBLY`: Parts placed together (`.assembly.toml`).
    """

    PAGE = "page"
    OUTLINE = "outline"
    DRAWING = "drawing"
    DATA = "data"
    DECLARATION = "declaration"
    ASSEMBLY = "assembly"


class Section(StrEnum):
    """A top section of the tree, whose page a guide's schema may
    name (`[sections]`, `T.ge~4` #s22, #s24).

    Attributes:
    * `VIEWS`: Views, the views, filters and marks.
    * `LAYERS`: Layers, a switch per layer.
    * `TREE`: Tree, the enabled layers' content.
    * `DESIGNS`: Designs, the designs open.
    """

    VIEWS = "views"
    LAYERS = "layers"
    TREE = "tree"
    DESIGNS = "designs"


# The keys a schema and each of its rules may hold.
SCHEMA_KEYS: frozenset[str] = frozenset(
    {
        formats.KEY,
        "type",
        "label",
        "order",
        "attributes",
        "child",
        "front",
        "sections",
        "contents",
    }
)
RULE_KEYS: frozenset[str] = frozenset(
    {"glob", "type", "label", "role", "attributes"}
)

# The key of an item's own attributes, in its `.toml` (#k64).
ATTRIBUTES: str = "attributes"


@dataclass(frozen=True, slots=True)
class Rule:
    """One `[[child]]` table: what the paths it matches are.

    Attributes:
    * `glob` (`str`): The path pattern, below the schema's directory,
      without its trailing `/`.
    * `directories` (`bool`): True when it matches only directories
      (its `glob` ended `/`).
    * `type` (`str`): The type it gives; "" for none.
    * `label` (`str`): The label it gives; "" for none.
    * `role` (`str`): The role it gives (a `Role`); "" for none.
    * `given` (`frozenset[str]`): The keys it gives (`type`, `label`,
      `role`): one given as "" clears what a rule before it gave.
    * `attributes` (`tuple[str, ...]`): The attributes it adds.

    Constructor:
    * `Rule(glob, directories, type, label, role, given, attributes)`
    """

    # Constructor arguments:
    glob: str = field()
    directories: bool = field()
    type: str = field()
    label: str = field()
    role: str = field()
    given: frozenset[str] = field(default=frozenset())
    attributes: tuple[str, ...] = field(default=())

    def matches(self, relative: PurePosixPath, is_directory: bool) -> bool:
        """Tell whether a path matches it.

        Arguments:
        * `relative` (`PurePosixPath`):
            The path, below the schema's directory.
        * `is_directory` (`bool`):
            True when the path is a directory.

        Returns:
        * (`bool`): True when it matches.
        """
        if self.directories and not is_directory:
            return False
        patterns: tuple[str, ...] = PurePosixPath(self.glob).parts
        if len(patterns) != len(relative.parts):
            return False
        return all(
            fnmatch.fnmatchcase(part, pattern)
            for part, pattern in zip(relative.parts, patterns, strict=True)
        )


@dataclass(frozen=True, slots=True)
class Contents:
    """How a collection's pages list their children, and what its
    owner is told is missing (`[contents]`, `T.d~3` #u97).

    Attributes:
    * `enable` (`bool`): False turns the whole table off (#u98).
    * `missing_only` (`bool`): A page's table of contents leaves out
      what the page's own text links to.
    * `nag_unlinked` (`bool`): Report a child its parent's page never
      links to.
    * `nag_missing_readme` (`bool`): Report a directory with pages
      but no `README.md`.
    * `nag_stub` (`bool`): Report a page with nothing but a title.

    Constructor:
    * `Contents(enable, missing_only, nag_unlinked,
      nag_missing_readme, nag_stub)`
    """

    # Constructor arguments:
    enable: bool = field(default=False)
    missing_only: bool = field(default=False)
    nag_unlinked: bool = field(default=False)
    nag_missing_readme: bool = field(default=False)
    nag_stub: bool = field(default=False)


# A collection that says nothing of its contents.
NO_CONTENTS: Contents = Contents()


# One attribute per key a schema may hold.
@dataclass(frozen=True, slots=True)
class Schema:  # pylint: disable=too-many-instance-attributes
    """A directory's `SCHEMA.toml`, as read.

    Attributes:
    * `path` (`Path`): The file.
    * `type` (`str`): The directory's own type; "" for none.
    * `label` (`str`): The directory's own label; "" for none.
    * `order` (`tuple[str, ...]`): The children's names put first.
    * `rules` (`tuple[Rule, ...]`): Its `[[child]]` tables, in order.
    * `problems` (`tuple[str, ...]`): What is wrong with it, each
      naming its entry; whatever is wrong is left out.
    * `attributes` (`tuple[str, ...]`): The directory's own
      attributes.
    * `front` (`str`): The directory's page, relative to it, when it
      is not its `README.md` ("": that one): a layer's front page
      kept elsewhere in the repository (`T.ge~4` #o23a).
    * `sections` (`tuple[tuple[str, str], ...]`): Each top section
      it gives a page (a `Section`), with the page, relative to it
      (`[sections]`, `T.ge~4` #s24).
    * `contents` (`Contents | None`): Its `[contents]`, as written;
      `None` without one.

    Constructor:
    * `Schema(path, type, label, order, rules, problems, attributes,
      front, sections, contents)`
    """

    # Constructor arguments:
    path: Path = field()
    type: str = field()
    label: str = field()
    order: tuple[str, ...] = field()
    rules: tuple[Rule, ...] = field()
    problems: tuple[str, ...] = field()
    attributes: tuple[str, ...] = field(default=())
    front: str = field(default="")
    sections: tuple[tuple[str, str], ...] = field(default=())
    contents: Contents | None = field(default=None)


@dataclass(frozen=True, slots=True)
class Facts:
    """What a path is, by the schemas above it.

    Attributes:
    * `type` (`str`): Its type; "" for none.
    * `label` (`str`): Its label, the words in "NAME (LABEL)"; "" for
      none (the tree's own words then).
    * `role` (`str`): A file's role (a `Role`); "" for none.
    * `attributes` (`tuple[str, ...]`): What it is like, each once,
      in the order given (#k63).

    Constructor:
    * `Facts(type, label, role, attributes)`
    """

    # Constructor arguments:
    type: str = field(default="")
    label: str = field(default="")
    role: str = field(default="")
    attributes: tuple[str, ...] = field(default=())


# The facts of a path no schema speaks of.
NO_FACTS: Facts = Facts()


def _text(table: dict[str, object], key: str, where: str) -> tuple[str, str]:
    """Return a table's text value, and the problem with it.

    Arguments:
    * `table` (`dict[str, object]`): The table.
    * `key` (`str`): The key.
    * `where` (`str`): The table, as problems name it.

    Returns:
    * (`tuple[str, str]`): The text ("" when absent or wrong), and the
      problem ("" for none).
    """
    value: object = table.get(key, "")
    if isinstance(value, str):
        return value, ""
    return "", f"{where}: `{key}` is not text"


def _names(
    table: dict[str, object], key: str, where: str, problems: list[str]
) -> tuple[str, ...]:
    """Return a table's list of names, each once, adding its problems.

    Arguments:
    * `table` (`dict[str, object]`): The table.
    * `key` (`str`): The key (`order`, `attributes`).
    * `where` (`str`): The table, as problems name it.
    * `problems` (`list[str]`): The problems, added to.

    Returns:
    * (`tuple[str, ...]`): The names, in order, each once; none when
      the value is not a list of names.
    """
    value: object = table.get(key, [])
    if not isinstance(value, list) or not all(
        isinstance(name, str) and name.strip() for name in value
    ):
        problems.append(f"{where}: `{key}` is not a list of names")
        return ()
    names: list[str] = []
    name: str
    for name in value:
        if name in names:
            problems.append(f"{where}: `{key}`: `{name}` listed twice")
        else:
            names.append(name)
    return tuple(names)


def _sections(
    table: dict[str, object], problems: list[str]
) -> tuple[tuple[str, str], ...]:
    """Return the pages a schema gives the top sections, adding its
    problems (`[sections]`, `T.ge~4` #s24).

    Arguments:
    * `table` (`dict[str, object]`): The schema, as read.
    * `problems` (`list[str]`): The problems, added to.

    Returns:
    * (`tuple[tuple[str, str], ...]`): Each section named, with its
      page, in the order given; what is wrong left out.
    """
    value: object = table.get("sections", {})
    if not isinstance(value, dict):
        problems.append("`sections` is not a table")
        return ()
    known: set[str] = {str(section) for section in Section}
    pages: list[tuple[str, str]] = []
    name: str
    page: object
    for name, page in value.items():
        if name not in known:
            problems.append(f"[sections]: unknown section `{name}`")
        elif not isinstance(page, str) or not page.strip():
            problems.append(f"[sections]: `{name}` is not a page")
        else:
            pages.append((name, page))
    return tuple(pages)


def _contents(
    table: dict[str, object], problems: list[str]
) -> Contents | None:
    """Return a schema's `[contents]`, adding its problems (`T.d~3`
    #u97).

    Arguments:
    * `table` (`dict[str, object]`): The schema, as read.
    * `problems` (`list[str]`): The problems, added to.

    Returns:
    * (`Contents | None`): It, what is wrong left out (false); `None`
      when there is none.
    """
    if "contents" not in table:
        return None
    value: object = table["contents"]
    if not isinstance(value, dict):
        problems.append("`contents` is not a table")
        return None
    known: set[str] = {each.name for each in fields(Contents)}
    given: dict[str, bool] = {}
    name: str
    setting: object
    for name, setting in value.items():
        if name not in known:
            problems.append(f"[contents]: unknown key `{name}`")
        elif not isinstance(setting, bool):
            problems.append(f"[contents]: `{name}` is not true or false")
        else:
            given[name] = setting
    return Contents(**given)


def own_attributes(data: dict[str, object]) -> tuple[tuple[str, ...], str]:
    """Return the attributes an item's own `.toml` adds (#k64).

    Arguments:
    * `data` (`dict[str, object]`): The item's file, as read.

    Returns:
    * (`tuple[tuple[str, ...], str]`): Its attributes (none when it
      gives none, or they are wrong), and the problem with them ("" for
      none): a file giving them must say format "1.1" or later.
    """
    if ATTRIBUTES not in data:
        return (), ""
    problems: list[str] = []
    names: tuple[str, ...] = _names(data, ATTRIBUTES, "the item", problems)
    try:
        found: formats.Format = formats.of(data)
    except ValueError:
        found = formats.Format(1, 0)
    if names and found < formats.Format(1, 1):
        problems.append(
            f'the item: `{ATTRIBUTES}` needs `{formats.KEY} = "1.1"`'
        )
    return names, "; ".join(problems)


def _rule(table: object, number: int) -> tuple[Rule | None, list[str]]:
    """Return a `[[child]]` table as a rule, and its problems.

    Arguments:
    * `table` (`object`): The table, as read.
    * `number` (`int`): Its place, from 1, as problems name it.

    Returns:
    * (`tuple[Rule | None, list[str]]`): The rule (`None` when it can
      not be used), and its problems.
    """
    # A table, with only the keys a rule knows.
    where: str = f"`[[child]]` {number}"
    if not isinstance(table, dict):
        return None, [f"{where} is not a table"]
    problems: list[str] = [
        f"{where}: unknown key `{key}`"
        for key in sorted(table)
        if key not in RULE_KEYS
    ]

    # Its pattern: a path below the directory.
    glob: str
    problem: str
    glob, problem = _text(table, "glob", where)
    pure: PurePosixPath = PurePosixPath(glob.rstrip("/"))
    if problem or not glob.strip("/"):
        return None, [*problems, problem or f"{where}: no `glob`"]
    if glob.startswith("/") or ".." in pure.parts:
        return None, [*problems, f"{where}: `glob` leaves its directory"]

    # What it gives.
    given: dict[str, str] = {}
    key: str
    for key in ("type", "label", "role"):
        given[key], problem = _text(table, key, where)
        if problem:
            problems.append(problem)
    if given["role"] and given["role"] not in tuple(Role):
        problems.append(f"{where}: no role `{given['role']}`")
        given["role"] = ""
    rule: Rule = Rule(
        str(pure),
        glob.endswith("/"),
        given["type"],
        given["label"],
        given["role"],
        frozenset(key for key in given if key in table),
        _names(table, ATTRIBUTES, where, problems),
    )
    return rule, problems


def _rules(table: dict[str, object], problems: list[str]) -> tuple[Rule, ...]:
    """Return a schema's `[[child]]` rules, adding their problems.

    Arguments:
    * `table` (`dict[str, object]`): The schema, as read.
    * `problems` (`list[str]`): Its problems, added to.

    Returns:
    * (`tuple[Rule, ...]`): The rules that can be used, in order.
    """
    tables: object = table.get("child", [])
    if not isinstance(tables, list):
        problems.append("`child` is not a list of tables")
        return ()
    rules: list[Rule] = []
    number: int
    each: object
    for number, each in enumerate(tables, start=1):
        rule: Rule | None
        found: list[str]
        rule, found = _rule(each, number)
        problems.extend(found)
        if rule is not None:
            rules.append(rule)
    return tuple(rules)


def read_schema(path: Path) -> Schema:
    """Read a `SCHEMA.toml`, keeping what is right in it.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`Schema`): It, its problems listed.
    """
    # Unreadable, or of a format we can not read: nothing but why.
    try:
        table: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        return Schema(path, "", "", (), (), (f"unreadable: {error}",))
    unreadable: str = formats.problem(table)
    if unreadable:
        return Schema(path, "", "", (), (), (unreadable,))
    problems: list[str] = [
        f"unknown key `{key}`"
        for key in sorted(table)
        if key not in SCHEMA_KEYS
    ]

    # The directory's own type, label and order; its rules.
    kind: str
    label: str
    problem: str
    kind, problem = _text(table, "type", "the file")
    problems.extend([problem] if problem else [])
    label, problem = _text(table, "label", "the file")
    problems.extend([problem] if problem else [])
    front: str
    front, problem = _text(table, "front", "the file")
    problems.extend([problem] if problem else [])
    names: tuple[str, ...] = _names(table, "order", "the file", problems)
    own: tuple[str, ...] = _names(table, ATTRIBUTES, "the file", problems)
    rules: tuple[Rule, ...] = _rules(table, problems)
    sections: tuple[tuple[str, str], ...] = _sections(table, problems)
    contents: Contents | None = _contents(table, problems)
    return Schema(
        path,
        kind,
        label,
        names,
        rules,
        tuple(problems),
        own,
        front,
        sections,
        contents,
    )


@lru_cache(maxsize=1024)
def _cached(path: Path, _stamp: tuple[int, int]) -> Schema:
    """Return a schema, read again only when its file changes.

    Arguments:
    * `path` (`Path`): The file.
    * `_stamp` (`tuple[int, int]`): Its modification time, in
      nanoseconds, and its size: a new one reads it again.

    Returns:
    * (`Schema`): It.
    """
    return read_schema(path)


def schema_of(directory: Path) -> Schema | None:
    """Return a directory's schema, `None` when it has none.

    Arguments:
    * `directory` (`Path`): The directory.

    Returns:
    * (`Schema | None`): Its `SCHEMA.toml`, as read.
    """
    path: Path = directory / SCHEMA_FILE
    try:
        found: os.stat_result = path.stat()
    except OSError:
        return None
    stamp: tuple[int, int] = (found.st_mtime_ns, found.st_size)
    return _cached(path, stamp)


def contents_of(top: Path) -> Contents:
    """Return a collection's `[contents]`, all of it off unless it is
    enabled (`T.d~3` #u98).

    Arguments:
    * `top` (`Path`): The collection's top directory.

    Returns:
    * (`Contents`): It; `NO_CONTENTS` without one, or not enabled.
    """
    found: Schema | None = schema_of(top)
    if found is None or found.contents is None or not found.contents.enable:
        return NO_CONTENTS
    return found.contents


def front_page(directory: Path) -> Path | None:
    """Return the page a directory's schema names as its own, in place
    of its `README.md` (`front`, `T.ge~4` #o23a): a file, never above
    the repository's top (#o09a).

    Arguments:
    * `directory` (`Path`): The directory.

    Returns:
    * (`Path | None`): The page; `None` when none is named, or it is
      not a file inside the repository.
    """
    found: Schema | None = schema_of(directory)
    if found is None or not found.front:
        return None
    page: Path = (directory / found.front).resolve()
    top: Path = identity.current().project.resolve()
    if not page.is_relative_to(top) or not page.is_file():
        return None
    return page


def package_top(guide: Path) -> Path:
    """Return the top of the package a guide ships in: its nearest
    ancestor holding `__init__.py` (the package's front page lives
    there, `T.d~3` #u76), or the guide itself when it is in none.

    Arguments:
    * `guide` (`Path`): The guide's directory.

    Returns:
    * (`Path`): The package's top directory, or the guide.
    """
    parent: Path
    for parent in guide.resolve().parents:
        if (parent / "__init__.py").is_file():
            return parent
    return guide.resolve()


def section_page(section: Section, guides: list[Path]) -> Path | None:
    """Return the page of a top section: the first guide whose schema
    names one (`[sections]`, `T.ge~4` #s22, #s24).  A page must be a
    file inside its guide's package (`package_top()`, so that the
    package's front page may be the Tree's, `T.d~3` #u76).

    Arguments:
    * `section` (`Section`): The section.
    * `guides` (`list[Path]`): The guides' directories, the one that
      wins first (the application's, then the base's).

    Returns:
    * (`Path | None`): The page; `None` when no guide names one.
    """
    guide: Path
    for guide in guides:
        found: Schema | None = schema_of(guide)
        named: dict[str, str] = dict(found.sections) if found else {}
        if section not in named:
            continue
        page: Path = guide / named[section]
        inside: bool = page.resolve().is_relative_to(package_top(guide))
        if inside and page.is_file():
            return page
    return None


def facts(path: Path, top: Path) -> Facts:
    """Return what a path is, by the schemas from `top` down to it.

    Arguments:
    * `path` (`Path`): A file or directory at or below `top`.
    * `top` (`Path`): Where the schemas start: its layer's top.

    Returns:
    * (`Facts`): Its type, label, role and attributes; `NO_FACTS`
      when no schema speaks of it, or it is not below `top`.
    """
    # The directories from `top` down to the path's parent.
    try:
        relative: PurePosixPath = PurePosixPath(
            path.relative_to(top).as_posix()
        )
    except ValueError:
        return NO_FACTS
    is_directory: bool = path.is_dir()
    given: dict[str, str] = {"type": "", "label": "", "role": ""}
    attributes: dict[str, None] = {}
    depth: int
    for depth in range(len(relative.parts)):
        directory: Path = top.joinpath(*relative.parts[:depth])
        schema: Schema | None = schema_of(directory)
        if schema is None:
            continue

        # Its rules, the later winning key by key.
        below: PurePosixPath = PurePosixPath(*relative.parts[depth:])
        rule: Rule
        for rule in schema.rules:
            if rule.matches(below, is_directory):
                given.update(
                    (key, value)
                    for key, value in (
                        ("type", rule.type),
                        ("label", rule.label),
                        ("role", rule.role),
                    )
                    if key in rule.given
                )
                attributes.update(dict.fromkeys(rule.attributes))

    # A directory's own words win.
    own: Schema | None = schema_of(path) if is_directory else None
    if own is not None:
        given.update(
            (key, value)
            for key, value in (("type", own.type), ("label", own.label))
            if value
        )
        attributes.update(dict.fromkeys(own.attributes))
    if not any(given.values()) and not attributes:
        return NO_FACTS
    return Facts(
        given["type"], given["label"], given["role"], tuple(attributes)
    )
