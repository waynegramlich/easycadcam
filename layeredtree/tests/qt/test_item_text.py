"""What a panel shows for each kind of node, `views.item_text()`
(`T.t~5` #S7): every kind, its problem, its text, its docstring or a
count."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import identity
from layeredtree.gui.tree import Kind, Node
from layeredtree.gui.views import item_text
from layeredtree.overrides import override
from layeredtree.tests import qt_app  # noqa: F401  # pylint: disable=unused-import


class ItemTextTest(unittest.TestCase):
    """Nodes of each kind on scratch files."""

    @override
    def setUp(self) -> None:
        """A scratch directory."""
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def node(self, kind: Kind, name: str, text: str | bytes = "") -> Node:
        """Return a node of a kind on a scratch file.

        Arguments:
        * `kind` (`Kind`): Its kind.
        * `name` (`str`): Its file's name.
        * `text` (`str | bytes`): Its file's contents; "" for none.

        Returns:
        * (`Node`): The node.
        """
        path: Path = self.top / name
        if isinstance(text, bytes):
            path.write_bytes(text)
        elif text:
            path.write_text(text, encoding="utf-8")
        return Node(name, kind, path)

    def test_files(self) -> None:
        """A file's own text; one that is not text, its size; one that
        is gone, why it can not be read."""
        self.assertEqual(
            item_text(self.node(Kind.FILE, "a.md", "# A\n")), "# A\n"
        )
        self.assertEqual(
            item_text(self.node(Kind.OTHER, "b.txt", "B\n")), "B\n"
        )
        self.assertIn(
            "3 bytes.",
            item_text(self.node(Kind.OTHER, "c.bin", b"\xff\xfe\x00")),
        )
        self.assertIn(
            "can not be read", item_text(self.node(Kind.DOCUMENT, "gone.md"))
        )
        self.assertIn(
            "can not be read", item_text(self.node(Kind.OTHER, "gone.txt"))
        )

    def test_others(self) -> None:
        """An error says its problem; the root names the application;
        a line is empty; hidden items and a directory are counted; a
        Python module gives its docstring."""
        broken: Node = self.node(Kind.ERROR, "bad.toml", "x")
        broken.error = "Unreadable."
        self.assertIn("Unreadable.", item_text(broken))
        self.assertIn(
            identity.current().name, item_text(self.node(Kind.ROOT, "r"))
        )
        self.assertEqual(item_text(self.node(Kind.RULE, "line")), "")
        hidden: Node = self.node(Kind.HIDDEN, "hidden")
        hidden.children = [self.node(Kind.FILE, "h.md", "x")]
        self.assertIn("1 items hidden", item_text(hidden))
        folder: Node = self.node(Kind.DIRECTORY, "d")
        (self.top / "d").mkdir()
        self.assertIn("0 items.", item_text(folder))
        module: Node = self.node(
            Kind.PYTHON, "m.py", '"""Says what it does."""\n'
        )
        self.assertEqual(item_text(module), "Says what it does.")
        package: Node = self.node(Kind.PACKAGE, "p")
        (self.top / "p").mkdir()
        self.assertEqual(item_text(package), str(self.top / "p"))


if __name__ == "__main__":
    unittest.main()
