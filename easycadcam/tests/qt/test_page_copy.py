"""Tests of [Copy to my shop] on a page we ship (`T.d~8` #D10,
#c89a)."""

import tomllib
import unittest
from pathlib import Path
from typing import cast
from unittest import mock

from layeredtree import copies, launches
from layeredtree.gui import window, window_exposed
from layeredtree.gui.app import App
from layeredtree.gui.views import COPY_PAGE, Panel
from layeredtree.overrides import override
from PySide6.QtCore import Qt

from easycadcam.program import copying
from easycadcam.program.doc_pages import SHIPPED_SHOP, node_page
from tests import qt_app


class PageCopyTest(unittest.TestCase):
    """A garage shop, and the drills' page we ship."""

    @override
    def setUp(self) -> None:
        """The garage shop with a drill, in a window."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.model: App = self.top.model
        self.drills: Path = self.place / "tools" / "drill"
        qt_app.drill_template(self.place)  # Ours, so our page fits.
        (self.drills / "instances" / "plain").mkdir(parents=True)
        self.drill: Path = self.drills / "instances" / "plain" / "plain.toml"
        self.drill.write_text('kind = "drill"\nname = "Plain"\n')
        self.model.reload_tree()
        self.page: Path = SHIPPED_SHOP / "tools" / "drill" / "README.md"
        self.copy: Path = self.place / "tools" / "drill" / "README.md"

    def panel(self) -> Panel:
        """Return the window's current panel."""
        return self.top.panels[self.top.current]

    def test_copy_and_undo(self) -> None:
        """The copy goes beside the items, is recorded, becomes their
        page, and greys the button; [Undo] takes it away."""
        # The drills' directory shows the page we ship in [Page]
        # (`T.d~8` #d33a), its button live.
        window_exposed.select(str(self.drills))
        self.assertEqual(self.panel().page_shown, self.page)
        button = self.panel().page_copy_button
        self.assertTrue(button.isVisibleTo(self.panel()))
        self.assertTrue(button.isEnabled(), button.toolTip())
        self.assertEqual(node_page(self.drill, self.place), self.page)

        # Pressed: copied, recorded, the items' page now.
        said: str = window_exposed.panel_button(COPY_PAGE)
        self.assertIn("Copied to tools/drill/README.md", said)
        self.assertEqual(self.copy.read_bytes(), self.page.read_bytes())
        record: dict[str, object] = tomllib.loads(
            (self.place / copies.COPIES).read_text()
        )
        self.assertEqual(
            record["copies"],
            [
                {
                    "path": "tools/drill/README.md",
                    "from_shop": "Home shop",
                    "from_place": str(SHIPPED_SHOP.resolve()),
                    "from_path": "tools/drill/README.md",
                    "sha256": copying.digest(self.page),
                    "date": record["copies"][0]["date"],  # type: ignore[index]
                }
            ],
        )
        self.assertEqual(node_page(self.drill, self.place), self.copy)
        self.assertFalse(button.isEnabled())
        self.assertIn("has it already", button.toolTip())

        # Shown again, the directory's [Page] is the copy.
        window_exposed.select(str(self.drill))
        window_exposed.select(str(self.drills))
        self.assertEqual(self.panel().page_shown, self.copy)

        # [Undo] takes it away.
        window_exposed.history_button("Undo")
        self.assertFalse(self.copy.exists())
        self.assertEqual(node_page(self.drill, self.place), self.page)

    def test_open_in_browser(self) -> None:
        """[Open in Browser] opens the page's `.html` where it is when
        its path is not hidden (`T.d~8` #D13)."""
        # A zipapp's copy is in the hidden `~/.easycadcam/` (`T.pr~6`
        # #S6): copied out first, which other tests cover.
        if any(part.startswith(".") for part in self.page.resolve().parts):
            self.skipTest("the package is in a hidden directory")
        window_exposed.select(str(self.drills))
        window_exposed.panel_tab("Page")
        with mock.patch(
            "PySide6.QtGui.QDesktopServices.openUrl", return_value=True
        ) as opened:
            said: str = window_exposed.panel_button("Open in Browser")
        html: Path = self.page.with_suffix(".html").resolve()
        self.assertIn(f"Opened {html} in your browser.", said)
        # Blocked in tests (#j92): recorded, the browser not reached.
        opened.assert_not_called()
        self.assertEqual(
            launches.LAUNCHES[-1].what,
            ("open", str(self.page.with_suffix(".html").resolve())),
        )

    def test_greyed_without_a_shop(self) -> None:
        """No shop of one's own: greyed, saying why."""
        self.model.shop = None
        window_exposed.select(str(self.drills))
        button = self.panel().page_copy_button
        self.assertFalse(button.isEnabled())
        self.assertIn(
            {
                "label": COPY_PAGE,
                "enabled": False,
                "tooltip": "No shop of your own is open",
            },
            cast(list[object], window_exposed.panel_state()["buttons"]),
        )


