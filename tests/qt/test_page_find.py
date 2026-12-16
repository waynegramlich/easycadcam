"""Tests of searching the pages from the GUI (`T.d~8` #S4)."""

import unittest

from layeredtree.gui.page_find import count_text, next_span, prev_span


class CountTest(unittest.TestCase):
    """The words after a label, and stepping through a page's hits."""

    def test_count_text(self) -> None:
        """Own hits, those under a closed node, both, or none."""
        self.assertEqual(count_text(3, 0), "  (3)")
        self.assertEqual(count_text(3, 5), "  (3 +5)")
        self.assertEqual(count_text(0, 5), "  (+5)")
        self.assertEqual(count_text(0, 0), "")

    def test_next_span(self) -> None:
        """The first hit after the one selected; none past the last."""
        spans: list[tuple[int, int]] = [(1, 3), (7, 9)]
        self.assertEqual(next_span(spans, -1), (1, 3))
        self.assertEqual(next_span(spans, 1), (7, 9))
        self.assertIsNone(next_span(spans, 7))
        self.assertEqual(prev_span(spans, 7), (1, 3))
        self.assertIsNone(prev_span(spans, 1))


if __name__ == "__main__":
    unittest.main()
