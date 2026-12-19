"""The generic layer checks (`T.ge~4` #m84)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from layeredtree.application import tree_flavor
from layeredtree.drawing import diagram_file
from layeredtree.layers import SOURCE_FILE, Layer, Mode
from layeredtree.overlay import checks
from layeredtree.overrides import override


class DiagramChecksTest(unittest.TestCase):
    """A diagram's `.svg` must be shown by a page beside `_diagrams/`
    (`T.ge~4` #s45a)."""

    @override
    def setUp(self) -> None:
        """Make a scratch layer with a node holding one diagram."""
        self.top: Path = Path(tempfile.mkdtemp())
        self.node: Path = self.top / "node"
        (self.node / "_diagrams").mkdir(parents=True)
        (self.node / "_diagrams" / "overview.diagram.toml").write_text(
            "", encoding="utf-8"
        )
        (self.node / "overview.svg").write_text("<svg/>\n", encoding="utf-8")
        self.layer: Layer = Layer(
            "scratch", self.top, tree_flavor(), Mode.READ_WRITE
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
        self.assertEqual(checks.DIAGRAM_SUFFIX, diagram_file.SUFFIX)
        self.assertEqual(checks.DRAWING_SUFFIX, diagram_file.DRAWING_SUFFIX)

    def test_unshown(self) -> None:
        """No page: reported; a page elsewhere does not count."""
        reported: list[str] = ["node/_diagrams/overview.diagram.toml"]
        self.assertEqual(self.unshown(), reported)
        (self.top / "README.md").write_text(
            "![x](node/overview.svg)\n", encoding="utf-8"
        )
        self.assertEqual(self.unshown(), reported)

    def test_shown(self) -> None:
        """A page beside `_diagrams/` showing it: nothing reported."""
        (self.node / "page.md").write_text(
            "# Page\n\n![Overview](overview.svg)\n", encoding="utf-8"
        )
        self.assertEqual(self.unshown(), [])

    def test_shown_in_picture(self) -> None:
        """A `<picture>` block's `src="NAME.svg"` shows it too."""
        (self.node / "page.md").write_text(
            '<picture><img alt="O" src="overview.svg"></picture>\n',
            encoding="utf-8",
        )
        self.assertEqual(self.unshown(), [])

    def test_only_diagrams(self) -> None:
        """An `.svg` with no diagram is not checked."""
        (self.node / "logo.svg").write_text("<svg/>\n", encoding="utf-8")
        self.assertEqual(
            self.unshown(), ["node/_diagrams/overview.diagram.toml"]
        )


class DrawingPathTest(unittest.TestCase):
    """A diagram's drawing is beside the pages; its source in
    `_diagrams/` (`T.ge~4` #s45a)."""

    def test_both_ways(self) -> None:
        """`drawing_path()` and `source_path()` undo each other."""
        source: Path = Path("/n/_diagrams/a.diagram.toml")
        self.assertEqual(diagram_file.drawing_path(source), Path("/n/a.svg"))
        self.assertEqual(diagram_file.source_path(Path("/n/a.svg")), source)

    def test_elsewhere(self) -> None:
        """A diagram outside `_diagrams/` draws beside itself."""
        self.assertEqual(
            diagram_file.drawing_path(Path("/n/a.diagram.toml")),
            Path("/n/a.svg"),
        )


class SourceChecksTest(unittest.TestCase):
    """What a source's `SOURCE.toml` says is checked (`T.was~7`
    #w33, #w44)."""

    @override
    def setUp(self) -> None:
        """A scratch source."""
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.top: Path = Path(scratch.name)
        self.layer: Layer = Layer("s", self.top, "shop", Mode.READ_ONLY)

    def found(self, text: str | None) -> list[tuple[str, str, str]]:
        """Return what the check finds with a `SOURCE.toml` of `text`
        (`None`: none), as (path, severity, text's start)."""
        if text is not None:
            (self.top / SOURCE_FILE).write_text(text, encoding="utf-8")
        check: checks.Check = checks.source_checks(("shop",))
        return [
            (str(issue.path), str(issue.severity), issue.text[:13])
            for issue in check(self.layer, [self.layer])
        ]

    def test_none(self) -> None:
        """No file, or a known flavor: nothing."""
        self.assertEqual(self.found(None), [])
        self.assertEqual(self.found('format = "1.0"\nflavor = "shop"\n'), [])

    def test_unreadable(self) -> None:
        """A file that can not be read is Important, on the top."""
        self.assertEqual(
            self.found("flavor = "),
            [(".", "Important", "Unreadable so")],
        )

    def test_incompatible(self) -> None:
        """An unknown flavor is Important, on the top."""
        self.assertEqual(
            self.found('format = "1.0"\nflavor = "cam"\n'),
            [(".", "Important", "Incompatible ")],
        )


if __name__ == "__main__":
    unittest.main()
