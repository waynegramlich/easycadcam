"""Followed notes layers in the page viewer (`T.d~8` #S8).

Run alone with `python3 -m unittest tests.qt.test_followed_layers`.
"""

from pathlib import Path

from scraftcam.program import books, notes
from scraftcam.program.gui import window, window_exposed
from scraftcam.program.gui.app import App
from scraftcam.program.settings import read_settings
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class FollowedLayersTest(ScratchDirTest):
    """The package's notes, followed as "scraftcam", on basics.md."""

    def setUp(self) -> None:
        """A window on the Guide's basics page, its settings scratch."""
        super().setUp()
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(notes.use_notes, None)
        self.model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        self.model.settings = self.top / ".scraftcam" / "settings.toml"
        self.model.reload_tree()
        top: window.Window = window.Window(self.model)
        top.show()
        window_exposed.select(str(books.DOCS / "basics.md"))
        qt_app.process_events()

    def test_shown_and_turned_off(self) -> None:
        """Its notes show, labelled with its name; its box turns them
        off, kept in the settings; on again, they come back."""
        text: str = window_exposed.shown_notes(0).browser.toPlainText()
        self.assertIn("Note (scraftcam):", text)
        shown: dict[str, object] = window_exposed.notes_layer(
            "scraftcam", False
        )
        self.assertEqual(shown["layers"], {"scraftcam": False})
        self.assertNotIn("Note (scraftcam):", str(shown["text"]))
        settings: Path | None = self.model.settings
        assert settings is not None
        self.assertEqual(read_settings(settings).hidden_notes, ("scraftcam",))
        shown = window_exposed.notes_layer("scraftcam", True)
        self.assertIn("Note (scraftcam):", str(shown["text"]))
