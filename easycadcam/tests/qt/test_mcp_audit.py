"""Every control the GUI shows has an MCP call (the user's rule,
`T.g~6` #0, #b34): a new button or slider with no MCP route fails here."""

import re
import shutil
import unittest
from pathlib import Path

import layeredtree
from layeredtree.exposed import exposed
from layeredtree.gui import window, window_exposed
from layeredtree.gui.app import App
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.gui.narration import NarrationPanel
from layeredtree.gui.tab_bar import TabBar
from layeredtree.gui.views import HELP_ARROW, Panel
from layeredtree.overrides import override
from PySide6.QtWidgets import (
    QAbstractButton,
    QCheckBox,
    QLabel,
    QPushButton,
    QSlider,
    QTabBar,
    QToolButton,
    QWidget,
)

from easycadcam.program.doc_pages import SHIPPED_SHOP
from easycadcam.program.gui import outline_exposed
from easycadcam.program.gui.outline_editor import CADEditor
from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.hmi import hmi_exposed
from easycadcam.program.shops import EXAMPLE_SHOP
from tests import qt_app

# A tutorial to play.
RECORDING: Path = (
    Path(__file__).resolve().parent.parent / "steps" / "move_a_corner.steps.md"
)


# The test suites of both parts, searched for each call's name
# (`layeredtree`'s own Qt tests call the base's, `T.ge~4` #m67):
# `layeredtree`'s beside its package, in its checkout (`T.pr~6` #s77;
# not in its wheel, #u05).
TESTS: Path = Path(__file__).resolve().parent.parent
BASE_TESTS: Path = Path(layeredtree.__file__).resolve().parents[1] / "tests"


# Function `untested()`:
def untested() -> list[str]:
    """Return each exposed call that no test, recording or tutorial
    names (`T.g~6` #j41).

    A name counts when it is called (`X_exposed.NAME(`), quoted
    (`"NAME"`), a recording's step (`do: NAME`) or a client's `call
    NAME`; a name that only appears in passing does not.

    Returns:
    * (`list[str]`): The calls' full names.
    """
    # Every test file's text, this audit's route table left out: it
    # names calls without calling them.
    texts: list[str] = [
        path.read_text(encoding="utf-8")
        for path in sorted([*TESTS.rglob("*"), *BASE_TESTS.rglob("*")])
        if path.is_file() and path.suffix in (".py", ".md", ".toml")
    ]
    text: str = "\n".join(texts)
    table: re.Pattern[str] = re.compile(
        r"^def route\(.*?^def missing\(", re.MULTILINE | re.DOTALL
    )
    text = table.sub("", text)

    # Each call looked for by its short name.
    missed: list[str] = []
    for full in sorted(exposed.REGISTRY):
        name: str = full.rsplit(".", 1)[1]
        pattern: str = (
            rf"(_exposed\.{name}\(|[\"']{name}[\"']|do: {name}\b"
            rf"|\bcall {name}\b)"
        )
        if not re.search(pattern, text):
            missed.append(full)
    return missed


# Function `inside()`:
def inside(widget: QWidget, kind: type[QWidget]) -> bool:
    """Tell whether a widget is inside one of a kind.

    Arguments:
    * `widget` (`QWidget`): The widget.
    * `kind` (`type[QWidget]`): The kind looked for.

    Returns:
    * (`bool`): True when one of its parents is of that kind.
    """
    parent: QWidget | None = widget.parentWidget()
    while parent is not None:
        if isinstance(parent, kind):
            return True
        parent = parent.parentWidget()
    return False


# Function `route()`:
def route(top: window.Window, control: QWidget) -> str:
    """Return the MCP call that works a control, "" for none.

    Arguments:
    * `top` (`window.Window`): The window it is in.
    * `control` (`QWidget`): A button or a slider.

    Returns:
    * (`str`): The call's name.
    """
    # A tutorial's controls first: they sit inside its editor.
    tabs: TabBar = top.tab_bar
    if inside(control, NarrationPanel):
        if isinstance(control, QSlider):
            return "tutorial_speed"
        return "panel_button" if isinstance(control, QPushButton) else ""
    if isinstance(control, QSlider):
        return ""
    routes: list[tuple[bool, str]] = [
        (control in top.buttons.values(), "top_button"),
        # The layers' switches, a source's ▾, [Add Source] (`T.d~8` #S4).
        (
            isinstance(control, QCheckBox)
            and control.objectName().startswith("layerSwitch:"),
            "layer_switch",
        ),
        (control.objectName().startswith("layerSource:"), "layer_source"),
        (control.objectName() == "layerAddSource", "layer_add_source"),
        (
            control in (top.undo_bar.undo_button, top.undo_bar.redo_button),
            "history_button",
        ),
        (control in tabs.pages, "tab_page"),
        # The preview tab's box (`T.d~8` #i70).
        (control is top.preview_box, "preview_toggle"),
        # The search's "Also N hidden by FILTER" links (`T.g~6` #j40).
        (control is top.search.hidden, "search_untick"),
        (control in tabs.closers, "tab_close"),
        (control.objectName().startswith(HELP_ARROW), "field_help"),
        # Qt's scroll arrows on a narrow panel's inner tabs only reach
        # a tab, which `panel_tab` picks by name (`T.d~8` #e48).
        (
            isinstance(control, QToolButton) and inside(control, QTabBar),
            "panel_tab",
        ),
        (inside(control, CADEditor), "button"),
        (inside(control, GeometryEditor), "button"),
        (
            inside(control, Panel) and isinstance(control, QPushButton),
            "panel_button",
        ),
    ]
    return next((name for found, name in routes if found), "")


