"""Tests for `scraftcam.doc_contents`: tables of contents (#c67)."""

import unittest
from pathlib import Path

from scraftcam import doc_contents
from tests.scratch_dir import ScratchDirTest

START: str = doc_contents.START
END: str = doc_contents.END


class ContentsTest(ScratchDirTest):
    """A scratch tree's `README.md` lists."""

    def setUp(self) -> None:
        """Make a scratch tree, removed after each test."""
        super().setUp()
        self.write("README.md", "# Top\n\nText.\n")
        self.write("b.md", "# B\n")
        self.write("a.md", "# A\n")
        self.write("tools/README.md", "# Tools\n")
        self.write("tools/one.md", "# One\n")
        self.write("tools/drills/README.md", "# Drills\n")
        self.write("tools/drills/two.md", "# Two\n")
        self.write("tools/drills/three.md", "# Three\n")
        self.write("tools/mills/README.md", "# Mills\n")
        self.write("tools/mills/deep/README.md", "# Deep\n")
        self.write("tools/mills/deep/four.md", "# Four\n")
        self.write("tools/pictures/drill.svg", "<svg/>\n")

    def contents(self, name: str, text: str) -> tuple[str, str]:
        """Return `with_contents()` for a scratch `README.md`."""
        return doc_contents.with_contents(self.top / name, text)

    def test_inserted_after_title(self) -> None:
        """Two levels, sizes counted below, after the title."""
        text: str
        problem: str
        text, problem = self.contents("README.md", "# Top\n\nText.\n")
        self.assertEqual(problem, "")
        self.assertEqual(
            text.splitlines(),
            [
                "# Top",
                "",
                START,
                "",
                "* [Tools](tools/README.md) (3 sections, 4 pages)",
                "  * [Drills](tools/drills/README.md) (2 pages)",
                "  * [Mills](tools/mills/README.md) (1 section, 1 page)",
                "  * [One](tools/one.md)",
                "* [A](a.md)",
                "* [B](b.md)",
                "",
                END,
                "",
                "Text.",
            ],
        )

    def test_made_again_in_place(self) -> None:
        """An old list is replaced where it is; nothing to list
        leaves the comments empty, and a page with none alone."""
        old: str = f"# Mills\n\nIntro.\n\n{START}\n* [Gone](gone.md)\n{END}\n"
        text: str
        problem: str
        text, problem = self.contents("tools/mills/README.md", old)
        self.assertEqual(problem, "")
        self.assertIn(f"{START}\n\n* [Deep](deep/README.md) (1 page)\n", text)
        self.assertTrue(text.startswith("# Mills\n\nIntro.\n\n"))
        self.assertEqual(self.contents("tools/mills/README.md", text)[0], text)
        empty: Path = self.write("empty/README.md", "# Empty\n")
        self.assertEqual(
            doc_contents.with_contents(empty, "# Empty\n"), ("# Empty\n", "")
        )
        self.assertEqual(
            doc_contents.with_contents(
                empty, f"# E\n{START}\n* [X](x.md)\n{END}\n"
            ),
            (f"# E\n{START}\n{END}\n", ""),
        )

    def test_refused(self) -> None:
        """A list edited by hand, or broken comments, is refused."""
        cases: dict[str, str] = {
            f"# T\n{START}\n* [A](a.md) is good\n{END}\n": "edited by hand",
            f"# T\n{START}\nA note.\n{END}\n": "edited by hand",
            f"# T\n{START}\n": "not one pair",
            f"# T\n{END}\n{START}\n": "not one pair",
            f"# T\n{START}\n{END}\n{START}\n{END}\n": "not one pair",
        }
        old: str
        why: str
        for old, why in cases.items():
            text: str
            problem: str
            text, problem = self.contents("README.md", old)
            self.assertIn(why, problem, old)
            self.assertEqual(text, old)


if __name__ == "__main__":
    unittest.main()
