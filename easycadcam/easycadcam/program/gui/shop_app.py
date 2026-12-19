"""The shops' model (`T.g~6` #j89): the GUI's `App` with what is
special to shops: copying items and shops between them (`copying`),
copying shipped pages into a shop, and making new shops, tools,
machines and catalogs.  `run.py` makes a `ShopApp`.
"""

import dataclasses
import json
import shutil
import tomllib
from pathlib import Path
from typing import ClassVar, assert_never

from layeredtree import application, copies
from layeredtree.gui.app import (
    READ_ONLY,
    App,
    file_name,
)
from layeredtree.overrides import override
from layeredtree.workspace import (
    Workspace,
    read_workspace,
    write_workspace,
)

from .. import copying, doc_pages
from ..item_dirs import INSTANCES, is_item_file, new_item_file
from ..shop_writer import item_file_text, item_text
from ..shops import (
    CATALOG,
    CATALOG_PAGES,
    FORMAT_VERSION,
    KIND_SUFFIX,
    SHOP_DIRECTORIES,
    outline_stem,
)

# Why a shop in the package is not changed (#683, #717).


# Function `pdf_pages()`:
def pdf_pages(pdf: Path) -> int:
    """Return how many pages a PDF has.

    Arguments:
    * `pdf` (`Path`): The PDF.

    Returns:
    * (`int`): Its page count.

    Raises:
    * `ValueError`: If it can not be read as a PDF.
    """
    # Imported here: it fetches the PDF packages on first use.
    from ..catalog.pdf import Document  # pylint: disable=import-outside-toplevel

    # The PDF libraries raise their own errors, of no common class.
    try:
        return len(Document(pdf))
    except Exception as error:
        raise ValueError(f"{pdf} can not be read as a PDF: {error}") from error


# Function `new_catalog_text()`:
def new_catalog_text(vendor: str, edition: str, pdf: str, pages: int) -> str:
    """Write a new catalog's `catalog.toml` (`T.c~6.3` #61).

    Arguments:
    * `vendor` (`str`): Who publishes it (not empty).
    * `edition` (`str`): Which edition (not empty).
    * `pdf` (`str`): The PDF's file name, in `pages/`.
    * `pages` (`int`): How many pages it has.

    Returns:
    * (`str`): The file's text.

    Raises:
    * `ValueError`: If the vendor or edition is empty.
    """
    vendor = " ".join(vendor.split())
    edition = " ".join(edition.split())
    if not vendor or not edition:
        raise ValueError("the catalog needs a vendor and an edition")
    return item_text(
        {
            "name": f"{vendor} {edition}",
            "kind": "catalog",
            "language": "English",
            "format": FORMAT_VERSION,
            "vendor": vendor,
            "edition": edition,
            "pdf": pdf,
            "pages": pages,
        }
    )


# Function `controller_templates()`:
def controller_templates(shop: Path) -> dict[str, Path]:
    """Return a shop's controller templates (#141).

    Arguments:
    * `shop` (`Path`): Its `shop.toml`.

    Returns:
    * (`dict[str, Path]`): Each template's file, by its name; a file
      that does not read, or is not a controller, is left out.
    """
    templates: dict[str, Path] = {}
    path: Path
    for path in sorted(
        (shop.parent / CONTROLLERS).glob("*/*.toml"), key=Path.as_posix
    ):
        if not is_item_file(path):
            continue
        try:
            with path.open("rb") as file:
                item: dict[str, object] = tomllib.load(file)
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if item.get("kind") == "controller" and "name" in item:
            templates[str(item["name"])] = path
    return templates


