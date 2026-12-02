#!/usr/bin/env python3
"""Each tree node's page (`T.d~8` #c44, #c48, #c49).

`docs/shop/` mirrors the example shop's directories: a directory's
page (its kind's, as `tools/drills/`) is `docs/shop/DIRECTORY/
README.md`, the shop's own `docs/shop/README.md`.  A tool still
loose in `tools/` (its kind has no directory yet, #727) has its
kind's page where that directory will be,
`docs/shop/tools/KINDs/README.md`.  An item may have a page of its
own beside its `.toml` (`NAME.md`), which comes first.

A kind's page holds a part generated from the software (its summary
and fields, from `shops.KINDS`) between `START` and `END`, made
again by `docs_html`.  A page counts as written only once text is
added by hand outside its title and generated parts (#c44).

`python3 -m scraftcam.doc_pages` writes a stub for every place of
the example shop that has no page yet, and names it.
"""

import re
import sys
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from . import doc_contents
from .doc_check import TOP, prose_lines
from .shops import (
    EXAMPLE_SHOP,
    KINDS,
    OUTLINE_SUFFIX,
    SHOP_DIRECTORIES,
    TableKind,
)

# The mirror, and a directory's page.
MIRROR: Path = TOP / "docs" / "shop"
README: str = "README.md"

# The comments around the generated part.
START: str = "<!-- Generated from the software starts here. -->"
END: str = "<!-- Generated from the software ends here. -->"

# HTML comments, left out when looking for hand-written text.
COMMENT: re.Pattern[str] = re.compile(r"<!--.*?-->", re.DOTALL)


def node_page(path: Path, shop: Path) -> Path:
    """Return the page that documents a shop's file or directory.

    Arguments:
    * `path` (`Path`):
      A file or directory in the shop.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`Path`): the item's own page (`NAME.md` beside it) when it
      exists, else its directory's page in `MIRROR` (which may not
      exist yet); `MIRROR`'s top page for what is outside the shop.
    """
    # An item's own page comes first.
    if path.is_file():
        own: Path = path.with_suffix(".md")
        if path.suffix == ".toml" and own.is_file():
            return own
    try:
        place: Path = path.relative_to(shop)
    except ValueError:
        return MIRROR / README
    if path.is_file() or path.suffix == ".toml":
        place = place.parent
        if place == Path("tools"):
            kind: str = kind_of(path)
            if kind:
                place = place / f"{kind}s"
    return MIRROR / place / README


def kind_of(path: Path) -> str:
    """Return an item file's `kind` (`""`: none, or unreadable).

    Arguments:
    * `path` (`Path`):
      The `.toml` file.

    Returns:
    * (`str`): its kind.
    """
    try:
        item: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return ""
    kind: object = item.get("kind", "")
    return kind if isinstance(kind, str) else ""


def places(shop: Path) -> list[Path]:
    """Return every place of a shop that has a page in `MIRROR`.

    Arguments:
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[Path]`): relative to the shop: `.` (the shop), each
      directory, and `tools/KINDs` for the kinds loose in `tools/`.
    """
    # Every directory, then the loose tools' kinds.
    found: set[Path] = {Path(".")}
    directory: Path
    for directory in shop.rglob("*"):
        if directory.is_dir() and not directory.name.startswith((".", "_")):
            found.add(directory.relative_to(shop))
    tool: Path
    for tool in (shop / "tools").glob("*.toml"):
        kind: str = kind_of(tool)
        if kind:
            found.add(Path("tools") / f"{kind}s")
    return sorted(found)