class WholeCopyTest(unittest.TestCase):
    """The Home shop's vise copied whole into the garage, under a name
    checked as typed, then shown in the tree (`T.d~8` #D15-#D17)."""

    @override
    def setUp(self) -> None:
        """The garage shop in a window, the Home shop's vise shown."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.vise: Path = SHIPPED_SHOP / "tooling" / "vise"
        window_exposed.select(str(self.vise))
        window_exposed.panel_tab("Page")

    def name_state(self) -> dict[str, object]:
        """Return how the copy's name stands."""
        state: object = window_exposed.panel_state()["copy_name"]
        self.assertIsInstance(state, dict)
        return cast(dict[str, object], state)

    def test_name_checked_as_typed(self) -> None:
        """A bad name is red and greys the button, saying why."""
        self.assertEqual(self.name_state()["text"], "vise")
        self.assertFalse(self.name_state()["red"])
        said: str = window_exposed.panel_copy_name("_vise")
        self.assertIn("greyed: A name may not start or end", said)
        self.assertTrue(self.name_state()["red"])
        self.assertIn("start or end", str(self.name_state()["tooltip"]))
        window_exposed.panel_copy_name("")
        self.assertTrue(self.name_state()["red"])
        window_exposed.panel_copy_name("Garage_Vise")
        self.assertFalse(self.name_state()["red"])

    def test_copy_shown_and_put_back(self) -> None:
        """Copied whole, renamed; the tree opens to it, highlighted,
        and is put back; [Undo] takes every file away."""
        window_exposed.panel_copy_name("Garage_Vise")
        tree = self.top.tree
        scroll: int = tree.verticalScrollBar().value()
        said: str = window_exposed.panel_button(COPY_PAGE)
        self.assertIn("Copied to tooling/Garage_Vise", said)
        top: Path = self.place / "tooling" / "Garage_Vise"
        self.assertTrue((top / "Garage_Vise.assembly.toml").is_file())

        # Shown: highlighted, the way to it open.
        self.assertTrue(tree.reveals.path)
        item = tree.item_at_path(Path(tree.reveals.path))
        self.assertIsNotNone(item)
        assert item is not None
        self.assertNotEqual(item.background(0).style(), Qt.BrushStyle.NoBrush)
        self.assertTrue(tree.reveals.opened)
        opened: list[str] = list(tree.reveals.opened)

        # Put back: no highlight, opened ones shut, scroll as before.
        tree.reveals.done()
        self.assertEqual(item.background(0).style(), Qt.BrushStyle.NoBrush)
        for path in opened:
            shut = tree.item_at_path(Path(path))
            assert shut is not None
            self.assertFalse(shut.isExpanded())
        self.assertEqual(tree.verticalScrollBar().value(), scroll)

        # Not copied twice, under any name: greyed, saying why (#D18).
        window_exposed.select(str(self.vise))
        window_exposed.panel_copy_name("other_vise")
        self.assertIn(
            {
                "label": COPY_PAGE,
                "enabled": False,
                "tooltip": "Your shop has this template already, as "
                "Garage_Vise",
            },
            cast(list[object], window_exposed.panel_state()["buttons"]),
        )

        # [Undo] takes the whole copy away.
        window_exposed.history_button("Undo")
        self.assertFalse(top.exists())

    def test_kind_copied_and_undone(self) -> None:
        """A kind's template comes with an empty `instances/`; [Undo]
        takes all of it away (#D18)."""
        window_exposed.select(str(SHIPPED_SHOP / "tools" / "drill"))
        window_exposed.panel_tab("Page")
        window_exposed.panel_copy_name("my_drill")
        window_exposed.panel_button(COPY_PAGE)
        top: Path = self.place / "tools" / "my_drill"
        self.assertTrue((top / "instances").is_dir())
        self.assertTrue((top / "my_drill.kind.toml").is_file())
        window_exposed.history_button("Undo")
        self.assertFalse(top.exists())

    def test_pressed_tree_kept(self) -> None:
        """A press in the tree while shown leaves it open."""
        window_exposed.panel_copy_name("Garage_Vise")
        window_exposed.panel_button(COPY_PAGE)
        tree = self.top.tree
        opened: list[str] = list(tree.reveals.opened)
        self.assertTrue(opened)
        tree.reveals.pressed = True
        tree.reveals.done()
        for path in opened:
            kept = tree.item_at_path(Path(path))
            assert kept is not None
            self.assertTrue(kept.isExpanded())


if __name__ == "__main__":
    unittest.main()
