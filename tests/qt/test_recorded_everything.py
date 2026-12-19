"""Every action in the GUI is recorded as its MCP call (`R.ldr`,
`T.ge~4` #u34): each control shown is clicked while a run is recorded,
and each must take a step, which says what the click really changed
(`T.mi~2` #S13); the drawing editors' own calls replay what a person
does in a drawing."""

import re
import tomllib
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractButton,
    QDialog,
    QFileDialog,
    QMessageBox,
    QWidget,
)

from layeredtree import launches
from layeredtree.exposed import exposed
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import (
    editor_exposed,
    gui_recorder,
    recorded_actions,
    state,
    window,
    window_exposed,
)
from layeredtree.gui.geometry_editor import GeometryEditor, spot_text
from layeredtree.gui.mode_tabs import ModeTab
from layeredtree.gui.views import new_diagram
from layeredtree.gui_states import Change, State, change_tables, changes
from layeredtree.overrides import override
from layeredtree.replays import differing, merged, table_changes
from tests import qt_app

# The window's calls, registered by importing them.
EXPOSED: object = window_exposed

# Never pressed here: they end the run.
NOT_PRESSED: frozenset[str] = frozenset({"Exit", "Stop All"})


# Function `label()`:
def label(widget: QWidget) -> str:
    """Return how a control is named in a failure.

    Arguments:
    * `widget` (`QWidget`): The control.

    Returns:
    * (`str`): Its kind and label.
    """
    if isinstance(widget, ModeTab):
        return f"tab [{widget.owner.strip.names[widget.place]}]"
    if isinstance(widget, QAbstractButton):
        return f"{type(widget).__name__} [{widget.text()}]"
    return type(widget).__name__