def kinds_at(place: Path, shop: Path) -> list[str]:
    """Return the kinds whose page a place is.

    Arguments:
    * `place` (`Path`):
      The place, relative to the shop.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[str]`): `shop` for the top; a directory's kinds by its
      outline files, else by `SHOP_DIRECTORIES`; a loose kind's own;
      only kinds in `KINDS`.
    """
    # The top is the shop; a kind directory names its outline.
    if place == Path("."):
        return ["shop"]
    found: list[str] = [
        outline.name.removesuffix(OUTLINE_SUFFIX)
        for outline in sorted((shop / place).glob(f"*{OUTLINE_SUFFIX}"))
    ]
    if not found and not (shop / place).is_dir():
        found = [place.name.removesuffix("s")]
    if not found:
        directory: str
        kinds: tuple[str, ...]
        for directory, kinds in SHOP_DIRECTORIES:
            if Path(directory) == place and len(kinds) <= 2:
                found = list(kinds)
    return [kind for kind in found if kind in KINDS]


def generated(kinds: Sequence[str]) -> list[str]:
    """Return the generated part's lines for some kinds.

    Arguments:
    * `kinds` (`Sequence[str]`):
      The kinds, in `KINDS`.

    Returns:
    * (`list[str]`): per kind, its summary and a table of its
      fields (key, letter, required, meaning).
    """
    # One section per kind.
    lines: list[str] = []
    name: str
    for name in kinds:
        kind: TableKind = KINDS[name]
        lines.extend(
            [
                f"## The `{name}` Kind",
                "",
                " ".join(kind.summary.split()),
                "",
                "| Key | Letter | Required | Meaning |",
                "|---|---|---|---|",
            ]
        )
        lines.extend(
            f"| `{field.key}` | {field.short or field.letter or ''} "
            f"| {'yes' if field.required else ''} "
            f"| {cell(field.meaning)} |"
            for field in kind.fields
        )
        lines.append("")
    return lines[:-1]


def cell(text: str) -> str:
    """Return Markdown made fit for one table cell.

    Arguments:
    * `text` (`str`):
      The Markdown.

    Returns:
    * (`str`): on one line, its `|` escaped.
    """
    return " ".join(text.split()).replace("|", r"\|")


def with_generated(text: str, kinds: Sequence[str]) -> str:
    """Return a page's text with its generated part made again.

    Arguments:
    * `text` (`str`):
      The page.
    * `kinds` (`Sequence[str]`):
      Its kinds (none: the page is left alone).

    Returns:
    * (`str`): the new text; without the comments, the part goes at
      the end.
    """
    # Between the comments, or added at the end.
    if not kinds:
        return text
    block: list[str] = [START, "", *generated(kinds), "", END]
    lines: list[str] = text.splitlines()
    if START in lines and END in lines:
        start: int = lines.index(START)
        end: int = lines.index(END)
        if start < end:
            lines[start : end + 1] = block
            return "\n".join(lines) + "\n"
    return "\n".join([*lines, "", *block]) + "\n"


def is_written(text: str) -> bool:
    """Tell whether a page has text written by hand (#c44).

    Arguments:
    * `text` (`str`):
      The page.

    Returns:
    * (`bool`): True when, without its first heading, its generated
      part, its table of contents and comments, anything is left.
    """
    # Cut the generated parts out, then the title and comments.
    lines: list[str] = text.splitlines()
    start: str
    end: str
    for start, end in ((START, END), (doc_contents.START, doc_contents.END)):
        if start in lines and end in lines:
            first: int = lines.index(start)
            last: int = lines.index(end)
            if first < last:
                del lines[first : last + 1]
    title: int = doc_contents.title_line("\n".join(lines))
    if title >= 0:
        del lines[title]
    rest: str = COMMENT.sub("", "\n".join(lines))
    return any(line.strip() for _, line, _ in prose_lines(rest))


def stub(place: Path, shop: Path) -> str:
    """Return a new page for a place: its title and generated part.

    Arguments:
    * `place` (`Path`):
      The place, relative to the shop.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`str`): the page.
    """
    title: str = (
        "The Shop"
        if place == Path(".")
        else place.name.replace("_", " ").capitalize()
    )
    return with_generated(f"# {title}\n", kinds_at(place, shop))


