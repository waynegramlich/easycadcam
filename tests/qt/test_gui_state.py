"""`gui_state`: everything the GUI shows, by area (`T.mi~2` #S2).

Run alone with `python3 -m unittest tests.qt.test_gui_state`.
"""

import unittest
from pathlib import Path
from typing import cast
from unittest import mock

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)

from layeredtree.doc_editor import BUILT_IN
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import (
    editor_exposed,
    prompt,
    state,
    window,
    window_exposed,
)
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.gui_states import Change, State, changes
from layeredtree.overrides import override
from layeredtree.tabs import TREE
from tests import qt_app


class GuiStateTest(unittest.TestCase):
    """The example tree's window."""

    @override
    def setUp(self) -> None:
        """The example tree in a window."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)

    def changed(self, before: State) -> dict[str, list[str]]:
        """Return the fields changed since a state, by area."""
        found: dict[str, list[str]] = {}
        each: Change
        for each in changes(before, state.gather()):
            found.setdefault(each.area, []).append(each.name)
        return found

    def test_areas(self) -> None:
        """Each part of the GUI is an area; an unknown one is refused."""
        node: str = self.top.tab_window().tabs[-1].node
        self.assertEqual(
            list(window_exposed.gui_state()),
            [
                "gui",
                "window 0",
                "window 0 > workspace",
                f"window 0 > tab {node}",
            ],
        )
        self.assertEqual(
            list(window_exposed.gui_state("window 0 > workspace")),
            ["window 0 > workspace"],
        )
        with self.assertRaisesRegex(ExposedError, "no area `window 7`"):
            window_exposed.gui_state("window 7")

    def test_sub_tabs(self) -> None:
        """A sub-tab opened or chosen shows as just that; a click on
        the open one changes nothing."""
        before: State = state.gather()
        window_exposed.workspace_tab("Tree")
        self.assertEqual(self.changed(before), {})
        window_exposed.workspace_tab_choose("Views", True)
        self.assertEqual(
            self.changed(before), {"window 0 > workspace": ["chosen"]}
        )
        window_exposed.workspace_tab_choose("Views", False)
        window_exposed.workspace_tab("Views")
        self.assertIn("open", self.changed(before)["window 0 > workspace"])

    def test_tabs(self) -> None:
        """A tab opened is in its window's fields, and an area."""
        page: str = next(
            path
            for path in self.top.tree.opened()
            if Path(path).is_dir() and Path(path) != self.place
        )
        window_exposed.select(page)
        shown = window_exposed.gui_state()
        self.assertIn(page, str(shown["window 0"]["open"]))
        self.assertEqual(shown["window 0"]["focus"], page)
        self.assertEqual(shown["window 0"]["chosen"], [])
        self.assertIn(f"window 0 > tab {page}", shown)
        window_exposed.tab_select(page, True)
        shown = window_exposed.gui_state()
        self.assertEqual(shown["window 0"]["chosen"], [page])
        self.assertEqual(shown["gui"]["selection"], [page])

    def test_preview(self) -> None:
        """Preview ticked is an area of its own."""
        window_exposed.preview_toggle(True)
        shown = window_exposed.gui_state("window 0")
        self.assertIn("window 0 > preview", shown)
        self.assertIs(shown["window 0 > workspace"]["preview"], True)

    def test_editor(self) -> None:
        """A drawing editor is an area, with its modes and drawing."""
        editor: GeometryEditor = GeometryEditor()
        editor_exposed.EDITORS.add(editor)
        self.addCleanup(editor_exposed.EDITORS.discard, editor)
        area: str = state.editor_area(editor_exposed.editor_name(editor))
        before: State = state.gather()
        self.assertEqual(before[area]["open"], editor.mode())
        self.assertIn("Grid", str(before[area]["down"]))
        editor.view.new_box()
        self.assertIn("drawing", self.changed(before)[area])
        self.assertEqual(state.area_of(editor.view.viewport()), area)

    def test_chosen_named(self) -> None:
        """Each kind of thing chosen in a drawing goes by its own name
        (a label was taken for a circle, `T.mi~2` #S13)."""
        editor: GeometryEditor = GeometryEditor()
        self.addCleanup(editor.deleteLater)
        editor.show()
        handle: str = editor_exposed.HANDLES.handle(editor)
        word: str
        names: list[object] = []
        for word in ("New Box", "New Circle", "New Label", "New Arrow"):
            editor_exposed.button(handle, word)
            names.append(state.editor_fields(editor)["selected"])
        drawing = editor.drawing
        self.assertEqual(
            names,
            [
                [drawing.polygons[0].name],
                [drawing.circles[0].name],
                [drawing.labels[0].name],
                [drawing.arrows[0].name],
            ],
        )

    def test_form_rows(self) -> None:
        """A form's labelled fields: on the row itself, or the first in
        a row of several; a row with no label or no field is none."""
        dialog: QDialog = QDialog()
        self.addCleanup(dialog.deleteLater)
        self.assertEqual(state.form_rows(dialog), [])
        layout: QFormLayout = QFormLayout(dialog)
        name: QLineEdit = QLineEdit("mine")
        place: QLineEdit = QLineEdit("/tmp")
        kind: QComboBox = QComboBox()
        kind.addItem("notes")
        several: QHBoxLayout = QHBoxLayout()
        several.addWidget(QPushButton("Choose"))
        several.addWidget(place)
        layout.addRow("Name:", name)
        layout.addRow("Place:", several)
        layout.addRow(QPushButton("No label"))
        layout.addRow(QLineEdit("alone"))
        hidden: QLabel = QLabel("hidden")
        layout.addRow(hidden)
        layout.addRow(QLabel(""))
        hidden.hide()
        layout.addRow("Only said:", QLabel("text"))
        layout.addRow("Kind:", kind)
        self.assertEqual(
            state.form_rows(dialog),
            [("Name:", name), ("Place:", place), ("Kind:", kind)],
        )
        self.assertEqual(
            state.form_fields(dialog)["fields"],
            {"Name:": "mine", "Place:": "/tmp", "Kind:": "notes"},
        )
        self.assertEqual(
            state.form_fields(dialog)["lines"],
            ["Name:", "Place:", "Only said:", "text", "Kind:"],
        )

    def test_buttons_shown(self) -> None:
        """Only the buttons with a label that show are told, and
        whether each can be pressed."""
        holder: QWidget = QWidget()
        self.addCleanup(holder.deleteLater)
        row: QHBoxLayout = QHBoxLayout(holder)
        for label in ("&Copy", "Greyed", "Gone", ""):
            row.addWidget(QPushButton(label))
        buttons: list[QPushButton] = holder.findChildren(QPushButton)
        buttons[1].setEnabled(False)
        buttons[2].hide()
        self.assertEqual(
            state.buttons_of(holder), {"Copy": True, "Greyed": False}
        )

    def test_scrollers(self) -> None:
        """What scrolls in each area: the tree, the Preview's page, a
        tab's page; nothing elsewhere."""
        node: str = self.top.tab_window().tabs[-1].node
        self.assertIs(state.scroller("window 0 > workspace"), self.top.tree)
        self.assertIs(
            state.scroller("window 0 > preview"), self.top.preview.page
        )
        self.assertIs(
            state.scroller(f"window 0 > tab {node}"),
            state.shown_browser(self.top.tab_panels[node]),
        )
        self.assertIsNone(state.scroller("window 0 > tab /none"))
        self.assertIsNone(state.scroller("gui"))

    def test_two_tabs_apart(self) -> None:
        """Each tab has its own page to scroll, and its width only
        while it is open."""
        for name in ("fruit", "vegetables"):
            self.top.open_path(str(self.place / name))
            window_exposed.panel_tab("Page")
        nodes: list[str] = list(self.top.tab_panels)
        found: list[object] = [
            state.scroller(f"window 0 > tab {self.place / name!s}")
            for name in ("fruit", "vegetables")
        ]
        self.assertNotIn(None, found)
        self.assertIsNot(found[0], found[1])
        self.assertEqual(
            found,
            [
                state.shown_browser(
                    self.top.tab_panels[str(self.place / name)]
                )
                for name in ("fruit", "vegetables")
            ],
        )
        for tab in self.top.tab_window().tabs:
            shown: State = state.gather()
            self.assertEqual(
                list(cast(dict[str, int], shown["window 0"]["widths"])),
                shown["window 0"]["open"],
            )
            if tab.node in nodes and tab.eye:
                window_exposed.tab_close(tab.node)

    def test_no_page(self) -> None:
        """A tab, and the Preview, with no page say ""."""
        panel = self.top.tab_panels[self.top.tab_window().tabs[-1].node]
        with mock.patch.object(type(panel), "shown_page", return_value=None):
            self.assertEqual(state.panel_fields(panel)["page"], "")
        with mock.patch.object(
            type(self.top.preview_pane), "page_file", return_value=(None, "")
        ):
            self.assertEqual(state.preview_fields(self.top)["page"], "")

    def test_form_floats(self) -> None:
        """A form floating in the window is an area, until it goes."""
        self.assertNotIn("window 0 > form", state.gather())
        window_exposed.workspace_tab("Sources")
        window_exposed.top_button("Add Source")
        self.assertIn("window 0 > form", state.gather())
        box = self.top.findChildren(prompt.FloatingBox)[0]
        self.assertEqual(state.area_of(box.dialog), "window 0 > form")
        box.hide()
        self.assertEqual(state.open_forms(self.top), [])

    def test_no_window(self) -> None:
        """With no window, the GUI says just that."""
        with mock.patch.object(window, "WINDOWS", []):
            self.assertEqual(state.gui_area(), {"windows": 0})

    def test_page_edited(self) -> None:
        """A tab says which page it shows, and the one edited with what
        is typed."""
        page: Path = self.place / "fruit" / "README.md"
        with mock.patch.object(
            self.top, "editor_command", return_value=BUILT_IN
        ):
            self.top.edit_page(page)
        panel = self.top.panels[self.top.current]
        shown = state.panel_fields(panel)
        self.assertEqual(shown["page"], str(page))
        self.assertEqual(shown["editing"], str(page))
        self.assertEqual(
            shown["typed"], page.read_text(encoding="utf-8").splitlines()
        )

    def test_editor_buttons(self) -> None:
        """A drawing editor's buttons staying down, only while down,
        and those greyed."""
        editor: GeometryEditor = GeometryEditor()
        self.addCleanup(editor.deleteLater)
        editor.show()
        shown = state.editor_fields(editor)
        self.assertIn("Grid", cast(list[str], shown["down"]))
        self.assertIn("Undo", cast(list[str], shown["greyed"]))
        self.assertNotIn("Fit", cast(list[str], shown["greyed"]))
        editor.button_actions["Grid"].trigger()
        shown = state.editor_fields(editor)
        self.assertNotIn("Grid", cast(list[str], shown["down"]))

    def test_no_row(self) -> None:
        """A part with no row of tabs has none open."""
        self.assertEqual(
            state.row_fields(None),
            {"tabs": [], "open": "", "chosen": [], "barred": {}},
        )

    def test_missing_diagram(self) -> None:
        """The Preview says which image has no diagram, and the tree
        which row was clicked last; with neither, "" for each."""
        page: Path = self.place / "plan.md"
        page.write_text("# Plan\n\n![Plan](plan.svg)\n", encoding="utf-8")
        self.top.model.reload_tree()
        window_exposed.preview_toggle(True)
        window_exposed.select(str(self.place / "fruit"))
        shown: State = state.gather()
        self.assertEqual(shown["window 0 > preview"]["missing"], "")
        window_exposed.select(str(page))
        shown = state.gather()
        self.assertEqual(shown["window 0 > preview"]["page"], str(page))
        self.assertEqual(
            shown["window 0 > preview"]["missing"], "No diagram plan"
        )
        item = self.top.tree.item_at_path(page)
        assert item is not None
        self.assertEqual(shown["window 0 > workspace"]["current"], "")
        self.top.tree.setCurrentItem(item)
        shown = state.gather()
        self.assertEqual(shown["window 0 > workspace"]["current"], str(page))

    def test_area_of(self) -> None:
        """A widget's area is the innermost it is in."""
        node: str = self.top.tab_window().tabs[-1].node
        window_exposed.preview_toggle(True)
        cases: list[tuple[QWidget | None, str]] = [
            (None, ""),
            (QWidget(), ""),
            (self.top, "window 0"),
            (self.top.tab_bar, "window 0"),
            (self.top.tree.viewport(), "window 0 > workspace"),
            (self.top.preview.page, "window 0 > preview"),
            (self.top.tab_panels[node].title, f"window 0 > tab {node}"),
        ]
        widget: QWidget | None
        area: str
        for widget, area in cases:
            with self.subTest(area=area):
                self.assertEqual(state.area_of(widget), area)
        self.assertNotEqual(node, TREE)


if __name__ == "__main__":
    unittest.main()
