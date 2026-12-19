"""Where the notes tree goes, asked at the first note (`T.d~8` #h52).

Run alone with `python3 -m unittest tests.qt.test_notes_place`.
"""

import unittest
from pathlib import Path

from layeredtree import books, identity, notes
from layeredtree.example import TREE
from layeredtree.gui import prompt, window, window_exposed
from layeredtree.gui.app import App
from layeredtree.gui.note_bar import ELSEWHERE, NoteBar
from layeredtree.overrides import override
from layeredtree.workspace import read_workspace
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class NotesPlaceTest(ScratchDirTest):
    """The first note asks where the notes go; the answer is kept."""

    @override
    def setUp(self) -> None:
        """A window on the example guide's page, its settings scratch."""
        super().setUp()
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(notes.use_notes, None)
        self.addCleanup(prompt.ANSWERS.clear)
        self.addCleanup(prompt.ASKED.clear)
        self.model: App = App(TREE / "tree.toml", None)
        self.model.workspace = (
            self.top
            / f".{identity.current().name}"
            / "workspaces"
            / "default.toml"
        )
        self.model.reload_tree()
        top: window.Window = window.Window(self.model)
        top.show()
        window_exposed.select(str(books.DOCS / "using_the_tree.md"))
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
        assert self.model.workspace is not None
        self.assertEqual(read_workspace(self.model.workspace).notes, elsewhere)
        asked: int = len(prompt.ASKED)
        self.first_note()
        self.assertEqual(len(prompt.ASKED), asked)

    def test_unattended(self) -> None:
        """With no one there, the default, `~/NAME/notes/`."""
        self.first_note()
        default: Path = self.top / identity.current().name / "notes"
        self.assertTrue(any(default.rglob("*.md")))
        assert self.model.workspace is not None
        self.assertEqual(read_workspace(self.model.workspace).notes, default)


if __name__ == "__main__":
    unittest.main()