@dataclass(frozen=True, slots=True)
class PageState:
    """What a tree node's document icon shows (#c61).

    Attributes:
    * `page` (`Path`):
      The node's page (`node_page()`), which may not exist.
    * `written` (`bool`):
      Whether it has hand-written text (`is_written()`): three
      lines, else a red "?".
    * `ours` (`bool`):
      Whether it ships with scraftcam (read only, a closed lock),
      else the user's (an open lock).

    Constructor:
    * `PageState(page, written, ours)`
    """

    # Constructor arguments:
    page: Path = field(init=True)
    written: bool = field(init=True)
    ours: bool = field(init=True)


def page_state(path: Path, shop: Path) -> PageState:
    """Return what a shop node's document icon shows (#c61).

    Arguments:
    * `path` (`Path`):
      The node's file or directory.
    * `shop` (`Path`):
      Its shop's directory.

    Returns:
    * (`PageState`): its page, written or not, ours or the user's.
    """
    # A page that can not be read is not written.
    page: Path = node_page(path, shop)
    try:
        written: bool = is_written(page.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        written = False
    ours: bool = page.resolve().is_relative_to(MIRROR.resolve())
    return PageState(page, written, ours)


def shop_page_state(path: Path) -> PageState | None:
    """Return a node's page state, if it is in a shop.

    Arguments:
    * `path` (`Path`):
      The node's file or directory.

    Returns:
    * (`PageState | None`): its state; `None` outside every shop
      (no `shop.toml` at or above it): designs, documents.
    """
    # The nearest directory holding `shop.toml`.
    resolved: Path = path.resolve()
    shop: Path
    for shop in (resolved, *resolved.parents):
        if (shop / "shop.toml").is_file():
            return page_state(path, shop)
    return None


def icon_svg(state: PageState) -> str:
    """Return the document icon for a node, our own SVG (#c61).

    A dog-eared page, 16 by 16: three lines when written, else a red
    "?"; a lock at the bottom right, shut for ours, open for the
    user's.  Every mark is a path (Qt draws them all).

    Arguments:
    * `state` (`PageState`):
      What to show.

    Returns:
    * (`str`): the SVG.
    """
    # The page, then its marks, then the lock.
    marks: str = (
        '<path d="M4 6h6M4 8.5h6M4 11h4" stroke="#555" '
        'stroke-width="1" fill="none"/>'
        if state.written
        else '<path d="M5 6.2a2 2 0 1 1 3 1.7c-.7.4-1 .8-1 1.6M7 '
        '11.6v.8" stroke="#d00" stroke-width="1.4" fill="none" '
        'stroke-linecap="round"/>'
    )
    shackle: str = (
        "M10.5 12.5v-1.5a1.5 1.5 0 0 1 3 0v1.5"
        if state.ours
        else "M10.5 12.5v-1.5a1.5 1.5 0 0 1 3 0v-.5"
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        'viewBox="0 0 16 16">'
        '<path d="M2.5 1.5h7l3 3v10h-10z" fill="white" stroke="#555"/>'
        '<path d="M9.5 1.5v3h3" fill="none" stroke="#555"/>'
        f"{marks}"
        f'<path d="{shackle}" fill="none" stroke="#333" '
        'stroke-width="1"/>'
        '<path d="M9.5 12.5h5v3h-5z" fill="#333"/>'
        "</svg>"
    )


def main(arguments: Sequence[str]) -> int:
    """Write a stub for each place of the example shop with no page.

    Arguments:
    * `arguments` (`Sequence[str]`):
      None are taken.

    Returns:
    * (`int`): 0, or 2 when given arguments.
    """
    # Only missing pages are written.
    if arguments:
        print("usage: python3 -m scraftcam.doc_pages", file=sys.stderr)
        return 2
    place: Path
    for place in places(EXAMPLE_SHOP):
        page: Path = MIRROR / place / README
        if not page.exists():
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(stub(place, EXAMPLE_SHOP), encoding="utf-8")
            print(f"wrote {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
