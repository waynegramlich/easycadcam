"""Tests of how notes name their pages (`T.d~8` #e52, #e53).

Run alone with `python3 -m unittest tests.fast.test_note_paths`: a
note names its page by its place in the tree, the same for the
user's copy and the package's own, and its heading is the words it
is on, linking that place.
"""

import unittest
from pathlib import Path

from scraftcam.program import notes
from scraftcam.program.notes import Note
from tests.scratch_dir import ScratchDirTest


class NotePathsTest(ScratchDirTest):
    """A scratch home and a scratch package, each with the same page."""

    def setUp(self) -> None:
        """Write `docs/basics.md` and the library's tools page in both
        roots."""
        super().setUp()
        self.home: Path = self.top / "home" / "scraftcam"
        self.package: Path = self.top / "package"
        for root, library in (
            (self.home, "library"),
            (self.package, "example_shop"),
        ):
            self.write(f"{root.relative_to(self.top)}/docs/basics.md", "# B\n")
            self.write(
                f"{root.relative_to(self.top)}/{library}/tools/README.md",
                "# Tools\n",
            )

    def key(self, page: Path) -> str:
        """Return a page's name in a note.

        Arguments:
        * `page` (`Path`): The page.

        Returns:
        * (`str`): Its name.
        """
        return notes.page_key(page, self.home, self.package)

    def test_same_name_either_root(self) -> None:
        """A copy and the package's own page have one name; the
        library is `library/` in both; outside, a path stays whole."""
        self.assertEqual(
            self.key(self.home / "docs/basics.md"), "docs/basics.md"
        )
        self.assertEqual(
            self.key(self.package / "docs/basics.md"), "docs/basics.md"
        )
        self.assertEqual(
            self.key(self.package / "example_shop/tools/README.md"),
            "library/tools/README.md",
        )
        outside: Path = self.write("elsewhere.md", "# E\n")
        self.assertEqual(self.key(outside), outside.resolve().as_posix())
        self.assertEqual(
            notes.page_paths(
                "library/tools/README.md", self.home, self.package
            ),
            [
                self.home / "library/tools/README.md",
                self.package / "example_shop/tools/README.md",
            ],
        )

    def test_heading_is_the_words(self) -> None:
        """The heading shows the words, `]` escaped, linking the page;
        it reads back the same."""
        note: Note = Note("docs/basics.md", "B", "", "a [b] c", "", "Mine.")
        text: str = notes.notes_text([note])
        self.assertIn("## [a [b\\] c](docs/basics.md)", text)
        self.assertEqual(notes.parse_notes(text), [note])

    def test_older_notes_rewritten(self) -> None:
        """At start, an older note's whole path becomes its place in
        the tree, and its heading its words."""
        page: Path = (self.home / "docs/basics.md").resolve()
        file: Path = notes.notes_file(self.home)
        file.write_text(
            f"# Notes\n\n## [{page}]({page})\n\n"
            '<!-- note {"heading": "B", "before": "", "words": "B", '
            '"after": ""} -->\n\nOld.\n',
            encoding="utf-8",
            newline="\n",
        )
        notes.refind_notes(self.home)
        self.assertEqual(notes.read_notes(file)[0].page, "docs/basics.md")
        self.assertIn(
            "## [B](docs/basics.md)", file.read_text(encoding="utf-8")
        )


if __name__ == "__main__":
    unittest.main()
