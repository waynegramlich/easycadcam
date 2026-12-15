"""Tests of HTML comments taken out of a page before Qt shows it
(`layeredtree.md_comments`, `T.ge~4` #s29)."""

import unittest

# The example's identity, which `packages` needs, before the module.
import layeredtree.example  # noqa: F401  # pylint: disable=unused-import
from layeredtree.md_comments import no_comments


class NoCommentsTest(unittest.TestCase):
    """Qt's Markdown reader drops only a comment's first line."""

    def test_multi_line(self) -> None:
        """A comment over several lines goes, its lines left blank,
        so that every other line keeps its number."""
        page: str = "# T\n\n<!-- one\ntwo\n-->\n\nText.\n"
        self.assertEqual(no_comments(page), "# T\n\n\n\n\n\nText.\n")

    def test_blank_inside_and_at_top(self) -> None:
        """A comment holding a blank line, or first on the page."""
        page: str = "<!-- one\n\ntwo -->\n# T\n"
        self.assertEqual(no_comments(page), "\n\n\n# T\n")

    def test_one_line(self) -> None:
        """A comment on one line goes too."""
        self.assertEqual(no_comments("A.\n\n<!-- x -->\n"), "A.\n\n\n")

    def test_left_alone(self) -> None:
        """Comments in fenced or indented code, or in a paragraph, and
        other HTML stay as written; a page with none is unchanged."""
        page: str = (
            "```\n<!-- in code\n-->\n```\n\n"
            "    <!-- indented -->\n\n"
            "Words <!-- inline --> more.\n\n"
            "<div>\nraw\n</div>\n"
        )
        self.assertEqual(no_comments(page), page)
        self.assertEqual(no_comments("# T\n\nText.\n"), "# T\n\nText.\n")


if __name__ == "__main__":
    unittest.main()
