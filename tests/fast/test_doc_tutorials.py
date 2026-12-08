"""Tests for `overlay_tree_gui.doc_tutorials`: tutorials made known (#c52)."""

import unittest
from pathlib import Path

from overlay_tree_gui import doc_tutorials
from scraftcam.program import docs_html
from tests.scratch_dir import ScratchDirTest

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

    def test_generated(self) -> None:
        """The box on the page, the kind page's link, the contents'
        mark."""
        self.write("README.md", "# Top\n")
        self.write("lessons/README.md", "# Lessons\n")
        self.write("lessons/drilling.steps.md", LESSON)
        self.write("example_shop/README.md", "# The Shop\n")
        self.write("example_shop/tools/README.md", "# Tools\n")
        self.write("example_shop/tools/drill/README.md", "# Drills\n")
        files: dict[Path, str] = docs_html.generate(self.top).files
        self.assertIn(
            doc_tutorials.BOX, files[self.top / "lessons/drilling.steps.md"]
        )
        self.assertIn(
            "Tutorials:\n\n* [Drilling](../../../lessons/drilling.steps.md)",
            files[self.top / "example_shop/tools/drill/README.md"],
        )
        self.assertIn(
            "* [Drilling](drilling.steps.md) (tutorial)",
            files[self.top / "lessons/README.md"],
        )


if __name__ == "__main__":
    unittest.main()
