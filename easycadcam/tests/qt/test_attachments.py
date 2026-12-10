"""Tests of attachments (`T.sa~6.11` #889, #897) and of converting
outline files from format 6 to 7 (#883, #908)."""

import math
import shutil
import tempfile
import unittest
from pathlib import Path

from PySide6.QtWidgets import QComboBox, QTableWidgetItem, QWidget

from easycadcam.program.gui import outline_values
from easycadcam.program.gui.assembly_file import (
    Assembly,
    Part,
    assembly_solid,
    attachment_frame,
)
from easycadcam.program.gui.outline_attachments import (
    X_LENGTH,
    attachment_strokes,
)
from easycadcam.program.gui.outline_convert import convert_text
from easycadcam.program.gui.outline_diagram import outline_sheet
from easycadcam.program.gui.outline_editor import (
    DimensionedEditor,
    Drawing,
    drawing_from_text,
)
from easycadcam.program.gui.outline_file import (
    Attachment,
    Outline,
    OutlineError,
    Role,
    outline_from_text,
    outline_text,
)
from easycadcam.program.gui.outline_values import (
    AttachmentsTable,
    LevelsTable,
    ValuesTable,
)
from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.program.solid import SolidAssembly
from easycadcam.tests import qt_app
from layeredtree.drawing.diagram import Stroke
from layeredtree.drawing.geometry import ArcSegment, XYSegment

# The shipped vise block and the Z setter's block, with attachments.
VISES: Path = EXAMPLE_SHOP / "tooling" / "vise"
VISE_BLOCK: Path = VISES / "vise_block.outline.toml"
Z_SETTERS: Path = EXAMPLE_SHOP / "tooling" / "z_setter"


# Function `vise_block()`:
def vise_block() -> Outline:
    """Return the shipped vise block's outline.

    Returns:
    * (`Outline`): The outline.
    """
    return outline_from_text(VISE_BLOCK.read_text(), "vise")


# Class `FileTest`:
class FileTest(unittest.TestCase):
    """Attachments in outline files."""

    def test_round_trip(self) -> None:
        """An attachment's `toward` and `angle` are written back."""
        outline: Outline = vise_block()
        self.assertEqual(
            outline.attachments, [Attachment("slot_corner", "V5")]
        )
        outline.attachments.append(Attachment("end", "V1", "V2", "90 deg"))
        again: Outline = outline_from_text(outline_text(outline))
        self.assertEqual(again.attachments, outline.attachments)

    def test_refused(self) -> None:
        """A missing vertex, a `toward` that is `at`, a name used twice,
        and, revolved, a `toward` or a vertex off the axis are named."""
        text: str = outline_text(vise_block())
        good: str = '[[attachments]]\nname = "slot_corner"\nat = "V5"\n'
        self.assertIn(good, text)
        bad: dict[str, str] = {
            'at = "V99"': "is not a vertex",
            'at = "V5"\ntoward = "V5"': "is not another vertex",
            'at = "V5"\n\n' + good: "used twice",
        }
        old: str
        said: str
        for old, said in bad.items():
            with self.subTest(old=old):
                broken: str = text.replace(
                    good, good.replace('at = "V5"', old)
                )
                with self.assertRaisesRegex(OutlineError, said):
                    outline_from_text(broken)
        drill: str = (
            EXAMPLE_SHOP / "tools" / "drill" / "drill.outline.toml"
        ).read_text()
        off_axis: Outline = outline_from_text(drill)
        on_axis: str = next(
            name
            for name, (x, _) in zip(
                off_axis.names, off_axis.points, strict=True
            )
            if x == 0.0
        )
        off: str = next(
            name
            for name, (x, _) in zip(
                off_axis.names, off_axis.points, strict=True
            )
            if x != 0.0
        )
        off_axis.attachments.append(Attachment("tip", on_axis))
        outline_from_text(outline_text(off_axis))
        off_axis.attachments[0] = Attachment("tip", off)
        with self.assertRaisesRegex(OutlineError, "not on the revolved axis"):
            outline_from_text(outline_text(off_axis))
        off_axis.attachments[0] = Attachment("tip", on_axis, off)
        with self.assertRaisesRegex(OutlineError, "no toward"):
            outline_from_text(outline_text(off_axis))

    def test_frame(self) -> None:
        """A frame is its vertex's real place, pointing toward its
        `toward` vertex, then turned by its `angle`."""
        outline: Outline = vise_block()
        x: float
        y: float
        angle: float
        x, y, angle = attachment_frame(outline, "slot_corner")
        self.assertAlmostEqual(x, 31.75)
        self.assertAlmostEqual(y, 34.925)
        self.assertEqual(angle, 0.0)
        outline.attachments.append(Attachment("side", "V2", "V3", "90 deg"))
        x, y, angle = attachment_frame(outline, "side")
        self.assertAlmostEqual(x, 152.4)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(angle, math.pi)
        with self.assertRaisesRegex(ValueError, "no such attachment"):
            attachment_frame(outline, "nothing")

    def test_rename_and_delete_follow(self) -> None:
        """Renaming a vertex renames it in attachments, circles and cut
        lines; deleting it takes its attachments."""
        drawing: Drawing = drawing_from_text(VISE_BLOCK.read_text(), "vise")
        drawing.attachments.append(Attachment("side", "V2", "V9"))
        drawing.names[drawing.names.index("V9")] = "C"
        drawing.rename_vertex("V9", "C")
        self.assertEqual(drawing.attachments[-1].toward, "C")
        self.assertEqual(drawing.circles[0].center, "C")
        drawing.names[drawing.names.index("V11")] = "E"
        drawing.rename_vertex("V11", "E")
        self.assertEqual(drawing.cuts[0].vertices[0], "E")
        drawing.remove(drawing.names.index("V5"))
        self.assertEqual([each.name for each in drawing.attachments], ["side"])


