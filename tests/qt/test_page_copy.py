"""Tests of [Copy to my shop] on a page we ship (`T.d~8` #D10,
#c89a)."""

import tomllib
import unittest
from pathlib import Path
from typing import cast
from unittest import mock

from scraftcam import copying
from scraftcam.doc_pages import MIRROR, SHIPPED, node_page
from scraftcam.gui import window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.views import COPY_PAGE, Panel
from tests import qt_app


class PageCopyTest(unittest.TestCase):
    """A garage shop, and the drills' page we ship."""

    def setUp(self) -> None:
        """The garage shop with a drill, in a window."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        self.model: App = self.top.model
        drills: Path = self.place / "tools" / "drills"
        drills.mkdir(parents=True)
        self.drill: Path = drills / "plain.toml"
        self.drill.write_text('kind = "drill"\nname = "Plain"\n')
        self.model.reload_tree()
        self.page: Path = MIRROR / "tools" / "drills" / "README.md"
        self.copy: Path = self.place / "tools" / "drills" / "README.md"

    def panel(self) -> Panel:
        """Return the window's current panel."""
        return self.top.panels[self.top.current]

    def test_copy_and_undo(self) -> None:
        """The copy goes beside the items, is recorded, becomes their
        page, and greys the button; [Undo] takes it away."""
        # The page we ship, its button live.
        window_exposed.select(str(self.page))
        button = self.panel().page_copy_button
        self.assertTrue(button.isVisibleTo(self.panel()))
        self.assertTrue(button.isEnabled(), button.toolTip())
        self.assertEqual(node_page(self.drill, self.place), self.page)

        # Pressed: copied, recorded, the items' page now.
        said: str = window_exposed.panel_button(COPY_PAGE)
        self.assertIn("Copied to tools/drills/README.md", said)
        self.assertEqual(self.copy.read_bytes(), self.page.read_bytes())
        record: dict[str, object] = tomllib.loads(
            (self.place / copying.COPIES).read_text()
        )
        self.assertEqual(
            record["copies"],
            [
                {
                    "path": "tools/drills/README.md",
                    "from_shop": SHIPPED,
                    "from_place": str(MIRROR.resolve()),
                    "from_path": "tools/drills/README.md",
                    "sha256": copying.digest(self.page),
                    "date": record["copies"][0]["date"],  # type: ignore[index]
                }
            ],
        )
        self.assertEqual(node_page(self.drill, self.place), self.copy)
        self.assertFalse(button.isEnabled())
        self.assertIn("has it already", button.toolTip())

        # The copy's own panel says how it stands.
        window_exposed.select(str(self.copy))
        found: dict[str, object] = window_exposed.panel_state()
        self.assertIn(f"Same as in {SHIPPED}", str(found["origin"]))
        self.assertEqual(found["page"], str(self.copy))

        # [Undo] takes it away.
        window_exposed.history_button("Undo")
        self.assertFalse(self.copy.exists())
        self.assertEqual(node_page(self.drill, self.place), self.page)

    def test_open_in_browser(self) -> None:
        """[Open in Browser] opens the page's `.html` where it is when
        its path is not hidden (`T.d~8` #D13)."""
        window_exposed.select(str(self.page))
        with mock.patch(
            "PySide6.QtGui.QDesktopServices.openUrl", return_value=True
        ) as opened:
            said: str = window_exposed.panel_button("Open in Browser")
        html: Path = self.page.with_suffix(".html").resolve()
        self.assertIn(f"Opened {html} in your browser.", said)
        self.assertEqual(
            opened.call_args.args[0].toLocalFile(),
            str(self.page.with_suffix(".html").resolve()),
        )

    def test_greyed_without_a_shop(self) -> None:
        """No shop of one's own: greyed, saying why."""
        self.model.shop = None
        window_exposed.select(str(self.page))
        button = self.panel().page_copy_button
        self.assertFalse(button.isEnabled())
        self.assertIn(
            {
                "label": COPY_PAGE,
                "enabled": False,
                "tooltip": "No shop of your own is open",
            },
            cast(list[object], window_exposed.panel_state()["buttons"]),
        )


if __name__ == "__main__":
    unittest.main()
