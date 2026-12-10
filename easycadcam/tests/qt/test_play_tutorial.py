"""Tests of [▶ Play] on a tutorial's page and its player (`T.d~8`
#D12, #951, #c93b, #c94a)."""

import shutil
import unittest
from pathlib import Path
from typing import cast

from easycadcam.program.gui import outline_exposed, shop_exposed
from easycadcam.program.gui.outline_editor import DimensionedEditor
from easycadcam.tests import qt_app
from layeredtree.gui import narration, window, window_exposed
from layeredtree.gui.narration import NarrationPanel
from layeredtree.gui.tutorial_mouse import (
    FLASH_MS,
    MouseFigure,
    MouseWatcher,
    Part,
)
from layeredtree.gui.views import Panel
from layeredtree.overrides import override
from layeredtree.packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QEvent, QObject  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The recording played.
RECORDING: Path = (
    Path(__file__).resolve().parent.parent / "steps" / "move_a_corner.steps.md"
)


class PlayTest(unittest.TestCase):
    """A tutorial's page in a garage shop, played."""

    @override
    def setUp(self) -> None:
        """The garage shop holding the tutorial, in a window."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.page: Path = self.place / RECORDING.name
        shutil.copyfile(RECORDING, self.page)
        self.top.model.reload_tree()

    def panel(self) -> Panel:
        """Return the window's current panel."""
        return self.top.panels[self.top.current]

    def test_play(self) -> None:
        """[▶ Play] opens the tutorial in a new tab beside the page;
        its buttons step it, start to end."""
        # The page, then its tutorial in a tab to its right.
        window_exposed.select(str(self.page))
        page_tab: Panel = self.panel()
        window_exposed.panel_button("▶ Play")
        self.assertIsNot(self.panel(), page_tab)
        self.assertEqual(
            self.top.panels.index(self.panel()),
            self.top.panels.index(page_tab) + 1,
        )
        player: NarrationPanel = self.panel().findChildren(NarrationPanel)[0]
        editor: DimensionedEditor = self.panel().findChildren(
            DimensionedEditor
        )[0]
        points: list[tuple[float, float]] = list(editor.view.drawing.points)

        # A window far smaller than the recording's: scaled (#c97).
        self.assertLess(editor.view.pixel_scale, 0.8)

        # [Next ▶] twice, [◀ Prev], [End ⏭], [⏮ Start].
        window_exposed.panel_button(narration.NEXT)
        window_exposed.panel_button(narration.NEXT)
        self.assertEqual(editor.view.drawing.points[2], (1.0, 6.0))
        window_exposed.panel_button(narration.PREV)
        self.assertEqual(player.player.done, 1)
        window_exposed.panel_button(narration.END)
        self.assertEqual(player.player.done, 3)
        self.assertFalse(player.forward.isEnabled())
        self.assertFalse(player.play.isEnabled())
        window_exposed.panel_button(narration.START)
        self.assertEqual(player.player.done, 0)
        self.assertEqual(list(editor.view.drawing.points), points)
        self.assertFalse(player.first.isEnabled())

        # [▶ Play] turns into [■ Stop]; the speed sets its pace.
        window_exposed.panel_button(narration.PLAY)
        self.assertEqual(player.play.text(), narration.STOP)
        self.assertEqual(window_exposed.tutorial_speed(4), "4× speed")
        self.assertEqual(player.timer.interval(), narration.PACE // 4)
        window_exposed.panel_button(narration.STOP)
        self.assertFalse(player.timer.isActive())

    def test_mouse_follows(self) -> None:
        """The drawn mouse and the pointer follow each replayed
        gesture: a click flashes its button, a drag holds it lit
        through every move, the wheel lights "^^" and the middle
        (#c98)."""
        window_exposed.select(str(self.page))
        window_exposed.panel_button("▶ Play")
        player: NarrationPanel = self.panel().findChildren(NarrationPanel)[0]
        editor: DimensionedEditor = self.panel().findChildren(
            DimensionedEditor
        )[0]
        watcher: MouseWatcher = editor.view.findChildren(MouseWatcher)[0]
        self.assertGreater(editor.view.glide_ms, 0)

        # A click: the left button flashes; the pointer shows, unlit.
        window_exposed.panel_button(narration.NEXT)
        self.assertEqual(player.mouse.flashed, {Part.LEFT})
        self.assertEqual(player.mouse.held, set())
        self.assertTrue(watcher.pointer.isVisible())
        self.assertFalse(watcher.pointer.lit)

        # A drag: lit at every move between press and release.
        lit: list[bool] = []

        class Moves(QObject):
            """Note whether the pointer is lit at each move."""

            @override
            def eventFilter(self, _watched: QObject, event: QEvent) -> bool:
                """Note it after the watcher has seen the move."""
                if event.type() == QEvent.Type.MouseMove:
                    lit.append(watcher.pointer.lit)
                return False

        moves: Moves = Moves()
        # Installed first, so it runs after the watcher (Qt runs the
        # last installed first).
        port = editor.view.viewport()
        port.removeEventFilter(watcher)
        port.installEventFilter(moves)
        port.installEventFilter(watcher)
        window_exposed.tutorial_speed(len(narration.SPEEDS) - 1)
        window_exposed.panel_button(narration.NEXT)
        self.assertGreater(len(lit), 5)
        self.assertTrue(all(lit))
        self.assertFalse(watcher.pointer.lit)
        self.assertEqual(player.mouse.held, set())

        # As MCP reads it (#d04): two steps run, the pointer shown.
        found: dict[str, object] = shop_exposed.tutorial_state()
        self.assertEqual(found["done"], 2)
        self.assertEqual(found["held"], [])
        self.assertIsNotNone(found["pointer"])
        self.assertFalse(found["pointer_lit"])
        self.assertLess(float(str(found["pixel_scale"])), 0.8)
        self.assertEqual(found["speed"], "4× speed")

        # The wheel over the drawing, in a step (#d05): forward lights
        # "^^" and the middle, back the middle and "vv", and the view
        # zooms; the user's own roll, outside one, lights nothing.
        handle: str = outline_exposed.HANDLES.handle(editor)
        for notches, expected, running in (
            (1, ["middle", "up"], True),
            (-1, ["down", "middle"], True),
            (1, [], False),
        ):
            player.mouse.unflash()
            player.running = running
            zoom: float = editor.view.zoom()
            outline_exposed.wheel(handle, "(0, 0)", notches=notches)
            player.running = False
            self.assertEqual(shop_exposed.tutorial_state()["lit"], expected)
            self.assertNotAlmostEqual(editor.view.zoom(), zoom)

    def test_flash_not_cut_short(self) -> None:
        """A flash lasts its full time, whatever flashed before it."""
        figure: MouseFigure = MouseFigure()
        figure.flash(Part.LEFT)
        QTest.qWait(FLASH_MS // 2)
        figure.flash(Part.UP)
        QTest.qWait(FLASH_MS // 2 + 100)
        self.assertEqual(figure.flashed, {Part.LEFT, Part.UP})
        QTest.qWait(FLASH_MS)
        self.assertEqual(figure.flashed, set())

    def test_steps_with_no_text(self) -> None:
        """A step with no text yet shows as "Step N" (#c93b)."""
        text: str = self.page.read_text()
        self.page.write_text(
            text.replace(
                "Press [Undo] to take the move back: the corner goes back.",
                "",
            )
        )
        window_exposed.select(str(self.page))
        window_exposed.panel_button("▶ Play")
        player: NarrationPanel = self.panel().findChildren(NarrationPanel)[0]
        self.assertEqual(player.lines.item(2).text(), "3. Step 3")

    def test_button_only_on_tutorials(self) -> None:
        """A page that is not a tutorial has no [▶ Play]."""
        other: Path = self.place / "notes.md"
        other.write_text("# Notes\n")
        self.top.model.reload_tree()
        window_exposed.select(str(other))
        found: dict[str, object] = window_exposed.panel_state()
        shown: list[str] = [
            str(button["label"])
            for button in cast(list[dict[str, object]], found["buttons"])
        ]
        self.assertNotIn("▶ Play", shown)
        self.assertIn("Open in Browser", shown)
        self.assertEqual(found["page"], str(other))

        # A tutorial's page has it (#d03).
        window_exposed.select(str(self.page))
        found = window_exposed.panel_state()
        self.assertIn(
            {
                "label": "▶ Play",
                "enabled": True,
                "tooltip": "Play this tutorial step by step, in a new tab",
            },
            cast(list[object], found["buttons"]),
        )


if __name__ == "__main__":
    unittest.main()
