"""The GUI's recording of tab, handle and window actions as MCP calls,
and their replay (`T.g~6` #b94)."""

import copy
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import Any, cast
from unittest import mock

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtTest import QTest

from layeredtree import replays
from layeredtree.exposed import exposed
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import (
    gui_recorder,
    recorded_actions,
    state,
    window,
    window_exposed,
)
from layeredtree.gui.app import App
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.gui.gui_recorder import Call
from layeredtree.gui_states import State
from layeredtree.overrides import override
from tests import qt_app

# The module's functions are registered when it is imported.
EXPOSED: object = window_exposed


class RecorderTest(unittest.TestCase):
    """Actions recorded once each, then replayed to the same tabs."""

    @override
    def setUp(self) -> None:
        """A scratch directory for the recording; no shop."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(gui_recorder.end)
        # Left by `enterContext()`, which cleans it up after the test.
        scratch: tempfile.TemporaryDirectory[str] = (
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.directory: Path = Path(self.enterContext(scratch))

    def fresh(self) -> window.Window:
        """Return a new window with a tab beside the tree, as both the
        recording and its replay start.

        Returns:
        * (`window.Window`): The window.
        """
        qt_app.close_every_window()
        window.WINDOWS.clear()
        top: window.Window = window.Window(App(None), {"shop mill"})
        top.show()
        top.resize(900, 400)
        top.click_node("tools/a.toml")
        qt_app.process_events()
        return top

    def test_record_and_replay(self) -> None:
        """Each action is one step (none inside another recorded);
        replayed in a fresh window, the tabs end the same."""
        self.fresh()
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.directory
        )

        # A handle dragged, the tree's tab clicked, a tab moved (not the
        # tree's, glued far left, `T.g~6` #g88n), [Undo].
        exposed.call("handle_drag", {"handle": 1, "by": 30})
        exposed.call("tab_name", {"node": "(workspace)"})
        exposed.call(
            "tab_drag", {"node": "tools/a.toml", "to_window": 0, "at": 3}
        )
        exposed.call("history_button", {"label": "Undo"})
        qt_app.process_events()
        ended: object = exposed.call("tabs", {})
        gui_recorder.end()

        # Recorded once each, as made.
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [step["call"] for step in recorded],
            ["handle_drag", "tab_name", "tab_drag", "history_button"],
        )
        self.assertEqual(
            recorded[0]["arguments"],
            {
                "handle": 1,
                "by": 30,
                "window_number": 0,
            },
        )
        self.assertEqual(
            recorded[1]["arguments"],
            {
                "node": "(workspace)",
                "window_number": 0,
            },
        )

        # Replayed from the same start: the same tabs, nothing refused.
        self.fresh()
        told: object = exposed.call("replay", {"file": str(path)})
        assert isinstance(told, list)
        self.assertEqual(len(told), 4)
        self.assertFalse([line for line in told if "refused" in line])
        self.assertEqual(exposed.call("tabs", {}), ended)

    def test_quiet_inside(self) -> None:
        """Nothing is recorded inside `quiet()`, nor without a
        recording."""
        self.fresh()
        exposed.call("tab_name", {"node": "(workspace)"})
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.directory
        )
        with gui_recorder.quiet():
            exposed.call("tab_name", {"node": "(workspace)"})
        gui_recorder.end()
        self.assertEqual(gui_recorder.steps(path), [])


class ChangesTest(unittest.TestCase):
    """What each step changed, from looks at a made up GUI."""

    @override
    def setUp(self) -> None:
        """A GUI of one area, recorded."""
        place: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.addCleanup(gui_recorder.end)
        self.shown: State = {"window 0": {"open": "Tree", "n": 0}}
        self.area: str = "window 0"
        self.path: Path = gui_recorder.begin(
            "",
            list,
            shop=None,
            directory=place,
            look=lambda: copy.deepcopy(self.shown),
            focused=lambda: self.area,
            roots={"guide": "/g"},
        )

    def take(self, value: str, *, done: bool = False) -> None:
        """Record a step opening a tab, opened already when `done`."""
        if done:
            self.shown["window 0"]["open"] = value
        with gui_recorder.step(
            Call.WORKSPACE_TAB, lambda: {"name": value}, done=done
        ):
            self.shown["window 0"]["open"] = value

    def ended(self) -> tuple[dict[str, object], list[dict[str, object]]]:
        """End the recording, and return it and its steps."""
        gui_recorder.end()
        return gui_recorder.load(self.path), gui_recorder.steps(self.path)

    def test_changes(self) -> None:
        """A step says what it changed, or that it changed nothing; the
        whole state is at the start and the end."""
        self.take("Views")
        self.take("Views")
        read, steps = self.ended()
        self.assertEqual(read["format"], 4)
        self.assertEqual(read["roots"], {"guide": "/g"})
        self.assertEqual(read["start"], {"window 0": {"open": "Tree", "n": 0}})
        self.assertEqual(read["end"], {"window 0": {"open": "Views", "n": 0}})
        self.assertEqual(
            steps[0]["changes"],
            [
                {
                    "area": "window 0",
                    "field": "open",
                    "from": "Tree",
                    "to": "Views",
                }
            ],
        )
        self.assertNotIn("no_change", steps[0])
        self.assertIs(steps[1]["no_change"], True)
        self.assertNotIn("changes", steps[1])

    def test_between(self) -> None:
        """What changed between two steps is a step of its own, not the
        next one's doing; after an action already made, it is its."""
        self.take("Views")
        gui_recorder.RECORDING[0].flush()
        self.shown["window 0"]["n"] = 5
        self.take("Tree")
        gui_recorder.RECORDING[0].settle()
        self.take("Sources", done=True)
        _, steps = self.ended()
        self.assertEqual(
            [each["call"] for each in steps],
            ["workspace_tab", "observed", "workspace_tab", "workspace_tab"],
        )
        self.assertEqual(
            steps[1]["arguments"],
            {"what": replays.BETWEEN, "details": "{}"},
        )
        fields: list[object] = [
            [change["field"] for change in cast(list[Any], each["changes"])]
            for each in steps
        ]
        self.assertEqual(fields, [["open"], ["n"], ["open"], ["open"]])

    def test_focus(self) -> None:
        """The input focus in another area: both areas' states; with no
        area, nothing."""
        self.take("Views")
        self.shown["editor E"] = {"open": "All"}
        self.area = "editor E"
        self.take("Tree")
        self.area = ""
        gui_recorder.focus_moved()
        _, steps = self.ended()
        self.assertEqual(len(steps), 2)
        self.assertEqual(steps[0].get("focus"), "editor E")
        self.assertEqual(steps[0]["left"], {"open": "Views", "n": 0})
        self.assertEqual(steps[0]["entered"], {"open": "All"})
        self.assertNotIn("focus", steps[-1])

    def test_focus_closed(self) -> None:
        """An area closed as the focus left it has no state to tell;
        nor one entered that shows nothing yet."""
        self.take("Views")
        self.shown = {"editor E": {"open": "All"}}
        self.area = "editor E"
        gui_recorder.focus_moved()
        gui_recorder.RECORDING[0].flush()
        self.area = "window 9"
        gui_recorder.focus_moved()
        _, steps = self.ended()
        moves = [each for each in steps if "focus" in each]
        self.assertEqual(
            [each["focus"] for each in moves], ["editor E", "window 9"]
        )
        self.assertNotIn("left", moves[0])
        self.assertEqual(moves[0]["entered"], {"open": "All"})
        self.assertEqual(moves[1]["left"], {"open": "All"})
        self.assertNotIn("entered", moves[1])

    def test_nothing_between(self) -> None:
        """Nothing changed between two steps: no step of its own.  The
        steps' times count from the start."""
        self.take("Views")
        gui_recorder.RECORDING[0].flush()
        gui_recorder.RECORDING[0].flush()
        self.take("Tree")
        _, steps = self.ended()
        self.assertEqual(
            [each["call"] for each in steps], ["workspace_tab"] * 2
        )
        for each in steps:
            self.assertLess(float(str(each["time"])), 60.0)

    def test_between_unsaid(self) -> None:
        """An action is taken as about to be made unless said done."""
        self.take("Views")
        gui_recorder.RECORDING[0].flush()
        self.shown["window 0"]["n"] = 5
        with gui_recorder.step(Call.TOP_BUTTON, lambda: {"label": "x"}):
            pass
        _, steps = self.ended()
        self.assertEqual(
            [each["call"] for each in steps],
            ["workspace_tab", "observed", "top_button"],
        )

    def test_written_once_quiet(self) -> None:
        """A step, an answer and a focus change each start the wait for
        quiet; the end stops it.  The focus alone starts nothing."""
        made = gui_recorder.RECORDING[0]
        assert made.timer is not None
        gui_recorder.focus_moved()
        self.assertFalse(made.timer.isActive())
        self.take("Views")
        self.assertTrue(made.timer.isActive())
        made.flush()
        made.timer.stop()
        gui_recorder.observe("note gone", {})
        self.assertTrue(made.timer.isActive())
        made.flush()
        made.timer.stop()
        gui_recorder.focus_moved()
        self.assertTrue(made.timer.isActive())
        gui_recorder.end()
        self.assertFalse(made.timer.isActive())
        gui_recorder.focus_moved()  # No recording: nothing to do.

    def test_never_looked(self) -> None:
        """A GUI that can not be looked at is recorded without states."""
        with mock.patch.object(
            gui_recorder.RECORDING[0], "look", side_effect=RuntimeError
        ):
            self.take("Views")
            read, steps = self.ended()
        self.assertEqual([each["call"] for each in steps], ["workspace_tab"])
        self.assertNotIn("start", read)
        self.assertNotIn("end", read)

    def test_files(self) -> None:
        """No sources named is an empty table; steps that are no list
        are none; a plain key stays bare."""
        place: Path = self.path.parent
        made: Path = gui_recorder.begin("", list, shop=None, directory=place)
        gui_recorder.end()
        self.assertEqual(gui_recorder.load(made)["roots"], {})

        # The same minute again: every recording kept (`T.mi~2` #y26).
        first: Path = place / "a.rec"
        self.assertEqual(gui_recorder.free_path(first), first)
        first.touch()
        (place / "a_2.rec").touch()
        self.assertEqual(gui_recorder.free_path(first), place / "a_3.rec")
        with mock.patch.object(gui_recorder, "NAME_FORMAT", "a.rec"):
            third: Path = gui_recorder.begin(
                "", list, shop=None, directory=place
            )
        gui_recorder.end()
        self.assertEqual(third.name, "a_3.rec")
        self.assertEqual(first.read_text(encoding="utf-8"), "")
        made.write_text(
            f"format = {gui_recorder.FORMAT}\nsteps = 3\n", encoding="utf-8"
        )
        self.assertEqual(gui_recorder.steps(made), [])
        self.assertEqual(
            gui_recorder.toml_value({"a_b": {}, "a b": 1}),
            '{ a_b = {}, "a b" = 1 }',
        )

    def test_observed_alone(self) -> None:
        """What the program did with no step pending is a step."""
        gui_recorder.observe("note gone", {})
        gui_recorder.observe("note made", {})
        _, steps = self.ended()
        self.assertEqual([each["call"] for each in steps], ["observed"] * 2)

    def test_observed(self) -> None:
        """What the program did in answer comes after its step, which
        keeps the whole change."""
        with gui_recorder.step(Call.PANEL_BUTTON, lambda: {"label": "Done"}):
            gui_recorder.observe("note made", {"words": "x"})
            self.shown["window 0"]["n"] = 1
        gui_recorder.observe("note gone", {})
        _, steps = self.ended()
        self.assertEqual(
            [each["call"] for each in steps],
            ["panel_button", "observed", "observed"],
        )
        self.assertIn("changes", steps[0])
        self.assertNotIn("changes", steps[1])

    def test_look_fails(self) -> None:
        """A look while a widget is being deleted records no changes,
        and stops nothing."""
        self.take("Views")
        with mock.patch.object(
            gui_recorder.RECORDING[0], "look", side_effect=RuntimeError
        ):
            gui_recorder.RECORDING[0].flush()
        self.take("Tree")
        _, steps = self.ended()
        self.assertEqual(steps[-1]["call"], "workspace_tab")

    def test_nothing_done(self) -> None:
        """With no action, the start and the end are still there."""
        read, steps = self.ended()
        self.assertEqual(steps, [])
        self.assertEqual(read["start"], read["end"])

    def test_toml(self) -> None:
        """Every kind of value reads back as it was."""
        value: dict[str, object] = {
            "a_b": [True, 1, -2.5, 'x\n"é\x7f'],
            "window 0 > tab /a": {},
            "é": {"/a b": [], "": ""},
        }
        self.assertEqual(
            tomllib.loads(f"v = {gui_recorder.toml_value(value)}"),
            {"v": value},
        )


