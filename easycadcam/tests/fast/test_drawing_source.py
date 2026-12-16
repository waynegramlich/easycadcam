"""`easycadcam`'s drawings and the files they are made from (`T.ge~4`
#o65a): an outline's `.mechdraw.svg` (or old `.outline.svg`) from its
outline, a diagram's as the base says."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.overrides import override

from easycadcam.program import application


class DrawingSourceTest(unittest.TestCase):
    """`EasycadcamApplication.drawing_source()`."""

    @override
    def setUp(self) -> None:
        """A scratch directory of drawings and their sources."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.place: Path = Path(scratch)
        name: str
        for name in (
            "drill.mechdraw.svg",
            "drill.mechdraw.toml",
            "old.outline.svg",
            "old.outline.toml",
            "renamed.mechdraw.svg",
            "renamed.outline.toml",
            "lost.mechdraw.svg",
            "layers.svg",
            "_diagrams/layers.diagram.toml",
        ):
            (self.place / name).parent.mkdir(exist_ok=True)
            (self.place / name).write_text("", encoding="utf-8")
        self.hooks: application.EasycadcamApplication = (
            application.EasycadcamApplication()
        )

    def source(self, name: str) -> Path | None:
        """Return a drawing's source.

        Arguments:
        * `name` (`str`): The drawing's name in the scratch directory.

        Returns:
        * (`Path | None`): Its source.
        """
        return self.hooks.drawing_source(self.place / name)

    def test_outline(self) -> None:
        """An outline's drawing: its outline."""
        self.assertEqual(
            self.source("drill.mechdraw.svg"),
            self.place / "drill.mechdraw.toml",
        )

    def test_old_names(self) -> None:
        """The old names, and a drawing whose outline kept its old
        name."""
        self.assertEqual(
            self.source("old.outline.svg"), self.place / "old.outline.toml"
        )
        self.assertEqual(
            self.source("renamed.mechdraw.svg"),
            self.place / "renamed.outline.toml",
        )

    def test_lost(self) -> None:
        """An outline's drawing whose outline is gone: none."""
        self.assertIsNone(self.source("lost.mechdraw.svg"))

    def test_diagram(self) -> None:
        """A diagram's drawing, as the base says."""
        self.assertEqual(
            self.source("layers.svg"),
            self.place / "_diagrams" / "layers.diagram.toml",
        )

    def test_kind(self) -> None:
        """[Edit: WHAT]'s word (`T.ge~4` #o78): an outline, new name or
        old, is a Mechdraw; a diagram as the base says."""
        name: str
        for name in ("drill.mechdraw.toml", "old.outline.toml"):
            self.assertEqual(
                self.hooks.drawing_kind(self.place / name), "Mechdraw"
            )
        self.assertEqual(
            self.hooks.drawing_kind(
                self.place / "_diagrams" / "layers.diagram.toml"
            ),
            "Diagram",
        )
        self.assertIn("Mechdraw", self.hooks.edit_words())
        self.assertIn("Diagram", self.hooks.edit_words())


if __name__ == "__main__":
    unittest.main()
