"""The GUI offscreen, for `layeredtree`'s Qt tests (`T.ge~4` #m67).

Importing this makes the one `QApplication`, drawing offscreen,
before any widget is made.  It needs nothing of an application's
own: `easycadcam`'s tests have their own, with shops and the HMI
(`easycadcam/tests/qt_app.py`).
"""

import atexit

from PySide6.QtWidgets import QApplication

from layeredtree import notes
from layeredtree.gui import prompt, window

# Offscreen, before the one `QApplication` is made; questions
# answered from `prompt.ANSWERS`.
prompt.use_headless(unattended=True)
APPLICATION: QApplication = window.make_application(headless=True)

# Every window deleted before Python's exit, ahead of PySide's own
# clean up.
atexit.register(window.delete_windows)


# Function `process_events()`:
def process_events() -> None:
    """Run Qt's waiting events (no event loop runs in the tests)."""
    APPLICATION.processEvents()


# Function `close_every_window()`:
def close_every_window() -> None:
    """Close and delete every top level widget a test made, so that
    none keeps its timers running into later tests; the GUI's
    module-wide choices go back to none."""
    for top in QApplication.topLevelWidgets():
        top.close()
        top.deleteLater()
    process_events()
    notes.use_notes(None)
    window.SELECTION.clear()