# Class `SymbolTest`:
class SymbolTest(unittest.TestCase):
    """The attachment symbol (#895b), in drawings and [Edit]."""

    def test_symbol(self) -> None:
        """A filled dot at the vertex; the X arrow toward `toward`,
        `X_LENGTH` text heights long; the sheet draws it."""
        outline: Outline = vise_block()
        outline.attachments = [Attachment("side", "V2", "V3")]
        strokes: list[Stroke] = attachment_strokes(outline, 2.0)
        x: float
        y: float
        x, y = outline.points[outline.names.index("V2")]
        dot: Stroke = strokes[0]
        self.assertTrue(dot.filled)
        arc: XYSegment = dot.segments[0]
        assert isinstance(arc, ArcSegment)
        self.assertEqual(arc.center, (x, y))
        arrow: XYSegment = strokes[1].segments[-1]
        self.assertAlmostEqual(arrow.end[0], x)
        self.assertAlmostEqual(arrow.end[1], y + X_LENGTH * 2.0)
        self.assertEqual(attachment_strokes(Outline(), 2.0), [])
        sheet: int = len(outline_sheet(outline).strokes)
        outline.attachments = []
        self.assertGreater(sheet, len(outline_sheet(outline).strokes))


# Class `EditorTest`:
class EditorTest(unittest.TestCase):
    """[New Attachment] and the [Attachments] tab (#894)."""

    def test_new_and_edit(self) -> None:
        """Two corners chosen make an attachment pointing from the
        first to the second; its name, angle and vertices are changed
        in [Attachments], a bad name or angle refused."""
        editor: DimensionedEditor = DimensionedEditor(
            drawing_from_text(VISE_BLOCK.read_text(), "vise")
        )
        drawing: Drawing = editor.view.drawing
        editor.view.chosen_points = [
            drawing.names.index("V2"),
            drawing.names.index("V3"),
        ]
        editor.view.new_attachment()
        self.assertEqual(editor.view.message, "")
        self.assertEqual(
            drawing.attachments[-1], Attachment("attach1", "V2", "V3")
        )
        editor.view.undo()
        self.assertEqual(len(drawing.attachments), 1)
        editor.view.redo()
        qt_app.process_events()
        values: ValuesTable = editor.values
        values.tabs.setCurrentIndex(outline_values.ATTACHMENTS_TAB)
        table: AttachmentsTable = values.attachment_table
        self.assertTrue(table.isVisibleTo(values))
        self.assertEqual(table.rowCount(), 2)
        table.setItem(1, 0, QTableWidgetItem("slot_corner"))
        self.assertIn("not a name for an attachment", editor.view.message)
        table.setItem(1, 0, QTableWidgetItem("side"))
        table.setItem(1, outline_values.ANGLE_COLUMN, QTableWidgetItem("Q"))
        self.assertIn("can not be worked out", editor.view.message)
        table.setItem(
            1, outline_values.ANGLE_COLUMN, QTableWidgetItem("90 deg")
        )
        toward: QWidget | None = table.cellWidget(
            1, outline_values.TOWARD_COLUMN
        )
        assert isinstance(toward, QComboBox)
        toward.setCurrentText("V2")
        self.assertIn("its own vertex", editor.view.message)
        toward.setCurrentText("V4")
        self.assertEqual(
            drawing.attachments[-1],
            Attachment("side", "V2", "V4", "90 deg"),
        )


