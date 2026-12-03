#!/usr/bin/env python3
"""Each tree node's page (`T.d~8` #c44, #c48, #c49).

`docs/shop/` mirrors the example shop's directories: a directory's
page (its kind's, as `tools/drills/`) is `docs/shop/DIRECTORY/
README.md`, the shop's own `docs/shop/README.md`.  A tool still
loose in `tools/` (its kind has no directory yet, #727) has its
kind's page where that directory will be,
`docs/shop/tools/KINDs/README.md`.  An item may have a page of its
own beside its `.toml` (`NAME.md`), which comes first; then the
shop's own copy of its kind's page, at the same place in the shop
(`SHOP/tools/drills/README.md`, made by [Copy to my shop],
`copy_page()`, #c89a); then the page we ship.

A kind's page holds a part generated from the software (its summary
and fields, from `shops.KINDS`) between `START` and `END`, made
again by `docs_html`.  A page counts as written only once text is
added by hand outside its title and generated parts (#c44).

`python3 -m scraftcam.doc_pages` writes a stub for every place of
the example shop that has no page yet, and names it.
"""

import datetime
import os
import re
import sys
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from . import copying, doc_contents
from .doc_check import TOP, prose_lines
from .item_dirs import is_item_file, item_file, item_home
from .shops import (
    EXAMPLE_SHOP,
    KINDS,
    OUTLINE_SUFFIX,
    SHOP_DIRECTORIES,
    TableKind,
    is_read_only,
    long_keys,
)

# The mirror, and a directory's page.
MIRROR: Path = TOP / "docs" / "shop"
README: str = "README.md"

# The comments around the generated part.
START: str = "<!-- Generated from the software starts here. -->"
END: str = "<!-- Generated from the software ends here. -->"

