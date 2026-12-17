"""An outline's file is written only on a real change: a mere choice
leaves an older or hand-edited file as it is (`T.ge~4` #u51)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.gui.geometry_editor import POLYGON
from layeredtree.overrides import override

from easycadcam.program.gui.outline_editor import (
    CADEditor,
    Drawing,
    drawing_from,
)
from easycadcam.program.gui.outline_file import outline_text
from tests import qt_app


class NeedlessWriteTest(unittest.TestCase):
    """A triangle's outline, its file in an older format."""

    @override
    def setUp(self) -> None:
        """The file as an older easycadcam wrote it, and its editor."""
        self.addCleanup(qt_app.close_every_window)
        # pylint: disable-next=consider-using-with
        top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path: Path = top / "t.outline.toml"
        # Format 7.3, before `names_given` (`T.ge~4` #u43a).
        older: str = outline_text(Drawing())
        older = older.replace('format = "7.4"', 'format = "7.3"')
        older = "".join(
            line
            for line in older.splitlines(keepends=True)
            if not line.startswith("names_given")
        )
        self.path.write_text(older, encoding="utf-8")
        self.older: str = older
        self.svg: Path = self.path.with_suffix(".svg")
        self.svg.write_text("<svg/>", encoding="utf-8")
        self.editor: CADEditor = CADEditor(
            drawing_from(self.path), path=self.path
        )

    def test_choice_writes_nothing(self) -> None:
        """Choosing the outline and letting go leave the file as it
        was."""
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.older)
        self.editor.view.choose((POLYGON, 0))
        self.editor.view.choose(None)
        self.editor.save()
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.older)

    def test_change_written(self) -> None:
        """A corner moved is written, in today's format."""
        x: float
        y: float
        x, y = self.editor.drawing.points[0]
        self.editor.drawing.points[0] = (x - 1.0, y)
        self.editor.save()
        self.assertEqual(
            self.path.read_text(encoding="utf-8"),
            outline_text(self.editor.drawing),
        )


if __name__ == "__main__":
    unittest.main()
