"""Tests of the one tree's mixing of layers (`T.d~8` #S5, #i17,
#i20.1, #i27)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from scraftcam.program.gui.one_tree import one_tree, short_names
from scraftcam.program.gui.tree import DIRECTORY, FILE, SHOP, Node


def shop(base: Path, files: dict[str, str]) -> Node:
    """Return a shop's root over files written under `base`: a
    directory node per directory, a node per file."""
    root: Node = Node(base.name, SHOP, base / "shop.toml")
    (base / "shop.toml").parent.mkdir(parents=True, exist_ok=True)
    (base / "shop.toml").write_text("x", encoding="utf-8")
    name: str
    text: str
    for name, text in files.items():
        path: Path = base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        holder: Node = root
        for part in Path(name).parent.parts:
            found: Node | None = next(
                (each for each in holder.children if each.name == part),
                None,
            )
            if found is None:
                found = Node(part, DIRECTORY, holder_dir(holder, base) / part)
                found.shown = part
                holder.children.append(found)
            holder = found
        leaf: Node = Node(path.name, FILE, path)
        leaf.shown = path.name
        holder.children.append(leaf)
    return root


def holder_dir(node: Node, base: Path) -> Path:
    """Return a node's directory (a shop root's is its base)."""
    return base if node.kind == SHOP else node.path


def labels(node: Node) -> list[tuple[str, str]]:
    """Return every node's label and layer, depth first."""
    return [(each.label(), each.layer) for each in node.walk()]


class OneTreeTest(unittest.TestCase):
    """Other shops mixed into one's own, or shown alone."""

    def setUp(self) -> None:
        """Make garage, work and Pat's shop."""
        self.top: Path = Path(tempfile.mkdtemp())
        self.garage: Node = shop(
            self.top / "garage", {"tools/a.toml": "a", "tools/b.toml": "b"}
        )
        self.work: Node = shop(self.top / "work", {"tools/w.toml": "w"})
        self.pat: Node = shop(
            self.top / "pat",
            {"tools/a.toml": "a", "tools/b.toml": "B", "tools/p.toml": "p"},
        )

    def tearDown(self) -> None:
        """Remove the shops."""
        shutil.rmtree(self.top)

    def test_short_names(self) -> None:
        """A layer's first word when unique, else its whole name."""
        self.assertEqual(
            short_names(["Pat Smith", "example_shop", "Lee", "Lee Two"]),
            {
                "Pat Smith": "Pat",
                "example_shop": "example",
                "Lee": "Lee",
                "Lee Two": "Lee Two",
            },
        )

    def test_mixed_into_first(self) -> None:
        """Pat's only file and differing file show grey, `(Pat)`; the
        identical one does not; Pat's root is not shown."""
        roots: list[Node] = one_tree(
            [self.garage, self.work], None, [("Pat Smith", self.pat)]
        )
        self.assertEqual(len(roots), 2)
        shown: list[tuple[str, str]] = labels(roots[0])
        self.assertIn(("p.toml (Pat)", "Pat Smith"), shown)
        self.assertIn(("b.toml (Pat)", "Pat Smith"), shown)
        self.assertNotIn(("a.toml (Pat)", "Pat Smith"), shown)
        self.assertIn(("b.toml", ""), shown)
        self.assertEqual(
            [label for label, layer in labels(roots[1]) if layer], []
        )
        self.assertEqual(labels(self.garage)[-1][1], "")  # A copy.

    def test_mixed_into_target(self) -> None:
        """Mixed into the shop last clicked."""
        roots: list[Node] = one_tree(
            [self.garage, self.work],
            self.top / "work",
            [("Pat", self.pat)],
        )
        self.assertFalse(any(layer for _, layer in labels(roots[0])))
        self.assertIn(("p.toml (Pat)", "Pat"), labels(roots[1]))

    def test_alone_before_a_shop(self) -> None:
        """Before one has a shop: the empty one, then each other shop
        on its own, grey, named on its top only."""
        first: Node = Node("Your_Shop_Please_Rename", SHOP, self.top / "y")
        roots: list[Node] = one_tree([], None, [("Pat", self.pat)], first)
        self.assertIs(roots[0], first)
        shown: list[tuple[str, str]] = labels(roots[1])
        self.assertTrue(shown[0][0].endswith(" (Pat)"))
        self.assertTrue(all(layer == "Pat" for _, layer in shown))
        self.assertFalse(any("(Pat)" in label for label, _ in shown[1:]))


if __name__ == "__main__":
    unittest.main()
