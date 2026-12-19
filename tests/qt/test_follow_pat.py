"""Following Pat's shop and notes ([Add Source], `T.d~8` #S10).

Run alone with `python3 -m unittest
tests.qt.test_follow_pat`.
"""

import unittest
from pathlib import Path
from unittest import mock

from layeredtree import application, books, notes, sources
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import views, window, window_exposed
from layeredtree.gui.app import App
from layeredtree.layers import SOURCE_FILE
from layeredtree.overrides import override
from tests import qt_app
from tests.pat import NAME, NOTED_PAGE, ONLY_PAT


# Function `flat()`:
def flat(labels: object) -> list[str]:
    """Return every label of a tree's labels, depth first.

    Arguments:
    * `labels` (`object`): `TreeView.labels()`.

    Returns:
    * (`list[str]`): The labels.
    """
    if isinstance(labels, str):
        return [labels]
    found: list[str] = []
    if isinstance(labels, list):
        for each in labels:
            found.extend(flat(each))
    return found


class FollowPatTest(unittest.TestCase):
    """The example follows Pat's tree and Pat's notes, then stops."""

    @override
    def setUp(self) -> None:
        """The example tree, its settings and sources scratch, and Pat."""
        self.place: Path
        self.top: window.Window
        self.shop: Path
        self.notes: Path
        self.place, self.top, self.shop, self.notes = qt_app.pat_tree(self)
        self.model: App = self.top.model

    def test_follow_and_stop(self) -> None:
        """Pat's shop: its items mixed into Garage, marked "(Pat)"; Pat's
        notes: a "Pat" box, Pat's notes in the page; [Remove Source]
        stops both."""
        self.model.add_source(self.place, "", str(self.shop), "directory")
        listed: list[sources.Source] = sources.read_sources(self.place)
        self.assertEqual([each.name for each in listed], [NAME])
        self.assertEqual(listed[0].kind, "directory")
        self.top.redraw()
        labels: list[str] = flat(self.top.tree.labels())
        self.assertIn(NAME, window_exposed.top_boxes(self.top.tree))
        special: Path = next(self.shop.rglob(f"{ONLY_PAT}.md"))
        cached: list[Path] = list(
            self.model.sources_directory.rglob(special.name)
        )
        self.assertEqual(len(cached), 1)
        self.assertIsNotNone(self.top.item_at(cached[0].resolve()))

        # Pat's notes, followed without a shop's list (#h80).
        self.model.add_source(None, "", str(self.notes), "directory")
        self.assertIn(NAME, [name for name, _ in notes.FOLLOWED])
        self.assertEqual(sources.read_sources(self.place), listed)
        window_exposed.select(str(books.DOCS / Path(NOTED_PAGE).name))
        shown = window_exposed.shown_notes(0)
        self.assertIn(NAME, window_exposed.top_boxes(self.top.tree))
        self.assertIn(f"Note ({NAME}):", shown.browser.toPlainText())

        # Stopped: out of both lists, gone from the tree and the page.
        for path in (self.shop, self.notes):
            self.model.remove_source(str(path.resolve()))
        self.assertEqual(sources.read_sources(self.place), [])
        self.assertNotIn(NAME, [name for name, _ in notes.FOLLOWED])
        self.top.redraw()
        labels = flat(self.top.tree.labels())
        self.assertFalse(any(label.endswith(f"({NAME})") for label in labels))

    def test_source_buttons(self) -> None:
        """Pat's shop's root: [Update Source] fetches it again, Pat's
        change seen; [Remove Source] stops following it (`T.t~5`
        #S4)."""
        # The buttons go by where sources are kept: the scratch one.
        self.enterContext(
            mock.patch.object(
                views, "SOURCES_DIRECTORY", self.model.sources_directory
            )
        )
        self.model.add_source(self.place, "", str(self.shop), "directory")
        self.top.redraw()
        cache: Path = next(iter(self.model.source_urls))
        root: str = str(cache / application.current().root_file())
        special: Path = next(self.shop.rglob(f"{ONLY_PAT}.md"))
        special.write_text("# Changed by Pat\n", encoding="utf-8")
        window_exposed.select(root)
        window_exposed.panel_button("Update Source")
        cached: Path = next(cache.rglob(special.name))
        self.assertEqual(
            cached.read_text(encoding="utf-8"), "# Changed by Pat\n"
        )
        # Only on the source's root, not its items.
        window_exposed.select(str(cached.resolve()))
        with self.assertRaisesRegex(ExposedError, "no button `Remove"):
            window_exposed.panel_button("Remove Source")
        window_exposed.select(root)
        window_exposed.panel_button("Remove Source")
        self.assertEqual(sources.read_sources(self.place), [])

    def test_no_layer(self) -> None:
        """A directory with no shop and no `_layer.toml` is refused."""
        empty: Path = self.place.parent / "empty"
        empty.mkdir()
        with self.assertRaises(sources.SourcesError):
            self.model.add_source(self.place, "", str(empty), "directory")

    def test_sources_below(self) -> None:
        """A directory holding sources, not one, names them, up to
        three levels down (`T.was~7` #w74)."""
        holder: Path = self.place.parent / "holder"
        deep: Path = holder / "a" / "b" / "c" / "d"
        deep.mkdir(parents=True)
        for each in (holder / "a" / "b", deep):
            (each / SOURCE_FILE).write_text(
                'format = "1.0"\nflavor = "notes"\n', encoding="utf-8"
            )
        with self.assertRaises(sources.SourcesError) as caught:
            self.model.add_source(None, "", str(holder), "directory")
        said: str = str(caught.exception)
        self.assertIn(f"sources below it: {holder / 'a' / 'b'}", said)
        self.assertNotIn("/d", said)


if __name__ == "__main__":
    unittest.main()
