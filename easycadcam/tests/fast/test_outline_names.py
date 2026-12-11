"""An outline's name: `NAME.mechdraw.toml`, and `NAME.outline.toml`
as named before `T.ge~4` #m71, still read."""

import tempfile
import unittest
from pathlib import Path

from easycadcam.program import item_dirs, shops, template_id
from easycadcam.program.gui import tree_looks


class OutlineNamesTest(unittest.TestCase):
    """Both names are outlines; new ones get the new name."""

    def test_names(self) -> None:
        """Each name is told, and its stem found."""
        name: str
        for name in ("drill.mechdraw.toml", "drill.outline.toml"):
            with self.subTest(name):
                self.assertTrue(shops.is_outline(name))
                self.assertEqual(shops.outline_stem(name), "drill")
                self.assertTrue(name.endswith(item_dirs.NOT_ITEMS))
                self.assertTrue(name.endswith(template_id.DEFINING))
        self.assertFalse(shops.is_outline("drill.kind.toml"))
        self.assertEqual(shops.outline_stem("drill.toml"), "drill.toml")
        self.assertEqual(shops.OUTLINE_SUFFIX, ".mechdraw.toml")

    def test_files(self) -> None:
        """A directory's outlines under either name are found; a new
        one goes under the new name; an old one's node is an outline's."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            (top / "drill").mkdir()
            old: Path = top / "drill" / "drill.outline.toml"
            old.write_text('kind = "outline"\n', encoding="utf-8")
            new: Path = top / "drill" / "tap.mechdraw.toml"
            new.write_text('kind = "outline"\n', encoding="utf-8")
            self.assertEqual(shops.outline_files(top, "*/*"), [old, new])
            self.assertEqual(shops.outline_in(top / "drill", "drill"), old)
            self.assertEqual(
                shops.outline_in(top / "drill", "reamer"),
                top / "drill" / "reamer.mechdraw.toml",
            )
            self.assertEqual(tree_looks.outline_node(old).name, "drill")

    def test_shipped(self) -> None:
        """Every shipped outline has the new name."""
        found: list[Path] = shops.outline_files(shops.EXAMPLE_SHOP, "**/*")
        self.assertGreater(len(found), 10)
        self.assertEqual(
            [path for path in found if path.name.endswith(".outline.toml")],
            [],
        )


if __name__ == "__main__":
    unittest.main()
