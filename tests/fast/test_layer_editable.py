"""A layer's label says when the GUI may change it (`T.ge~4` #o66a):
`NAME (source TYPE, editable)`."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import identity, page_locks
from layeredtree.gui import app, tree
from layeredtree.overrides import override


class LayerLabelTest(unittest.TestCase):
    """The words of the label."""

    def test_editable(self) -> None:
        """`, editable` inside the brackets, after the type."""
        self.assertEqual(
            tree.layer_label("Garage", ["shop"], editable=True),
            "Garage (source shop, editable)",
        )
        self.assertEqual(
            tree.layer_label("Garage", [], editable=True),
            "Garage (source, editable)",
        )

    def test_read_only(self) -> None:
        """No word when it may not be changed (as before)."""
        self.assertEqual(
            tree.layer_label("guide", ["pages", "x"]), "guide (source pages?)"
        )

    def test_state_after(self) -> None:
        """A layer's state follows, inside the same brackets."""
        node: tree.Node = tree.layer_node(
            tree.Node("Garage", tree.Kind.DIRECTORY, Path("/nowhere")),
            "Garage",
            ["shop"],
            switched_on=True,
            editable=True,
        )
        self.assertEqual(node.shown, "Garage (source shop, editable, empty)")


class LayerEditableTest(unittest.TestCase):
    """Which layers are editable."""

    @override
    def setUp(self) -> None:
        """A scratch tree of one's own."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)

    def node(self, path: Path) -> tree.Node:
        """Return a layer's node at a path.

        Arguments:
        * `path` (`Path`): Its directory.

        Returns:
        * (`tree.Node`): The node.
        """
        return tree.Node(path.name, tree.Kind.DIRECTORY, path)

    def test_own(self) -> None:
        """One's own tree may be changed."""
        self.assertTrue(app.layer_editable(self.node(self.place)))

    def test_missing(self) -> None:
        """A tree not there holds nothing to change."""
        self.assertFalse(app.layer_editable(self.node(self.place / "missing")))

    def test_locked(self) -> None:
        """A locked tree (the issues, Internal, followed notes)."""
        page_locks.LOCKED_TREES[self.place] = "Read only: test"
        self.addCleanup(page_locks.LOCKED_TREES.pop, self.place)
        self.assertFalse(app.layer_editable(self.node(self.place)))

    def test_guide(self) -> None:
        """The Guide's node (no directory) goes by its pages: shipped,
        so read only in the tests."""
        self.assertTrue(identity.current().guide.is_dir())
        self.assertFalse(app.layer_editable(self.node(tree.ROOT_PATH)))
        with mock.patch.object(app, "page_lock", return_value=""):
            self.assertTrue(app.layer_editable(self.node(tree.ROOT_PATH)))


if __name__ == "__main__":
    unittest.main()
