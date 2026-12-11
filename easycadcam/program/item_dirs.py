"""Every object in a shop is a directory (`T.d~8` #L1, #L2).

An item such as a machine, a controller or a material is a directory
named for it, holding its `.toml` under the same name and whatever
else belongs to it (its `.svg`, its pages), so that it is copied,
moved and documented as one (#L1, #d22).  Under `tools/` and
`tooling/` a template (a kind) is a directory too, named for it in the
singular, holding its outline (or assembly and part outlines), its
declaration, and `instances/`, one directory per tool (#L2, #d14):

```
machines/shop_mill/shop_mill.toml
tools/drill/drill.mechdraw.toml
tools/drill/drill.kind.toml
tools/drill/instances/15_64_in_hss_jobber_drill/15_64_in_hss_jobber_drill.toml
tools/drill/instances/15_64_in_hss_jobber_drill/15_64_in_hss_jobber_drill.svg
tooling/vise/vise.assembly.toml
tooling/vise/vise_jaw.mechdraw.toml
```

`instances/` is made when its first tool is; git keeps no empty
directory.  `tools/materials/` is a plain place of items.  A catalog
is already a directory (`catalogs/VENDOR/EDITION/catalog.toml`).  A
shop in an older layout is converted with `python3 -m
easycadcam.program.item_dirs SHOP_DIR`.  No Qt here.
"""

import sys
import tomllib
from pathlib import Path

from layeredtree.drawing.diagram_file import DIAGRAMS
from layeredtree.schema import SCHEMA_FILE

# A template's own files, never items: an outline is
# `NAME.mechdraw.toml`, or `NAME.outline.toml` as named before
# `T.ge~4` #m71; its drawing `NAME.mechdraw.svg` (or `.outline.svg`).
OUTLINE: str = ".mechdraw.toml"
OLD_OUTLINE: str = ".outline.toml"
ASSEMBLY: str = ".assembly.toml"
KIND: str = ".kind.toml"
NOT_ITEMS: tuple[str, ...] = (OUTLINE, OLD_OUTLINE, ASSEMBLY, KIND)
DRAWINGS: tuple[str, ...] = (".mechdraw.svg", ".outline.svg")
SHOP_FILE: str = "shop.toml"

# The record of copies (`copies.COPIES`).
COPIES: str = "_copies.toml"

# A template's directory of tools (#L2); an object's page (#L3).
INSTANCES: str = "instances"
README: str = "README.md"

# The places whose items are directories side by side (#L1).
FLAT_PLACES: tuple[str, ...] = (
    "controllers",
    "machines",
    "stock/materials",
    "tools/materials",
)

# The places whose items are in their templates' `instances/` (#L2).
TEMPLATED: tuple[str, ...] = ("tools", "tooling")


# Function `is_own_file()`:
def is_own_file(path: Path) -> bool:
    """Tell whether a file is the program's own, never an item: a
    `_` file (`_order.toml`, `_copies.toml`) or `SCHEMA.toml`
    (`T.g~6` #S3).

    Arguments:
    * `path` (`Path`):
      The file.

    Returns:
    * (`bool`): True when it is.
    """
    return path.name.startswith("_") or path.name == SCHEMA_FILE


def is_item_file(path: Path) -> bool:
    """Tell whether a `.toml` is an item's own file: `NAME/NAME.toml`.

    Arguments:
    * `path` (`Path`):
      The file.

    Returns:
    * (`bool`): True when it is a `.toml`, not a drawing, assembly,
      declaration or `shop.toml`, and its directory is named as it
      is.
    """
    return (
        path.suffix == ".toml"
        and not path.name.endswith(NOT_ITEMS)
        and not is_own_file(path)
        and path.name != SHOP_FILE  # A shop's directory may be `shop/`.
        and path.parent.name == path.stem
    )


def item_file(directory: Path) -> Path | None:
    """Return a directory's item file, when it is an item.

    Arguments:
    * `directory` (`Path`):
      A directory.

    Returns:
    * (`Path | None`): `directory/NAME.toml`, when it is a file (and
      its name is an item's); else `None`.
    """
    file: Path = directory / f"{directory.name}.toml"
    return file if is_item_file(file) and file.is_file() else None


def new_item_file(place: Path, file_name: str) -> Path:
    """Return where a new item goes.

    Arguments:
    * `place` (`Path`):
      The directory that holds the kind's items (`machines/`, or a
      template's `instances/`).
    * `file_name` (`str`):
      The item's file name (`shop_mill.toml`).

    Returns:
    * (`Path`): `place/shop_mill/shop_mill.toml` (not made).
    """
    stem: str = Path(file_name).stem
    return place / stem / f"{stem}.toml"


def item_at(place: str, name: str) -> str:
    """Return an item's file, relative to its shop, as text.

    Arguments:
    * `place` (`str`):
      The directory holding the kind's items (`machines`).
    * `name` (`str`):
      The item's name in files (`shop_mill`).

    Returns:
    * (`str`): `machines/shop_mill/shop_mill.toml`.
    """
    return f"{place}/{name}/{name}.toml"


