"""Tests of notes shown in their page, never written into it
(`T.d~8` #e55).

Run alone with `python3 -m unittest tests.fast.test_inline_notes`.
"""

import unittest

from scraftcam.notes import DETACHED, Note, with_notes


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
        """The user's example: the words in bold italics and a colon,
        the note a list, a blank line, the rest of the line."""
        self.assertEqual(
            with_notes(
                "Mary had a little lamb whose fleece was white as snow.\n",
                [note("little lamb", "Lambs are cute!")],
            ),
            "Mary had a ***little lamb***:\n- Lambs are cute!\n\n"
            "whose fleece was white as snow.\n",
        )

    def test_in_a_list_item(self) -> None:
        """Inside an item the note's list nests, and the rest of the
        line keeps the item's indent; a note's lines stay together."""
        self.assertEqual(
            with_notes(
                "- Some standard buttons that are below.\n- Two.\n",
                [note("standard buttons", "Check.\nAgain.")],
            ),
            "- Some ***standard buttons***:\n  - Check.\n    Again.\n\n"
            "  that are below.\n- Two.\n",
        )

    def test_before_a_sublist(self) -> None:
        """The user's page (#e85): words ending an item, a colon after
        them, a list under; the note joins that list with its bullet,
        no blank line and no lone colon, so nothing after is moved."""
        self.assertEqual(
            with_notes(
                "* Buttons.\n* A green tab:\n  * this is named.\n"
                "  * Leaf nodes.\n",
                [note("A green tab", "Green!")],
            ),
            "* Buttons.\n* ***A green tab***:\n  * Green!\n"
            "  * this is named.\n  * Leaf nodes.\n",
        )

    def test_across_lines_and_ends(self) -> None:
        """Words across a line break are found; after words ending
        their line, the next line still starts after a blank line
        (else Markdown joins it to the note)."""
        self.assertEqual(
            with_notes("One two\nthree four.\n", [note("two three", "N.")]),
            "One ***two\nthree***:\n- N.\n\nfour.\n",
        )
        self.assertEqual(
            with_notes("End here\nNext.\n", [note("here", "N.")]),
            "End ***here***:\n- N.\n\nNext.\n",
        )

    def test_heading_code_and_detached(self) -> None:
        """A heading's note follows it; words only in code, or gone,
        are listed at the end, never dropped; the best place wins."""
        shown: str = with_notes(
            "# Little lamb\n\n```\ncode words\n```\n",
            [note("Little lamb", "H."), note("code words", "C.")],
        )
        self.assertIn("# Little lamb\n\n- ***Little lamb***: H.\n", shown)
        self.assertIn(f"## {DETACHED}\n\n- ***code words***: C.", shown)
        self.assertEqual(
            with_notes(
                "A cat sat.  The cat ran.\n",
                [note("cat", "Second.", before="The", after="ran.")],
            ),
            "A cat sat.  The ***cat***:\n- Second.\n\nran.\n",
        )


if __name__ == "__main__":
    unittest.main()
