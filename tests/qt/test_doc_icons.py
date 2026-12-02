"""Tests of the tree's document icons (`T.d~8` #D9, #c61, #c84a)."""

import tempfile
import unittest
from pathlib import Path

from scraftcam.doc_pages import MIRROR, PageState
from scraftcam.gui import window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.views import DOC_ROLE
from scraftcam.packages import require
from tests import qt_app

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QRect, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QTreeWidgetItem  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


class DocIconTest(unittest.TestCase):
    """A shop's items, their icons, and pressing them over MCP."""

    def setUp(self) -> None:
        """A garage shop with two drills, one with its own page."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        temporary: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = qt_app.garage(temporary)[0]
        drills: Path = self.place / "tools" / "drills"
        drills.mkdir(parents=True)
        self.own: Path = drills / "own.toml"
        self.own.write_text('kind = "drill"\nname = "Own"\n')
        (drills / "own.md").write_text("# Own\n\nMine.\n")
        self.plain: Path = drills / "plain.toml"
        self.plain.write_text('kind = "drill"\nname = "Plain"\n')
        self.odd: Path = self.place / "tools" / "odd.toml"
        self.odd.write_text('kind = "widget"\nname = "Odd"\n')
        model: App = App(self.place / "shop.toml", None)
        self.top: window.Window = window.Window(model)
        self.top.show()

    def state(self, path: Path) -> object:
        """Return the page state stored on a path's item."""
        item = self.top.tree.item_at_path(path.resolve())
        assert item is not None
        return item.data(0, DOC_ROLE)

    def test_states(self) -> None:
        """Each shop item's icon: its page, written, whose."""
        self.assertEqual(
            self.state(self.own),
            PageState(self.own.with_suffix(".md"), True, False),
        )
        plain: object = self.state(self.plain)
        assert isinstance(plain, PageState)
        self.assertEqual(plain.page, MIRROR / "tools/drills/README.md")
        self.assertTrue(plain.ours)

    def shown(self) -> str:
        """Return the title of the panel the window shows."""
        return self.top.panels[self.top.current].title.text()

    def label(self, path: Path) -> str:
        """Return the title a click on a path's own item shows."""
        return str(window_exposed.select(str(path))["label"])

    def test_press_opens_the_page(self) -> None:
        """Pressing an icon opens the page's item; a page not in the
        tree (no Documentation here), or not written yet, is said on
        the top line."""
        own_page: str = self.label(self.own.with_suffix(".md"))
        self.label(self.plain)
        found: dict[str, object] = window_exposed.doc_page(str(self.own))
        self.assertEqual(found["written"], True)
        self.assertEqual(self.shown(), own_page)
        found = window_exposed.doc_page(str(self.plain))
        self.assertIn("is not shown in the tree", str(found["message"]))
        self.assertEqual(self.shown(), own_page)
        found = window_exposed.doc_page(str(self.odd))
        self.assertIn("is not written yet", str(found["message"]))

    def test_press_beside_selects(self) -> None:
        """A press on the name, not the icon, does what a click on
        the item does."""
        plain: str = self.label(self.plain)
        self.assertNotEqual(self.label(self.odd), plain)
        self.top.tree.scrollToItem(self.item(self.plain))
        qt_app.process_events()
        place: QRect = self.top.tree.visualItemRect(self.item(self.plain))
        QTest.mouseClick(
            self.top.tree.viewport(),
            Qt.MouseButton.LeftButton,
            pos=place.center(),
        )
        qt_app.process_events()
        self.assertEqual(self.shown(), plain)

    def item(self, path: Path) -> QTreeWidgetItem:
        """Return a path's tree item."""
        found: QTreeWidgetItem | None = self.top.tree.item_at_path(
            path.resolve()
        )
        assert found is not None
        return found


if __name__ == "__main__":
    unittest.main()
