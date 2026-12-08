"""Tests of notes on whole nodes and the "Internal" layer (`T.d~8`
#S2, #i18, #i19, #i22)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui import books, notes
from overlay_tree_gui.layers import Layer, LayerKind, package_layers
from overlay_tree_gui.notes import Note
from overlay_tree_gui.overlay.checks import check_layers
from overlay_tree_gui.overrides import override
from scraftcam.program.shop_checks import CHECKS

# A page key, and a node note on it.
PAGE: str = "guide/basics.md"


def node_note(text: str) -> Note:
    """Return a node note on `PAGE`."""
    return Note(PAGE, "", "", "", "", text, node=True)


class NodeNotesTest(unittest.TestCase):
    """Node notes kept, ordered, numbered and shown."""

    def test_round_trip(self) -> None:
        """`node` is kept in the anchor; a word note has none."""
        word: Note = Note(PAGE, "H", "a", "words", "b", "Text.")
        text: str = notes.notes_text([node_note("On the node."), word])
        self.assertEqual(
            notes.parse_notes(text), [node_note("On the node."), word]
        )
        self.assertEqual(text.count('"node": true'), 1)

    def test_order(self) -> None:
        """One's own first, then each layer in turn, each
        alphabetically, case ignored."""
        own: list[Note] = [node_note("Beta"), node_note("alpha")]
        followed: list[tuple[str, Note]] = [
            ("Internal", node_note("zeta")),
            ("Pat", node_note("gamma")),
            ("Internal", node_note("Eta")),
            ("Pat", Note(PAGE, "", "", "words", "", "on words")),
        ]
        listed: list[tuple[str, str]] = [
            (name, note.text) for name, note in notes.node_notes(own, followed)
        ]
        self.assertEqual(
            listed,
            [
                ("", "alpha"),
                ("", "Beta"),
                ("Internal", "Eta"),
                ("Internal", "zeta"),
                ("Pat", "gamma"),
            ],
        )

    def test_shown_under_title(self) -> None:
        """Numbered, under the title, between horizontal lines; word
        notes still placed after their paragraph."""
        shown: str = notes.with_notes(
            "# Title\n\nSome words here.\n",
            [node_note("b"), Note(PAGE, "Title", "", "words", "", "W.")],
            [("Internal", node_note("a\n\nmore"))],
        )
        self.assertTrue(
            shown.startswith(
                "# Title\n\n***\n\n1. Note: b\n"
                "2. Note (Internal): a\n\n   more\n\n***\n\n"
                "Some ***words*** here."
            ),
            shown,
        )
        self.assertNotIn("Detached", shown)

    def test_shown_without_title(self) -> None:
        """A page with no title gets them first; none, nothing."""
        self.assertEqual(
            notes.with_notes("Text.\n", [node_note("n")]),
            "***\n\n1. Note: n\n\n***\n\nText.\n",
        )
        self.assertEqual(notes.with_notes("Text.\n", []), "Text.\n")


class InternalLayerTest(unittest.TestCase):
    """The "Internal" layer's notes are shown with the followed."""

    @override
    def setUp(self) -> None:
        """Make a scratch home."""
        self.home: Path = Path(tempfile.mkdtemp())

    @override
    def tearDown(self) -> None:
        """Remove the scratch home."""
        shutil.rmtree(self.home)

    def test_internal_followed(self) -> None:
        """A note in `~/scraftcam/internal/` comes first among the
        followed, named "Internal"; it is never detached."""
        tree: Path = notes.internal_tree(self.home)
        (tree / "guide").mkdir(parents=True)
        (tree / PAGE).write_text(
            notes.notes_text([node_note("Found.")]), encoding="utf-8"
        )
        page: Path = books.DOCS / "basics.md"
        found: list[tuple[str, Note]] = notes.followed_notes(page, self.home)
        self.assertEqual(found[0], ("Internal", node_note("Found.")))
        self.assertFalse(notes.is_detached(node_note("Found."), self.home))

    def test_checker_never_detaches(self) -> None:
        """The checker takes a node note as attached."""
        layer: Layer = Layer(
            "internal", self.home, LayerKind.NOTES, writable=True
        )
        (self.home / "guide").mkdir()
        (self.home / PAGE).write_text(
            notes.notes_text([node_note("Found.")]), encoding="utf-8"
        )
        issues: list[str] = [
            str(issue)
            for issue in check_layers([package_layers()[0], layer], CHECKS)
            if issue.layer == "internal"
        ]
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
