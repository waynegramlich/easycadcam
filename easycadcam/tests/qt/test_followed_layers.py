"""Followed notes layers in the page viewer (`T.d~8` #S8).

Run alone with `python3 -m unittest tests.qt.test_followed_layers`.
"""

from pathlib import Path

from layeredtree import books, notes
from layeredtree.gui import window, window_exposed
from layeredtree.gui.app import App
from layeredtree.gui.note_bar import NoteBar, layer_color
from layeredtree.notes import Note
from layeredtree.overrides import override
from layeredtree.workspace import read_workspace

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class FollowedLayersTest(ScratchDirTest):
    """The package's notes, followed as "easycadcam", on basics.md."""

    @override
    def setUp(self) -> None:
        """A window on the Guide's basics page, its settings scratch."""
        super().setUp()
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(notes.use_notes, None)
        self.model: App = ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        self.model.workspace = (
            self.top / ".easycadcam" / "workspaces" / "default.toml"
        )
        self.model.reload_tree()
        top: window.Window = window.Window(self.model)
        top.show()
        window_exposed.select(str(books.DOCS / "basics.md"))
        qt_app.process_events()

    def test_shown_and_turned_off(self) -> None:
        """Its notes show, labelled with its name; its box turns them
        off, kept in the settings; on again, they come back."""
        text: str = window_exposed.shown_notes(0).browser.toPlainText()
        self.assertIn("Note (easycadcam):", text)
        shown: dict[str, object] = window_exposed.source_switch(
            "easycadcam", False
        )
        layers: object = shown["sources"]
        assert isinstance(layers, dict)
        self.assertFalse(layers["easycadcam"])
        self.assertTrue(layers["mine"])
        self.assertNotIn("Note (easycadcam):", str(shown["text"]))
        settings: Path | None = self.model.workspace
        assert settings is not None
        self.assertEqual(
            read_workspace(settings).hidden_layers,
            ("Important", "Internal", "Other", "easycadcam"),
        )
        shown = window_exposed.source_switch("easycadcam", True)
        self.assertIn("Note (easycadcam):", str(shown["text"]))

    def test_words_held_by_one_s_own(self) -> None:
        """One's own note on words a followed note holds: both shown,
        one's own first; the words underlined in the layer's colour
        (#h43, #h44)."""
        tree: Path = notes.notes_file(self.top / "easycadcam")
        notes.write_notes(
            tree,
            [
                Note(
                    "guide/basics.md",
                    "easycadcam Basics",
                    "",
                    "typical web browser",
                    "",
                    "Mine.",
                )
            ],
        )
        shown: NoteBar = window_exposed.shown_notes(0)
        shown.reload_page()
        text: str = shown.browser.toPlainText()
        self.assertIn("Note: Mine.", text)
        self.assertIn("Note (easycadcam):", text)
        self.assertLess(
            text.index("Note: Mine."), text.index("Note (easycadcam):")
        )
        underlines: list[str] = [
            mark.format.underlineColor().name()
            for mark in shown.browser.extraSelections()
            if mark.format.fontUnderline()
            or mark.format.underlineStyle()
            != mark.format.underlineStyle().NoUnderline
        ]
        self.assertIn(layer_color("easycadcam"), underlines)
