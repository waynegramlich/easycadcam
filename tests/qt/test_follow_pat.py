"""Following Pat's shop and notes ([Add Source], `T.d~8` #S10).

Run alone with `python3 -m unittest tests.qt.test_follow_pat`.
"""

import unittest
from pathlib import Path

from scraftcam.program import books, notes, sources
from scraftcam.program.gui import window, window_exposed
from scraftcam.program.gui.app import App
from scraftcam.program.make_pat import NAME, ONLY_PAT, make_pat
from tests import qt_app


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
    """Garage follows Pat's shop and Pat's notes, then stops."""

    def setUp(self) -> None:
        """Garage, its settings and sources scratch, and Pat."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.addCleanup(notes.use_notes, None)
        home: Path = self.place.parent
        self.model: App = self.top.model
        self.model.settings = home / ".scraftcam" / "settings.toml"
        self.model.sources_directory = home / "sources"
        self.shop: Path
        self.notes: Path
        self.shop, self.notes = make_pat(home / "pat")
        self.model.reload_tree()
        self.top.redraw()

    def test_follow_and_stop(self) -> None:
        """Pat's shop: its items in Browsing, marked "(Pat)"; Pat's
        notes: a "Pat" box, Pat's notes in the page; [Remove Source]
        stops both."""
        self.model.add_source(self.place, "", str(self.shop), "directory")
        listed: list[sources.Source] = sources.read_sources(self.place)
        self.assertEqual([each.name for each in listed], [NAME])
        self.assertEqual(listed[0].kind, "directory")
        window_exposed.top_button("Browse")
        labels: list[str] = flat(window_exposed.browsing()["tree"])
        self.assertTrue(any(label.endswith(f"({NAME})") for label in labels))
        view = self.top.browse_view
        assert view is not None
        special: Path = next(self.shop.rglob(f"{ONLY_PAT}.toml"))
        cached: list[Path] = list(
            self.model.sources_directory.rglob(special.name)
        )
        self.assertEqual(len(cached), 1)
        self.assertIsNotNone(view.tree.item_at_path(cached[0].resolve()))

        # Pat's notes, followed without a shop's list (#h80).
        self.model.add_source(None, "", str(self.notes), "directory")
        self.assertIn(NAME, [name for name, _ in notes.FOLLOWED])
        self.assertEqual(sources.read_sources(self.place), listed)
        window_exposed.select(str(books.DOCS / "basics.md"))
        shown = window_exposed.shown_notes(0)
        self.assertIn(NAME, shown.layer_boxes)
        self.assertIn(f"Note ({NAME}):", shown.browser.toPlainText())

        # Stopped: out of both lists, gone from Browsing and the page.
        for path in (self.shop, self.notes):
            self.model.remove_source(str(path.resolve()))
        self.assertEqual(sources.read_sources(self.place), [])
        self.assertNotIn(NAME, [name for name, _ in notes.FOLLOWED])
        labels = flat(window_exposed.browsing()["tree"])
        self.assertFalse(any(label.endswith(f"({NAME})") for label in labels))

    def test_no_layer(self) -> None:
        """A directory with no shop and no `_layer.toml` is refused."""
        empty: Path = self.place.parent / "empty"
        empty.mkdir()
        with self.assertRaises(sources.SourcesError):
            self.model.add_source(self.place, "", str(empty), "directory")


if __name__ == "__main__":
    unittest.main()
