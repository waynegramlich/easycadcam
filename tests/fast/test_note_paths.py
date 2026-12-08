"""Tests of how notes name their pages (`T.d~8` #h45, #h69).

Run alone with `python3 -m unittest tests.fast.test_note_paths`: a
note names its page by its path in the notes tree, `guide/...` for
the Guide's pages and `shop/...` for a shop's, relative to the
shop's root, so that every shop holding the page shares its notes.
"""

import unittest
from pathlib import Path

from overlay_tree_gui import notes
from overlay_tree_gui.notes import Note
from overlay_tree_gui.overrides import override
from tests.scratch_dir import ScratchDirTest


class NotePathsTest(ScratchDirTest):
    """A scratch Guide, two shops with the same page, and a home."""

    @override
    def setUp(self) -> None:
        """Write the Guide's `basics.md` and each shop's tools page."""
        super().setUp()
        self.home: Path = self.top / "home" / "scraftcam"
        self.guide: Path = self.top / "guide"
        self.write("guide/basics.md", "# B\n")
        for shop in ("garage", "work"):
            self.write(f"{shop}/shop.toml", 'name = "x"\n')
            self.write(f"{shop}/tools/README.md", "# Tools\n")
        notes.use_notes(
            self.home, shops=[self.top / "garage", self.top / "work"]
        )

    @override
    def tearDown(self) -> None:
        """Keep no notes after the test."""
        notes.use_notes(None)
        super().tearDown()

    def key(self, page: Path) -> str:
        """Return a page's name in a note.

        Arguments:
        * `page` (`Path`): The page.

        Returns:
        * (`str`): Its name.
        """
        return notes.page_key(page, self.home, self.guide)

    def test_keys(self) -> None:
        """The Guide's pages are `guide/...`; a page in a shop is under
        its layer's name, so two shops' notes are apart (`T.d~8`
        #j52); an older `shop/...` key still stands for every shop's;
        outside, a path stays whole."""
        self.assertEqual(self.key(self.guide / "basics.md"), "guide/basics.md")
        for shop in ("garage", "work"):
            key: str = self.key(self.top / shop / "tools/README.md")
            self.assertEqual(key, f"{shop}/tools/README.md")
            self.assertEqual(
                notes.page_paths(key, self.home, self.guide),
                [self.top / shop / "tools/README.md"],
            )
        outside: Path = self.write("elsewhere.md", "# E\n")
        self.assertEqual(self.key(outside), outside.resolve().as_posix())
        self.assertEqual(
            notes.page_paths("shop/tools/README.md", self.home, self.guide)[
                :2
            ],
            [
                self.top / "garage/tools/README.md",
                self.top / "work/tools/README.md",
            ],
        )
        self.assertEqual(
            notes.page_paths("guide/basics.md", self.home, self.guide),
            [self.guide / "basics.md"],
        )

    def test_heading_is_the_words(self) -> None:
        """The heading shows the words, `]` escaped, linking the page;
        it reads back the same."""
        note: Note = Note("guide/basics.md", "B", "", "a [b] c", "", "Mine.")
        text: str = notes.notes_text([note])
        self.assertIn("## [a [b\\] c](guide/basics.md)", text)
        self.assertEqual(notes.parse_notes(text), [note])

    def test_tree(self) -> None:
        """Each page's notes in the file at its key; emptied files go."""
        tree: Path = notes.notes_file(self.home)
        kept: list[Note] = [
            Note("guide/basics.md", "B", "", "B", "", "One."),
            Note("shop/tools/README.md", "Tools", "", "Tools", "", "Two."),
        ]
        notes.write_notes(tree, kept)
        self.assertTrue((tree / "guide/basics.md").is_file())
        self.assertTrue((tree / "shop/tools/README.md").is_file())
        self.assertEqual(notes.read_notes(tree), kept)
        notes.write_notes(tree, kept[:1])
        self.assertFalse((tree / "shop").exists())
        self.assertEqual(notes.read_notes(tree), kept[:1])


if __name__ == "__main__":
    unittest.main()