# Class `LevelsTest`:
class LevelsTest(unittest.TestCase):
    """The [Levels] tab (#905)."""

    def test_one_height(self) -> None:
        """A row per shape: its level chosen, the level's height typed
        once for every shape in it, a bad formula refused; a shape put
        in a new level keeps its height; what it stands on and its role
        are chosen there too (#916)."""
        editor: DimensionedEditor = DimensionedEditor(
            drawing_from_text(VISE_BLOCK.read_text(), "vise")
        )
        drawing: Drawing = editor.view.drawing
        values: ValuesTable = editor.values
        values.tabs.setCurrentIndex(outline_values.LEVELS_TAB)
        table: LevelsTable = values.level_table
        self.assertTrue(table.isVisibleTo(values))
        self.assertEqual(table.shapes()[2], "bore1")
        self.assertEqual(table.rowCount(), 6)
        table.setItem(
            2, outline_values.LEVEL_Z_COLUMN, QTableWidgetItem("H - 1/4 in")
        )
        self.assertEqual(drawing.z_of("bore1"), "H - 1/4 in")
        self.assertEqual(drawing.z_of("bore2"), "H - 1/4 in")
        table.setItem(2, outline_values.LEVEL_Z_COLUMN, QTableWidgetItem("?"))
        self.assertIn("can not be worked out", editor.view.message)
        level: QWidget | None = table.cellWidget(
            2, outline_values.LEVEL_COLUMN
        )
        assert isinstance(level, QComboBox)
        level.setCurrentText(outline_values.NEW_LEVEL)
        self.assertEqual(drawing.z_of("bore1"), "H - 1/4 in")
        self.assertNotEqual(
            drawing.region_of("bore1"), drawing.region_of("bore2")
        )
        self.assertEqual(len(drawing.levels), 5)
        level = table.cellWidget(2, outline_values.LEVEL_COLUMN)
        assert isinstance(level, QComboBox)
        level.setCurrentText("L2")
        self.assertEqual(drawing.z_of("bore1"), "H - SD")
        on: QWidget | None = table.cellWidget(
            2, outline_values.LEVEL_ON_COLUMN
        )
        assert isinstance(on, QComboBox)
        self.assertNotIn("hole1", [on.itemText(n) for n in range(on.count())])
        role: QWidget | None = table.cellWidget(
            2, outline_values.LEVEL_ROLE_COLUMN
        )
        assert isinstance(role, QComboBox)
        role.setCurrentText("keep_out")
        self.assertEqual(drawing.role_of("bore1"), Role.KEEP_OUT)


