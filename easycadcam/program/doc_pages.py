#!/usr/bin/env python3
"""Each tree node's page (`T.d~8` #c44, #c48, #c49, #L3).

Every object is a directory, and its page is that directory's
`README.md`, beside it (#d19, #d22): the pages we ship are in the
example shop (`SHIPPED_SHOP`), a kind's in its template directory
(`tools/drill/README.md`), a place's in its directory
(`machines/README.md`), the shop's in its top.  An item's own page
(`NAME/README.md`) comes first; then the shop's own copy of the
page at its place (`SHOP/machines/README.md`, made by [Copy to my
shop], `copy_page()`, #c89a); then the page we ship.

A kind's page holds a part generated from the software (its summary
and fields, from `shops.KINDS`) between `START` and `END`, made
again by `docs_html`.  A page counts as written only once text is
added by hand outside its title and generated parts (#c44).

`python3 -m easycadcam.program.doc_pages` writes a stub for every place of
the example shop that has no page yet, and names it.
"""

import datetime
import os
import shutil
import sys
import tempfile
import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path

from layeredtree import copies, doc_contents, names
from layeredtree.dir_order import editors_own
from layeredtree.doc_contents import first_heading
from layeredtree.doc_tutorials import by_kind
from layeredtree.page_states import (
    END,
    START,
    PageState,
    cell,
    is_written,
)

from . import copying, template_id
from .item_dirs import (
    INSTANCES,
    is_item_file,
    is_own_file,
    item_file,
    item_home,
    item_place,
)
from .shops import (
    EXAMPLE_SHOP,
    KINDS,
    OUTLINE_SUFFIX,
    SHOP_DIRECTORIES,
    TableKind,
    is_read_only,
    long_keys,
)

# The pages we ship, beside the example shop's objects (#L3), and a
# directory's page.
SHIPPED_SHOP: Path = EXAMPLE_SHOP
README: str = "README.md"

# Where the library's pages are shown from: the user's page-only
# copy, `~/easycadcam/library/`, once made (`T.d~8` #S1, #e19.1,
# `page_copies`), else `SHIPPED_SHOP` (`use_library()` sets it).
LIBRARY: list[Path] = [SHIPPED_SHOP]

