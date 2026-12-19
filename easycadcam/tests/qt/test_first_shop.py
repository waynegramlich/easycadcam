"""The empty first shop, made at the first drop (`T.d~8` #S7).

Run alone with `python3 -m unittest tests.qt.test_first_shop`.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

from layeredtree.gui import window
from layeredtree.gui.app import FIRST_SHOP, LIBRARY, App
from layeredtree.gui.views import TreeView
from PySide6.QtCore import QMimeData, QPointF, Qt
from PySide6.QtGui import QDragMoveEvent, QDropEvent

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.shops import EXAMPLE_SHOP
from tests import qt_app


class FirstShopTest(unittest.TestCase):
    """With only the library, `Your_Shop_Please_Rename` takes a drop."""

    def test_first_drop(self) -> None:
        """The empty shop shows; any drop on it is allowed; the first
        makes it, under `git`, and copies; then it is gone."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            model: App = ShopApp(LIBRARY, None)
            model.workspace = (
                top / ".easycadcam" / "workspaces" / "default.toml"
            )
            model.reload_tree()
            shown: window.Window = window.Window(model)
            place: Path = top / "easycadcam" / "shops" / FIRST_SHOP
            assert model.root is not None
            labels: list[str] = [
                child.label() for child in model.root.children
            ]
            self.assertIn(f"{FIRST_SHOP} (drag things here)", labels)
            hss: Path = (
                EXAMPLE_SHOP / "tools" / "materials" / "hss" / "hss.toml"
            )
            # Even a drill, whose template a made shop would need first.
            drill: Path = qt_app.example_drill()
            self.assertEqual(model.drops_problem([hss, drill], place), "")

            shown.copy_items([hss], place)
            self.assertTrue((place / "shop.toml").is_file())
            self.assertTrue((place / hss.relative_to(EXAMPLE_SHOP)).is_file())
            if shutil.which("git") is not None:
                self.assertTrue((place / ".git").is_dir())
            self.assertIsNone(model.first_shop())

    def test_dropped_in_the_tree(self) -> None:
        """Dragged from the library's node onto the empty shop beside
        it in the one tree, as a person does: taken, the shop made (the
        user's tour, 2026-12-05; `T.d~8` #S5)."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            model: App = ShopApp(LIBRARY, None)
            model.workspace = (
                top / ".easycadcam" / "workspaces" / "default.toml"
            )
            model.reload_tree()
            shown: window.Window = window.Window(model)
            shown.show()
            qt_app.process_events()
            place: Path = top / "easycadcam" / "shops" / FIRST_SHOP
            target = shown.tree.item_at_path(place / "shop.toml")
            assert target is not None
            hss: Path = EXAMPLE_SHOP / "tools/materials/hss/hss.toml"
            dragged = shown.item_at(hss)
            assert dragged is not None
            source = dragged.treeWidget()
            assert isinstance(source, TreeView)
            data: QMimeData = source.mimeData([dragged])
            point: QPointF = QPointF(
                shown.tree.visualItemRect(target).center()
            )
            moving: QDragMoveEvent = QDragMoveEvent(
                point.toPoint(),
                Qt.DropAction.CopyAction,
                data,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            shown.tree.dragMoveEvent(moving)
            self.assertTrue(moving.isAccepted())
            dropped: QDropEvent = QDropEvent(
                point,
                Qt.DropAction.CopyAction,
                data,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            shown.tree.dropEvent(dropped)
            self.assertTrue((place / "shop.toml").is_file())
            self.assertTrue((place / hss.relative_to(EXAMPLE_SHOP)).is_file())


if __name__ == "__main__":
    unittest.main()
