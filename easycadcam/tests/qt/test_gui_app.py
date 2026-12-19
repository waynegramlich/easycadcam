"""Tests of `layeredtree.gui.app`."""


# Its set-up is also in `layeredtree`'s `test_gui_app`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import books
from layeredtree.gui import app, tree
from layeredtree.gui.fetching import Fetcher
from layeredtree.workspace import (
    Workspace,
    read_workspace,
    start_shop,
    workspace_file,
    write_workspace,
)

from easycadcam.program import shops
from easycadcam.program.gui import shop_app
from tests import EXAMPLE_EDITABLE, qt_app


class FindShopTest(unittest.TestCase):
    """Tests of `shop_name()` and `design_name()`."""


class VersionControlTest(unittest.TestCase):
    """Tests of `in_repository()` and `version_control_hint()`."""


class AppTest(unittest.TestCase):
    """Tests of `App`."""

    def test_no_shop(self) -> None:
        """With no shop, the names are `(none)`, and it says so."""
        model: app.App = shop_app.ShopApp(None, None)
        self.assertEqual(model.title(), "easycadcam: (none) ((none))")
        self.assertTrue(model.latest().problem)
        self.assertIn("No shop.toml", model.latest().text)

    def test_shop_and_design(self) -> None:
        """The title has both names; a bad shop file is a problem."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / ".git").mkdir()
            shop: Path = top / "shop.toml"
            shop.write_text('name = "Home"\n')
            (top / "plate.py").write_text("def main() -> int:\n    return 0\n")
            model: app.App = shop_app.ShopApp(shop, top / "plate.py")
            self.assertEqual(model.title(), "easycadcam: Home (plate)")
            self.assertEqual(model.messages, [])

            # Not TOML: reported, never raised.
            shop.write_text("name = \n")
            model = shop_app.ShopApp(shop, None)
            self.assertEqual(model.shop_title, app.NONE_NAME)
            self.assertTrue(model.latest().problem)

    def test_library_root(self) -> None:
        """One root, its page easycadcam's: Documents (the Guide's
        pages, `T.d~8` #d36a) and Shops (one's own "(shop)", then the
        library, read only) (#a53); the library alone is the only shop
        (#S11a)."""
        with tempfile.TemporaryDirectory() as temporary:
            shop: Path = Path(temporary) / "shop.toml"
            shop.write_text('name = "Garage"\n')
            model: app.App = shop_app.ShopApp(shop, None)
            assert model.shop_root is not None
            self.assertEqual(
                model.shop_root.label(),
                "Garage (source shop, editable, empty)",
            )
            assert model.root is not None
            # The Guide's pages first, its front page the root's
            # (`T.d~8` #h65), then each shop (#h70).
            # The top nodes: the shop, then the Guide, its page the
            # front page, its pages under it, then the example shop and
            # its notes, each a layer (`T.d~8` #i03, #i23, #i55).
            labels: list[str] = [
                child.label() for child in model.root.children
            ]
            self.assertEqual(
                labels,
                [
                    "Garage (source shop, editable, empty)",
                    "guide (source pages)",
                    "gui_guide (source pages)",
                    f"Home shop (source shop{EXAMPLE_EDITABLE})",
                    "easycadcam (source notes)",
                ],
            )
            guide: tree.Node = model.root.children[1]
            self.assertEqual(guide.children[0].label(), "Introduction")
            # Its page is the one its schema names: the package's front
            # page (`T.ge~4` #o23a).
            self.assertEqual(
                guide.page, (books.DOCS / "../../README.md").resolve()
            )
            self.assertEqual(books.ROOT_PAGE, books.DOCS / "README.md")
            # The tree holds a copy, the library mixed in (`T.d~8` #S5).
            self.assertIn(
                model.shop_root.path,
                [child.path for child in model.root.children],
            )
            library: tree.Node | None = model.library_root
            assert library is not None
            # A layer by its shop's name; read only is no longer in the
            # label (`T.d~8` #j46, #j50).
            self.assertEqual(
                library.label(), f"Home shop (source shop{EXAMPLE_EDITABLE})"
            )

            self.assertNotIn(
                tree.BOOK, [child.kind for child in library.children]
            )
        alone: app.App = shop_app.ShopApp(app.LIBRARY, None)
        self.assertIsNone(alone.library_root)
        assert alone.shop_root is not None
        self.assertEqual(
            alone.shop_root.label(),
            f"Home shop (source shop{EXAMPLE_EDITABLE})",
        )
        self.assertNotIn(
            tree.BOOK, [child.kind for child in alone.shop_root.children]
        )

    def test_update_copy(self) -> None:
        """A copy's panel line follows its original; [Update] takes a
        newer one, and [Undo] puts the old one back (#G5)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            places: dict[str, Path] = {}
            for name in ("source", "garage"):
                places[name] = top / name
                places[name].mkdir()
                (places[name] / "shop.toml").write_text(f'name = "{name}"\n')
            original: Path = places["source"] / "tools" / "a.toml"
            original.parent.mkdir()
            original.write_text("x = 1\n")
            model: app.App = shop_app.ShopApp(
                places["garage"] / "shop.toml", None
            )
            model.copy_item(original, places["garage"])
            copy: Path = places["garage"] / "tools" / "a.toml"
            self.assertEqual(model.copy_status(copy)[1], False)
            self.assertIn("Same as in source", model.copy_status(copy)[0])

            # Newer there: [Update] takes it; [Undo] puts it back.
            original.write_text("x = 2\n")
            self.assertEqual(model.copy_status(copy)[1], True)
            model.update_copy(copy)
            self.assertEqual(copy.read_text(), "x = 2\n")
            model.history.undo()
            self.assertEqual(copy.read_text(), "x = 1\n")

            # Edited here: kept, and said so.
            copy.write_text("x = 9\n")
            self.assertIn("Changed here and in", model.copy_status(copy)[0])

            # Side by side, then [Take Theirs]; [Undo] (#a33).
            rows, both = model.copy_comparison(copy)
            self.assertTrue(both)
            self.assertIn(("x = 9", "x = 2", True), rows)
            model.settle_copy(copy, theirs=True)
            self.assertEqual(copy.read_text(), "x = 2\n")
            self.assertIn("Same as in", model.copy_status(copy)[0])
            model.history.undo()
            self.assertEqual(copy.read_text(), "x = 9\n")
            model.settle_copy(copy, theirs=False)
            self.assertIn("Edited here", model.copy_status(copy)[0])

    def test_follow_a_source(self) -> None:
        """A shop followed from a local directory: a read only
        root, its items copyable; [Update Source] flags a change;
        [Undo] stops following it (#G8)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            cache: Path = top / "cache"
            origin: Path = top / "origin"
            (origin / "tools").mkdir(parents=True)
            (origin / "shop.toml").write_text('name = "Theirs"\n')
            tool: Path = origin / "tools" / "a.toml"
            tool.write_text("x = 1\n")
            garage: Path = top / "garage"
            garage.mkdir()
            (garage / "shop.toml").write_text('name = "Garage"\n')
            with (
                mock.patch(
                    "easycadcam.program.shops.SOURCES_DIRECTORY", cache
                ),
                mock.patch(
                    "layeredtree.gui.views.SOURCES_DIRECTORY",
                    cache,
                ),
            ):
                model: app.App = shop_app.ShopApp(garage / "shop.toml", None)
                model.sources_directory = cache
                model.add_source(garage, "Theirs", str(origin))
                self.assertEqual(len(model.source_roots), 1)
                root: tree.Node = model.source_roots[0]
                self.assertEqual(root.label(), "Theirs (source shop)")
                theirs: Path = root.path.parent / "tools" / "a.toml"
                self.assertIn((garage, ""), model.copy_targets(theirs))

                # Changed there: Changed after [Update Source].
                tool.write_text("x = 2\n")
                model.update_source(root.path.parent)
                self.assertIn("(1 changed)", model.source_roots[0].label())

                # Hidden: kept in the garage's sources.toml (#a31).
                theirs = model.source_roots[0].path.parent / "tools" / "a.toml"
                model.set_hidden(theirs, True)
                self.assertIn(
                    'hidden = ["tools/a.toml"]',
                    (garage / "sources.toml").read_text(),
                )
                self.assertTrue(model.is_hidden(theirs))
                model.history.undo()
                model.reload_tree()
                self.assertFalse(model.is_hidden(theirs))

                # The cache deleted: fetched again at start, in the
                # background (#a46).
                shutil.rmtree(cache)
                model.reload_tree()
                self.assertEqual(model.source_roots, [])
                fetcher: Fetcher = Fetcher(model)
                self.assertTrue(fetcher.start())
                self.assertIn("Fetching Theirs", model.latest().text)
                assert fetcher.worker is not None
                fetcher.worker.join(30)
                qt_app.process_events()
                self.assertEqual(len(model.source_roots), 1)
                self.assertIn("Fetched Theirs", model.latest().text)

                # [Undo]: no longer followed.
                model.history.undo()
                model.reload_tree()
                self.assertEqual(model.source_roots, [])

    def test_unique_names(self) -> None:
        """A shop's name is its own in the tree, case ignored (#a64);
        a directory of the library is copied whole (#a65)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            garage: Path = top / "garage"
            garage.mkdir()
            (garage / "shop.toml").write_text('name = "Garage"\n')
            model: app.App = shop_app.ShopApp(garage / "shop.toml", None)
            self.assertIn("already in the tree", model.name_problem("GARAGE"))
            self.assertEqual(model.name_problem("Garage", garage), "")
            model.workspace = workspace_file(top)
            with self.assertRaises(ValueError) as clash:
                model.new_shop("garage", "in")
            self.assertIn("already in the tree", str(clash.exception))

            # The library's drills, all at once.
            drills: Path = app.LIBRARY.parent / "tools" / "drill"
            self.assertEqual(model.drop_problem(drills, garage), "")
            model.copy_item(drills, garage)
            self.assertEqual(
                sorted(path.name for path in drills.glob("*.toml")),
                sorted(
                    path.name
                    for path in (garage / "tools" / "drill").glob("*.toml")
                ),
            )
            self.assertEqual(
                model.drop_problem(drills, garage), "Already here, the same."
            )

    def test_shops_as_roots(self) -> None:
        """Every shop the settings list is a root; [Remove from Tree]
        takes one out, and [Undo] brings it back (#G2)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            places: list[Path] = []
            for name in ("garage", "bench"):
                place: Path = top / name
                place.mkdir()
                (place / "shop.toml").write_text(f'name = "{name}"\n')
                places.append(place.resolve())
            settings: Path = workspace_file(top)
            write_workspace(Workspace(shops=tuple(places)), settings)
            model: app.App = shop_app.ShopApp(None, None)
            model.workspace = settings
            model.open_shop(places[0])
            self.assertEqual(
                [root.path.parent for root in model.other_roots],
                [places[1]],
            )

            # Removed: its files kept; undone: back in the tree.
            model.remove_shop(places[1])
            self.assertEqual(model.other_roots, [])
            self.assertTrue((places[1] / "shop.toml").is_file())
            model.history.undo()
            model.reload_tree()
            self.assertEqual(len(model.other_roots), 1)

            # Removing the shop shown first shows the next.
            model.remove_shop(places[0])
            assert model.shop is not None
            self.assertEqual(model.shop.parent, places[1])

    def test_copy_between_shops(self) -> None:
        """A library drill copied into a shop with what it needs, its
        origin recorded; a second drop refused; [Undo] takes it away
        (#G3)."""
        with tempfile.TemporaryDirectory() as temporary:
            place: Path
            model: app.App
            place, model = qt_app.garage(temporary)
            drill: Path = next(
                (app.LIBRARY.parent / "tools" / "drill").glob(
                    "instances/*_drill/*.toml"
                )
            )
            # No drill template there: allowed, the drop brings it
            # (`T.d~8` #h40, #h76).
            self.assertEqual(dict(model.copy_targets(drill))[place], "")
            qt_app.drill_template(place)
            targets: list[tuple[Path, str]] = model.copy_targets(drill)
            self.assertIn((place, ""), targets)
            model.copy_item(drill, place)
            copied: Path = place / drill.relative_to(app.LIBRARY.parent)
            self.assertTrue(copied.is_file())
            self.assertTrue((place / "_copies.toml").is_file())
            self.assertIn("the same", model.drop_problem(drill, place))
            model.history.undo()
            self.assertFalse(copied.exists())
            self.assertFalse((place / "_copies.toml").exists())


class CopyShopTest(unittest.TestCase):
    """[Copy Shop]: where a copy may go, and the copy (#709, #710)."""

    def test_copy(self) -> None:
        """The example shop copied: named, unlocked, found, shown."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            model: app.App = shop_app.ShopApp(shops.EXAMPLE_SHOP_FILE, None)
            model.workspace = workspace_file(top)
            with mock.patch.object(
                shutil, "copytree", wraps=shutil.copytree
            ) as copying:
                copied: Path = model.copy_shop("mine")
            # In the user's shops, with their page (`T.d~8` #L5).
            mine: Path = top / "easycadcam/shops/mine/shop.toml"
            self.assertEqual(copied, mine.resolve())
            self.assertTrue((top / "easycadcam/shops/README.md").is_file())
            self.assertEqual(model.shop_title, "mine")
            self.assertIn("Copied to", model.messages[-1].text)
            ignore = copying.call_args_list[0].kwargs["ignore"]
            self.assertEqual(
                ignore(".", [shops.ALLOW_EDITS, "shop.toml"]),
                {shops.ALLOW_EDITS},
            )
            self.assertFalse(shops.is_read_only(copied))
            self.assertTrue(
                (copied.parent / "tools/drill/drill.mechdraw.toml").is_file()
            )

            # Remembered as the last shop.
            remembered: Workspace = read_workspace(model.workspace)
            self.assertEqual(start_shop(remembered), copied)

            # Not twice to one place.
            with self.assertRaises(ValueError):
                model.copy_shop("mine")


if __name__ == "__main__":
    unittest.main()