class RecordedGuiTest(unittest.TestCase):
    """The example's window, recorded with its state."""

    @override
    def setUp(self) -> None:
        """The window, recorded."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.addCleanup(gui_recorder.end)
        self.path: Path = gui_recorder.begin(
            "",
            window.problems_now,
            shop=None,
            directory=self.place,
            look=state.gather,
            focused=state.focused_area,
        )
        watcher: recorded_actions.ActionWatcher = (
            recorded_actions.ActionWatcher(window.WINDOWS)
        )
        qt_app.APPLICATION.installEventFilter(watcher)
        self.addCleanup(qt_app.APPLICATION.removeEventFilter, watcher)

    def steps(self) -> list[dict[str, object]]:
        """End the recording and return its steps."""
        gui_recorder.end()
        return gui_recorder.steps(self.path)

    def test_branch(self) -> None:
        """A branch closed is recorded, with the branch gone; closed
        again, it changed nothing.  Opened by the person (Qt's signal
        alone), it is recorded too."""
        path: str = self.top.tree.opened()[-1]
        self.assertEqual(
            window_exposed.branch_open(path, False), f"closed {path}"
        )
        self.assertEqual(
            window_exposed.branch_open(path, False), f"closed {path}"
        )
        self.assertEqual(
            window_exposed.branch_open(path, True), f"opened {path}"
        )
        item = self.top.tree.nodes_item(path)
        assert item is not None
        gui_recorder.RECORDING[0].settle()
        item.setExpanded(False)
        steps = self.steps()
        self.assertEqual(
            [each.get("no_change", False) for each in steps],
            [False, True, False, False],
        )
        self.assertEqual(
            [(each["call"], each["arguments"]) for each in steps],
            [
                (
                    "branch_open",
                    {"path": path, "on": on, "window_number": 0},
                )
                for on in (False, False, True, False)
            ],
        )
        with self.assertRaisesRegex(ExposedError, "no item for /none"):
            window_exposed.branch_open("/none", True)

    def test_scroll(self) -> None:
        """The wheel over the tree is one step, where it came to rest;
        the call scrolls there again."""
        self.top.resize(500, 200)
        self.top.tree.open_items(list(self.top.tree.nodes))
        qt_app.process_events()
        gui_recorder.RECORDING[0].flush()
        port = self.top.tree.viewport()
        for _ in range(2):
            QTest.wheelEvent(
                self.top.windowHandle(),
                port.mapTo(self.top, port.rect().center()),
                QPoint(0, -120),
            )
        rested: int = self.top.tree.verticalScrollBar().value()
        self.assertGreater(rested, 0)
        area: str = "window 0 > workspace"
        self.assertEqual(window_exposed.scroll(area, 0), 0)
        steps = [each for each in self.steps() if each["call"] == "scroll"]
        self.assertEqual(
            [each["arguments"] for each in steps],
            [{"area": area, "to": rested}, {"area": area, "to": 0}],
        )
        with self.assertRaisesRegex(ExposedError, "nothing scrolls in `gui`"):
            window_exposed.scroll("gui", 0)

    def test_scroll_bar(self) -> None:
        """The scroll bar dragged is one step, where it came to rest;
        the pointer passing over it, or a press in the tree, none."""
        self.top.resize(500, 200)
        self.top.tree.open_items(list(self.top.tree.nodes))
        qt_app.process_events()
        gui_recorder.RECORDING[0].flush()
        bar = self.top.tree.verticalScrollBar()
        left: Qt.MouseButton = Qt.MouseButton.LeftButton
        QTest.mouseMove(bar, QPoint(5, 30))
        port = self.top.tree.viewport()
        QTest.mousePress(
            port, left, pos=QPoint(port.width() - 2, port.height() - 2)
        )
        qt_app.process_events()
        gui_recorder.RECORDING[0].flush()
        self.assertNotIn(
            "scroll",
            [each["call"] for each in gui_recorder.steps(self.path)],
        )
        QTest.mousePress(bar, left, pos=QPoint(5, bar.height() - 25))
        QTest.mouseRelease(bar, left, pos=QPoint(5, bar.height() - 25))
        rested: int = bar.value()
        self.assertGreater(rested, 0)
        self.assertEqual(
            [
                each["arguments"]
                for each in self.steps()
                if each["call"] == "scroll"
            ],
            [{"area": "window 0 > workspace", "to": rested}],
        )

    def test_scrolled_only(self) -> None:
        """Only what scrolls is recorded: not the wheel over the rest
        of the tab, nor where nothing scrolls."""
        watcher = recorded_actions.ActionWatcher(window.WINDOWS)
        wheel: QEvent = QEvent(QEvent.Type.Wheel)
        for widget in (self.top.tree, self.top.search.field, self.top):
            watcher.scrolled(widget, wheel)
        self.assertIsNone(gui_recorder.RECORDING[0].pending)
        watcher.scrolled(self.top.tree.viewport(), wheel)
        self.assertIsNotNone(gui_recorder.RECORDING[0].pending)

    def test_tree_press_ends_step(self) -> None:
        """A press in the tree writes the step before it."""
        window_exposed.workspace_tab("Tree")
        self.assertIsNotNone(gui_recorder.RECORDING[0].pending)
        watcher = recorded_actions.ActionWatcher(window.WINDOWS)
        watcher.eventFilter(
            self.top.tree.viewport(), QEvent(QEvent.Type.MouseButtonPress)
        )
        self.assertIsNone(gui_recorder.RECORDING[0].pending)

    def test_replay_waits(self) -> None:
        """A replay passes over what the program did itself, and gives
        a late change time to come."""
        window_exposed.workspace_tab("Views")
        gui_recorder.observe("note gone", {})
        gui_recorder.end()
        window_exposed.workspace_tab("Tree")
        with mock.patch.object(
            replays.Checker, "differs", side_effect=[["late"], []]
        ):
            told: list[str] = window_exposed.replay(str(self.path))
        told = [each for each in told if each.startswith("step")]
        self.assertTrue(told[0].startswith("step 1: workspace_tab"))
        self.assertTrue(told[0].endswith("as recorded"), told[0])
        self.assertTrue(told[1].startswith("step 2: observed"))
        self.assertTrue(told[1].endswith("not replayed"), told[1])

    def test_editor_wheel(self) -> None:
        """The wheel over a drawing is the view it left in its editor,
        not a scroll."""
        editor: GeometryEditor = GeometryEditor()
        self.addCleanup(editor.deleteLater)
        editor.show()
        qt_app.process_events()
        port = editor.view.viewport()
        QTest.wheelEvent(
            editor.windowHandle(),
            port.mapTo(editor, port.rect().center()),
            QPoint(0, 120),
        )
        calls: list[object] = [each["call"] for each in self.steps()]
        self.assertIn("editor_view", calls)
        self.assertNotIn("scroll", calls)

    def test_focus_watched(self) -> None:
        """Once watched, every focus change has the recording look."""
        recorded_actions.watch(window.WINDOWS)
        with mock.patch.object(gui_recorder, "focus_moved") as moved:
            qt_app.APPLICATION.focusChanged.emit(None, None)
        moved.assert_called_once_with()

    def test_tour(self) -> None:
        """The tour that could not be debugged (#w92-#w99): each step
        says what it did, a click on the open sub-tab that it did
        nothing."""
        window_exposed.workspace_tab("Tree")
        window_exposed.workspace_tab_choose("Views", True)
        window_exposed.workspace_tab_move(["Views"], 0)
        steps = self.steps()
        self.assertIs(steps[0].get("no_change"), True)
        area: str = "window 0 > workspace"
        self.assertEqual(
            steps[1]["changes"],
            [{"area": area, "field": "chosen", "from": [], "to": ["Views"]}],
        )
        self.assertEqual(
            steps[2]["changes"],
            [
                {
                    "area": area,
                    "field": "tabs",
                    "from": ["Sources", "Views", "Tree", "Preferences"],
                    "to": ["Views", "Sources", "Tree", "Preferences"],
                }
            ],
        )

    def test_replay_checked(self) -> None:
        """Replayed from the same start, every step is as recorded;
        from another, the first that differs ends it, shown with its
        area (`T.mi~2` #y13)."""
        row = self.top.sub_tabs
        window_exposed.workspace_tab("Tree")
        window_exposed.workspace_tab_choose("Views", True)
        window_exposed.workspace_tab_move(["Views"], 0)
        self.steps()

        # Put back as it began.
        window_exposed.workspace_tab_choose("Views", False)
        window_exposed.workspace_tab_move(["Views"], 2)
        told: list[str] = window_exposed.replay(str(self.path))
        self.assertEqual(len(told), 3, told)
        self.assertTrue(
            all(line.endswith(": as recorded") for line in told), told
        )

        # Now [Views] is chosen already.
        window_exposed.workspace_tab_move(["Views"], 2)
        self.assertTrue(row.strip.chosen[1])
        with mock.patch.object(window_exposed, "REPLAY_WAIT_MS", 0):
            told = window_exposed.replay(str(self.path))
        self.assertEqual(len(told), 3, told)
        self.assertTrue(told[0].startswith("the start differs:"))
        self.assertEqual(
            told[2].splitlines()[1:],
            ["  window 0 > workspace", "    -chosen: [] -> ['Views']"],
        )
        self.assertEqual(len(window_exposed.replay(str(self.path), upto=1)), 2)


if __name__ == "__main__":
    unittest.main()
