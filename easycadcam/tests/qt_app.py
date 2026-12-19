"""The GUI and the HMI, offscreen, for their tests.

Importing this makes the one `QApplication`, drawing offscreen,
before any window or HMI is made.
"""

import atexit
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import books, notes
from layeredtree.gui import app, prompt, window
from PySide6.QtWidgets import QApplication

from easycadcam.program import doc_pages
from easycadcam.program.gui import shop_app
from easycadcam.program.gui.shop_panel import ShopPanel
from easycadcam.program.hmi import machine_panel
from easycadcam.program.hmi.hmi_machine import HMIMachine
from easycadcam.program.make_pat import make_pat
from easycadcam.program.shops import EXAMPLE_SHOP

# Offscreen, before the one `QApplication` is made; the HMI's
# questions answered from `prompt.ANSWERS`.
prompt.use_headless(unattended=True)
APPLICATION: QApplication = window.make_application(headless=True)

# Every window and HMI deleted before Python's exit, ahead of PySide's
# own clean up, which crashed with many of them left.
atexit.register(window.delete_windows)


# Function `process_events()`:
def shop_panel_of(panel: object) -> ShopPanel:
    """Return a window's panel as the shop panel it is (#j88).

    Arguments:
    * `panel` (`object`): The panel.

    Returns:
    * (`ShopPanel`): It.
    """
    assert isinstance(panel, ShopPanel)
    return panel


# Function `process_events()`:
def process_events() -> None:
    """Run Qt's waiting events (no event loop runs in the tests)."""
    APPLICATION.processEvents()


# Function `close_every_window()`:
def close_every_window() -> None:
    """Close and delete every window a test made, so that none keeps
    its timers and listeners running into later tests; the GUI's
    module-wide choices (notes, the library's pages) go back to none
    (`T.d~8` #S1, #S8)."""
    for top in QApplication.topLevelWidgets():
        if isinstance(top, window.Window):
            top.close()
            top.deleteLater()
    process_events()
    notes.use_notes(None)
    doc_pages.use_library(doc_pages.SHIPPED_SHOP)
    window.SELECTION.clear()  # One for every window (`T.d~8` #i91).


# Function `example_window()`:
def example_window(test: unittest.TestCase) -> window.Window:
    """Show a window on the example shop, closed after the test.

    Arguments:
    * `test` (`unittest.TestCase`): The test.

    Returns:
    * (`window.Window`): The window.
    """
    window.WINDOWS.clear()
    test.addCleanup(window.WINDOWS.clear)
    test.addCleanup(close_every_window)
    top: window.Window = window.Window(
        shop_app.ShopApp(EXAMPLE_SHOP / "shop.toml", None)
    )
    top.show()
    return top


# Function `shop_alone()`:
def shop_alone(test: unittest.TestCase) -> None:
    """Leave easycadcam's Guide and the library out of the tree for one
    test, so that its expected trees hold only its own shop and do
    not change as the Guide is written (`T.d~8` #S9, #S11a).

    Arguments:
    * `test` (`unittest.TestCase`): The test, which puts them back
      after.
    """
    test.enterContext(mock.patch.object(books, "DOCS", Path("/no/docs")))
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
    return place, shop_app.ShopApp(place / "shop.toml", None)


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
    top: window.Window = window.Window(
        shop_app.ShopApp(place / "shop.toml", None)
    )
    top.show()
    return place, top


# Function `pat_garage()`:
def pat_garage(
    test: unittest.TestCase,
) -> tuple[Path, window.Window, Path, Path]:
    """Make Garage in a window (`garage_window()`), with settings and
    sources kept in its scratch home, and Pat's shop and notes there
    to follow (`make_pat`, `T.d~8` #S10).

    Arguments:
    * `test` (`unittest.TestCase`): The test.

    Returns:
    * (`tuple[Path, window.Window, Path, Path]`): Garage's directory,
      its window, Pat's shop and Pat's notes.
    """
    place: Path
    top: window.Window
    place, top = garage_window(test)
    test.addCleanup(notes.use_notes, None)
    home: Path = place.parent
    model: app.App = top.model
    model.workspace = home / ".easycadcam" / "workspaces" / "default.toml"
    model.sources_directory = home / "sources"
    shop: Path
    kept: Path
    shop, kept = make_pat(home / "pat")
    model.reload_tree()
    top.redraw()
    return place, top, shop, kept


