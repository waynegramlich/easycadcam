"""Every object in a shop is a directory (`T.d~8` #L1, #d22).

An item such as a machine, a controller, a material or a tool is a
directory named for it, holding its `.toml` under the same name and
whatever else belongs to it (its `.svg`, its pages), so that it is
copied, moved and documented as one:

```
machines/shop_mill/shop_mill.toml
tools/drills/15_64_in_hss_jobber_drill/15_64_in_hss_jobber_drill.toml
tools/drills/15_64_in_hss_jobber_drill/15_64_in_hss_jobber_drill.svg
```

A catalog is already one (`catalogs/VENDOR/EDITION/catalog.toml`).
A shop in the older layout, each item a loose `.toml`, is converted
with `python3 -m scraftcam.item_dirs SHOP`.  No Qt here.
"""

import sys
from pathlib import Path

# Names that are never items: drawings, assemblies and kind
# declarations stay beside their kind's items (until #L2), the shop's
# own file, and scraftcam's own (`_order.toml`, `_copies.toml`).
NOT_ITEMS: tuple[str, ...] = (
    ".outline.toml",
    ".assembly.toml",
    ".kind.toml",
)
SHOP_FILE: str = "shop.toml"

# The shop's directories whose loose `.toml` files are items (a
# catalog is a directory already).
ITEM_PLACES: tuple[str, ...] = (
    "controllers",
    "machines",
    "stock/materials",
    "tools",
    "tooling",
)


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
        and not path.name.startswith("_")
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
      The directory that holds the kind's items (`machines/`).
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


def item_home(path: Path) -> Path:
    """Return the directory that is an item, given its file.

    Arguments:
    * `path` (`Path`):
      An item's `.toml`, or any other path.

    Returns:
    * (`Path`): Its directory for an item file; else `path` itself.
    """
    return path.parent if is_item_file(path) else path


def loose_items(shop: Path) -> list[Path]:
    """List a shop's items still in the older layout.

    Arguments:
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[Path]`): Each loose item `.toml`, sorted.
    """
    found: list[Path] = []
    place: str
    for place in ITEM_PLACES:
        directory: Path = shop / place
        if not directory.is_dir():
            continue

        # Its own `.toml` files, and those of its kind directories
        # (`tools/drills/`, `tooling/grid_plates/`).
        holders: list[Path] = [directory]
        if place in ("tools", "tooling"):
            holders += sorted(
                child
                for child in directory.iterdir()
                if child.is_dir()
                and item_file(child) is None
                and child.name != "materials"
            )
        holder: Path
        for holder in holders:
            path: Path
            for path in sorted(holder.glob("*.toml")):
                if (
                    not path.name.endswith(NOT_ITEMS)
                    and not path.name.startswith("_")
                    and path.name != SHOP_FILE
                    and path.parent.name != path.stem
                ):
                    found.append(path)

    # `tools/materials/` is a place of its own.
    materials: Path = shop / "tools" / "materials"
    if materials.is_dir():
        found += sorted(
            path
            for path in materials.glob("*.toml")
            if not path.name.startswith("_")
        )
    return sorted(found)


def convert(shop: Path) -> list[tuple[Path, Path]]:
    """Move each loose item into a directory of its own, taking the
    files beside it with the same stem (its `.svg`, its `.md`).

    Arguments:
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[tuple[Path, Path]]`): Each file moved, from and to.

    Raises:
    * `FileExistsError`: when an item's directory is already there.
    """
    moved: list[tuple[Path, Path]] = []
    item: Path
    for item in loose_items(shop):
        home: Path = item.parent / item.stem
        if home.exists():
            raise FileExistsError(f"{home} is already there")
        home.mkdir()
        sibling: Path
        for sibling in sorted(item.parent.glob(f"{item.stem}.*")):
            if sibling.is_file() and sibling.stem == item.stem:
                target: Path = home / sibling.name
                sibling.rename(target)
                moved.append((sibling, target))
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
        print("usage: python3 -m scraftcam.item_dirs SHOP_DIR ...")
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
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
