"""Tests of searching the pages from the GUI (`T.d~8` #S4)."""

import unittest
from pathlib import Path

from overlay_tree_gui import notes
from overlay_tree_gui.gui import window, window_exposed
from overlay_tree_gui.gui.app import App
from overlay_tree_gui.gui.page_find import count_text, next_span, prev_span
from overlay_tree_gui.notes import Note
from overlay_tree_gui.overrides import override
from overlay_tree_gui.settings import copies_home
from scraftcam.program.gui.shop_app import ShopApp
from scraftcam.program.shops import EXAMPLE_SHOP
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
        self.assertEqual(prev_span(spans, 7), (1, 3))
        self.assertIsNone(prev_span(spans, 1))


class SearchTest(unittest.TestCase):
    """The search field, the counts on the tree and [Next Hit]."""

    @override
    def setUp(self) -> None:
        """A window on the example shop."""
        self.top: window.Window = qt_app.example_window(self)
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
        # In tree order from where it starts (the Guide, shown at the
        # start, is the last top node, `T.d~8` #S7), wrapping round.
        order: list[str] = list(counts)
        start: int = order.index(nodes[0])
        self.assertEqual(nodes[: len(counts)], order[start:] + order[:start])
        self.assertEqual(nodes[-1], nodes[0])  # Wrapped.

        # Cleared: no counts, [Next Hit] greyed.
        window_exposed.search("")
        shown = self.top.tree.node_of(item)
        assert shown is not None
        self.assertEqual(item.text(0), self.top.tree.labelled(item, shown))
        self.assertFalse(self.top.buttons[window.NEXT_HIT].isEnabled())
        self.assertEqual(window_exposed.search("zzqqx")["counts"], {})

    def tab_count(self) -> int:
        """Return how many tabs the window has, the tree's too."""
        listed: list[dict[str, object]] = window_exposed.tabs()
        found: object = listed[0]["tabs"]
        assert isinstance(found, list)
        return len(found)

    def test_no_trail_of_tabs(self) -> None:
        """[Next] replaces the tab it opened, unless it was gone into;
        [Prev] goes back (`T.d~8` #e46, found on the tour)."""
        window_exposed.search("drill")
        before: int = self.tab_count()
        nodes: list[str] = []
        for _ in range(40):
            window_exposed.top_button(window.NEXT_HIT)
            node: str = str(window_exposed.search_hit()["node"])
            if not nodes or nodes[-1] != node:
                nodes.append(node)
            self.assertLessEqual(self.tab_count(), before + 1)
        self.assertGreater(len(nodes), 2)

        # Gone into: kept when [Next] moves on.
        kept: str = nodes[-1]
        self.top.panels[self.top.current].clicked.emit()
        while window_exposed.search_hit()["node"] == kept:
            window_exposed.top_button(window.NEXT_HIT)
        self.assertIsNotNone(self.top.model.tabs.find(kept))

        # [Prev] goes back: to the hit before, and from a page's first
        # hit to the last hit of the page before.
        here: dict[str, object] = window_exposed.search_hit()
        window_exposed.top_button(window.NEXT_HIT)
        last: dict[str, object] = window_exposed.search_hit()
        while window_exposed.search_hit()["node"] == last["node"]:
            last = window_exposed.search_hit()
            window_exposed.top_button(window.NEXT_HIT)
        window_exposed.top_button(window.PREV_HIT)
        self.assertEqual(window_exposed.search_hit(), last)
        self.assertNotEqual(here, {})


class NotedSearchTest(ScratchDirTest):
    """Notes' words are searched too (`T.d~8` #S5, #e14.1)."""

    def test_notes_counted(self) -> None:
        """A word only in a note counts for its page's node."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        model: App = ShopApp(EXAMPLE_SHOP / "shop.toml", None)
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