class RecordedEverythingTest(unittest.TestCase):
    """A window on a scratch copy of the example tree, recorded."""

    @override
    def setUp(self) -> None:
        """The copy in a window, a run recorded, and every step taken
        noted; dialogs, file choosers and launches stubbed."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.top.resize(1400, 900)
        self.addCleanup(gui_recorder.end)
        self.file: Path = gui_recorder.begin(
            "",
            window.problems_now,
            shop=None,
            directory=self.place.parent,
            look=state.gather,
            focused=state.focused_area,
        )
        recorded_actions.watch(window.WINDOWS)
        self.read: int = 0  # How much of the file was looked at.
        self.taken: list[str] = []
        real = gui_recorder.Recording.note

        def note(
            made: gui_recorder.Recording,
            taken: gui_recorder.Step,
            *,
            done: bool = False,
        ) -> None:
            """Note the step's call, then take it."""
            self.taken.append(str(taken.call))
            real(made, taken, done=done)

        stack: ExitStack = self.enterContext(ExitStack())
        stack.enter_context(
            mock.patch.object(gui_recorder.Recording, "note", note)
        )
        stack.enter_context(mock.patch.object(QDialog, "exec", return_value=0))
        stack.enter_context(
            mock.patch.object(QMessageBox, "exec", return_value=0)
        )
        stack.enter_context(
            mock.patch.object(
                QFileDialog, "getExistingDirectory", return_value=""
            )
        )
        stack.enter_context(
            mock.patch.object(
                QFileDialog, "getOpenFileName", return_value=("", "")
            )
        )
        was: bool = launches.BLOCKED[0]
        launches.BLOCKED[0] = True
        self.addCleanup(launches.BLOCKED.__setitem__, 0, was)

    def written(self) -> list[Change]:
        """Return what the steps written since the last look say they
        changed, all together.

        Returns:
        * (`list[Change]`): The net changes.
        """
        gui_recorder.RECORDING[0].flush()
        text: str = self.file.read_text(encoding="utf-8")
        steps: object = tomllib.loads(text[self.read :]).get("steps", [])
        self.read = len(text)
        assert isinstance(steps, list)
        return merged(
            [
                change
                for step in steps
                for change in table_changes(step.get("changes", []))
            ]
        )

    def unrecorded(self, root: QWidget, *, tabs: bool = True) -> list[str]:
        """Click each control shown and enabled under `root`, once, and
        return those whose click took no step, or whose steps do not
        say what it changed.

        Arguments:
        * `root` (`QWidget`): Where to look.
        * `tabs` (`bool`): False to leave the mode tabs alone.

        Returns:
        * (`list[str]`): The controls not recorded.
        """
        qt_app.process_events()
        missed: list[str] = []
        found: list[QWidget] = [
            widget
            for widget in root.findChildren(QWidget)
            if (
                isinstance(widget, QAbstractButton)
                or (tabs and isinstance(widget, ModeTab))
            )
            and widget.isVisible()
            and widget.isEnabled()
        ]
        widget: QWidget
        for widget in found:
            try:
                if not widget.isVisible() or not widget.isEnabled():
                    continue
            except RuntimeError:
                continue  # Deleted by an earlier click.
            name: str = label(widget)
            if any(word in name for word in NOT_PRESSED):
                continue
            self.written()
            before: State = state.gather()
            self.taken.clear()
            spot: QPoint = (
                widget.name.geometry().center()
                if isinstance(widget, ModeTab)
                else widget.rect().center()
            )
            QTest.mouseClick(widget, Qt.MouseButton.LeftButton, pos=spot)
            qt_app.process_events()
            if not self.taken:
                missed.append(name)
            did: list[Change] = table_changes(
                change_tables(changes(before, state.gather()))
            )
            said: list[str] = [each.text() for each in self.written()]
            if sorted(said) != sorted(each.text() for each in did):
                missed.append(
                    "\n".join(
                        [f"{name}:"]
                        + differing(
                            sorted(said), sorted(each.text() for each in did)
                        )
                    )
                )
        return missed

    def test_window_preview_panel(self) -> None:
        """The window's, the Preview's and a panel's controls."""
        missed: list[str] = self.unrecorded(self.top)
        if not self.top.preview_box.isChecked():
            self.top.preview_box.click()
        self.top.preview_click(str(self.place / "fruit"))
        missed += self.unrecorded(self.top)
        self.top.preview_box.click()
        self.top.open_path(str(self.place / "fruit"))
        missed += self.unrecorded(self.top)
        self.assertEqual(missed, [])

    def test_preview_button(self) -> None:
        """`preview_button` presses a button on the Preview's bar by its
        label; an unknown or greyed one is refused, saying why."""
        if not self.top.preview_box.isChecked():
            self.top.preview_box.click()
        self.top.preview_click(str(self.place / "fruit"))
        qt_app.process_events()
        self.assertEqual(window_exposed.preview_button("Up"), "pressed Up")
        with self.assertRaisesRegex(ExposedError, "no button `Nothing`"):
            window_exposed.preview_button("Nothing")
        self.top.preview_click(str(self.place / "fruit"))
        qt_app.process_events()
        pane = self.top.preview_pane
        pane.edit_button.setEnabled(False)
        pane.edit_button.setToolTip("Greyed: test")
        with self.assertRaisesRegex(ExposedError, "Greyed: test"):
            window_exposed.preview_button("Edit")

    def test_diagram_editor(self) -> None:
        """The diagram editor's tabs and buttons, in every mode."""
        made: Path = new_diagram(self.place / "fruit")
        self.top.open_path(str(made))
        qt_app.process_events()
        editor: GeometryEditor | None = self.top.panels[
            self.top.current
        ].diagram
        assert editor is not None
        missed: list[str] = [
            f"tabs: {each}" for each in self.unrecorded(editor.mode_tabs)
        ]
        name: str
        for name in list(editor.mode_tabs.strip.names):
            editor.mode_tabs.click_name(name)
            missed += [
                f"{name}: {each}"
                for each in self.unrecorded(editor, tabs=False)
            ]
        self.assertEqual(missed, [])


