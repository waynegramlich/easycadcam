"""Tests for `layeredtree.doc_tutorials`: tutorials made known (#c52)."""


# Its set-up is also in `layeredtree`'s `test_doc_tutorials`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import unittest
from pathlib import Path

from layeredtree import doc_tutorials, docs_html

from tests.scratch_dir import ScratchDirTest

# A tutorial teaching drills, with a recording comment.
LESSON: str = (
    "# Drilling\n\n* Click the drill. <!-- do: click -->\n\n"
    '<!-- recording\nformat = 2\nkinds = ["drill"]\n-->\n'
)


class TutorialTest(ScratchDirTest):
    """Kinds, the box, and the links."""

    def test_generated(self) -> None:
        """The box on the page, the kind page's link, the contents'
        mark."""
        self.write("README.md", "# Top\n")
        self.write("SCHEMA.toml", "[contents]\nenable = true\n")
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
