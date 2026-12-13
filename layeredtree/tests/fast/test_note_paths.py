"""Tests of how notes name their pages (`T.d~8` #h45, #h69).

Run alone with `python3 -m unittest layeredtree.tests.fast.test_note_paths`: a
note names its page by its path in the notes tree, `guide/...` for
the Guide's pages and `shop/...` for a shop's, relative to the
shop's root, so that every shop holding the page shares its notes.
"""

import unittest
from pathlib import Path

from layeredtree import notes
from layeredtree.notes import Note
from layeredtree.overrides import override
from layeredtree.tests.scratch_dir import ScratchDirTest


class NotePathsTest(ScratchDirTest):
    """A scratch Guide, two shops with the same page, and a home."""

    @override
    def setUp(self) -> None:
        """Write the Guide's `basics.md` and each shop's tools page."""
        super().setUp()
        self.home: Path = self.top / "home" / "easycadcam"
        self.guide: Path = self.top / "guide"
        self.write("guide/using_the_tree.md", "# B\n")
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

    def test_tree(self) -> None:
        """Each page's notes in the file at its key; emptied files go."""
        tree: Path = notes.notes_file(self.home)
        kept: list[Note] = [
            Note("guide/using_the_tree.md", "B", "", "B", "", "One."),
            Note("shop/tools/README.md", "Tools", "", "Tools", "", "Two."),
        ]
        notes.write_notes(tree, kept)
        self.assertTrue((tree / "guide/using_the_tree.md").is_file())
        self.assertTrue((tree / "shop/tools/README.md").is_file())
        self.assertEqual(notes.read_notes(tree), kept)
        notes.write_notes(tree, kept[:1])
        self.assertFalse((tree / "shop").exists())
        self.assertEqual(notes.read_notes(tree), kept[:1])


if __name__ == "__main__":
    unittest.main()
