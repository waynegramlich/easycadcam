"""Tests of notes shown in their page, never written into it
(`T.d~8` #e55).

Run alone with `python3 -m unittest tests.fast.test_inline_notes`.
"""

import unittest

from scraftcam.program.notes import DETACHED, Note, with_notes


# Function `note()`:
def note(words: str, text: str, before: str = "", after: str = "") -> Note:
    """Return a note on some words.

    Arguments:
    * `words` (`str`): The words.
    * `text` (`str`): The note.
    * `before` (`str`): Words before them.
    * `after` (`str`): Words after them.

    Returns:
    * (`Note`): The note.
    """
    return Note("page.md", "", before, words, after, text)


class InlineNotesTest(unittest.TestCase):
    """`with_notes()`: the Markdown the viewer is given."""

    def test_lamb(self) -> None:
        """The user's example: the words in bold italics, the note
        after the paragraph between horizontal lines (#e87a)."""
        self.assertEqual(
            with_notes(
                "Mary had a little lamb whose fleece\n"
                "    was white as snow.\n\nNext.\n",
                [note("little lamb", "Lambs are cute!")],
            ),
            "Mary had a ***little lamb*** whose fleece\n"
            "    was white as snow.\n\n***\n\nNote: Lambs are cute!\n\n"
            "***\n\nNext.\n",
        )

    def test_stacked(self) -> None:
        """Two notes on one paragraph stack in their words' order,
        one horizontal line between them."""
        self.assertEqual(
            with_notes(
                "A b c.\n",
                [note("c", "Two.\nMore."), note("A", "One.")],
            ),
            "***A*** b ***c***.\n\n***\n\nNote: One.\n\n***\n\n"
            "Note: Two.\nMore.\n\n***\n",
        )

    def test_in_a_list_item(self) -> None:
        """Inside an item the lines and note take the item's indent,
        so that a list under it stays in the item (#e85)."""
        self.assertEqual(
            with_notes(
                "* Buttons.\n* A green tab:\n  * this is named.\n",
                [note("A green tab", "Green!")],
            ),
            "* Buttons.\n* ***A green tab***:\n\n  ***\n\n"
            "  Note: Green!\n\n  ***\n\n  * this is named.\n",
        )

    def test_heading_table_code_and_detached(self) -> None:
        """A heading's note follows it, a table's the table; words
        only in code, or gone, are listed at the end, never dropped;
        the best place wins."""
        shown: str = with_notes(
            "# Little lamb\n\n```\ncode words\n```\n",
            [note("Little lamb", "H."), note("code words", "C.")],
        )
        self.assertIn("# ***Little lamb***\n\n***\n\nNote: H.\n", shown)
        self.assertIn(f"## {DETACHED}\n\n- ***code words***: C.", shown)
        self.assertEqual(
            with_notes("| a |\n|---|\n| x |\n| y |\n", [note("x", "T.")]),
            "| a |\n|---|\n| ***x*** |\n| y |\n\n***\n\nNote: T.\n\n***\n",
        )
        self.assertEqual(
            with_notes(
                "A cat sat.  The cat ran.\n",
                [note("cat", "Second.", before="The", after="ran.")],
            ),
            "A cat sat.  The ***cat*** ran.\n\n***\n\nNote: Second.\n\n***\n",
        )


if __name__ == "__main__":
    unittest.main()
