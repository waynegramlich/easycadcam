"""The GUI offscreen, for `layeredtree`'s Qt tests (`T.ge~4` #m67).

Importing this makes the one `QApplication`, drawing offscreen,
before any widget is made.  It needs nothing of an application's
own: `easycadcam`'s tests have their own, with shops and the HMI
(`easycadcam/tests/qt_app.py`).
"""

import atexit
import shutil
import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

from layeredtree import notes
from layeredtree.example import TREE
from layeredtree.gui import prompt, window
from layeredtree.gui.app import App
from tests.pat import make_pat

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
    # `processEvents()` never deletes outside an event loop; left
    # alive, every test's widgets slowed each later one (#u48).
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    notes.use_notes(None)
    window.SELECTION.clear()


# Function `scratch_top()`:
def scratch_top(test: unittest.TestCase) -> Path:
    """Return a scratch directory for a test's files, removed after the
    test, every window the test made closed first (`T.pr~6` #u06).

    Arguments:
    * `test` (`unittest.TestCase`): The test.

    Returns:
    * (`Path`): The scratch directory.
    """
    test.addCleanup(close_every_window)
    # `enterContext()` is the `with`; pylint does not know it.
    # pylint: disable-next=consider-using-with
    return Path(test.enterContext(tempfile.TemporaryDirectory()))


# Function `example_window()`:
def example_window(test: unittest.TestCase) -> tuple[Path, window.Window]:
    """Show a window on a scratch copy of the example tree, which the
    test may change, all put away after the test (`T.t~5` #S5).

    Arguments:
    * `test` (`unittest.TestCase`): The test.

    Returns:
    * (`tuple[Path, window.Window]`): The copy's directory and the
      window on it.
    """
    window.WINDOWS.clear()
    test.addCleanup(window.WINDOWS.clear)
    test.addCleanup(close_every_window)
    # `enterContext()` is the `with`; pylint does not know it.
    # pylint: disable-next=consider-using-with
    scratch: str = test.enterContext(tempfile.TemporaryDirectory())
    place: Path = Path(scratch).resolve() / "tree"
    shutil.copytree(TREE, place)
    top: window.Window = window.Window(App(place / TREE_FILE, None))
    top.show()
    process_events()
    return place, top


# The file at the example tree's root.
TREE_FILE: str = "tree.toml"

# The top sections that are not the tree (`T.g~6` #m06-#m11).
OTHER_SECTIONS: tuple[str, ...] = ("Views", "Sources (")


# Function `unwrapped()`:
def unwrapped(labels: object) -> list[object]:
    """Return the tree section's roots, from `TreeView.labels()` or
    MCP's `tree`: the other sections (Views, Sources) and the lines
    between them left out, so that a test of a tree's rows need not
    change as the sections do.

    Arguments:
    * `labels` (`object`): The rows, nested lists.

    Returns:
    * (`list[object]`): The roots under "Tree (...)" and "Designs
      (...)", each with its children.
    """
    roots: list[object] = []
    section: object
    for section in labels if isinstance(labels, list) else []:
        if not isinstance(section, list) or not section or not section[0]:
            continue
        head: str = str(section[0])
        if head.startswith(OTHER_SECTIONS):
            continue
        if head.startswith(("Tree (", "Designs (")):
            roots.extend(section[1:])
        else:
            roots.append(section)
    return roots


# Function `pat_tree()`:
def pat_tree(
    test: unittest.TestCase,
) -> tuple[Path, window.Window, Path, Path]:
    """Show a scratch copy of the example tree (`example_window()`),
    with settings and sources kept in its scratch home, and Pat's tree
    and notes there to follow (`tests.pat`).

    Arguments:
    * `test` (`unittest.TestCase`): The test.

    Returns:
    * (`tuple[Path, window.Window, Path, Path]`): The copy's
      directory, its window, Pat's tree and Pat's notes.
    """
    place: Path
    top: window.Window
    place, top = example_window(test)
    test.addCleanup(notes.use_notes, None)
    home: Path = place.parent
    model: App = top.model
    model.workspace = home / ".layeredtree" / "workspaces" / "default.toml"
    model.sources_directory = home / "sources"
    tree: Path
    kept: Path
    tree, kept = make_pat(home / "pat")
    model.reload_tree()
    top.redraw()
    return place, top, tree, kept


# Function `garage()`:
def garage(temporary: str) -> tuple[Path, App]:
    """Make an empty tree named "Garage" and open it, as
    `easycadcam`'s tests make an empty shop.

    Arguments:
    * `temporary` (`str`): The temporary directory it goes in.

    Returns:
    * (`tuple[Path, App]`): The tree's directory and the model opened
      on it.
    """
    place: Path = Path(temporary).resolve() / "garage"
    place.mkdir()
    (place / TREE_FILE).write_text('name = "Garage"\n', encoding="utf-8")
    return place, App(place / TREE_FILE, None)
