"""Links from one source's pages to another's (`T.d~3` #S1).

A page links to a page of another source, a *neighbor*, as
`[views](/LT/using/views.md)`: `/LT/` is the top of the source the
page's own `SOURCE.toml` calls `LT`:

```
url = "https://github.com/OWNER/EZ/blob/main/ez/guide"
[neighbors]
LT = "https://github.com/OWNER/LT/blob/main/lt/guide"
```

`url` is where the source itself is published.  The link has two forms,
the short one above, which is written by hand, and the long one, whose
`/LT` is the neighbor's address, which works on GitHub and PyPI.
`lengthen()` and `shorten()` turn one into the other, leaving code
alone.  Where a neighbor's pages are on this machine is
`neighbor_pages`' to say.

No Qt here, nor the application's identity: the git filter
(`link_filter`) runs this alone.
"""

import re
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

# The file at a source's top, and the keys read here.
SOURCE_FILE: str = "SOURCE.toml"
URL: str = "url"
NEIGHBORS: str = "neighbors"

# A guide's schema, which may name its package's front page.
SCHEMA_FILE: str = "SCHEMA.toml"

# A neighbor's name, and a short link's target.
NAME: re.Pattern[str] = re.compile(r"[A-Za-z0-9_-]+")
SHORT: re.Pattern[str] = re.compile(
    r"^/(?P<name>[A-Za-z0-9_-]+)(?P<rest>(?:[/#].*)?)$"
)

# A link's target, inline (`](TARGET`) or in a reference definition
# (`[LABEL]: TARGET`), after what comes before it.
TARGET: re.Pattern[str] = re.compile(
    r"(?P<before>\]\(\s*<?|^ {0,3}\[[^\]]+\]:\s*<?)(?P<target>[^)\s>]+)"
)

# Code, whose links are only shown: fences and spans.
FENCE: re.Pattern[str] = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE_SPAN: re.Pattern[str] = re.compile(r"(`+)(.+?)\1")


# Class `Published`:
@dataclass(frozen=True, slots=True)
class Published:
    """Where a source is published, and the neighbors it links to.

    Attributes:
    * `url` (`str`): The address of its top, "" for none.
    * `neighbors` (`Mapping[str, str]`): Each neighbor's address, by
      the name this source's pages call it.

    Constructor:
    * `Published(url="", neighbors={})`
    """

    # Constructor arguments:
    url: str = field(init=True, default="")
    neighbors: Mapping[str, str] = field(init=True, default_factory=dict)


# Function `address()`:
def address(value: object, key: str) -> str:
    """Return an address read from a `SOURCE.toml`, without a last `/`.

    Arguments:
    * `value` (`object`): The value read.
    * `key` (`str`): Its key, for the message.

    Returns:
    * (`str`): The address.

    Raises:
    * `ValueError`: When it is no `https://` address.
    """
    if not isinstance(value, str) or not re.match(r"https?://\S+$", value):
        raise ValueError(f"`{key}` must be an `https://` address")
    return value.rstrip("/")


# Function `published_in()`:
def published_in(data: Mapping[str, object]) -> Published:
    """Return what a `SOURCE.toml`'s data says of its links.

    Arguments:
    * `data` (`Mapping[str, object]`): The file as read.

    Returns:
    * (`Published`): Its address and neighbors.

    Raises:
    * `ValueError`: When an address or a name is wrong.
    """
    url: str = address(data[URL], URL) if URL in data else ""
    table: object = data.get(NEIGHBORS, {})
    if not isinstance(table, dict):
        raise ValueError(  # noqa: TRY004  (one error for a bad file)
            f"`{NEIGHBORS}` must be a table"
        )
    neighbors: dict[str, str] = {}
    name: object
    value: object
    for name, value in table.items():
        if not NAME.fullmatch(str(name)):
            raise ValueError(
                f"`{name}` is no neighbor's name (letters, digits, `_`, `-`)"
            )
        neighbors[str(name)] = address(value, f"{NEIGHBORS}.{name}")
    return Published(url, neighbors)


# Function `published()`:
def published(top: Path) -> Published:
    """Return what a source says of its links; nothing when its
    `SOURCE.toml` is missing or wrong (the checker reports it).

    Arguments:
    * `top` (`Path`): The source's top.

    Returns:
    * (`Published`): Its address and neighbors.
    """
    try:
        return published_in(
            tomllib.loads((top / SOURCE_FILE).read_text(encoding="utf-8"))
        )
    except (OSError, ValueError):  # `TOMLDecodeError` is one.
        return Published()


# Function `source_of()`:
def source_of(page: Path) -> Path | None:
    """Return the source a page belongs to: the nearest directory above
    it with a `SOURCE.toml`; for a package's front page, outside every
    source, the guide below it whose schema names it (`[sections]`).

    Arguments:
    * `page` (`Path`): The page.

    Returns:
    * (`Path | None`): The source's top, `None` for none.
    """
    where: Path = page.resolve()
    top: Path
    for top in where.parents:
        if (top / SOURCE_FILE).is_file():
            return top
    found: Path
    for pattern in (f"*/{SOURCE_FILE}", f"*/*/{SOURCE_FILE}"):
        for found in sorted(where.parent.glob(pattern)):
            if front_page(found.parent) == where:
                return found.parent
    return None


