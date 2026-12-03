"""Tests of searching the pages from the GUI (`T.d~8` #S4)."""

import unittest
from pathlib import Path

from scraftcam import notes
from scraftcam.gui import window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.page_find import count_text, next_span
from scraftcam.notes import Note
from scraftcam.page_copies import copies_home
from scraftcam.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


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


class SearchTest(unittest.TestCase):
    """The search field, the counts on the tree and [Next Hit]."""

    def setUp(self) -> None:
        """A window on the example shop."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.top: window.Window = window.Window(
            App(EXAMPLE_SHOP / "shop.toml", None)
        )
        self.top.show()
        qt_app.process_events()

    def test_search(self) -> None:
        """Hits counted per node, each page once; [Next Hit] goes
        through them in tree order, wrapping; cleared, it is greyed."""
        found: dict[str, object] = window_exposed.search("drill")
        counts: object = found["counts"]
        assert isinstance(counts, dict)
        self.assertGreater(len(counts), 1)
        self.assertIn(" in ", str(found["count"]))
        self.assertTrue(self.top.buttons[window.NEXT_HIT].isEnabled())

        # A count after a label.
        first: str = next(iter(counts))
        item = self.top.tree.nodes_item(first)
        assert item is not None
        self.assertTrue(item.text(0).endswith(")"))

        # Every hit is the word, and the pages come in tree order.
        nodes: list[str] = []
        for _ in range(sum(counts.values()) + 1):
            self.top.buttons[window.NEXT_HIT].click()
            hit: dict[str, object] = window_exposed.search_hit()
            self.assertEqual(str(hit["text"]).lower(), "drill")
            if not nodes or nodes[-1] != hit["node"]:
                nodes.append(str(hit["node"]))
        self.assertEqual(nodes[: len(counts)], list(counts))
        self.assertEqual(nodes[-1], nodes[0])  # Wrapped.

        # Cleared: no counts, [Next Hit] greyed.
        window_exposed.search("")
        self.assertFalse(item.text(0).endswith(")"))
        self.assertFalse(self.top.buttons[window.NEXT_HIT].isEnabled())
        self.assertEqual(window_exposed.search("zzqqx")["counts"], {})


class NotedSearchTest(ScratchDirTest):
    """Notes' words are searched too (`T.d~8` #S5, #e14.1)."""

    def test_notes_counted(self) -> None:
        """A word only in a note counts for its page's node."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        model.settings = self.top / ".scraftcam" / "settings.toml"
        top: window.Window = window.Window(model)
        home: Path = copies_home(model.settings)
        page: Path = EXAMPLE_SHOP / "tools" / "README.md"
        notes.add_note(
            notes.notes_file(home),
            Note(notes.page_key(page, home), "", "", "Tools", "", "Qwzzy!"),
        )
        found: dict[str, object] = window_exposed.search("qwzzy")
        counts: object = found["counts"]
        assert isinstance(counts, dict)
        self.assertEqual(list(counts.values()), [1])
        node: str = next(iter(counts))
        self.assertIn("tools", node)
        self.assertTrue(top.buttons[window.NEXT_HIT].isEnabled())


if __name__ == "__main__":
    unittest.main()