# Function `drill_template()`:
def drill_template(place: Path) -> None:
    """Give a shop the example shop's drill template, its defining
    files' text the same, so drills may be copied in (`T.d~8` #D18).

    Arguments:
    * `place` (`Path`): The shop's directory.
    """
    home: Path = EXAMPLE_SHOP / "tools" / "drill"
    mine: Path = place / "tools" / "drill"
    mine.mkdir(parents=True, exist_ok=True)
    path: Path
    for path in home.glob("drill.*.toml"):
        (mine / path.name).write_bytes(path.read_bytes())


# Function `garage_with_drill()`:
def garage_with_drill(temporary: str) -> "tuple[Path, app.App]":
    """Return the garage shop with the example shop's first drill
    copied in, its template first (`T.d~8` #D18).

    Arguments:
    * `temporary` (`str`): A scratch directory.

    Returns:
    * (`tuple[Path, app.App]`): The shop's directory and the model.
    """
    place, model = garage(temporary)
    copied_drill(model, place)
    return place, model


# Function `copied_drill()`:
def copied_drill(model: "app.App", place: Path) -> Path:
    """Copy the example shop's first drill into a shop, given our drill
    template first (`T.d~8` #D18).

    Arguments:
    * `model` (`app.App`): The GUI's model.
    * `place` (`Path`): The shop's directory.

    Returns:
    * (`Path`): The drill copied, in the example shop.
    """
    drill: Path = example_drill()
    drill_template(place)
    model.copy_item(drill, place)
    return drill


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
    the "easycadcam" level, the Guide's pages (#h65, #h70), the notes
    layers and "Views" (#j07), so
    that tests of a shop's tree need not change as the root grows.

    Arguments:
    * `labels` (`object`): `TreeView.labels()` or MCP's `tree` (a
      list).

    Returns:
    * (`list[object]`): The shops' and the design's labels.
    """
    # The sections' children as roots, the lines left out (`T.d~8`
    # #j54-#j56).
    roots: list[object] = []
    for section in labels if isinstance(labels, list) else []:
        if section in ("", [""]):
            continue
        if (
            isinstance(section, list)
            and section
            and (
                str(section[0]).startswith("Tree (")
                or str(section[0]).startswith("Designs (")
            )
        ):
            roots.extend(section[1:])
        else:
            roots.append(section)
    found: list[object] = []
    for root in roots:
        # The Guide and the notes layers are top nodes now (`T.d~8`
        # #i03, #i49), and "Views" (#j07, `T.g~6` #S6).
        if (
            isinstance(root, list)
            and root
            and str(root[0]).startswith(("Views", "Sources ("))
        ):
            continue
        # A notes or pages layer, by its label (`T.d~8` #j50).
        if (
            isinstance(root, list)
            and root
            and (
                "(source notes" in str(root[0])
                or "(source pages" in str(root[0])
            )
        ):
            continue
        if (
            isinstance(root, list)
            and root
            and root[0]
            in (
                "Guide",
                "Private Notes",
                "Important",
                "Other",
                "Internal",
                "easycadcam notes",
            )
        ):
            continue
        if not (isinstance(root, list) and root and root[0] == "easycadcam"):
            found.append(root)
            continue
        # A shop's or the design's label ends in its kind, "(shop)".
        for child in root[1:]:
            if (
                isinstance(child, list)
                and child
                and str(child[0]).endswith(")")
            ):
                found.append(child)
    return found
