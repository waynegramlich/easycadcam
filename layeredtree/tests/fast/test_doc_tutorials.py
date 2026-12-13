"""Tests for `layeredtree.doc_tutorials`: tutorials made known (#c52)."""

import unittest

from layeredtree import doc_tutorials
from layeredtree.tests.scratch_dir import ScratchDirTest

# A tutorial teaching drills, with a recording comment.
LESSON: str = (
    "# Drilling\n\n* Click the drill. <!-- do: click -->\n\n"
    '<!-- recording\nformat = 2\nkinds = ["drill"]\n-->\n'
)


class TutorialTest(ScratchDirTest):
    """Kinds, the box, and the links."""

    def test_kinds(self) -> None:
        """The last recording comment's `kinds`; none when bad."""
        self.assertEqual(doc_tutorials.declared_kinds(LESSON), ["drill"])
        older: str = '<!-- recording\nkinds = ["end_mill"]\n-->\n' + LESSON
        self.assertEqual(doc_tutorials.declared_kinds(older), ["drill"])
        for text in (
            "# X\n",
            "<!-- recording\nkinds = [\n-->",
            ('<!-- recording\nkinds = "drill"\n-->'),
        ):
            self.assertEqual(doc_tutorials.declared_kinds(text), [], text)

    def test_box(self) -> None:
        """After the title, made again in place, never twice."""
        boxed: str = doc_tutorials.with_box(LESSON)
        self.assertTrue(
            boxed.startswith(f"# Drilling\n\n{doc_tutorials.START}\n> ")
        )
        self.assertEqual(doc_tutorials.with_box(boxed), boxed)
        old: str = boxed.replace(doc_tutorials.BOX, "> Old words.")
        self.assertEqual(doc_tutorials.with_box(old), boxed)


if __name__ == "__main__":
    unittest.main()