# Function `new_machine_text()`:
def new_machine_text(name: str, kind: str, template: dict[str, object]) -> str:
    """Write a new machine's file, with its own copy of a controller.

    Only what is known: its kind, its axes' letters, and a copy of the
    controller template, naming it (`template`, #141); the rest is left
    out, "not initialized yet" (#145).

    Arguments:
    * `name` (`str`): The machine's name (not empty).
    * `kind` (`str`): One of `NEW_MACHINE_KINDS`.
    * `template` (`dict[str, object]`): The controller template, as
      read.

    Returns:
    * (`str`): The file's text.

    Raises:
    * `ValueError`: If the name is empty or the kind unknown.
    """
    # The answers.
    if not name.strip():
        raise ValueError("the machine needs a name")
    if kind not in NEW_MACHINE_KINDS:
        raise ValueError(
            f"a new machine is one of {', '.join(NEW_MACHINE_KINDS)}"
        )

    # The machine's own controller: the template's, less its header.
    controller: dict[str, object] = {
        key: value
        for key, value in template.items()
        if key not in ("kind", "language", "format", "template")
    }
    controller["template"] = template.get("name", "")
    return item_text(
        {
            "name": " ".join(name.split()),
            "kind": "machine",
            "language": "English",
            "format": FORMAT_VERSION,
            "machine": kind,
            "axes": [{"letter": letter} for letter in NEW_AXES[kind]],
            "controller": controller,
        }
    )


# Moved from `layeredtree.gui.app` (`T.t~5` #q15): shop words.

# A shop's controller templates (#141).
CONTROLLERS: str = "controllers"

# The kinds of machine [New Machine] makes (#141), and each one's axes;
# the rest is left out, "not initialized yet" (#145).
NEW_MACHINE_KINDS: tuple[str, ...] = ("mill", "router")
NEW_AXES: dict[str, tuple[str, ...]] = {
    "mill": ("X", "Y", "Z"),
    "router": ("X", "Y", "Z"),
}
MACHINES: str = "machines"
CATALOGS: str = "catalogs"

# A catalog's `pages/` is never under version control (`T.c~6.3`
# #50, #58): the line that keeps it out, per ignore file, for any
# catalog wherever the shop is in the repository.
IGNORE_LINES: dict[str, str] = {
    ".git": "**/catalogs/*/*/pages/",
    ".hg": "re:(^|/)catalogs/[^/]+/[^/]+/pages/",
}
IGNORE_FILES: dict[str, str] = {".git": ".gitignore", ".hg": ".hgignore"}


# Function `ignores_needed()`:
def ignores_needed(directory: Path) -> list[tuple[Path, str]]:
    """Return the ignore lines a shop's catalogs still need (#51).

    Arguments:
    * `directory` (`Path`): The shop's directory.

    Returns:
    * (`list[tuple[Path, str]]`): Each ignore file of the nearest
      repository (`.gitignore`, `.hgignore`) that lacks its line,
      with the line; `[]` outside a repository.
    """
    top: Path
    for top in (directory.resolve(), *directory.resolve().parents):
        found: list[str] = [
            marker for marker in IGNORE_LINES if (top / marker).exists()
        ]
        if found:
            needed: list[tuple[Path, str]] = []
            marker: str
            for marker in found:
                path: Path = top / IGNORE_FILES[marker]
                text: str = (
                    path.read_text(encoding="utf-8") if path.exists() else ""
                )
                if IGNORE_LINES[marker] not in text.splitlines():
                    needed.append((path, IGNORE_LINES[marker]))
            return needed
    return []


# Function `add_ignores()`:
def add_ignores(needed: list[tuple[Path, str]]) -> None:
    """Add ignore lines at the end of their files (#51).

    Arguments:
    * `needed` (`list[tuple[Path, str]]`): From `ignores_needed()`.

    Raises:
    * `OSError`: If a file can not be written.
    """
    path: Path
    line: str
    for path, line in needed:
        text: str = path.read_text(encoding="utf-8") if path.exists() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        text += f"# Catalog PDFs and their pages (easycadcam).\n{line}\n"
        path.write_text(text, encoding="utf-8", newline="\n")


