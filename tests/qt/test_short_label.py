"""A shortened line of text, the message line's kind: selectable, its
whole text copied (`T.was~7` #w73).

Run alone with `python3 -m unittest tests.qt.test_short_label`.
"""

import unittest

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

from layeredtree.gui.undo_bar import ShortLabel

# Imported only to make the application, which the label needs.
from tests import qt_app  # noqa: F401  # pylint: disable=unused-import


class ShortLabelTest(unittest.TestCase):
    """Selectable by the mouse; Copy takes the whole text."""

    def test_copy_whole(self) -> None:
        """A long text shortened on the screen is copied whole."""
        label: ShortLabel = ShortLabel()
        self.addCleanup(label.deleteLater)
        label.resize(60, 20)
        text: str = "a long error message " * 10
        label.show_text(text)
        self.assertNotEqual(label.text(), text)
        self.assertTrue(
            label.textInteractionFlags()
            & Qt.TextInteractionFlag.TextSelectableByMouse
        )
        label.copy_full()
        self.assertEqual(QGuiApplication.clipboard().text(), text)


if __name__ == "__main__":
    unittest.main()
