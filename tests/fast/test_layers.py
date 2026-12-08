"""Tests of `overlay_tree_gui.layers`: the union of layers (`T.d~8`)."""

import tempfile
import unittest
from pathlib import Path, PurePosixPath

import overlay_tree_gui
from overlay_tree_gui.layers import (
    Layer,
    LayerKind,
    key,
    name_problem,
    package_layers,
    path_problem,
    union,
)
from scraftcam.program import places


class NameTest(unittest.TestCase):
    """Windows' rules for names and paths (#h41, #h47)."""

    def test_names(self) -> None:
        """Bad characters, reserved names, trailing space or dot."""
        for good in ("Drill", "15_64 in drill", "a.b", "conveyor", "lpt"):
            with self.subTest(good=good):
                self.assertEqual(name_problem(good), "")
        for bad in (
            "",
            "a:b",
            'a"b',
            "a?",
            "a*",
            "a|b",
            "a\x01",
            "CON",
            "nul.txt",
            "Com1",
            "x.",
            "x ",
        ):
            with self.subTest(bad=bad):
                self.assertNotEqual(name_problem(bad), "")
        self.assertNotEqual(path_problem(PurePosixPath("a/LPT9/b")), "")
        self.assertNotEqual(path_problem(PurePosixPath("a" * 201)), "")
        self.assertEqual(path_problem(PurePosixPath("tools/drill")), "")

    def test_case(self) -> None:
        """Names differing only in case are one name."""
        self.assertEqual(
            key(PurePosixPath("Tools/Drill.toml")),
            key(PurePosixPath("tools/drill.TOML")),
        )


class UnionTest(unittest.TestCase):
    """The union by relative path, the first layer first (#h27, #h63)."""

    def test_union(self) -> None:
        """Identical files show once; a differing one as `NAME.N`;
        case is ignored and the first layer's spelling shown."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            texts: dict[str, dict[str, str]] = {
                "mine": {"Tools/a.toml": "1", "b.md": "same", "only.md": "x"},
                "pat": {"tools/A.toml": "2", "b.md": "same", "pat.md": "y"},
                "lee": {"tools/a.toml": "3", "b.md": "other"},
            }
            layers: list[Layer] = []
            name: str
            for name, written in texts.items():
                for relative, text in written.items():
                    path: Path = top / name / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text)
                layers.append(
                    Layer(name, top / name, LayerKind.SHOP, name == "mine")
                )
            shown: list[tuple[str, str]] = [
                (entry.shown.as_posix(), entry.layer.name)
                for entry in union(layers)
            ]
            self.assertEqual(
                shown,
                [
                    ("b.md", "mine"),
                    ("b.md.1", "lee"),
                    ("only.md", "mine"),
                    ("pat.md", "pat"),
                    ("Tools/a.toml", "mine"),
                    ("Tools/a.toml.1", "pat"),
                    ("Tools/a.toml.2", "lee"),
                ],
            )

    def test_package(self) -> None:
        """The package ships four read only layers: its Guide, the
        GUI's (`T.g~6` #S8), the example shop, its notes."""
        layers: list[Layer] = package_layers()
        self.assertEqual(
            [layer.root for layer in layers],
            [
                places.GUIDE,
                overlay_tree_gui.GUIDE,
                places.EXAMPLE_SHOP,
                places.EXAMPLE_NOTES,
            ],
        )
        self.assertFalse(any(layer.writable for layer in layers))
        self.assertTrue(all(layer.root.is_dir() for layer in layers))


if __name__ == "__main__":
    unittest.main()
