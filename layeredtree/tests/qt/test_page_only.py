"""Tests of nodes that are only pages: [Page] alone (`T.d~8` #e41)."""

import unittest
from unittest import mock

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QDialog,
    QPushButton,
    QRadioButton,
    QWidget,
)

from layeredtree.gui import prompt
from layeredtree.tests import qt_app


class RadioTest(unittest.TestCase):
    """`prompt.ask_radio()`: [Continue] ungreys once one is chosen
    (`T.d~8` #e44, found on the tour)."""

    def test_continue(self) -> None:
        """Greyed at first; a choice ungreys it; the choice is given."""
        # The host and its dialog put away after, or a later test's
        # dialog finds freed memory (a crash, `T.t~5` #S7).
        host: QWidget = QWidget()
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(host.deleteLater)
        seen: list[bool] = []

        # Choose the second, once the question is up.
        def choose() -> None:
            """Note [Continue] before and after a choice, then press it."""
            box: QDialog = host.findChildren(QDialog)[0]
            go: QPushButton = next(
                button
                for button in box.findChildren(QPushButton)
                if button.text() == "Continue"
            )
            seen.append(go.isEnabled())
            box.findChildren(QRadioButton)[1].click()
            seen.append(go.isEnabled())
            go.click()

        self.enterContext(mock.patch.object(prompt, "UNATTENDED", False))
        QTimer.singleShot(0, choose)
        answer: str | None = prompt.ask_radio(
            host, "T", "M", [("a", "x"), ("b", "y")]
        )
        self.assertEqual(seen, [False, True])
        self.assertEqual(answer, "b")


if __name__ == "__main__":
    unittest.main()
