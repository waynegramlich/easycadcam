"""A page's drawing and the file it was made from (`T.ge~4` #o65a):
the default hook, a diagram's `NAME.svg` -> `_diagrams/NAME.diagram.toml`
(#s45a)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import application
from layeredtree.overrides import override


class DrawingSourceTest(unittest.TestCase):
    """The base application's `drawing_source()`."""

    @override
    def setUp(self) -> None:
        """A scratch page directory: one diagram, in `_diagrams/`, and a
        plain `.svg`."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)
        name: str
        (self.place / "_diagrams").mkdir()
        for name in (
            "layers.svg",
            "_diagrams/layers.diagram.toml",
            "plain.svg",
        ):
            (self.place / name).write_text("", encoding="utf-8")
        self.hooks: application.Application = application.Application()

    def test_diagram(self) -> None:
        """A diagram's drawing: its `.diagram.toml`."""
        self.assertEqual(
            self.hooks.drawing_source(self.place / "layers.svg"),
            self.place / "_diagrams" / "layers.diagram.toml",
        )

    def test_none(self) -> None:
        """A drawing with no source beside it, or no drawing."""
        self.assertIsNone(self.hooks.drawing_source(self.place / "plain.svg"))
        self.assertIsNone(self.hooks.drawing_source(self.place / "layers.png"))

    def test_kind(self) -> None:
        """[Edit: WHAT]'s word (`T.ge~4` #o78): a diagram's source is a
        Diagram, any other a Drawing, both among the words."""
        self.assertEqual(
            self.hooks.drawing_kind(self.place / "layers.diagram.toml"),
            "Diagram",
        )
        self.assertEqual(
            self.hooks.drawing_kind(self.place / "layers.other.toml"),
            "Drawing",
        )
        self.assertEqual(self.hooks.edit_words(), ("Diagram", "Drawing"))


if __name__ == "__main__":
    unittest.main()
