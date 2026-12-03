"""Tests of the tree's document icons (`T.d~8` #D9, #c61, #c84a)."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scraftcam.doc_editor import BUILT_IN_NAME
from scraftcam.doc_pages import MIRROR, PageState
from scraftcam.gui import prompt, window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.views import DOC_ROLE, PageEdit, Panel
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
        self.blank: Path = drills / "blank.toml"
        self.blank.write_text('kind = "drill"\nname = "Blank"\n')
        (drills / "blank.md").write_text("# Blank\n")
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
        """Each shop item's icon: its page, written, whose; the
        shop's pages' `.html` made at the start (#c65)."""
        self.assertTrue(self.own.with_suffix(".html").is_file())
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
        """Pressing a written page's icon opens the page's item."""
        own_page: str = self.label(self.own.with_suffix(".md"))
        self.label(self.plain)
        found: dict[str, object] = window_exposed.doc_page(str(self.own))
        self.assertEqual(found["written"], True)
        self.assertEqual(self.shown(), own_page)

    def test_question_makes_the_page(self) -> None:
        """A red "?" on an item makes its own page from its file and
        opens it in the editor, or says none is chosen (#c42, #c63)."""
        with mock.patch.object(self.top, "editor_command", return_value=""):
            found: dict[str, object] = window_exposed.doc_page(str(self.plain))
        self.assertIn("no editor is chosen yet", str(found["message"]))
        made: str = self.plain.with_suffix(".md").read_text()
        self.assertTrue(made.startswith("# Plain\n"))
        started: list[tuple[str, Path]] = []

        def edit(command: str, page: Path) -> None:
            """Note what the editor would be started on."""
            started.append((command, page))

        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", edit),
        ):
            found = window_exposed.doc_page(str(self.odd))
        self.assertEqual(started, [("ed {file}", self.odd.with_suffix(".md"))])
        self.assertIn("Editing odd.md", str(found["message"]))

        # A page of its own with no text yet goes to the editor too.
        self.odd.with_suffix(".md").write_text("# Odd\n")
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
        edit.setPlainText("# Blank\n\nNow written.\n")
        self.assertEqual(
            self.blank.with_suffix(".md").read_text(),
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

    def item(self, path: Path) -> QTreeWidgetItem:
        """Return a path's tree item."""
        found: QTreeWidgetItem | None = self.top.tree.item_at_path(
            path.resolve()
        )
        assert found is not None
        return found


if __name__ == "__main__":
    unittest.main()