# Function `outline_defaults()`:
def outline_defaults(outline: Path) -> dict[str, object]:
    """Return a kind's outline's defaults for the letters a tool keeps
    (those with a `key`), by letter.

    Arguments:
    * `outline` (`Path`): The kind's `KIND.mechdraw.toml`.

    Returns:
    * (`dict[str, object]`): Each kept letter's default.

    Raises:
    * `ValueError`: When the outline can not be read.
    """
    try:
        drawing: dict[str, object] = tomllib.loads(
            outline.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(f"{outline}: {error}") from error
    letters: object = drawing.get("letters", {})
    values: dict[str, object] = {}
    if isinstance(letters, dict):
        for letter, entry in letters.items():
            if (
                isinstance(entry, dict)
                and "key" in entry
                and isinstance(entry.get("default"), str)
            ):
                values[str(letter)] = entry["default"]
    return values


# Function `next_unique_id()`:
def next_unique_id(shop: Path) -> int:
    """Return a `unique_id` no tool in a shop has yet: one more than
    the largest.

    Arguments:
    * `shop` (`Path`): The shop's directory.

    Returns:
    * (`int`): The number.
    """
    largest: int = 0
    for path in (shop / "tools").rglob("*.toml"):
        try:
            data: dict[str, object] = tomllib.loads(
                path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            continue
        number: object = data.get("unique_id")
        if isinstance(number, int):
            largest = max(largest, number)
    return largest + 1


# Class `ShopApp`:
# As `App`: the shops' actions are its public methods, many small ones.
# pylint: disable-next=too-many-public-methods
class ShopApp(App):
    """The model of a GUI showing shops (#j89).

    Attributes:
    * (those of `App`)
    """

    # A shop's units (`T.d~8` #S11c), inches first.
    UNITS_CHOICES: ClassVar[tuple[str, ...]] = ("in", "mm")

    @override
    def files_problem(self, item: Path, source: Path, target: Path) -> str:
        """Return why an item may not be dropped into a shop: with
        templates and kinds (`copying.drop_problem()`, #a11).

        Arguments:
        * `item` (`Path`): The item, relative to its shop.
        * `source` (`Path`): Its shop's directory.
        * `target` (`Path`): The To shop's directory.

        Returns:
        * (`str`): The reason, "" when it may.
        """
        return copying.drop_problem(item, source, target)

    @override
    def files_written(
        self, item: Path, source: Path, target: Path
    ) -> list[Path]:
        """Return every file a drop may write, a tool's in the template
        matching its own (`copying.copy_targets()`, #D18).

        Arguments:
        * `item` (`Path`): The item, relative to its shop.
        * `source` (`Path`): Its shop's directory.
        * `target` (`Path`): The To shop's directory.

        Returns:
        * (`list[Path]`): The files, in the To shop.
        """
        return copying.copy_targets(item, source, target)

    @override
    def copy_files(self, item: Path, source: Path, target: Path) -> list[Path]:
        """Copy an item with what it needs, its template too
        (`copying.copy_item()`, #G3).

        Arguments:
        * `item` (`Path`): The item, relative to its shop.
        * `source` (`Path`): Its shop's directory.
        * `target` (`Path`): The To shop's directory.

        Returns:
        * (`list[Path]`): The files written, relative to the To shop.

        Raises:
        * `ValueError`: When the copy is refused.
        * `OSError`: When a file can not be copied.
        """
        return copying.copy_item(item, source, target)

    @override
    def copy_status(self, path: Path) -> tuple[str, bool]:
        """Return how a copied item stands, in plain words, and whether
        [Update] may be pressed (#G5, #983).

        Arguments:
        * `path` (`Path`): The item's `.toml`.

        Returns:
        * (`tuple[str, bool]`): The line for its panel ("" when it was
          not copied), and True when [Update] may be pressed.
        """
        # A copy of our pages (`T.d~8` #S2); a page outside every shop
        # (`docs/`) otherwise was never copied.
        state: copies.CopyState
        origin: copies.Origin | None
        place: Path = application.root_of(path)
        if not path.resolve().is_relative_to(place.resolve()):
            return "", False
        state, origin = copying.item_state(path, place)
        if origin is None:
            return "", False
        source: str = origin.from_shop
        line: str
        match state:
            case copies.CopyState.NOT_COPIED:
                line = ""
            case copies.CopyState.SAME:
                line = f"Same as in {source} (copied {origin.date})."
            case copies.CopyState.UPDATE:
                line = f"{source} has a newer one: [Update] takes it."
            case copies.CopyState.EDITED:
                line = f"Edited here since copied from {source}; kept."
            case copies.CopyState.BOTH:
                line = f"Changed here and in {source}: never written over."
            case copies.CopyState.LOST:
                line = (
                    f"Its original in {source} ({origin.from_place}) is "
                    "not there any more."
                )
            case _:
                assert_never(state)
        return line, state == copies.CopyState.UPDATE

    @override
    def copy_comparison(
        self, path: Path
    ) -> tuple[list[tuple[str, str, bool]], bool]:
        """Return a copied item's file beside its original, when the
        original changed (#a33).

        Arguments:
        * `path` (`Path`): The item's `.toml`.

        Returns:
        * (`tuple[list[tuple[str, str, bool]], bool]`): The rows (none
          when there is nothing to compare), and True when it changed
          here too ([Take Theirs], [Keep Mine]).
        """
        # A file in no shop (a guide's diagram, `T.ge~4` #o65a; #h19)
        # was never copied.
        place: Path = application.root_of(path)
        if not path.resolve().is_relative_to(place.resolve()):
            return [], False
        state: copies.CopyState = copying.item_state(path, place)[0]
        if state not in (copies.CopyState.UPDATE, copies.CopyState.BOTH):
            return [], False
        pairs: list[tuple[Path, copies.Origin]] = copying.differing(
            path, place
        )
        if not pairs:
            return [], False
        file: Path
        origin: copies.Origin
        file, origin = pairs[0]
        there: Path = Path(origin.from_place) / origin.from_path
        try:
            rows: list[tuple[str, str, bool]] = copies.side_by_side(
                file.read_text(encoding="utf-8") if file.is_file() else "",
                there.read_text(encoding="utf-8"),
            )
        except (OSError, UnicodeDecodeError):
            rows = []
        return rows, state == copies.CopyState.BOTH

    @override
    def settle_copy(self, path: Path, *, theirs: bool) -> None:
        """Settle a copy changed both here and there ([Take Theirs] or
        [Keep Mine], #a33); [Undo] reverses either.

        Arguments:
        * `path` (`Path`): The item's `.toml`.
        * `theirs` (`bool`): True to take theirs, False to keep mine.
        """
        place: Path = application.root_of(path)
        files: list[Path] = [
            file for file, _ in copying.differing(path, place)
        ]
        word: str = "took theirs for" if theirs else "kept mine for"
        with self.history.action(
            f"{word} {path.name.split('.')[0]}"
        ) as action:
            action.touch(*files, place / copies.COPIES)
            if theirs:
                copying.take_theirs(path, place)
            else:
                copying.keep_mine(path, place)
        self.reload_tree()

    @override
    def page_copy_problem(self, page: Path, name: str = "") -> str:
        """Return why [Copy to my shop] may not copy a page ("" when
        it may, `T.d~8` #c89a, #D16).

        Arguments:
        * `page` (`Path`): A page we ship.
        * `name` (`str`): The copy's name; "" copies the page alone.

        Returns:
        * (`str`): why not, for the greyed button's tooltip.
        """
        return doc_pages.copy_problem(page, self.own_shop(), name)

    @override
    def page_copy_name(self, page: Path, node: Path | None) -> str:
        """Return the name offered for a copy of a page's object: its
        own, or the next free one (#D16, #D17).

        Arguments:
        * `page` (`Path`): A page we ship.
        * `node` (`Path | None`): The tree node showing it.

        Returns:
        * (`str`): the name; "" for a page copied alone: one shown
          for a node of the user's own shop, or of no object.
        """
        shop: Path | None = self.own_shop()
        if shop is None:
            return ""
        if node is not None and node.resolve().is_relative_to(shop.resolve()):
            return ""
        return doc_pages.copy_name(page, shop)

    @override
    def copy_page(self, page: Path, name: str = "") -> None:
        """Copy a page we ship, with the object it belongs to, into the
        user's shop ([Copy to my shop], #c89a, #D17); [Undo] takes it
        away again, and the tree shows where it went (#D15).

        Arguments:
        * `page` (`Path`): The page, in `doc_pages.SHIPPED_SHOP`.
        * `name` (`str`): The copy's name; "" copies the page alone.
        """
        shop: Path | None = self.own_shop()
        if shop is None:
            self.say("No shop of your own is open.", problem=True)
            return
        targets: list[Path] = [
            target for _, target in doc_pages.copy_files(page, shop, name)
        ]
        # The page alone, or the object under its name.
        top: Path = targets[0]
        if name:
            top = doc_pages.copy_place(page, shop).parent.parent / name
        try:
            label: str = top.name if name else f"{top.parent.name}'s page"
            with self.history.action(f"copied {label}") as action:
                action.touch(
                    *targets,
                    *([top] if name else []),
                    shop / copies.COPIES,
                )
                doc_pages.copy_page(page, shop, name=name)
        except (OSError, ValueError) as error:
            self.say(f"Not copied: {error}", problem=True)
            return
        self.reload_tree()
        self.say(
            f"Copied to {top.relative_to(shop).as_posix()}: your shop's now, "
            "yours to change."
        )
        self.reveal(top if name else top.parent)

    @override
    def update_copy(self, path: Path) -> None:
        """Take the newer files of a copied item ([Update], #G5); only
        those not changed here, and [Undo] puts them back.

        Arguments:
        * `path` (`Path`): The item's `.toml`.
        """
        place: Path = application.root_of(path)
        with self.history.action(
            f"updated {path.name.split('.')[0]}"
        ) as action:
            action.touch(
                *copying.update_files(path, place), place / copies.COPIES
            )
            written: list[Path] = copying.update_item(path, place)
        self.reload_tree()
        self.say(
            f"Updated {', '.join(file.name for file in written)}."
            if written
            else f"{path.name} has nothing to update."
        )

    @override
    def name_problem(self, name: str, place: Path | None = None) -> str:
        """Return why a shop may not have a name: another shop in the
        tree has it, case ignored (#a64); "" when it may.

        Arguments:
        * `name` (`str`): The name.
        * `place` (`Path | None`): The shop's own directory, left out
          (renaming a shop to its own name is fine).

        Returns:
        * (`str`): The reason, or "".
        """
        wanted: str = name.strip().casefold()
        for other in self.shop_places():
            if place is not None and other.resolve() == place.resolve():
                continue
            if copying.shop_title(other).casefold() == wanted:
                return f"a shop named {name.strip()} is already in the tree"
        return ""

    @override
    def add_shop(self, place: Path) -> None:
        """Add a shop that is there to the tree ([Add Shop], #G2),
        after the others; the first shop is shown first.

        Arguments:
        * `place` (`Path`): The shop's directory.

        Raises:
        * `ValueError`: If it has no `shop.toml`.
        * `WorkspaceError`: If the settings file can not be read.
        * `OSError`: If it can not be written.
        """
        file: Path = place / application.current().root_file()
        if not file.is_file():
            raise ValueError(
                f"no {application.current().root_file()} at {place}"
            )
        clash: str = self.name_problem(copying.shop_title(place), place)
        if clash and place.resolve() not in self.shop_places():
            raise ValueError(clash)
        if self.workspace is None or self.shop is None:
            self.open_shop(file)
            return
        old: Workspace = read_workspace(self.workspace)
        resolved: Path = place.resolve()
        if resolved in (*old.shops, self.shop.parent):
            self.say(f"{place.name} is already in the tree.")
            return
        with self.history.action(f"added shop {place.name}") as action:
            action.touch(self.workspace)
            write_workspace(
                dataclasses.replace(old, shops=(*old.shops, resolved)),
                self.workspace,
            )
        self.reload_tree()
        self.say(f"Added {place.name} to the tree.")

    @override
    @override
    def fill_new_tree(self, target: Path, name: str, units: str) -> None:
        """Write a new shop's directories and its `shop.toml`, naming
        it, in its units (`T.d~8` #S11c, #964).

        Arguments:
        * `target` (`Path`): The shop's directory, made.
        * `name` (`str`): Its name.
        * `units` (`str`): Its units, `"in"` or `"mm"`.

        Raises:
        * `OSError`: If it can not be written.
        """
        relative: str
        for relative, _ in SHOP_DIRECTORIES:
            (target / relative).mkdir(parents=True, exist_ok=True)
        (target / application.current().root_file()).write_text(
            f"name = {json.dumps(name)}\n"
            'kind = "shop"\n'
            'language = "English"\n'
            'format = "1.0"\n'
            f"units = {json.dumps(units)}\n",
            encoding="utf-8",
            newline="\n",
        )

    @override
    def new_tool_problem(self, outline: Path) -> str:
        """Return why [New] may not make a tool from a kind's outline
        ("" when it may, #G9, `T.d~8` #961).

        Arguments:
        * `outline` (`Path`): The kind's `KIND.mechdraw.toml`.

        Returns:
        * (`str`): The reason, for [New]'s tooltip.
        """
        kind: str = outline_stem(outline.name)
        if application.current().read_only(outline):
            return (
                "This shop is read only: copy the outline into a shop of "
                "your own, then make tools there"
            )
        if not (outline.parent / f"{kind}{KIND_SUFFIX}").is_file():
            return f"There is no {kind}{KIND_SUFFIX} declaring the {kind} kind"
        return ""

    @override
    def new_tool(self, outline: Path) -> Path:
        """Make a tool of a kind from its outline's defaults ([New],
        #G9): named "New KIND", its letters' defaults, the next free
        `unique_id`; [Undo] takes it away.

        Arguments:
        * `outline` (`Path`): The kind's `KIND.mechdraw.toml`.

        Returns:
        * (`Path`): The new tool's file.

        Raises:
        * `ValueError`: When it may not (`new_tool_problem()`).
        * `OSError`: When it can not be written.
        """
        problem: str = self.new_tool_problem(outline)
        if problem:
            raise ValueError(problem)
        kind: str = outline_stem(outline.name)

        # Its letters' defaults, under the keys the shop files use.
        values: dict[str, object] = outline_defaults(outline)

        # A name and file not yet used, the next free `unique_id`.
        shop: Path = application.root_of(outline)
        name: str = f"New {kind.replace('_', ' ')}"
        tools: Path = outline.parent / INSTANCES
        path: Path = new_item_file(tools, file_name(name))
        number: int = 2
        while path.parent.exists():
            name = f"New {kind.replace('_', ' ')} {number}"
            path = new_item_file(tools, file_name(name))
            number += 1
        item: dict[str, object] = {
            "name": name,
            "kind": kind,
            "language": "English",
            "format": FORMAT_VERSION,
            "unique_id": next_unique_id(shop),
            **values,
        }
        with self.history.action(f"made {name}") as action:
            action.touch(path.parent)
            path.parent.mkdir(parents=True)
            path.write_text(
                item_file_text(item, path), encoding="utf-8", newline="\n"
            )
        self.created.add(str(path.resolve()))
        self.reload_tree()
        self.say(f"Made {path.name}: fill in its fields.")
        return path

    @override
    def new_machine(
        self,
        name: str,
        kind: str,
        template: str,
        *,
        shop: Path | None = None,
    ) -> Path:
        """Make a new machine from a controller template, and show it.

        Arguments:
        * `name` (`str`): The machine's name.
        * `kind` (`str`): One of `NEW_MACHINE_KINDS`.
        * `template` (`str`): The controller template's name.

        * `shop` (`Path | None`): The shop's `shop.toml`, `None` for
          the one shown first (#G2: the action's own shop).

        Returns:
        * (`Path`): The new machine's file.

        Raises:
        * `ValueError`: With no shop, a read only one, no such
          template, an answer not allowed, or a machine there already.
        * `OSError`: If it can not be written.
        """
        shop = self.shop if shop is None else shop
        if shop is None:
            raise ValueError("there is no shop")
        if application.current().read_only(shop):
            raise ValueError(READ_ONLY)
        templates: dict[str, Path] = controller_templates(shop)
        if template not in templates:
            raise ValueError(f'no controller template "{template}"')
        with templates[template].open("rb") as file:
            copied: dict[str, object] = tomllib.load(file)
        text: str = new_machine_text(name, kind, copied)
        directory: Path = shop.parent / MACHINES
        path: Path = new_item_file(directory, file_name(name))
        if path.parent.exists():
            raise ValueError(f"{path.parent} already exists")
        with self.history.action(f"made machine {name}") as action:
            action.touch(path.parent)
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        self.created.add(str(path.resolve()))
        self.reload_tree()
        self.say(f"Created {path}.")
        return path.resolve()

    # Three of its six arguments are keyword-only already.
    @override
    def new_catalog(  # pylint: disable=too-many-arguments
        self,
        vendor: str,
        edition: str,
        pdf: Path,
        *,
        link: bool,
        pages: int,
        shop: Path | None = None,
    ) -> Path:
        """Make a new catalog, its PDF copied or linked into `pages/`.

        Arguments:
        * `vendor` (`str`): Who publishes it.
        * `edition` (`str`): Which edition.
        * `pdf` (`Path`): The catalog's PDF.
        * `link` (`bool`): True to link to the PDF, False to copy it.
        * `pages` (`int`): How many pages it has (`pdf_pages()`).

        * `shop` (`Path | None`): The shop's `shop.toml`, `None` for
          the one shown first (#G2: the action's own shop).

        Returns:
        * (`Path`): The new `catalog.toml`.

        Raises:
        * `ValueError`: With no shop, a read only one, an empty
          answer, no such PDF, or a catalog there already.
        * `OSError`: If it can not be written.
        """
        shop = self.shop if shop is None else shop
        if shop is None:
            raise ValueError("there is no shop")
        if application.current().read_only(shop):
            raise ValueError(READ_ONLY)
        if not pdf.is_file():
            raise ValueError(f"{pdf} is not a file")
        text: str = new_catalog_text(vendor, edition, pdf.name, pages)
        directory: Path = (
            shop.parent
            / CATALOGS
            / Path(file_name(vendor)).stem
            / Path(file_name(edition)).stem
        )
        path: Path = directory / CATALOG
        if path.exists():
            raise ValueError(f"{path} already exists")
        with self.history.action(
            f"made catalog {directory.parent.name} {directory.name}"
        ) as action:
            action.touch(directory)
            (directory / CATALOG_PAGES).mkdir(parents=True, exist_ok=True)
            placed: Path = directory / CATALOG_PAGES / pdf.name
            if link:
                placed.symlink_to(pdf.resolve())
            else:
                shutil.copyfile(pdf, placed)
            path.write_text(text, encoding="utf-8", newline="\n")
        self.created.add(str(path.resolve()))
        self.reload_tree()
        self.say(f"Created {path}.")
        return path.resolve()
