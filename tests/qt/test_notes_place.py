"""Where the notes tree goes, asked at the first note (`T.d~8` #h52).

Run alone with `python3 -m unittest tests.qt.test_notes_place`.
"""

import unittest
from pathlib import Path

from overlay_tree_gui import books, notes
from overlay_tree_gui.gui import prompt, window, window_exposed
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.gui.note_bar import ELSEWHERE, NoteBar
from overlay_tree_gui.overrides import override
from overlay_tree_gui.settings import read_settings
from scraftcam.program.gui.shop_app import ShopApp
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class NotesPlaceTest(ScratchDirTest):
    """The first note asks where the notes go; the answer is kept."""

    @override
    def setUp(self) -> None:
        """A window on the Guide's basics page, its settings scratch."""
        super().setUp()
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(notes.use_notes, None)
        self.addCleanup(prompt.ANSWERS.clear)
        self.addCleanup(prompt.ASKED.clear)
        self.model: App = ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        self.model.settings = self.top / ".scraftcam" / "settings.toml"
        self.model.reload_tree()
        top: window.Window = window.Window(self.model)
        top.show()
        window_exposed.select(str(books.DOCS / "basics.md"))
        qt_app.process_events()

    def first_note(self) -> None:
        """Make a note on two words of the page."""
        shown: NoteBar = window_exposed.shown_notes(0)
        text: str = shown.browser.toPlainText()
        words: str = next(
            " ".join(line.split()[1:3])
            for line in text.splitlines()
            if len(line.split()) > 4
        )
        window_exposed.page_select(words)
        window_exposed.notes_press()

    def test_elsewhere(self) -> None:
        """Another directory chosen: the note and the setting there,
        and the next note asks nothing."""
        elsewhere: Path = self.top / "my_notes"
        prompt.ANSWERS.extend([ELSEWHERE, str(elsewhere)])
        self.first_note()
        self.assertTrue(any(elsewhere.rglob("*.md")))
        assert self.model.settings is not None
        self.assertEqual(read_settings(self.model.settings).notes, elsewhere)
        asked: int = len(prompt.ASKED)
        self.first_note()
        self.assertEqual(len(prompt.ASKED), asked)

    def test_unattended(self) -> None:
        """With no one there, the default, `~/scraftcam/notes/`."""
        self.first_note()
        default: Path = self.top / "scraftcam" / "notes"
        self.assertTrue(any(default.rglob("*.md")))
        assert self.model.settings is not None
        self.assertEqual(read_settings(self.model.settings).notes, default)


if __name__ == "__main__":
    unittest.main()