def tool_at(top: str, kind: str, name: str) -> str:
    """Return a tool's (or tooling's) file, relative to its shop.

    Arguments:
    * `top` (`str`):
      `tools` or `tooling`.
    * `kind` (`str`):
      Its template (`drill`).
    * `name` (`str`):
      The item's name in files.

    Returns:
    * (`str`): `tools/drill/instances/NAME/NAME.toml`.
    """
    return item_at(f"{top}/{kind}/{INSTANCES}", name)


def item_home(path: Path) -> Path:
    """Return the directory that is an item, given its file.

    Arguments:
    * `path` (`Path`):
      An item's `.toml`, or any other path.

    Returns:
    * (`Path`): Its directory for an item file; else `path` itself.
    """
    return path.parent if is_item_file(path) else path


def item_place(path: Path) -> Path:
    """Return the directory an item belongs to: its template's for a
    tool (the one above `instances/`, #d30a), else the one holding
    it.  (The tree now shows `instances/` too, `T.d~8` #i99.)

    Arguments:
    * `path` (`Path`):
      An item's `.toml`, or any other path.

    Returns:
    * (`Path`): `tools/drill` for a drill; `machines` for a machine.
    """
    holder: Path = item_home(path).parent
    return holder.parent if holder.name == INSTANCES else holder


def template_of(path: Path) -> Path:
    """Return the directory of an item's template, where its kind's
    outline and declaration are.

    Arguments:
    * `path` (`Path`):
      An item's `.toml`.

    Returns:
    * (`Path`): `tools/drill` for a drill.
    """
    return item_place(path)


def read_kind(path: Path) -> str:
    """Return an item file's `kind` ("" when none or unreadable).

    Arguments:
    * `path` (`Path`):
      The `.toml`.

    Returns:
    * (`str`): Its kind.
    """
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return ""
    kind: object = data.get("kind")
    return kind if isinstance(kind, str) else ""


def base(path: Path) -> str:
    """Return a file's name up to its first dot."""
    return path.name.partition(".")[0]


def template_file_in_place(path: Path) -> bool:
    """Tell whether a template's file is in its template's directory:
    named for it, or a part outline beside its directory's assembly.

    Arguments:
    * `path` (`Path`):
      An outline, assembly or declaration (or its `.svg`).

    Returns:
    * (`bool`): True when in place.
    """
    directory: Path = path.parent
    return base(path) == directory.name or (
        path.name.endswith((OUTLINE, OLD_OUTLINE, *DRAWINGS))
        and (directory / f"{directory.name}{ASSEMBLY}").is_file()
    )


def loose_items(shop: Path) -> list[Path]:
    """List a shop's files still in an older layout.

    Arguments:
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[Path]`): Each item `.toml` not in its own directory, or
      (under `tools/` and `tooling/`) not in its template's
      `instances/`, and each template file not in its template's
      directory; sorted.
    """
    found: list[Path] = []

    # A flat place: its own items' directories only.
    place: str
    for place in FLAT_PLACES:
        directory: Path = shop / place
        if directory.is_dir():
            found += [
                path
                for path in directory.glob("*.toml")
                if not is_own_file(path)
            ]
            found += [  # An item's page, now `README.md` (#L3).
                path
                for path in directory.glob("*/*.md")
                if path.parent.name == path.stem
            ]

    # Under `tools/` and `tooling/`: `KIND/instances/NAME/NAME.toml`.
    top: str
    for top in TEMPLATED:
        where: Path = shop / top
        if not where.is_dir():
            continue
        path: Path
        for path in where.rglob("*"):
            relative: tuple[str, ...] = path.relative_to(where).parts
            # A node's diagrams are its own, no items (`T.ge~4` #m60).
            if (
                not path.is_file()
                or is_own_file(path)
                or (top == "tools" and relative[0] == "materials")
                or DIAGRAMS in relative
            ):
                continue
            if path.name.endswith(NOT_ITEMS):
                if len(relative) != 2 or not template_file_in_place(path):
                    found.append(path)
            elif path.suffix == ".md" and path.parent.name == path.stem:
                found.append(path)  # An item's page, now `README.md`.
            elif path.suffix == ".toml" and not (
                is_item_file(path)
                and len(relative) == 4
                and relative[1] == INSTANCES
            ):
                found.append(path)
    return sorted(found)


