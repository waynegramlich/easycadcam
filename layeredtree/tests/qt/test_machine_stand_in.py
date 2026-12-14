"""Machines in the base (`T.t~5` #q16a): a stand-in machine, a plain
`MachineControl`, connected, opened, stopped, and keeping the GUI open
while busy.  Before, only `easycadcam`'s HMI reached this code."""

import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QLabel

from layeredtree import application
from layeredtree.gui import window
from layeredtree.gui.controls import Due, MachineControl
from layeredtree.gui.tree import Node
from layeredtree.gui.views import Panel
from layeredtree.overrides import override
from layeredtree.tests import qt_app


class StandIn:
    """A machine that does nothing, its state set by the test.

    Attributes:
    * `why` (`str`): Why it is busy, "" when idle.
    * `stops` (`int`): How many times it was stopped.
    """

    def __init__(self) -> None:
        """Idle, never stopped."""
        self.why: str = ""
        self.stops: int = 0

    def busy(self) -> str:
        """Return why it is busy ("" when idle).

        Returns:
        * (`str`): The reason.
        """
        return self.why

    def stop(self) -> None:
        """Stop: idle from now on."""
        self.stops += 1
        self.why = ""

    def due(self) -> Due | None:
        """Return when its operator is next needed: never.

        Returns:
        * (`Due | None`): `None`.
        """
        return None

    def control(self, name: str) -> MachineControl:
        """Return its controls, as a panel shows them.

        Arguments:
        * `name` (`str`): The machine's name.

        Returns:
        * (`MachineControl`): The controls.
        """
        return MachineControl(
            name, QLabel(f"{name} controls"), self.busy, self.stop, self.due
        )


# Function `apple_is_the_mill()`:
@contextmanager
def apple_is_the_mill() -> Iterator[None]:
    """The example's `fruit/apple.md` is the mill's file while in it.

    Yields:
    * (`None`): Nothing.
    """

    # Function `machine_name()`:
    def machine_name(node: Node) -> str:
        """Return the machine a node's file names ("" for none)."""
        return "mill" if node.path.name == "apple.md" else ""

    with mock.patch.object(
        application.current(), "machine_name", machine_name
    ):
        yield


class MachineStandInTest(unittest.TestCase):
    """A window on the example, the stand-in mill connected."""

    @override
    def setUp(self) -> None:
        """The window, the mill connected (idle)."""
        self.enterContext(apple_is_the_mill())
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.mill: StandIn = StandIn()
        self.top.connect_machine(self.mill.control("mill"))
        self.addCleanup(window.CONNECT.clear)

    def test_opened_by_its_file(self) -> None:
        """The mill's file names it; opened, its controls show in its
        file's tab; opened again, the same tab."""
        apple: Path = self.place / "fruit" / "apple.md"
        self.assertEqual(self.top.machine_path("mill"), str(apple))
        self.assertEqual(
            self.top.machine_label("mill"),
            self.top.tree.nodes[str(apple)].label(),
        )
        self.assertEqual(self.top.machine_label("lathe"), "")
        self.top.open_machine("mill")
        qt_app.process_events()
        panel: Panel = self.top.tab_panels[str(apple)]
        self.assertEqual([each.name for each in panel.machines], ["mill"])
        # Another tab in front, then the mill opened again: its tab
        # comes forward, still holding the one machine.
        self.top.click_node(str(self.place / "vegetables"))
        qt_app.process_events()
        self.assertIsNot(self.top.free_panel(), panel)
        self.top.open_machine("mill")
        qt_app.process_events()
        self.assertIs(self.top.free_panel(), panel)
        self.assertEqual(len(panel.machines), 1)

    def test_not_connected(self) -> None:
        """A machine not connected is said so; with a maker, it is
        connected and shown (one at a time)."""
        self.top.open_machine("lathe")
        self.assertIn("not connected", self.top.model.latest().text)
        lathe: StandIn = StandIn()

        # Function `make()`:
        def make(name: str) -> MachineControl | None:
            """Make a stand-in's controls."""
            return lathe.control(name)

        window.CONNECT.append(make)
        self.top.open_machine("lathe")
        self.assertIn("in use", self.top.model.latest().text)
        self.top.machines.clear()
        self.top.open_machine("lathe")
        qt_app.process_events()
        self.assertEqual(
            [machine.name for machine in self.top.machines], ["lathe"]
        )

    def test_busy_keeps_it_open(self) -> None:
        """Busy, it keeps the GUI open, saying why, its file marked in
        the tree; [Stop All] stops it."""
        self.top.open_machine("mill")
        qt_app.process_events()
        self.assertFalse(self.top.running())
        self.mill.why = "The mill's spindle is on: stop it first"
        self.assertTrue(self.top.running())
        self.assertEqual(window.active_reasons(), [self.mill.why])
        window.refuse_exit(self.top.model)
        self.assertEqual(
            self.top.model.latest().text, f"Stop first: {self.mill.why}"
        )
        self.assertEqual(self.top.tree.active, {"mill"})
        self.top.stop_all()
        self.assertEqual(self.mill.stops, 1)
        self.assertFalse(self.top.running())
