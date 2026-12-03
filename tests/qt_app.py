"""The GUI and the HMI, offscreen, for their tests.

Importing this makes the one `QApplication`, drawing offscreen,
before any window or HMI is made.
"""

import atexit
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QApplication

from scraftcam import books
from scraftcam.gui import app, prompt, window
from scraftcam.hmi import machine_panel
from scraftcam.hmi.hmi_machine import HMIMachine
from scraftcam.shops import EXAMPLE_SHOP

# Offscreen, before the one `QApplication` is made; the HMI's
# questions answered from `prompt.ANSWERS`.
prompt.use_headless(unattended=True)
APPLICATION: QApplication = window.make_application(headless=True)

# Every window and HMI deleted before Python's exit, ahead of PySide's
# own clean up, which crashed with many of them left.
atexit.register(window.delete_windows)


# Function `process_events()`:
def process_events() -> None:
    """Run Qt's waiting events (no event loop runs in the tests)."""
    APPLICATION.processEvents()


# Function `close_every_window()`:
def close_every_window() -> None:
    """Close and delete every window a test made, so that none keeps
    its timers and listeners running into later tests."""
    for top in QApplication.topLevelWidgets():
        if isinstance(top, window.Window):
            top.close()
            top.deleteLater()
    process_events()


# Function `shop_alone()`:
def shop_alone(test: unittest.TestCase) -> None:
    """Leave scraftcam's Guide and the library out of the tree for one
    test, so that its expected trees hold only its own shop and do
    not change as the Guide is written (`T.d~8` #S9, #S11a).

    Arguments:
    * `test` (`unittest.TestCase`): The test, which puts them back
      after.
    """
    test.enterContext(
        mock.patch.object(books, "GUIDE", Path("/no/docs/SUMMARY.md"))
    )
    test.enterContext(
        mock.patch.object(app, "LIBRARY", Path("/no/library/shop.toml"))
    )


# Function `garage()`:
def garage(temporary: str) -> tuple[Path, app.App]:
    """Make an empty shop named "Garage" and open it.

    Arguments:
    * `temporary` (`str`): The temporary directory it goes in.

    Returns:
    * (`tuple[Path, app.App]`): The shop's directory and the model
      opened on it.
    """
    place: Path = Path(temporary).resolve() / "garage"
    place.mkdir()
    (place / "shop.toml").write_text('name = "Garage"\n')
    return place, app.App(place / "shop.toml", None)


# Function `garage_window()`:
def garage_window(test: unittest.TestCase) -> tuple[Path, window.Window]:
    """Make the "Garage" shop in a temporary directory, shown in a
    window, all put away after the test.

    Arguments:
    * `test` (`unittest.TestCase`): The test.

    Returns:
    * (`tuple[Path, window.Window]`): The shop's directory and the
      window on it.
    """
    window.WINDOWS.clear()
    test.addCleanup(window.WINDOWS.clear)
    test.addCleanup(close_every_window)
    # `enterContext()` is the `with`; pylint does not know it.
    # pylint: disable-next=consider-using-with
    temporary: str = test.enterContext(tempfile.TemporaryDirectory())
    place: Path = garage(temporary)[0]
    top: window.Window = window.Window(app.App(place / "shop.toml", None))
    top.show()
    return place, top


# Function `example_drill()`:
def example_drill() -> Path:
    """The example shop's first drill, as `glob()` finds it.

    Returns:
    * (`Path`): The drill's `.toml`.
    """
    return next(
        (EXAMPLE_SHOP / "tools" / "drill").glob(
            "instances/*_drill/*_drill.toml"
        )
    )


# Function `make_hmi()`:
def make_hmi(machine: HMIMachine) -> machine_panel.HMI:
    """Make an HMI, with no questions waiting.

    Its timer runs, but nothing runs Qt's loop, so `poll()` runs only
    when a test calls it.

    Arguments:
    * `machine` (`HMIMachine`): The LinuxCNC back end.

    Returns:
    * (`machine_panel.HMI`): The HMI, its speed slider up to 10x.
    """
    prompt.ANSWERS.clear()
    prompt.ASKED.clear()
    return machine_panel.HMI(machine, 10.0)


# Function `unwrapped()`:
def unwrapped(labels: object) -> list[object]:
    """Return a tree's labels as the roots under the one root were
    before it (`T.d~8` #a53): the shops, then the design, without
    the "scraftcam" and "Shops" levels and Documentation, so that
    tests of a shop's tree need not change as the root grows.

    Arguments:
    * `labels` (`object`): `TreeView.labels()` or MCP's `tree` (a
      list).

    Returns:
    * (`list[object]`): The shops' and the design's labels.
    """
    found: list[object] = []
    for root in labels if isinstance(labels, list) else []:
        if not (isinstance(root, list) and root and root[0] == "scraftcam"):
            found.append(root)
            continue
        for child in root[1:]:
            if isinstance(child, list) and child and child[0] == "Shops":
                found.extend(child[1:])
            elif isinstance(child, list) and child[:1] != ["Documentation"]:
                found.append(child)
    return found