# The name a copied page's origin gives for where it came from.
SHIPPED: str = "scraftcam's pages"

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
      exists, else the shop's copy of its directory's page, else
      that page in `MIRROR` (which may not exist yet); `MIRROR`'s
      top page for what is outside the shop.
    """
    # An item's own page comes first, then the shop's copy (#c89a).
    if path.is_file():
        own: Path = path.with_suffix(".md")
        if path.suffix == ".toml" and own.is_file():
            return own
    shipped: Path = kind_page(path, shop)
    copy: Path = copy_place(shipped, shop)
    return copy if copy.is_file() else shipped


def copy_place(page: Path, shop: Path) -> Path:
    """Return where a shop's copy of a page we ship goes.

    Arguments:
    * `page` (`Path`):
      A page in `MIRROR`.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`Path`): the same place in the shop
      (`SHOP/tools/drills/README.md`).

    Raises:
    * `ValueError`: If the page is not in `MIRROR`.
    """
    return shop / page.resolve().relative_to(MIRROR.resolve())


def copy_problem(page: Path, shop: Path | None) -> str:
    """Return why a page we ship may not be copied into a shop.

    Arguments:
    * `page` (`Path`):
      The page.
    * `shop` (`Path | None`):
      The shop's directory; `None` when no shop of the user's is
      open.

    Returns:
    * (`str`): why not, or "" when it may be.
    """
    if not page.resolve().is_relative_to(MIRROR.resolve()):
        return "Only a page that ships with scraftcam is copied"
    if not page.is_file():
        return "The page is not written yet"
    if shop is None:
        return "No shop of your own is open"
    if is_read_only(shop / "shop.toml"):
        return "This shop is read only: [Copy Shop] makes one of your own"
    copy: Path = copy_place(page, shop)
    if copy.exists():
        return f"Your shop has it already: {copy.relative_to(shop)}"
    return ""


def copy_page(
    page: Path, shop: Path, *, today: datetime.date | None = None
) -> Path:
    """Copy a page we ship into a shop, recording where it came from
    in the shop's `_copies.toml`, so its state shows as any copy's
    (#c60, #c62, #c89a).

    Arguments:
    * `page` (`Path`):
      The page, in `MIRROR`.
    * `shop` (`Path`):
      The shop's directory.
    * `today` (`datetime.date | None`):
      The date to record, `None` for today.

    Returns:
    * (`Path`): the copy.

    Raises:
    * `ValueError`: If it may not be copied (`copy_problem()`).
    * `OSError`: If it can not be written.
    """
    problem: str = copy_problem(page, shop)
    if problem:
        raise ValueError(problem)
    copy: Path = copy_place(page, shop)
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_bytes(page.read_bytes())
    relative: str = copy.relative_to(shop).as_posix()
    found: dict[str, copying.Origin] = copying.origins(shop)
    found[relative] = copying.Origin(
        relative,
        SHIPPED,
        str(MIRROR.resolve()),
        page.resolve().relative_to(MIRROR.resolve()).as_posix(),
        copying.digest(copy),
        (today or datetime.date.today()).isoformat(),
    )
    (shop / copying.COPIES).write_text(
        copying.copies_text(found), encoding="utf-8"
    )
    return copy


def kind_page(path: Path, shop: Path) -> Path:
    """Return the page in `MIRROR` for a shop's file or directory.

    Arguments:
    * `path` (`Path`):
      A file (a `.toml`) or directory in the shop.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`Path`): its directory's page (a loose tool's kind's); the top
      page for what is outside the shop.
    """
    try:
        place: Path = path.relative_to(shop)
    except ValueError:
        return MIRROR / README
    if path.is_file() or path.suffix == ".toml":
        place = item_home(place).parent  # An item is a directory (#L1).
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
        if (
            directory.is_dir()
            and not directory.name.startswith((".", "_"))
            and item_file(directory) is None  # An item (#L1).
        ):
            found.add(directory.relative_to(shop))
    tool: Path
    for tool in (shop / "tools").glob("*/*.toml"):
        if not is_item_file(tool):
            continue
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


def generated(
    kinds: Sequence[str], tutorials: Mapping[str, Sequence[str]]
) -> list[str]:
    """Return the generated part's lines for some kinds.

    Arguments:
    * `kinds` (`Sequence[str]`):
      The kinds, in `KINDS`.
    * `tutorials` (`Mapping[str, Sequence[str]]`):
      Each kind's tutorials, as list lines (`* [TITLE](LINK)`).

    Returns:
    * (`list[str]`): per kind, its summary, its tutorials (#c75),
      and a table of its fields (key, letter, required, meaning).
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
                *(
                    ["Tutorials:", "", *tutorials[name], ""]
                    if tutorials.get(name)
                    else []
                ),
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


def with_generated(
    text: str,
    kinds: Sequence[str],
    tutorials: Mapping[str, Sequence[str]] | None = None,
) -> str:
    """Return a page's text with its generated part made again.

    Arguments:
    * `text` (`str`):
      The page.
    * `kinds` (`Sequence[str]`):
      Its kinds (none: the page is left alone).
    * `tutorials` (`Mapping[str, Sequence[str]] | None`):
      Each kind's tutorials, as list lines (none: no tutorials).

    Returns:
    * (`str`): the new text; without the comments, the part goes at
      the end.
    """
    # Between the comments, or added at the end.
    if not kinds:
        return text
    block: list[str] = [START, "", *generated(kinds, tutorials or {}), "", END]
    made: str | None = doc_contents.replaced(text, block)
    if made is not None:
        return made
    return "\n".join([*text.splitlines(), "", *block]) + "\n"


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

    A page, 16 by 16, its top right corner folded over (a grey
    triangle, #c85a): three lines when written, else a red "?"; a
    lock at the bottom left, shut for ours, open for the user's.
    Every mark is a path (Qt draws them all).

    Arguments:
    * `state` (`PageState`):
      What to show.

    Returns:
    * (`str`): the SVG.
    """
    # The page with its top right corner folded over, then its
    # marks, then the lock at the bottom left (#c85a).
    marks: str = (
        '<path d="M6 7.5h6M6 9.5h6M6 11.5h4" stroke="#555" '
        'stroke-width="1" fill="none"/>'
        if state.written
        else '<path d="M7.2 7a1.8 1.8 0 1 1 2.6 1.6c-.6.3-.9.7-.9 1.4M8.9 '
        '12.1v.6" stroke="#d00" stroke-width="1.3" fill="none" '
        'stroke-linecap="round"/>'
    )
    shackle: str = (
        "M1.75 12.5v-1.25a1.25 1.25 0 0 1 2.5 0v1.25"
        if state.ours
        else "M1.75 12.5v-1.25a1.25 1.25 0 0 1 2.5 0v-.75"
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        'viewBox="0 0 16 16">'
        '<path d="M3.5 .5h7l4 4v11h-11z" fill="white" stroke="#555"/>'
        '<path d="M10.5 .5v4h4z" fill="#999" stroke="#555" '
        'stroke-linejoin="round"/>'
        f"{marks}"
        f'<path d="{shackle}" fill="none" stroke="#333" '
        'stroke-width="1"/>'
        '<path d="M.5 12.5h5v3h-5z" fill="#333"/>'
        "</svg>"
    )


def item_page_text(item: Path, shop: Path) -> str:
    """Return a new page for an item, from its file (#c42, #c43).

    Its kind's page linked at its top, then its `description`, its
    `notes` (copied once: later notes are the page's), and the
    values of its kind's fields, as the file holds them now.

    Arguments:
    * `item` (`Path`):
      The item's `.toml`.
    * `shop` (`Path`):
      Its shop's directory.

    Returns:
    * (`str`): the page.
    """
    # The item's file, as read (a bad one gives a bare page).
    try:
        data: dict[str, object] = tomllib.loads(
            item.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        data = {}
    name: str = str(data.get("name", "")).strip() or item.stem
    kinds: Path = kind_page(item, shop)
    link: str = Path(os.path.relpath(kinds, item.parent)).as_posix()
    lines: list[str] = [
        f"# {name}",
        "",
        f"Its kind: [{kind_title(kinds)}]({link}).",
        "",
    ]

    # Its words, then its values.
    description: str = str(data.get("description", "")).strip()
    if description:
        lines.extend([description, ""])
    notes: str = str(data.get("notes", "")).strip()
    if notes:
        lines.extend(["## Notes", "", notes, ""])
    kind: str = str(data.get("kind", ""))
    data = long_keys(data)
    values: list[str] = [
        f"| `{each.key}` | {cell(shown_value(data[each.key]))} |"
        for each in (KINDS[kind].fields if kind in KINDS else ())
        if each.key in data and each.key not in ("description", "notes")
    ]
    if values:
        lines.extend(
            ["## Values", "", "| Key | Value |", "|---|---|", *values, ""]
        )
    return "\n".join(lines).rstrip("\n") + "\n"


def shown_value(value: object) -> str:
    """Return a value as a page shows it: a list's items joined.

    Arguments:
    * `value` (`object`):
      The value, as TOML gave it.

    Returns:
    * (`str`): the text.
    """
    if isinstance(value, list):
        return ", ".join(str(each) for each in value)
    return str(value)


def kind_title(page: Path) -> str:
    """Return a kind page's title, or its directory's name.

    Arguments:
    * `page` (`Path`):
      The kind's page.

    Returns:
    * (`str`): its first heading when it can be read.
    """
    try:
        return doc_contents.first_heading(page)
    except (OSError, UnicodeDecodeError):
        return page.parent.name


def make_item_page(item: Path, shop: Path) -> Path:
    """Write an item's own page beside it, unless it has one.

    Arguments:
    * `item` (`Path`):
      The item's `.toml`.
    * `shop` (`Path`):
      Its shop's directory.

    Returns:
    * (`Path`): the page (left alone when it was there).

    Raises:
    * `OSError`: If it can not be written.
    """
    page: Path = item.with_suffix(".md")
    if not page.exists():
        page.write_text(item_page_text(item, shop), encoding="utf-8")
    return page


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
