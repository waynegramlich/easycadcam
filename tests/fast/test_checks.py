"""The generic layer checks (`T.ge~4` #m84)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from layeredtree.drawing import diagram_file
from layeredtree.layers import Layer, LayerKind
from layeredtree.overlay import checks
from layeredtree.overrides import override


class DiagramChecksTest(unittest.TestCase):
    """A diagram's `.svg` must be shown by a page beside `diagrams/`."""

    @override
    def setUp(self) -> None:
        """Make a scratch layer with a node holding one diagram."""
        self.top: Path = Path(tempfile.mkdtemp())
        self.node: Path = self.top / "node"
        (self.node / "diagrams").mkdir(parents=True)
        (self.node / "diagrams" / "overview.svg").write_text(
            "<svg/>\n", encoding="utf-8"
        )
        self.layer: Layer = Layer(
            "scratch", self.top, LayerKind.SHOP, writable=True
        )

    @override
    def tearDown(self) -> None:
        """Remove the scratch layer."""
        shutil.rmtree(self.top)

    def unshown(self) -> list[str]:
        """Return the paths reported as unshown diagrams."""
        issues: list[checks.Issue] = checks.check_layers([self.layer])
        return [
            str(issue.path)
            for issue in issues
            if issue.text.startswith("Unshown diagram")
        ]

    def test_names_match(self) -> None:
        """The checker's copies of the names are the diagram file's."""
        self.assertEqual(checks.DIAGRAMS, diagram_file.DIAGRAMS)
        self.assertEqual(checks.DRAWING_SUFFIX, diagram_file.DRAWING_SUFFIX)

    def test_unshown(self) -> None:
        """No page: reported; a page elsewhere does not count."""
        self.assertEqual(self.unshown(), ["node/diagrams/overview.svg"])
        (self.top / "README.md").write_text(
            "![x](node/diagrams/overview.svg)\n", encoding="utf-8"
        )
        self.assertEqual(self.unshown(), ["node/diagrams/overview.svg"])

    def test_shown(self) -> None:
        """A page beside `diagrams/` showing it: nothing reported."""
        (self.node / "page.md").write_text(
            "# Page\n\n![Overview](diagrams/overview.svg)\n",
            encoding="utf-8",
        )
        self.assertEqual(self.unshown(), [])

    def test_only_drawings_in_diagrams(self) -> None:
        """An `.svg` elsewhere, or a diagram's source, is not checked."""
        (self.node / "logo.svg").write_text("<svg/>\n", encoding="utf-8")
        (self.node / "diagrams" / "overview.diagram.toml").write_text(
            "", encoding="utf-8"
        )
        self.assertEqual(self.unshown(), ["node/diagrams/overview.svg"])


if __name__ == "__main__":
    unittest.main()
