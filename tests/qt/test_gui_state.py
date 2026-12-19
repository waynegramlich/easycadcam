"""`gui_state`: everything the GUI shows, by area (`T.mi~2` #S2).

Run alone with `python3 -m unittest tests.qt.test_gui_state`.
"""

import unittest
from pathlib import Path

from PySide6.QtWidgets import QWidget

from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import editor_exposed, state, window, window_exposed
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
