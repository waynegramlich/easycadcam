"""A notes layer shown as a mirror of what it notes (`T.d~8` #j49,
#j53), not a flat list of page keys.

Run alone with `python3 -m unittest tests.fast.test_notes_mirror`.
"""

import tempfile
import unittest
from pathlib import Path

from scraftcam.program.gui.tree import (
    DIRECTORY,
    DOCUMENT,
    Node,
    notes_layer_node,
)


# Function `outline()`:
def outline(node: Node) -> list[object]:
    """Return a node's label and its children's, nested.

    Arguments:
    * `node` (`Node`): The node.

    Returns:
    * (`list[object]`): `[label, [child...], ...]`.
    """
    return [node.label(), *(outline(child) for child in node.children)]


class MirrorTest(unittest.TestCase):
    """Directories as nodes, a `README.md` its directory's own."""

    def test_mirror(self) -> None:
        """`shop/tools/README.md` is the `tools` node; `drill` under it;
        a page by its name; nothing without notes."""
        with tempfile.TemporaryDirectory() as temporary:
            tree: Path = Path(temporary)
            for key in (
                "shop/tools/README.md",
                "shop/tools/drill/README.md",
                "shop/a.md",
                "guide/README.md",
            ):
                (tree / key).parent.mkdir(parents=True, exist_ok=True)
                (tree / key).write_text("x\n", encoding="utf-8")
            (tree / "shop/empty").mkdir()
            (tree / "shop/x.txt").write_text("x\n", encoding="utf-8")
            node: Node = notes_layer_node("Other", tree, "Other issues.")
            self.assertEqual(
                outline(node),
                [
                    "Other",
                    ["guide"],
                    ["shop", ["tools", ["drill"]], ["a.md"]],
                ],
            )

            # A node opens its notes file; every one is the layer's.
            tools: Node = node.children[1].children[0]
            self.assertEqual(tools.path, tree / "shop/tools/README.md")
            self.assertEqual(tools.kind, DIRECTORY)
            self.assertEqual(node.children[1].path, tree / "shop")
            self.assertEqual(node.children[1].children[1].kind, DOCUMENT)
            self.assertEqual(
                {each.layer for each in node.walk()[1:]}, {"Other"}
            )


if __name__ == "__main__":
    unittest.main()
