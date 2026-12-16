"""Tests of the Qt tests' bench (`tests/qt_app.py`)."""

import unittest

from PySide6.QtWidgets import QApplication, QLabel, QWidget

from tests import qt_app


class CloseEveryWindowTest(unittest.TestCase):
    """What a test leaves is gone before the next (#u48)."""

    def test_widgets_deleted(self) -> None:
        """Every widget a test made is deleted, not only closed:
        left alive, they slowed every later test."""
        top: QWidget = QWidget()
        QLabel("child", top)
        top.show()
        stray: QLabel = QLabel("never shown")
        qt_app.process_events()
        self.assertGreaterEqual(len(QApplication.allWidgets()), 3)
        qt_app.close_every_window()
        self.assertEqual(QApplication.allWidgets(), [])
        with self.assertRaises(RuntimeError):
            stray.text()


if __name__ == "__main__":
    unittest.main()
