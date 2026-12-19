"""Tests for `layeredtree.gui.tree_preview`: the preview tab
beside the tree tab (`T.g~6` #g88, `T.d~8` #i39-#i70)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.gui import window, window_exposed
from layeredtree.gui.acting import ActingTest
from layeredtree.overrides import override

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.shops import EXAMPLE_SHOP
from tests import qt_app

# The MCP calls are registered when their module is imported.
EXPOSED: object = window_exposed


class ShopFilesTest(ActingTest):
    """A shop holding the drill's template directory, as the user's
    shops copied before the pages were written: no `README.md`."""

    @override
    def setUp(self) -> None:
        """The garage with `tools/drill/`'s outline and drawing, in a
        window with Preview ticked."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        temporary: str = self.enterContext(tempfile.TemporaryDirectory())
        place: Path = qt_app.garage(temporary)[0]
        qt_app.drill_template(place)
        drill: Path = place / "tools" / "drill"
        svg: Path = EXAMPLE_SHOP / "tools/drill/drill.mechdraw.svg"
        (drill / svg.name).write_bytes(svg.read_bytes())
        self.outline: Path = drill / "drill.mechdraw.toml"
        self.drawing: Path = drill / svg.name
        self.top: window.Window = window.Window(ShopApp(place / "shop.toml"))
        self.top.show()
        self.act("preview_toggle", on=True)
        qt_app.process_events()

    def test_files_show_themselves(self) -> None:
        """A shop's outline shows its own text and its drawing the
        drawing, not their kind's page (`T.g~6` #k05: every click
        in `tools/end_mill/` showed "End mills")."""
        # The outline: its own text.
        self.act("select", path=str(self.outline))
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.text)
        self.assertEqual(
            self.top.preview.text.toPlainText(),
            self.outline.read_text(encoding="utf-8"),
        )

        # The drawing: drawn, not its text.
        self.act("select", path=str(self.drawing))
        self.assertIs(
            self.top.preview.currentWidget(), self.top.preview.drawing
        )
        self.assertTrue(self.top.preview.drawing.renderer().isValid())


if __name__ == "__main__":
    unittest.main()
