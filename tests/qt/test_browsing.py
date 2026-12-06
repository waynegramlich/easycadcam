"""The Browsing tab: other shops mixed into one's own (`T.d~8` #S6).

Run alone with `python3 -m unittest tests.qt.test_browsing`.
"""

import shutil
import unittest
from pathlib import Path

from PySide6.QtWidgets import QTreeWidgetItem, QTreeWidgetItemIterator

from scraftcam.program.gui import window, window_exposed
from scraftcam.program.gui.browsing import BROWSING_TAB, OTHER_LAYER_COLOR
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app


# Function `flat()`:
def flat(labels: object) -> list[str]:
    """Return every label of a tree's labels, depth first.

    Arguments:
    * `labels` (`object`): `TreeView.labels()`.

    Returns:
    * (`list[str]`): The labels.
    """
    found: list[str] = []
    if isinstance(labels, str):
        return [labels]
    if isinstance(labels, list):
        for each in labels:
            found.extend(flat(each))
    return found


class BrowsingTest(unittest.TestCase):
    """The Garage shop, browsed against the example shop."""

    def setUp(self) -> None:
        """Garage with the example shop's HSS, one copy changed."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.garage_window(self)
        materials: Path = self.place / "tools" / "materials"
        materials.mkdir(parents=True)
        for name in ("hss", "carbide"):
            shutil.copytree(
                EXAMPLE_SHOP / "tools" / "materials" / name, materials / name
            )
        changed: Path = materials / "carbide" / "carbide.toml"
        changed.write_text(changed.read_text() + "# Mine.\n")
        self.top.model.reload_tree()
        self.top.redraw()

    def test_browse(self) -> None:
        """[Browse] opens one tab; the library's items show beside the
        shop's, marked; an identical copy once, a changed one again as
        `NAME.1`; a click opens the node's tab."""
        self.assertEqual(window_exposed.browsing()["tree"], [])
        window_exposed.top_button("Browse")
        self.assertIn(BROWSING_TAB, self.top.tab_panels)
        shown: dict[str, object] = window_exposed.browsing()
        self.assertIn("Garage", str(shown["compared"]))
        labels: list[str] = flat(shown["tree"])
        marked: list[str] = [
            label for label in labels if label.endswith("(example shop)")
        ]
        self.assertTrue(marked)
        self.assertTrue(any(label.startswith("HSS (") for label in labels))
        self.assertFalse(
            any(label.casefold().startswith("hss.") for label in labels)
        )
        self.assertTrue(any(label.startswith("carbide.1") for label in labels))
        # Grey, read only (#h67d, #h78).
        view = self.top.browse_view
        assert view is not None
        greys: list[str] = []
        found: QTreeWidgetItemIterator = QTreeWidgetItemIterator(view.tree)
        while found.value() is not None:
            item: QTreeWidgetItem = found.value()
            if item.text(0).endswith("(example shop)"):
                greys.append(item.foreground(0).color().name())
            found += 1
        self.assertTrue(greys)
        self.assertEqual(set(greys), {OTHER_LAYER_COLOR})
        machines: Path = EXAMPLE_SHOP / "machines"
        label: str = window_exposed.browse_select(str(machines))
        self.assertTrue(label)
        window_exposed.top_button("Browse")
        self.assertEqual(list(self.top.tab_panels).count(BROWSING_TAB), 1)


if __name__ == "__main__":
    unittest.main()