# The name a copied page's origin gives for where it came from.
SHIPPED: str = "easycadcam's pages"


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
      that page in the library's copy (`use_library()`), else in
      `SHIPPED_SHOP` (which may not exist yet); `SHIPPED_SHOP`'s
      top page for what is outside the shop.
    """
    # An item's own page comes first, then the shop's copy (#c89a).
    if path.is_file():
        own: Path = item_home(path) / README
        if is_item_file(path) and own.is_file():
            return own
    shipped: Path = kind_page(path, shop)
    copy: Path = copy_place(shipped, shop)
    if copy.is_file() and copy.resolve() != shipped.resolve():
        return copy

    # Ours, from the library's copy when there is one (#S1).
    library: Path = library_page(shipped)
    return library if library.is_file() else shipped


def use_library(directory: Path) -> None:
    """Show the library's pages from a directory laid out as the
    example shop (`T.d~8` #S1): the user's copy, or `SHIPPED_SHOP`.

    Arguments:
    * `directory` (`Path`):
      The directory.
    """
    LIBRARY[0] = directory


def library_page(page: Path) -> Path:
    """Return where a page we ship is shown from (`T.d~8` #S1).

    Arguments:
    * `page` (`Path`):
      A page in `SHIPPED_SHOP`.

    Returns:
    * (`Path`): the same place in `LIBRARY` (which may not exist).
    """
    return LIBRARY[0] / page.resolve().relative_to(SHIPPED_SHOP.resolve())


def shipped_page(page: Path) -> Path:
    """Return the page we ship that a page shown stands for: a page
    of the library's copy maps back to `SHIPPED_SHOP` (`T.d~8` #S1).

    Arguments:
    * `page` (`Path`):
      A page shown.

    Returns:
    * (`Path`): its page in `SHIPPED_SHOP`, else `page` itself.
    """
    library: Path = LIBRARY[0].resolve()
    resolved: Path = page.resolve()
    if library != SHIPPED_SHOP.resolve() and resolved.is_relative_to(library):
        return SHIPPED_SHOP / resolved.relative_to(library)
    return page


def copy_place(page: Path, shop: Path) -> Path:
    """Return where a shop's copy of a page we ship goes.

    Arguments:
    * `page` (`Path`):
      A page in `SHIPPED_SHOP`.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`Path`): the same place in the shop
      (`SHOP/tools/drill/README.md`).

    Raises:
    * `ValueError`: If the page is not in `SHIPPED_SHOP`.
    """
    return shop / page.resolve().relative_to(SHIPPED_SHOP.resolve())


def object_of(page: Path) -> Path | None:
    """Return the object a page we ship belongs to, when it is one
    to copy whole (`T.d~8` #D17).

    Arguments:
    * `page` (`Path`):
      A page in `SHIPPED_SHOP`.

    Returns:
    * (`Path | None`): its directory, when that holds more than
      pages (an item's or template's files, `instances/`); `None`
      for the shop's own page and a place's (`tools/`), whose page
      alone is copied.
    """
    directory: Path = page.parent
    if directory.resolve() == SHIPPED_SHOP.resolve():
        return None
    entry: Path
    for entry in directory.iterdir():
        if entry.is_dir() and entry.name == INSTANCES:
            return directory
        if (
            entry.is_file()
            and entry.name.partition(".")[0] != "README"
            and not is_own_file(entry)  # `SCHEMA.toml` (`T.g~6` #S3).
        ):
            return directory
    return None


def copy_name(page: Path, shop: Path) -> str:
    """Return the name a copy is offered: the object's own, or the
    next free one (`vise_2`, #d69).

    Arguments:
    * `page` (`Path`):
      A page in `SHIPPED_SHOP`.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`str`): the name; "" for a page copied alone.
    """
    thing: Path | None = object_of(page)
    if thing is None:
        return ""
    return names.free(
        thing.name, names.taken_in(copy_place(thing, shop).parent)
    )


def copy_problem(page: Path, shop: Path | None, name: str = "") -> str:
    """Return why a page we ship may not be copied into a shop.

    Arguments:
    * `page` (`Path`):
      The page.
    * `shop` (`Path | None`):
      The shop's directory; `None` when no shop of the user's is
      open.
    * `name` (`str`):
      The copy's name: the page's object is copied whole under it;
      "" copies the page alone.

    Returns:
    * (`str`): why not, or "" when it may be.
    """
    if not page.resolve().is_relative_to(SHIPPED_SHOP.resolve()):
        return "Only a page that ships with easycadcam is copied"
    if not page.is_file():
        return "The page is not written yet"
    if shop is None:
        return "No shop of your own is open"
    if is_read_only(shop / "shop.toml"):
        return "This shop is read only: [Copy Shop] makes one of your own"
    return _place_problem(page, shop, name)


def _place_problem(page: Path, shop: Path, name: str) -> str:
    """Return why a page (or its object, under a name) has no place
    in a shop ("" when it has).

    Arguments:
    * `page` (`Path`):
      A page in `SHIPPED_SHOP`.
    * `shop` (`Path`):
      The shop's directory.
    * `name` (`str`):
      The copy's name; "" for the page alone.

    Returns:
    * (`str`): why not, or "".
    """
    thing: Path | None = object_of(page)
    if name:
        if thing is None:
            return "Only a page is copied from here"
        # A template the shop has, under any name, is not copied
        # again (`T.d~8` #D18); else a good, free name.
        held: Path | None = copying.templates(shop).get(
            template_id.template_hash(thing)
        )
        if held is not None:
            return f"Your shop has this template already, as {held.name}"
        place: Path = copy_place(thing, shop).parent
        return names.problem(name, names.taken_in(place))

    # The page alone: onto the same template only, under any name:
    # unchanged by hash, else asking the same of its tools (`T.d~8`
    # #S10, was #D19).
    if thing is not None and template_id.template_hash(thing):
        own: Path = page_template(thing, shop)
        if (
            own.is_dir()
            and template_id.template_hash(own)
            != template_id.template_hash(thing)
            and template_id.dimension_options(own)
            != template_id.dimension_options(thing)
        ):
            return (
                f"Your {own.name} template's dimension options differ "
                "from ours, so our page would not fit it"
            )
    copy: Path = page_copy_place(page, shop)
    if copy.exists():
        return f"Your shop has it already: {copy.relative_to(shop).as_posix()}"
    return ""


def page_template(thing: Path, shop: Path) -> Path:
    """Return the shop's template that our template's page goes onto:
    the one matching it by hash, under any name; else the one of its
    name, else one declaring its kind (`T.d~8` #S10).

    Arguments:
    * `thing` (`Path`):
      Our template's directory, in `SHIPPED_SHOP`.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`Path`): its directory in the shop (which may not exist).
    """
    held: Path | None = copying.templates(shop).get(
        template_id.template_hash(thing)
    )
    if held is not None:
        return shop / held

    # Changed since copied: the one of its name, else of its kind.
    named: Path = copy_place(thing, shop)
    if named.is_dir():
        return named
    kin: list[Path] = sorted(
        directory
        for directory in named.parent.glob("*")
        if directory.is_dir()
        and template_id.template_kind(directory) == thing.name
    )
    return kin[0] if kin else named


def page_copy_place(page: Path, shop: Path) -> Path:
    """Return where our page alone goes in a shop: beside the shop's
    matching template, whatever its name (`T.d~8` #S10).

    Arguments:
    * `page` (`Path`):
      A page in `SHIPPED_SHOP`.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`Path`): the copy's place.
    """
    thing: Path | None = object_of(page)
    if thing is None or not template_id.template_hash(thing):
        return copy_place(page, shop)
    return page_template(thing, shop) / page.resolve().relative_to(
        thing.resolve()
    )


def copy_files(
    page: Path, shop: Path, name: str = ""
) -> list[tuple[Path, Path]]:
    """Return each file a copy brings and where it goes (#D17).

    Arguments:
    * `page` (`Path`):
      A page in `SHIPPED_SHOP`.
    * `shop` (`Path`):
      The shop's directory.
    * `name` (`str`):
      The copy's name: the page's object is copied whole under it;
      "" copies the page alone.

    Returns:
    * (`list[tuple[Path, Path]]`): (from, to) pairs: the page alone,
      or every file under its object, the object's directory and its
      files named after it (`vise.assembly.toml`) given the new name.
    """
    thing: Path | None = object_of(page)
    if thing is None or not name:
        return [(page, page_copy_place(page, shop))]
    new: str = name
    top: Path = copy_place(thing, shop).parent / new
    pairs: list[tuple[Path, Path]] = []
    source: Path
    for source in sorted(thing.rglob("*"), key=Path.as_posix):
        if not source.is_file() or editors_own(source):
            continue
        relative: Path = source.relative_to(thing)
        if relative.parts[0] == INSTANCES:
            continue  # Tools are copied into it afterwards (#D18).
        if len(relative.parts) == 1:
            stem, dot, rest = relative.name.partition(".")
            if stem == thing.name:
                relative = Path(f"{new}{dot}{rest}")
        pairs.append((source, top / relative))
    return pairs


def copy_page(
    page: Path,
    shop: Path,
    *,
    name: str = "",
    today: datetime.date | None = None,
) -> Path:
    """Copy a page we ship into a shop, with the object it belongs to
    (#D17), recording where each file came from in the shop's
    `_copies.toml`, so its state shows as any copy's (#c60, #c62,
    #c89a).

    Arguments:
    * `page` (`Path`):
      The page, in `SHIPPED_SHOP`.
    * `shop` (`Path`):
      The shop's directory.
    * `name` (`str`):
      The copy's name: the page's object is copied whole under it;
      "" copies the page alone.
    * `today` (`datetime.date | None`):
      The date to record, `None` for today.

    Returns:
    * (`Path`): the copy of the page.

    Raises:
    * `ValueError`: If it may not be copied (`copy_problem()`).
    * `OSError`: If it can not be written.
    """
    problem: str = copy_problem(page, shop, name)
    if problem:
        raise ValueError(problem)

    # An object is built aside, checked to be the same template, and
    # only then moved in (#D18); a page alone is written at once.
    pairs: list[tuple[Path, Path]] = copy_files(page, shop, name)
    thing: Path | None = object_of(page) if name else None
    if thing is not None:
        _build_aside(thing, copy_place(thing, shop).parent / name, pairs)

    # Each file's origin, named by the shop it came from.
    day: str = (today or datetime.date.today()).isoformat()
    found: dict[str, copies.Origin] = copies.origins(shop)
    home: Path = SHIPPED_SHOP.resolve()
    copied: Path = copy_place(page, shop)
    source: Path
    target: Path
    for source, target in pairs:
        if thing is None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        if source == page:
            copied = target
        relative: str = target.relative_to(shop).as_posix()
        found[relative] = copies.Origin(
            relative,
            copying.shop_title(SHIPPED_SHOP),
            str(home),
            source.resolve().relative_to(home).as_posix(),
            copying.digest(target),
            day,
        )
    (shop / copies.COPIES).write_text(
        copies.copies_text(found),
        encoding="utf-8",
        newline="\n",
    )
    return copied


def _build_aside(
    thing: Path, top: Path, pairs: list[tuple[Path, Path]]
) -> None:
    """Copy an object into a scratch directory beside its place, check
    that it is the same template, and move it in (`T.d~8` #D18).

    Arguments:
    * `thing` (`Path`): The object, in `SHIPPED_SHOP`.
    * `top` (`Path`): Its copy's directory, not there yet.
    * `pairs` (`list[tuple[Path, Path]]`): Its files and their places
      (`copy_files()`).

    Raises:
    * `ValueError`: If the copy is not the same template, or a
      `.toml` of it does not read; nothing is left behind.
    * `OSError`: If it can not be written.
    """
    top.parent.mkdir(parents=True, exist_ok=True)
    aside: Path = Path(
        tempfile.mkdtemp(prefix=f".{top.name}.", dir=top.parent)
    )
    try:
        # The files, then an empty `instances/` for its tools.
        source: Path
        target: Path
        for source, target in pairs:
            staged: Path = aside / target.relative_to(top)
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(source.read_bytes())
        if (thing / INSTANCES).is_dir():
            (aside / INSTANCES).mkdir()

        # Right, or not at all: every `.toml` reads, the same template.
        toml: Path
        for toml in aside.glob("*.toml"):
            tomllib.loads(toml.read_text(encoding="utf-8"))
        # Moved in under its name (one rename), then compared there,
        # where its files are named after it.
        aside.rename(top)
        if template_id.template_hash(top) != template_id.template_hash(thing):
            raise ValueError(f"the copy of {thing.name} is not the same")
    except (ValueError, tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        for leftover in (top, aside):
            if leftover.exists():
                shutil.rmtree(leftover)
        raise ValueError(f"not copied: {error}") from error


def kind_page(path: Path, shop: Path) -> Path:
    """Return the page in `SHIPPED_SHOP` for a shop's file or directory.

    Arguments:
    * `path` (`Path`):
      A file (a `.toml`) or directory in the shop.
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`Path`): its directory's page (a tool's, its template's); the
      top page for what is outside the shop.
    """
    try:
        place: Path = path.relative_to(shop)
    except ValueError:
        return SHIPPED_SHOP / README
    if path.is_file() or path.suffix == ".toml":
        place = item_place(place)  # An item is a directory (#L1, #L2).
    return SHIPPED_SHOP / place / README


def places(shop: Path) -> list[Path]:
    """Return every place of a shop that has a page in `SHIPPED_SHOP`.

    Arguments:
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[Path]`): relative to the shop: `.` (the shop) and each
      directory but items and templates' `instances/` (#L1, #L2).
    """
    found: set[Path] = {Path(".")}
    directory: Path
    for directory in shop.rglob("*"):
        if (
            directory.is_dir()
            and not directory.name.startswith((".", "_"))
            and item_file(directory) is None  # An item (#L1).
            and INSTANCES not in directory.relative_to(shop).parts
        ):
            found.add(directory.relative_to(shop))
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
      outline files, else a template's by its name, else by
      `SHOP_DIRECTORIES`;
      only kinds in `KINDS`.
    """
    # The top is the shop; a kind directory names its outline.
    if place == Path("."):
        return ["shop"]
    found: list[str] = [
        outline.name.removesuffix(OUTLINE_SUFFIX)
        for outline in sorted(
            (shop / place).glob(f"*{OUTLINE_SUFFIX}"), key=Path.as_posix
        )
    ]
    if not found and place.parent.as_posix() in ("tools", "tooling"):
        found = [place.name]  # A template is named for its kind (#L2).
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
    ours: bool = page.resolve().is_relative_to(SHIPPED_SHOP.resolve())
    return PageState(page, written, ours)


def shop_page_state(path: Path) -> PageState | None:
    """Return a node's page state, if it is in a shop.

    Arguments:
    * `path` (`Path`):
      The node's file or directory.

    Returns:
    * (`PageState | None`): its state; `None` outside every shop
      (no `shop.toml` at or above it): designs, documents; `None`
      for a file that is not an item (an outline, a drawing), which
      shows itself, not its kind's page (`T.g~6` #k05).
    """
    if path.is_file() and not is_item_file(path):
        return None

    # The nearest directory holding `shop.toml`.
    resolved: Path = path.resolve()
    shop: Path
    for shop in (resolved, *resolved.parents):
        if (shop / "shop.toml").is_file():
            return page_state(path, shop)
    return None


def item_page_text(item: Path) -> str:
    """Return a new page for an item, from its file (#c42, #c43).

    Its title, then its `description`, its
    `notes` (copied once: later notes are the page's), and the
    values of its kind's fields, as the file holds them now.

    Arguments:
    * `item` (`Path`):
      The item's `.toml`.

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
    # No link up to its kind's page: links only go down, the tree
    # leads up (`T.d~8` #d19, #L3; how a page links back is #d27).
    name: str = str(data.get("name", "")).strip() or item.stem
    lines: list[str] = [f"# {name}", ""]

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


def make_item_page(item: Path) -> Path:
    """Write an item's own page, its directory's `README.md`, unless
    it has one.

    Arguments:
    * `item` (`Path`):
      The item's `.toml`.

    Returns:
    * (`Path`): the page (left alone when it was there).

    Raises:
    * `OSError`: If it can not be written.
    """
    page: Path = item_home(item) / README
    if not page.exists():
        page.write_text(item_page_text(item), encoding="utf-8", newline="\n")
    return page


def with_kinds(page: Path, top: Path, markdown: str) -> str:
    """Return a shop page's text with its kinds' part made again.

    Arguments:
    * `page` (`Path`):
      A `README.md`; only those in the tree's example shop
      (`example_shop/`, `T.d~8` #L3, beside its objects) change.
    * `top` (`Path`):
      The tree's top.
    * `markdown` (`str`):
      Its text.

    Returns:
    * (`str`): the text, its generated part made again (#c49).
    """
    # The page's place in the example shop gives its kinds.
    try:
        place: Path = page.parent.resolve().relative_to(
            (top / SHIPPED_SHOP.name).resolve()
        )
    except ValueError:
        return markdown
    # Each kind's tutorials, linked from this page (#c75).
    lessons: dict[str, list[str]] = {
        kind: [
            f"* [{first_heading(lesson)}]"
            f"({Path(os.path.relpath(lesson, page.parent)).as_posix()})"
            for lesson in found
        ]
        for kind, found in by_kind(top).items()
    }
    return with_generated(markdown, kinds_at(place, SHIPPED_SHOP), lessons)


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
        print(
            "usage: python3 -m easycadcam.program.doc_pages", file=sys.stderr
        )
        return 2
    place: Path
    for place in places(EXAMPLE_SHOP):
        page: Path = SHIPPED_SHOP / place / README
        if not page.exists():
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(
                stub(place, EXAMPLE_SHOP), encoding="utf-8", newline="\n"
            )
            print(f"wrote {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