# Class `MateTest`:
class MateTest(unittest.TestCase):
    """Parts put on attachments (#898)."""

    def test_own_attachment(self) -> None:
        """A part's own attachment is brought to its parent's: a jaw put
        on the slot corner by another of its corners sits back by that
        corner's place, turned with the parent's attachment."""
        with tempfile.TemporaryDirectory() as scratch:
            directory: Path = Path(scratch)
            shutil.copy(VISE_BLOCK, directory)
            jaw_path: Path = directory / "vise_jaw.outline.toml"
            jaw: Outline = outline_from_text(
                (VISES / "vise_jaw.outline.toml").read_text()
            )
            jaw.attachments.append(Attachment("back", jaw.names[1]))
            jaw_path.write_text(outline_text(jaw))
            cx: float
            cy: float
            cx, cy, _ = attachment_frame(jaw, "back")
            parts: list[Part] = [
                Part("body", "vise_block.outline.toml"),
                Part(
                    "jaw",
                    "vise_jaw.outline.toml",
                    on="body",
                    at="slot_corner",
                    face="slot",
                    attach="back",
                ),
            ]
            solid: SolidAssembly = assembly_solid(
                Assembly(parts=parts), "v", directory
            )
            got: tuple[float, float, float] = solid.parts[1].placement.mm()
            want: tuple[float, float, float] = (
                31.75 - cx,
                34.925 - cy,
                25.4,
            )
            index: int
            for index in range(3):
                self.assertAlmostEqual(got[index], want[index], places=5)

            # The parent's attachment turned a quarter turn turns the jaw.
            block: Outline = outline_from_text(VISE_BLOCK.read_text())
            block.attachments[0].angle = "90 deg"
            (directory / VISE_BLOCK.name).write_text(outline_text(block))
            solid = assembly_solid(Assembly(parts=parts), "v", directory)
            got = solid.parts[1].placement.mm()
            want = (31.75 + cy, 34.925 - cx, 25.4)
            for index in range(3):
                self.assertAlmostEqual(got[index], want[index], places=5)


# Class `ConvertTest`:
class ConvertTest(unittest.TestCase):
    """Format 6 files made format 7."""

    def test_convert(self) -> None:
        """Roles, parents and heights move into levels, siblings
        sharing one only when their `z` is the same text; revolved
        roles into `[[revolved]]`; format 7 is refused."""
        flat: str = "\n".join(
            [
                'kind = "outline"',
                "version = 6",
                "revolve = false",
                "",
                "[letters.H]",
                'name = "Height"',
                'default = "1 in"',
                'help = ""',
            ]
            + [
                f'\n[[vertices]]\nname = "V{n + 1}"\nat = [{x}, {y}]'
                for n, (x, y) in enumerate(
                    [(0, 0), (10, 0), (10, 10), (0, 10), (5, 5), (3, 3)]
                )
            ]
            + [
                (
                    '\n[[polygons]]\nname = "box"\nrole = "support"\n'
                    'vertices = ["V1", "V2", "V3", "V4"]\nz = "H"'
                ),
                (
                    '\n[[circles]]\nname = "a"\nrole = "other"\n'
                    'center = "V5"\ndiameter = "1 mm"\nparent = "box"\n'
                    'z = "0 in"'
                ),
                (
                    '\n[[circles]]\nname = "b"\nrole = "keep_out"\n'
                    'center = "V6"\ndiameter = "1 mm"\nparent = "box"\n'
                    'z = "0 in"'
                ),
            ]
        )
        outline: Outline = outline_from_text(convert_text(flat))
        self.assertEqual(
            [(level.z, len(level.regions)) for level in outline.levels],
            [("H", 1), ("0 in", 2)],
        )
        self.assertEqual(outline.role_of("box"), Role.SUPPORT)
        self.assertEqual(outline.role_of("b"), Role.KEEP_OUT)
        self.assertEqual(outline.parent_of("a"), "box")
        with self.assertRaises(ValueError):
            convert_text(outline_text(outline))


if __name__ == "__main__":
    unittest.main()