def _move(source: Path, target: Path, moved: list[tuple[Path, Path]]) -> None:
    """Move a file or directory, noting each file moved.

    Raises:
    * `FileExistsError`: when the target is already there.
    """
    if target.exists():
        raise FileExistsError(f"{target} is already there")
    files: list[Path] = (
        sorted(path for path in source.rglob("*") if path.is_file())
        if source.is_dir()
        else [source]
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    source.rename(target)
    file: Path
    for file in files:
        moved.append((file, target / file.relative_to(source)))


def _to_directories(directory: Path, moved: list[tuple[Path, Path]]) -> None:
    """Move each loose item `.toml` of a directory into one of its
    own, with the files beside it named alike (#L1)."""
    item: Path
    for item in sorted(directory.glob("*.toml"), key=Path.as_posix):
        if (
            item.name.endswith(NOT_ITEMS)
            or is_own_file(item)
            or item.name == SHOP_FILE
        ):
            continue
        home: Path = directory / item.stem
        if home.exists():
            raise FileExistsError(f"{home} is already there")
        sibling: Path
        for sibling in sorted(
            directory.glob(f"{item.stem}.*"), key=Path.as_posix
        ):
            if sibling.is_file() and sibling.stem == item.stem:
                _move(sibling, home / sibling.name, moved)


def _to_templates(where: Path, moved: list[tuple[Path, Path]]) -> None:
    """Move `tools/` (or `tooling/`) into template directories (#L2):
    each item into `KIND/instances/`, each template's files into
    `KIND/`; emptied directories go."""
    # Loose items become directories first.
    _to_directories(where, moved)
    directory: Path
    for directory in sorted(where.iterdir(), key=Path.as_posix):
        if directory.is_dir() and not (
            where.name == "tools" and directory.name == "materials"
        ):
            _to_directories(directory, moved)

    # Each item into its template's `instances/`.
    home: Path
    for home in sorted(where.glob("*"), key=Path.as_posix) + sorted(
        where.glob("*/*"), key=Path.as_posix
    ):
        own: Path | None = item_file(home) if home.is_dir() else None
        if own is None or home.parent.name == INSTANCES:
            continue
        if where.name == "tools" and home.parent.name == "materials":
            continue
        kind: str = read_kind(own)
        if kind:
            _move(home, where / kind / INSTANCES / home.name, moved)

    # Each template file into its template's directory: an assembly
    # takes the outlines beside it.
    for directory in sorted(where.iterdir(), key=Path.as_posix):
        if not directory.is_dir() or directory.name == "materials":
            continue
        assemblies: list[Path] = sorted(
            directory.glob(f"*{ASSEMBLY}"), key=Path.as_posix
        )
        owner: str = base(assemblies[0]) if assemblies else ""
        file: Path
        for file in sorted(directory.iterdir(), key=Path.as_posix):
            if not file.is_file() or not file.name.endswith(
                (*NOT_ITEMS, *DRAWINGS)
            ):
                continue
            target: str = (
                owner
                if owner
                and (".outline." in file.name or ".mechdraw." in file.name)
                else base(file)
            )
            if target != directory.name:
                _move(file, where / target / file.name, moved)
        if not any(directory.iterdir()):
            directory.rmdir()


def _repath_copies(shop: Path, moved: list[tuple[Path, Path]]) -> None:
    """Follow the moves in the shop's record of copies, whose paths
    are quoted strings (`copies.COPIES`; not imported, as `copying`
    uses this module)."""
    record: Path = shop / COPIES
    if not record.is_file():
        return
    renamed: dict[str, str] = {
        old.relative_to(shop).as_posix(): new.relative_to(shop).as_posix()
        for old, new in moved
    }
    text: str = record.read_text(encoding="utf-8")
    old: str
    new: str
    for old, new in renamed.items():
        # In the order moved: a file moved twice (into a directory,
        # then a template) is followed both times.
        text = text.replace(f'"{old}"', f'"{new}"')
    record.write_text(text, encoding="utf-8", newline="\n")


def convert(shop: Path) -> list[tuple[Path, Path]]:
    """Convert a shop to the layout of directories: each item a
    directory, tools and tooling in their templates' `instances/`.

    Arguments:
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[tuple[Path, Path]]`): Each file moved, from and to.

    Raises:
    * `FileExistsError`: when a place to move to is already there.
    """
    moved: list[tuple[Path, Path]] = []
    place: str
    for place in FLAT_PLACES:
        if (shop / place).is_dir():
            _to_directories(shop / place, moved)
    top: str
    for top in TEMPLATED:
        if (shop / top).is_dir():
            _to_templates(shop / top, moved)

    # An item's own page is its directory's `README.md` (#L3).
    page: Path
    for page in sorted(shop.rglob("*.md"), key=Path.as_posix):
        if page.parent.name == page.stem and item_file(page.parent):
            _move(page, page.parent / README, moved)
    if moved:
        _repath_copies(shop, moved)
    return moved


def main(arguments: list[str]) -> int:
    """Convert the shops named to the layout of directories.

    Arguments:
    * `arguments` (`list[str]`):
      The shops' directories.

    Returns:
    * (`int`): 0 when every one converted, else 1.
    """
    if not arguments:
        print("usage: python3 -m easycadcam.program.item_dirs SHOP_DIR ...")
        return 1
    status: int = 0
    argument: str
    for argument in arguments:
        shop: Path = Path(argument)
        if not (shop / SHOP_FILE).is_file():
            print(f"{shop}: no {SHOP_FILE}, not a shop")
            status = 1
            continue
        try:
            moved: list[tuple[Path, Path]] = convert(shop)
        except FileExistsError as error:
            print(f"{shop}: {error}")
            status = 1
            continue
        print(f"{shop}: {len(moved)} files moved")
        left: list[Path] = loose_items(shop)
        if left:
            print(f"{shop}: {len(left)} files left; first {left[0]}")
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