class EditorGestureTest(unittest.TestCase):
    """`gesture`, `editor_mouse` and `editor_wheel` (`T.ge~4` #u34,
    #u38): a press, drag and release, and the wheel, as recorded and
    replayed."""

    @override
    def setUp(self) -> None:
        """An editor with a box, named as it was made."""
        scratch: Path = qt_app.scratch_top(self)
        self.editor: GeometryEditor = GeometryEditor(
            path=scratch / "g.diagram.toml"
        )
        self.editor.show()
        qt_app.process_events()
        self.handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(self.handle, "New Box")

    def test_named_when_made(self) -> None:
        """An editor has its handle from the start."""
        later: GeometryEditor = GeometryEditor()
        self.addCleanup(later.deleteLater)
        self.assertIn(later, editor_exposed.HANDLES.names)

    def test_drag_pans(self) -> None:
        """A press on empty space, a move and a release pan the view;
        an unknown kind is refused."""
        scroll = self.editor.view.horizontalScrollBar()
        scroll.setRange(-1000, 1000)
        before: int = scroll.value()
        editor_exposed.editor_mouse(self.handle, "press", 5, 5)
        editor_exposed.editor_mouse(self.handle, "move", 60, 5)
        editor_exposed.editor_mouse(self.handle, "release", 60, 5)
        self.assertNotEqual(scroll.value(), before)
        with self.assertRaisesRegex(ExposedError, "no mouse kind"):
            editor_exposed.editor_mouse(self.handle, "hover", 5, 5)

    def test_part_names(self) -> None:
        """Each circle and thing has a name, and is found again by it
        (`T.ge~4` #u38i); a name of nothing there is not."""
        view = self.editor.view
        drawing = self.editor.drawing
        corner: tuple[float, float] = drawing.points[0]
        self.assertEqual(view.part_at(corner), "Corner V1")
        name: str
        for name in ("Corner V1", "Edge V1-V2", "Middle P2", "Shape P2"):
            found: tuple[float, float] | None = view.part_point(name)
            assert found is not None, name
            self.assertEqual(view.part_at(found), name)
        self.assertEqual(view.part_point("Corner V1"), corner)
        far: tuple[float, float] = (corner[0] - 50.0, corner[1] - 50.0)
        empty: str = view.part_at(far)
        self.assertTrue(empty.startswith("Empty ("), empty)
        self.assertEqual(view.part_point(empty), far)
        self.assertIsNone(view.part_point("Corner V99"))
        self.assertIsNone(view.part_point("Empty (x)"))
        self.assertIsNone(view.part_point(f"Empty {spot_text(corner)}"))
        self.assertEqual(view.where_of("Corner V1"), corner)
        self.assertIsNone(view.where_of("Edge V1-V2"))

    def test_gesture_replays(self) -> None:
        """A gesture grabs by name and drops in drawing units, at any
        zoom; it checks what it did, and stops saying why when that
        differs from the recording (`T.ge~4` #u38g-k)."""
        editor_exposed.button(self.handle, "New Arrow")
        middle: tuple[float, float] | None = self.editor.view.where_of(
            "Middle P2"
        )
        assert middle is not None
        editor_exposed.editor_wheel(self.handle, 50, 50, 240)
        editor_exposed.gesture(
            self.handle,
            "Arrow A1 end 2",
            drop=spot_text(middle),
            bound="P2",
            lands=spot_text(middle),
        )
        self.assertEqual(self.editor.drawing.arrows[0].end_on, "P2")
        self.assertTrue(self.editor.view.bound_of("Arrow A1").endswith(", P2"))
        with self.assertRaisesRegex(ExposedError, "is bound to `P2`"):
            editor_exposed.gesture(self.handle, "Arrow A1 end 2", bound="")
        with self.assertRaisesRegex(ExposedError, "landed at"):
            editor_exposed.gesture(
                self.handle, "Corner V1", lands="(999, 999)"
            )
        with self.assertRaisesRegex(ExposedError, "no `Label L9`"):
            editor_exposed.gesture(self.handle, "Label L9")
        with self.assertRaisesRegex(ExposedError, "is not `"):
            editor_exposed.gesture(self.handle, "Corner V1", drop="here")
        bad: str
        for bad in ("0", "-1", "nan", "x"):
            with self.assertRaisesRegex(ExposedError, f"grid `{bad}`"):
                editor_exposed.gesture(
                    self.handle, "Corner V1", drop="(1, 1)", grid=bad
                )

    def test_gesture_grid(self) -> None:
        """A gesture's drop snaps to the grid it names, or not at all
        with none, whatever the view's own snapping, which is left as
        it was (`T.ge~4` #u38m)."""
        view = self.editor.view
        view.snap_on = False
        editor_exposed.gesture(
            self.handle, "Corner V1", drop="(0.3, 0.7)", grid="1"
        )
        self.assertEqual(view.where_of("Corner V1"), (0.0, 1.0))
        self.assertFalse(view.snap_on)
        view.snap_on = True
        editor_exposed.gesture(
            self.handle, "Corner V1", drop="(0.3, 0.7)", grid=""
        )
        spot: tuple[float, float] | None = view.where_of("Corner V1")
        assert spot is not None
        self.assertAlmostEqual(spot[0], 0.3, places=1)
        self.assertAlmostEqual(spot[1], 0.7, places=1)
        self.assertTrue(view.snap_on)

    def test_gesture_recorded(self) -> None:
        """A person's drag of a corner is one `gesture` step: what was
        grabbed, where it was dropped, where it lies and what it is
        bound to, once Qt has settled (`T.ge~4` #u38g-k)."""
        place: Path = qt_app.scratch_top(self)
        self.addCleanup(gui_recorder.end)
        made: Path = gui_recorder.begin("", list, shop=None, directory=place)
        recorded_actions.watch(window.WINDOWS)
        view = self.editor.view
        port: QWidget = view.viewport()
        corner: tuple[float, float] = self.editor.drawing.points[0]
        start: QPoint = view.mapFromScene(QPointF(*corner))
        end: QPoint = start + QPoint(0, -int(view.zoom() * 2.0))
        QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(port, (start + end) / 2)
        QTest.mouseMove(port, end)
        QTest.mouseRelease(port, Qt.MouseButton.LeftButton, pos=end)
        QTest.mouseClick(port, Qt.MouseButton.LeftButton, pos=end)
        gui_recorder.RECORDING[0].flush()
        grid: str = f"{view.step():g}"
        steps: list[dict[str, object]] = gui_recorder.steps(made)
        moved: tuple[float, float] = self.editor.drawing.points[0]
        self.assertEqual(moved, (corner[0], corner[1] + 2.0))  # Y is up.
        self.assertEqual(
            [step["arguments"] for step in steps],
            [
                {
                    "editor": self.handle,
                    "grab": "Corner V1",
                    "drop": spot_text(moved),
                    "grid": grid,
                    "bound": "",
                    "lands": spot_text(moved),
                },
                {
                    "editor": self.handle,
                    "grab": "Corner V1",
                    "drop": "",
                    "grid": grid,
                    "bound": "",
                    "lands": spot_text(moved),
                },
            ],
        )

    def test_calls_recorded(self) -> None:
        """A drawing editor's tab, button and label, done over MCP,
        are recorded as those calls, though no mouse event says so
        (`T.ge~4` #u52)."""
        place: Path = qt_app.scratch_top(self)
        self.addCleanup(gui_recorder.end)
        made: Path = gui_recorder.begin("", list, shop=None, directory=place)
        recorded_actions.watch(window.WINDOWS)
        tab: str = next(
            name
            for name in self.editor.mode_tabs.strip.names
            if name != self.editor.mode()
        )
        editor_exposed.editor_tab(self.handle, tab)
        editor_exposed.button(self.handle, "Fit")
        gui_recorder.RECORDING[0].flush()
        self.assertEqual(
            [
                (step["call"], step["arguments"])
                for step in gui_recorder.steps(made)
            ],
            [
                ("editor_tab", {"editor": self.handle, "name": tab}),
                ("button", {"editor": self.handle, "word": "Fit"}),
            ],
        )

    def test_tab_circle_and_drag(self) -> None:
        """A person's click on a mode tab's circle and drag of a tab
        are recorded as `editor_tab_choose` and `editor_tab_move`,
        which do the same over MCP (`T.ge~4` #u37)."""
        place: Path = qt_app.scratch_top(self)
        self.addCleanup(gui_recorder.end)
        made: Path = gui_recorder.begin("", list, shop=None, directory=place)
        recorded_actions.watch(window.WINDOWS)
        row = self.editor.mode_tabs
        before: list[str] = list(row.strip.names)
        last: str = before[-1]

        # The last tab's circle clicked: chosen.
        tab: ModeTab = row.tabs[row.strip.place(last)]
        QTest.mouseClick(
            tab, Qt.MouseButton.LeftButton, pos=tab.circle.geometry().center()
        )
        self.assertTrue(row.strip.chosen[row.strip.place(last)])

        # Dragged to the front of the row.
        tab = row.tabs[row.strip.place(last)]
        start: QPoint = tab.name.geometry().center()
        end: QPoint = tab.mapFrom(row, row.tabs[0].geometry().topLeft())
        end += QPoint(2, start.y())
        QTest.mousePress(tab, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(tab, (start + end) / 2)
        QTest.mouseMove(tab, end)
        QTest.mouseRelease(tab, Qt.MouseButton.LeftButton, pos=end)
        qt_app.process_events()
        self.assertEqual(row.strip.names[0], last)
        self.assertTrue(row.mark.isHidden())

        # It stays chosen; the row's empty space clicked lets it go
        # (`T.was~7` #w95).
        self.assertTrue(row.strip.chosen[0])
        empty: QPoint = QPoint(row.width() - 2, row.height() // 2)
        self.assertIsNone(row.childAt(empty))
        QTest.mouseClick(row, Qt.MouseButton.LeftButton, pos=empty)
        self.assertFalse(any(row.strip.chosen))

        # A barred tab's name clicked: refused, nothing recorded.
        barred: str = next(
            name for name in before if name not in (last, self.editor.mode())
        )
        row.set_barred(barred, "Barred for the test.")
        shown: ModeTab = row.tabs[row.strip.place(barred)]
        middle: QPoint = shown.name.geometry().center()
        QTest.mouseClick(shown, Qt.MouseButton.LeftButton, pos=middle)
        qt_app.process_events()
        row.set_barred(barred, "")
        gui_recorder.RECORDING[0].flush()
        self.assertEqual(
            [
                (step["call"], step["arguments"])
                for step in gui_recorder.steps(made)
            ],
            [
                (
                    "editor_tab_choose",
                    {"editor": self.handle, "name": last, "on": True},
                ),
                (
                    "editor_tab_move",
                    {"editor": self.handle, "names": [last], "to": 0},
                ),
                ("editor_tabs_let_go", {"editor": self.handle}),
            ],
        )

        # Back over MCP: chosen, let go either way, then moved last
        # again.
        editor_exposed.editor_tab_choose(self.handle, last, True)
        self.assertTrue(row.strip.chosen[row.strip.place(last)])
        editor_exposed.editor_tab_choose(self.handle, last, False)
        self.assertFalse(any(row.strip.chosen))
        editor_exposed.editor_tab_choose(self.handle, last, True)
        editor_exposed.editor_tabs_let_go(self.handle)
        self.assertFalse(any(row.strip.chosen))
        editor_exposed.editor_tab_move(self.handle, [last], len(before))
        self.assertEqual(row.strip.names, before)
        with self.assertRaisesRegex(ExposedError, "no tab"):
            editor_exposed.editor_tab_move(self.handle, ["Nope"], 0)
        with self.assertRaisesRegex(ExposedError, "is not from 0"):
            editor_exposed.editor_tab_move(self.handle, [last], -1)

    def test_wheel_zooms(self) -> None:
        """A notch of the wheel zooms in."""
        before: float = self.editor.view.zoom()
        editor_exposed.editor_wheel(self.handle, 50, 50, 120)
        self.assertGreater(self.editor.view.zoom(), before)

    def test_recorded(self) -> None:
        """A person's click on empty space is a gesture there; a turn
        of the wheel, then a pan, are one step, what the view shows
        then, the same box shown again in a replay (`T.ge~4` #u38g,
        #u38l)."""
        place: Path = qt_app.scratch_top(self)
        self.addCleanup(gui_recorder.end)
        made: Path = gui_recorder.begin("", list, shop=None, directory=place)
        recorded_actions.watch(window.WINDOWS)
        view = self.editor.view
        port: QWidget = view.viewport()
        corner: tuple[float, float] = self.editor.drawing.points[0]
        far: QPoint = view.mapFromScene(
            QPointF(corner[0] - 20.0, corner[1] - 20.0)
        )
        empty: str = view.part_at(view.mapToScene(far).toTuple())
        grid: str = f"{view.step():g}"
        QTest.mouseClick(port, Qt.MouseButton.LeftButton, pos=far)
        editor_exposed.turn_wheel(port, 20, 30, 120)
        shown: str = view.shown_box()
        QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=far)
        QTest.mouseMove(port, far + QPoint(10, 0))
        QTest.mouseMove(port, far + QPoint(40, 0))
        QTest.mouseRelease(
            port, Qt.MouseButton.LeftButton, pos=far + QPoint(40, 0)
        )
        panned: str = view.shown_box()
        gui_recorder.RECORDING[0].flush()
        steps: list[dict[str, object]] = gui_recorder.steps(made)
        self.assertEqual(
            [(step["call"], step["arguments"]) for step in steps],
            [
                (
                    "gesture",
                    {
                        "editor": self.handle,
                        "grab": empty,
                        "drop": "",
                        "grid": grid,
                        "bound": "",
                        "lands": "*",
                    },
                ),
                ("editor_view", {"editor": self.handle, "shows": panned}),
            ],
        )  # The wheel's and the pan's views one step: the last kept.
        self.assertNotEqual(shown, panned)

        # Shown again: the same box, whole (Qt keeps a margin).
        editor_exposed.editor_view(self.handle, shown)
        self.assertTrue(holds(view.shown_box(), shown))
        with self.assertRaisesRegex(ExposedError, "is not `"):
            editor_exposed.editor_view(self.handle, "(1, 2)")


# Function `holds()`:
def holds(outer: str, inner: str) -> bool:
    """Return whether one shown box holds another.

    Arguments:
    * `outer` (`str`): A box, as `shown_box()` writes it.
    * `inner` (`str`): Another.

    Returns:
    * (`bool`): Whether `inner` is inside `outer`.
    """
    numbers: list[list[float]] = [
        [float(each) for each in re.findall(r"-?[0-9.]+", box)]
        for box in (outer, inner)
    ]
    out: list[float] = numbers[0]
    within: list[float] = numbers[1]
    return (
        out[0] <= within[0] + 1e-3
        and out[1] <= within[1] + 1e-3
        and within[2] <= out[2] + 1e-3
        and within[3] <= out[3] + 1e-3
    )


# A click on empty space, letting everything go.
LET_GO: tuple[str, dict[str, object]] = (
    "gesture",
    {"grab": "Empty (4.5, 2.5)"},
)


class ThreeSizesTest(unittest.TestCase):
    """One recording replayed in windows of three sizes does the same
    to the drawing (`T.ge~4` #u38m)."""

    def test_same_drawing(self) -> None:
        """Gestures in drawing units, and the view as a box: the files
        come out the same, whatever the window's size."""
        steps: list[tuple[str, dict[str, object]]] = [
            ("editor_view", {"shows": "(-5, -3) (5, 3)"}),  # New ones' place.
            ("button", {"word": "New Arrow"}),  # Bound to nothing.
            ("button", {"word": "New Box"}),
            LET_GO,
            ("gesture", {"grab": "Corner V1", "drop": "(-3, -2)"}),
            LET_GO,
            ("drag", {"target": "Corner V3", "to": "(3, 2)"}),
            LET_GO,
            (
                "gesture",
                {"grab": "Arrow A1 end 1", "drop": "(0, 0)", "bound": "P2"},
            ),
            LET_GO,
            (
                "gesture",
                {
                    "grab": "Arrow A1 end 2",
                    "drop": "(2, -1)",
                    "bound": "corner V2",
                },
            ),
            LET_GO,
            ("click", {"target": "Middle P2"}),
        ]
        texts: list[str] = []
        size: tuple[int, int]
        for size in ((420, 320), (800, 600), (1400, 900)):
            scratch: Path = qt_app.scratch_top(self)
            editor: GeometryEditor = GeometryEditor(
                path=scratch / "g.diagram.toml"
            )
            editor.resize(*size)
            editor.show()
            qt_app.process_events()
            handle: str = editor_exposed.HANDLES.handle(editor)
            call: str
            arguments: dict[str, object]
            for call, arguments in steps:
                exposed.call(call, {"editor": handle, **arguments})
            texts.append(
                (scratch / "g.diagram.toml").read_text(encoding="utf-8")
            )
            editor.close()
            editor.deleteLater()
        self.assertIn('end_on = "corner V2"', texts[0])
        self.assertIn("at = [-3.0, -2.0]", texts[0])
        self.assertEqual(texts[0], texts[1])
        self.assertEqual(texts[1], texts[2])


if __name__ == "__main__":
    unittest.main()