# Function `missing()`:
def missing(top: window.Window) -> list[str]:
    """Return each shown button, slider or label with links that has
    no MCP call (links: `T.g~6` #j40).

    Arguments:
    * `top` (`window.Window`): The window.

    Returns:
    * (`list[str]`): Each one's kind and label (or tooltip).
    """
    controls: list[QWidget] = [
        *top.findChildren(QAbstractButton),
        *top.findChildren(QSlider),
        *(
            label
            for label in top.findChildren(QLabel)
            if "<a " in label.text() and not label.openExternalLinks()
        ),
    ]
    return [
        f"{type(control).__name__} "
        + (
            control.text()
            if isinstance(control, (QAbstractButton, QLabel))
            and control.text()
            else control.toolTip()
        )
        for control in controls
        if control.isVisibleTo(top) and not route(top, control)
    ]


class AuditTest(unittest.TestCase):
    """Every shown button reached by an MCP call."""

    @override
    def setUp(self) -> None:
        """A window on the example shop showing a tool, `machines/` and
        the shop's root, each in its tab."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.assertTrue(window_exposed.__name__)
        self.model: App = ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        self.top: window.Window = window.Window(self.model)
        self.top.show()
        nodes: list[str] = list(self.top.tree.nodes)
        self.drill: str = next(
            path for path in nodes if path.endswith("_drill.toml")
        )
        for path in (
            self.drill,
            next(path for path in nodes if path.endswith("/machines")),
            str(EXAMPLE_SHOP / "shop.toml"),
        ):
            self.top.click_node(path)
        qt_app.process_events()

    def route(self, button: QAbstractButton) -> str:
        """Return the MCP call that presses a button, "" for none.

        Arguments:
        * `button` (`QAbstractButton`): The button.

        Returns:
        * (`str`): The call's name.
        """
        return route(self.top, button)

    def test_every_button_has_a_call(self) -> None:
        """No shown button lacks an MCP call."""
        self.assertEqual(missing(self.top), [])
        for name in (
            "top_button",
            "history_button",
            "tab_name",
            "tab_close",
            "field_help",
            "panel_button",
        ):
            self.assertTrue(exposed.lookup(name).name, name)

    def test_every_call_is_tested(self) -> None:
        """Every exposed call, the window's, the outline editor's and
        the HMI's, is named by some test (`T.g~6` #j41)."""
        for module in (window_exposed, outline_exposed, hmi_exposed):
            self.assertTrue(module.__name__)
        self.assertEqual(untested(), [])

    def test_links_need_a_call(self) -> None:
        """A shown label with a link and no call is missed; the
        search's hidden hits line has `search_untick` (`T.g~6`
        #j40)."""
        self.assertEqual(
            route(self.top, self.top.search.hidden), "search_untick"
        )
        stray: QLabel = QLabel('<a href="x">stray</a>', self.top)
        stray.show()
        self.assertIn('QLabel <a href="x">stray</a>', missing(self.top))
        stray.deleteLater()

    def test_field_help_and_history(self) -> None:
        """`field_help` opens and closes a field's ▶; `history_button`
        refuses a greyed [Undo], saying why."""
        self.top.click_node(self.drill)
        self.assertTrue(exposed.call("field_help", {"key": "name"}))
        self.assertFalse(exposed.call("field_help", {"key": "name"}))
        with self.assertRaises(exposed.ExposedError):
            exposed.call("field_help", {"key": "no_such_field"})
        with self.assertRaisesRegex(exposed.ExposedError, "greyed"):
            exposed.call("history_button", {"label": "Undo"})
        arrow: QToolButton | None = self.top.tab_panels[self.drill].findChild(
            QToolButton, f"{HELP_ARROW}name"
        )
        self.assertIsNotNone(arrow)


class PagesAuditTest(unittest.TestCase):
    """The controls of pages and tutorials (`T.d~8` #d07): a page we
    ship, a tutorial's page, and the tutorial playing."""

    def test_pages_and_tutorials(self) -> None:
        """No control shown on them lacks an MCP call."""
        place: Path
        top: window.Window
        place, top = qt_app.garage_window(self)
        page: Path = place / RECORDING.name
        shutil.copyfile(RECORDING, page)
        top.model.reload_tree()
        shown: list[str] = []
        # The drills' page we ship, in its [Page] tab (`T.d~8` #d33a).
        window_exposed.select(str(SHIPPED_SHOP / "tools" / "drill"))
        window_exposed.panel_tab("Page")
        shown.extend(missing(top))
        window_exposed.select(str(page))
        shown.extend(missing(top))
        window_exposed.panel_button("▶ Play")
        qt_app.process_events()
        self.assertTrue(top.findChildren(NarrationPanel))
        shown.extend(missing(top))
        self.assertEqual(shown, [])


if __name__ == "__main__":
    unittest.main()
