"""A drawing's file is written only on a real change: a mere choice
leaves an older or hand-edited file as it is (`T.ge~4` #u51)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.drawing.diagram_file import Diagram, diagram_text
from layeredtree.gui import editor_exposed
from layeredtree.gui.diagram_editor import open_diagram
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.overrides import override
from tests import qt_app


class NeedlessWriteTest(unittest.TestCase):
    """A box's diagram, its file with a comment of its own."""

    @override
    def setUp(self) -> None:
        """The file written as a person might have left it."""
        self.addCleanup(qt_app.close_every_window)
        # pylint: disable-next=consider-using-with
        top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path: Path = top / "box.diagram.toml"
        self.path.write_text(
            "# Kept as written.\n" + diagram_text(Diagram()),
            encoding="utf-8",
        )
        self.editor: GeometryEditor = open_diagram(self.path)
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)

    def test_choice_writes_nothing(self) -> None:
        """Choosing and letting go leave the file as it was."""
        before: str = self.path.read_text(encoding="utf-8")
        editor_exposed.gesture(self.handle, "Empty (1, 1)")
        self.editor.save()
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_change_written(self) -> None:
        """A real change is written, in today's format; taken back,
        written again."""
        before: str = self.path.read_text(encoding="utf-8")
        editor_exposed.button(self.handle, "New Box")
        after: str = self.path.read_text(encoding="utf-8")
        self.assertNotEqual(after, before)
        self.assertEqual(after, diagram_text(self.editor.drawing))
        editor_exposed.button(self.handle, "Undo")
        self.assertEqual(
            self.path.read_text(encoding="utf-8"),
            diagram_text(self.editor.drawing),
        )

    def test_new_file_written(self) -> None:
        """An editor on a file not there yet writes it at once."""
        fresh: Path = self.path.with_name("fresh.diagram.toml")
        editor: GeometryEditor = GeometryEditor(path=fresh)
        editor.save()
        self.assertEqual(
            fresh.read_text(encoding="utf-8"), diagram_text(editor.drawing)
        )


if __name__ == "__main__":
    unittest.main()
