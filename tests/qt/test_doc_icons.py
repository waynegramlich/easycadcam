"""Tests of the tree's document icons (`T.d~8` #D9, #c61, #c84a)."""

import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from unittest import mock

from scraftcam.books import ROOT_PAGE
from scraftcam.doc_editor import BUILT_IN, BUILT_IN_NAME
from scraftcam.doc_pages import SHIPPED_SHOP, PageState
from scraftcam.exposed.exposed import ExposedError
from scraftcam.gui import prompt, window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.page_edit import PageEdit
from scraftcam.gui.tab_bar import (
    PAGE_WRITTEN,
    DragCircle,
    PageButton,
    TabBar,
)
from scraftcam.gui.tree import ROOT_PATH, SHOPS_PATH
from scraftcam.gui.views import DOC_ROLE, Panel
from scraftcam.packages import require
from scraftcam.settings import make_shops_directory, settings_file
from scraftcam.tabs import TREE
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
        # Each tool its own directory in its kind's `instances/`, its
        # page that directory's `README.md` (`T.d~8` #L2, #L3).
        drills: Path = self.place / "tools" / "drill" / "instances"

        def tool(where: Path, name: str, page: str = "") -> Path:
            """Write a tool (and its page, if given)."""
            home: Path = where / name
            home.mkdir(parents=True)
            (home / f"{name}.toml").write_text(
                f'kind = "{where.parent.name}"\nname = "{name.title()}"\n'
            )
            if page:
                (home / "README.md").write_text(page)
            return home / f"{name}.toml"

        self.own: Path = tool(drills, "own", "# Own\n\nMine.\n")
        self.plain: Path = tool(drills, "plain")
        self.blank: Path = tool(drills, "blank", "# Blank\n")
        self.odd: Path = tool(
            self.place / "tools" / "widget" / "instances", "odd"
        )
        model: App = App(self.place / "shop.toml", None)
        self.top: window.Window = window.Window(model)
        self.top.show()

    def state(self, path: Path) -> object:
        """Return the page state stored on a path's item."""
        item = self.top.tree.item_at_path(path.resolve())
        assert item is not None
        return item.data(0, DOC_ROLE)

    def test_states(self) -> None:
        """Each shop item's icon: its page, written, whose; the
        shop's pages' `.html` made at the start (#c65)."""
        self.assertTrue((self.own.parent / "README.html").is_file())
        self.assertEqual(
            self.state(self.own),
            PageState(self.own.parent / "README.md", True, False),
        )
        plain: object = self.state(self.plain)
        assert isinstance(plain, PageState)
        self.assertEqual(plain.page, SHIPPED_SHOP / "tools/drill/README.md")
        self.assertTrue(plain.ours)

    def shown(self) -> str:
        """Return the title of the panel the window shows."""
        return self.top.panels[self.top.current].title.text()

    def label(self, path: Path) -> str:
        """Return the title a click on a path's own item shows."""
        return str(window_exposed.select(str(path))["label"])

    def test_press_opens_the_page(self) -> None:
        """Pressing a written page's icon selects its node and shows
        the page in its [Page] tab (`T.d~8` #d33a)."""
        self.label(self.plain)
        found: dict[str, object] = window_exposed.doc_page(str(self.own))
        self.assertEqual(found["written"], True)
        panel: Panel = self.top.panels[self.top.current]
        assert panel.node is not None
        self.assertEqual(panel.node.path.resolve(), self.own.resolve())
        self.assertIs(panel.tabs.currentWidget(), panel.page_view)
        self.assertEqual(panel.page_shown, self.own.parent / "README.md")

    def test_edit_button(self) -> None:
        """[Edit] on a page that may change opens the editor chosen;
        the built-in [Edit] tab only when it is the one chosen
        (`T.d~8` #L7, #d10)."""
        started: list[tuple[str, Path]] = []

        def edit(command: str, page: Path, said: Callable[[str], None]) -> str:
            """Note what the editor would be started on."""
            del said
            started.append((command, page))
            return f"Opened {page.name} in ed."

        page: Path = self.own.parent / "README.md"
        window_exposed.select(str(self.own))
        window_exposed.panel_tab("Page")
        panel: Panel = self.top.panels[self.top.current]
        assert panel.page_view is not None
        self.assertTrue(panel.page_view.edit_button.isVisibleTo(panel))
        self.assertIsNone(panel.page_edit)
        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", edit),
        ):
            window_exposed.panel_button("Edit")
        self.assertEqual(started, [("ed {file}", page)])
        self.assertIsNone(panel.page_edit)

        # The built-in editor chosen: the [Edit] tab, on this page.
        with mock.patch.object(
            self.top, "editor_command", return_value=BUILT_IN
        ):
            window_exposed.panel_button("Edit")
        assert panel.page_edit is not None
        self.assertEqual(panel.page_edit.path, page)
        self.assertIs(panel.tabs.currentWidget(), panel.page_edit)

    def test_shops_page(self) -> None:
        """Shops' page is the user's `README.md` of their shops, edited
        in the built-in [Edit] tab when chosen (`T.d~8` #L5, #L7)."""
        model: App = self.top.model
        model.settings = settings_file(self.place.parent)
        page: Path = make_shops_directory(model.settings) / "README.md"
        model.reload_tree()
        self.top.redraw()
        shops: object = self.state(SHOPS_PATH)
        assert isinstance(shops, PageState)
        self.assertEqual(shops.page, page)
        self.assertFalse(shops.ours)
        window_exposed.select(str(SHOPS_PATH))
        window_exposed.panel_tab("Page")
        with mock.patch.object(
            self.top, "editor_command", return_value=BUILT_IN
        ):
            window_exposed.panel_button("Edit")
        panel: Panel = self.top.panels[self.top.current]
        assert panel.page_edit is not None
        self.assertEqual(panel.page_edit.path, page)

    def test_every_node_has_its_page(self) -> None:
        """The root, Shops and the shop's directories show their page
        icons too (`T.d~8` #L6)."""
        root: object = self.state(ROOT_PATH)
        assert isinstance(root, PageState)
        self.assertEqual(root.page, ROOT_PAGE)
        self.assertTrue(root.ours)
        tools: object = self.state(self.place / "tools")
        assert isinstance(tools, PageState)
        self.assertEqual(tools.page, SHIPPED_SHOP / "tools" / "README.md")

    def test_question_makes_the_page(self) -> None:
        """A red "?" on an item makes its own page from its file and
        opens it in the editor, or says none is chosen (#c42, #c63)."""
        with mock.patch.object(self.top, "editor_command", return_value=""):
            found: dict[str, object] = window_exposed.doc_page(str(self.plain))
        self.assertIn("no editor is chosen yet", str(found["message"]))
        made: str = (self.plain.parent / "README.md").read_text()
        self.assertTrue(made.startswith("# Plain\n"))
        started: list[tuple[str, Path]] = []

        def edit(command: str, page: Path, said: Callable[[str], None]) -> str:
            """Note what the editor would be started on."""
            del said
            started.append((command, page))
            return f"Opened {page.name} in ed."

        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", edit),
        ):
            found = window_exposed.doc_page(str(self.odd))
        self.assertEqual(
            started, [("ed {file}", self.odd.parent / "README.md")]
        )
        self.assertIn("Opened README.md in", str(found["message"]))

        # A page of its own with no text yet goes to the editor too.
        (self.odd.parent / "README.md").write_text("# Odd\n")
        started.clear()
        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", edit),
        ):
            window_exposed.doc_page(str(self.odd))
        self.assertEqual(len(started), 1)

    def test_built_in_edit(self) -> None:
        """Chosen once in the window and kept; a "?" then opens the
        page's [Edit] tab, which saves as it is typed in (#c63,
        #c64)."""
        kept: Path = self.place.parent / "settings.toml"
        prompt.ANSWERS.append(BUILT_IN_NAME)
        self.addCleanup(prompt.ANSWERS.clear)
        with mock.patch.object(self.top.model, "settings", kept):
            window_exposed.doc_page(str(self.blank))
        self.assertIn('editor = "built-in"', kept.read_text())
        panel: Panel = self.top.panels[self.top.current]
        edit: PageEdit | None = panel.page_edit
        assert edit is not None
        self.assertIs(panel.tabs.currentWidget(), edit)
        edit.text.setPlainText("# Blank\n\nNow written.\n")
        self.assertEqual(
            (self.blank.parent / "README.md").read_text(),
            "# Blank\n\nNow written.\n",
        )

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

    def test_tab_page_icons(self) -> None:
        """A tab shows its node's page icon between its eye and its
        name, the tree tab none; a press does what the tree's icon
        does; the eye and the icon are as high as the drag circle (`T.d~8`
        #g26, #g27)."""
        window_exposed.select(str(self.own))
        qt_app.process_events()
        tab_bar: TabBar = self.top.tab_bar
        nodes: list[str] = [tab.node for tab in self.top.tab_holder.tabs]
        place: int = next(
            index
            for index, node in enumerate(nodes)
            if node.endswith("own.toml")
        )

        # The icon, as the tree's; none on the tree tab.
        icon: PageButton | None = tab_bar.pages[place]
        assert icon is not None
        self.assertEqual(icon.toolTip(), PAGE_WRITTEN)
        self.assertIsNone(tab_bar.pages[nodes.index(TREE)])
        eye_x: int = tab_bar.eyes[place].geometry().x()
        name_x: int = tab_bar.names[place].geometry().x()
        self.assertLess(eye_x, icon.geometry().x())
        self.assertLess(icon.geometry().x(), name_x)
        dot: DragCircle | None = tab_bar.frames[place].findChild(DragCircle)
        assert dot is not None
        circle: int = dot.height()
        self.assertEqual(tab_bar.eyes[place].height(), circle)
        self.assertEqual(icon.height(), circle)

        # A press: the tree's icon's action, over MCP too.
        with mock.patch.object(self.top, "open_doc") as opened:
            QTest.mouseClick(icon, Qt.MouseButton.LeftButton)
            window_exposed.tab_page(nodes[place])
        self.assertEqual(len(opened.call_args_list), 2)
        self.assertEqual(
            opened.call_args.args,
            (self.own.resolve(), self.state(self.own)),
        )
        with self.assertRaises(ExposedError):
            window_exposed.tab_page(TREE)

    def item(self, path: Path) -> QTreeWidgetItem:
        """Return a path's tree item."""
        found: QTreeWidgetItem | None = self.top.tree.item_at_path(
            path.resolve()
        )
        assert found is not None
        return found


if __name__ == "__main__":
    unittest.main()