# Function `front_page()`:
def front_page(top: Path) -> Path | None:
    """Return the page a source's schema names as the tree's.

    Arguments:
    * `top` (`Path`): The source's top.

    Returns:
    * (`Path | None`): The page, resolved; `None` for none.
    """
    try:
        sections: object = tomllib.loads(
            (top / SCHEMA_FILE).read_text(encoding="utf-8")
        ).get("sections")
    except (OSError, ValueError):
        return None
    if not isinstance(sections, dict):
        return None
    named: object = sections.get("tree")
    return (top / named).resolve() if isinstance(named, str) else None


# Function `neighbors_of()`:
def neighbors_of(page: Path) -> Mapping[str, str]:
    """Return the neighbors a page may link to.

    Arguments:
    * `page` (`Path`): The page.

    Returns:
    * (`Mapping[str, str]`): Each one's address, by name.
    """
    top: Path | None = source_of(page)
    return {} if top is None else published(top).neighbors


# Function `long_target()`:
def long_target(target: str, neighbors: Mapping[str, str]) -> str:
    """Return a link's target in its long form.

    Arguments:
    * `target` (`str`): The target, as written.
    * `neighbors` (`Mapping[str, str]`): The page's neighbors.

    Returns:
    * (`str`): A short link to a neighbor made long; any other target
      as it is.
    """
    match: re.Match[str] | None = SHORT.match(target)
    if match is None or match["name"] not in neighbors:
        return target
    return neighbors[match["name"]] + match["rest"]


# Function `below()`:
def below(target: str, url: str) -> str | None:
    """Return the rest of an address below another.

    Arguments:
    * `target` (`str`): The address.
    * `url` (`str`): The one above it, without a last `/`.

    Returns:
    * (`str | None`): The rest, with its first `/` or `#` ("" for the
      same address); `None` when it is not below.
    """
    if not url or not target.startswith(url):
        return None
    rest: str = target[len(url) :]
    return rest if rest[:1] in ("", "/", "#") else None


# Function `short_target()`:
def short_target(target: str, neighbors: Mapping[str, str]) -> str:
    """Return a link's target in its short form.

    Arguments:
    * `target` (`str`): The target, as written.
    * `neighbors` (`Mapping[str, str]`): The page's neighbors.

    Returns:
    * (`str`): A long link into a neighbor made short (the longest
      address, when one is inside another); any other as it is.
    """
    name: str
    for name in sorted(neighbors, key=lambda each: -len(neighbors[each])):
        rest: str | None = below(target, neighbors[name])
        if rest is not None:
            return f"/{name}{rest}"
    return target


# Function `change_targets()`:
def change_targets(text: str, change: Callable[[str], str]) -> str:
    """Change the target of each link of a page, but not in code.

    Arguments:
    * `text` (`str`): The page's Markdown.
    * `change` (`Callable[[str], str]`): Gives the new target.

    Returns:
    * (`str`): The page, all else as it was.
    """

    # One link, its target changed.
    def changed(match: re.Match[str]) -> str:
        return match["before"] + change(match["target"])

    # Line by line, as written; a fence closes on the same character,
    # at least as long.
    pieces: list[str] = []
    fence: str = ""
    line: str
    for line in text.splitlines(keepends=True):
        match: re.Match[str] | None = FENCE.match(line)
        if fence or match:
            pieces.append(line)
            if match and not fence:
                fence = match[1]
            elif match and match[1].startswith(fence):
                fence = ""
            continue

        # Only links that start outside the line's code spans.
        spans: list[tuple[int, int]] = [
            span.span() for span in CODE_SPAN.finditer(line)
        ]
        place: int = 0
        link: re.Match[str]
        for link in TARGET.finditer(line):
            if any(start <= link.start() < end for start, end in spans):
                continue
            pieces += [line[place : link.start()], changed(link)]
            place = link.end()
        pieces.append(line[place:])
    return "".join(pieces)


# Function `lengthen()`:
def lengthen(text: str, neighbors: Mapping[str, str]) -> str:
    """Make a page's short links long, as a commit holds them.

    Arguments:
    * `text` (`str`): The page's Markdown.
    * `neighbors` (`Mapping[str, str]`): The page's neighbors.

    Returns:
    * (`str`): The page.
    """
    return change_targets(text, lambda target: long_target(target, neighbors))


# Function `shorten()`:
def shorten(text: str, neighbors: Mapping[str, str]) -> str:
    """Make a page's long links short, as its writer sees them.

    Arguments:
    * `text` (`str`): The page's Markdown.
    * `neighbors` (`Mapping[str, str]`): The page's neighbors.

    Returns:
    * (`str`): The page.
    """
    return change_targets(text, lambda target: short_target(target, neighbors))
