"""Tests of `easycadcam.program.sim_controller`, in simulated time.

(`T.cps~3.5`)
"""

import dataclasses
import math
import socket
import tempfile
import unittest
from pathlib import Path
from typing import Any

from easycadcam.program import shops
from easycadcam.program.hmi import hmi_machine
from easycadcam.program.lcnc import sim_linuxcnc
from easycadcam.program.lcnc.lcnc_client import constant
from easycadcam.program.sim_controller import (
    Move,
    SimMachine,
    SimServer,
    SimulatedController,
    corner_factor,
    move_seconds,
    only_motion,
    serve,
    sim_machine,
)

# A machine like the example shop's mill, rapids at 60 in/min.
MACHINE: SimMachine = SimMachine(
    "Test mill", (0.0, 0.0, -16.0), (18.0, 9.0, 0.0), 60.0
)


# A callable: `__call__` is its one method.
class Clock:  # pylint: disable=too-few-public-methods
    """A clock the test moves by hand."""

    def __init__(self) -> None:
        self.now: float = 0.0

    def __call__(self) -> float:
        return self.now


def ready(mode: str = "MODE_MDI") -> tuple[SimulatedController, Clock]:
    """Return a machine on, homed, in a mode, G54 at (0, 0, -8)."""
    clock: Clock = Clock()
    sim: SimulatedController = SimulatedController(MACHINE, clock)
    sim.call("command.state", constant("STATE_ESTOP_RESET"))
    sim.call("command.state", constant("STATE_ON"))
    sim.call("command.mode", constant("MODE_MANUAL"))
    sim.call("command.home", -1)
    sim.call("command.mode", constant("MODE_MDI"))
    sim.call("command.mdi", "G20 G90 G10 L2 P1 X0 Y0 Z-8")
    sim.call("command.mode", constant(mode))
    return sim, clock


def work(sim: SimulatedController) -> list[float]:
    """Return where the tool is in work coordinates."""
    stat: dict[str, Any] = sim.stat("actual_position", "g5x_offset")
    return [
        round(stat["actual_position"][axis] - stat["g5x_offset"][axis], 6)
        for axis in range(3)
    ]


def run(sim: SimulatedController, clock: Clock, text: str) -> float:
    """Run a program to its end, resuming at each pause; its seconds."""
    sim.call("command.mode", constant("MODE_AUTO"))
    path: str = sim.call("program.write", "test.ngc", text)
    sim.call("command.program_open", path)
    start: float = clock.now
    sim.call("command.auto", constant("AUTO_RUN"), 0)
    while sim.stat("interp_state")["interp_state"] != 1:
        if sim.stat("paused")["paused"]:
            sim.call("command.auto", constant("AUTO_RESUME"))
        clock.now += 0.01
        if clock.now - start > 10000.0:
            raise AssertionError("the program never ended")
    return clock.now - start


def messages(sim: SimulatedController) -> list[str]:
    """Return the messages waiting."""
    found: list[str] = []
    message: Any = sim.call("error_channel.poll")
    while message:
        found.append(str(message[1]))
        message = sim.call("error_channel.poll")
    return found


class TestMachine(unittest.TestCase):
    """The machine from the shop's file (#g66a)."""

    def test_example_mill(self) -> None:
        """Travel and rapid rate (the controller's `max_velocity`,
        20 in/s, as `lcnc_sim.ini`'s) come from the machine's file."""
        shop: dict[str, object] = shops.read(shops.EXAMPLE_SHOP_FILE)
        machines: Any = shop["machines"]
        mill: dict[str, object] = next(
            machine for machine in machines if machine["name"] == "Shop mill"
        )
        self.assertEqual(
            sim_machine(mill),
            SimMachine(
                "Shop mill", (0.0, 0.0, -16.0), (18.0, 9.0, 0.0), 1200.0, 200.0
            ),
        )


class TestStartUp(unittest.TestCase):
    """E-stop, on, homing and modes."""

    def test_not_on_until_reset(self) -> None:
        """In E-stop it will not turn on, and says so."""
        sim: SimulatedController = SimulatedController(MACHINE, Clock())
        sim.call("command.state", constant("STATE_ON"))
        self.assertEqual(sim.stat("task_state")["task_state"], 1)
        self.assertEqual(messages(sim), ["in E-stop"])

    def test_mdi_needs_homing(self) -> None:
        """MDI before homing is refused, with a message."""
        sim: SimulatedController = SimulatedController(MACHINE, Clock())
        sim.call("command.state", constant("STATE_ESTOP_RESET"))
        sim.call("command.state", constant("STATE_ON"))
        sim.call("command.mode", constant("MODE_MDI"))
        sim.call("command.mdi", "G0 X1")
        self.assertEqual(messages(sim), ["the machine is not homed"])

    def test_answers_as_the_bridge(self) -> None:
        """`ping` and `constants` answer as `serve_linuxcnc` does."""
        sim: SimulatedController = SimulatedController(MACHINE, Clock())
        self.assertEqual(sim.call("ping")["protocol"], 2)
        self.assertEqual(sim.call("constants")["STATE_ON"], 4)
        with self.assertRaises(ValueError):
            sim.stat("nothing_like_this")


class TestTiming(unittest.TestCase):
    """A move's time is its length / feed (#g62a)."""

    def test_rapid(self) -> None:
        """A 3 inch rapid at 60 in/min takes 3 seconds."""
        sim, clock = ready()
        sim.call("command.mdi", "G0 X3")
        clock.now = 1.5
        self.assertEqual(work(sim), [1.5, 0.0, 8.0])
        self.assertEqual(sim.stat("interp_state")["interp_state"], 2)
        clock.now = 3.0
        self.assertEqual(work(sim), [3.0, 0.0, 8.0])
        self.assertEqual(sim.stat("interp_state")["interp_state"], 1)

    def test_feed_and_override(self) -> None:
        """2 inches at 10 in/min is 12 s; at 200% it is 6 s."""
        sim, clock = ready("MODE_AUTO")
        self.assertAlmostEqual(
            run(sim, clock, "G0 Z0\nG1 Y2 F10\n"), 8 + 12, 1
        )
        sim.call("command.feedrate", 2.0)
        self.assertAlmostEqual(run(sim, clock, "G1 Y0\n"), 6.0, 1)

    def test_millimeters(self) -> None:
        """`G21` words are millimeters."""
        sim, clock = ready("MODE_AUTO")
        run(sim, clock, "G21\nG0 X25.4 Y50.8 Z-25.4\n")
        self.assertEqual(work(sim), [1.0, 2.0, -1.0])

    def test_dwell(self) -> None:
        """`G4 P2` waits 2 seconds."""
        sim, clock = ready("MODE_AUTO")
        self.assertAlmostEqual(run(sim, clock, "G4 P2\n"), 2.0, 1)


class TestPrograms(unittest.TestCase):
    """Programs: arcs, cycles, tools, pauses, errors."""

    def test_arc(self) -> None:
        """A half circle of radius 1 ends across, after pi inches."""
        sim, clock = ready("MODE_AUTO")
        run(sim, clock, "G0 X0 Y1 Z0\n")
        seconds: float = run(sim, clock, "G3 X2 Y1 I1 J0 F60\n")
        self.assertEqual(work(sim), [2.0, 1.0, 0.0])
        self.assertAlmostEqual(seconds, math.pi, 1)

    def test_drilling_cycle(self) -> None:
        """`G81` drills each hole and comes back to the start (`G98`)."""
        sim, clock = ready("MODE_AUTO")
        seconds: float = run(
            sim,
            clock,
            "G0 X0 Y0 Z1\nG98 G81 X1 Y1 Z-0.5 R0.1 F6\nX2\nG80\n",
        )
        self.assertEqual(work(sim), [2.0, 1.0, 1.0])
        # Two holes of 0.6 in at 6 in/min: 12 s, and the rapids.
        self.assertGreater(seconds, 12.0)

    def test_pecks_take_longer(self) -> None:
        """`G83` pecks take longer than `G81` for the same hole."""
        sim, clock = ready("MODE_AUTO")
        one: float = run(sim, clock, "G0 X0 Y0 Z1\nG81 X1 Z-1 R0.1 F6\nG80\n")
        sim, clock = ready("MODE_AUTO")
        peck: float = run(
            sim, clock, "G0 X0 Y0 Z1\nG83 X1 Z-1 R0.1 Q0.25 F6\nG80\n"
        )
        self.assertGreater(peck, one + 1.0)

    def test_tool_change_and_length(self) -> None:
        """`T4 M6 G43 H4` puts T4 in and offsets by its length."""
        sim, clock = ready("MODE_AUTO")
        sim.call("tool_table.write", "T4 P4 Z1.5 D0.25 ;drill\n")
        sim.call("command.load_tool_table")
        run(sim, clock, "T4 M6 G43 H4\nG0 Z0\n")
        stat: dict[str, Any] = sim.stat("tool_in_spindle", "actual_position")
        self.assertEqual(stat["tool_in_spindle"], 4)
        self.assertAlmostEqual(stat["actual_position"][2], -8.0 + 1.5)

    def test_message_and_pause(self) -> None:
        """`(MSG, ...)` is sent, and `M0` pauses until resumed."""
        sim, clock = ready("MODE_AUTO")
        path: str = sim.call(
            "program.write", "p.ngc", "(MSG, Insert T05)\nM0\nG0 X1\n"
        )
        sim.call("command.program_open", path)
        sim.call("command.auto", constant("AUTO_RUN"), 0)
        clock.now += 1.0
        self.assertTrue(sim.stat("paused")["paused"])
        self.assertEqual(messages(sim), ["Insert T05"])
        sim.call("command.auto", constant("AUTO_RESUME"))
        clock.now += 100.0
        self.assertEqual(work(sim)[0], 1.0)

    def test_outside_travel(self) -> None:
        """A move past the travel stops the program, naming the line."""
        sim, clock = ready("MODE_AUTO")
        run(sim, clock, "G0 X1\nG0 X20\nG0 Y1\n")
        self.assertEqual(work(sim)[:2], [1.0, 0.0])
        found: list[str] = messages(sim)
        self.assertEqual(len(found), 1)
        self.assertIn("line 2", found[0])
        self.assertIn("invalid params in linear command", found[0])

    def test_unknown_code(self) -> None:
        """A code the simulator does not know stops the program."""
        sim, clock = ready("MODE_AUTO")
        run(sim, clock, "G0 X1\nG28\n")
        self.assertEqual(messages(sim), ["line 2: G28 is not known"])

    def test_start_line_keeps_modes(self) -> None:
        """Lines before the start set modes but do not move."""
        sim, clock = ready("MODE_AUTO")
        path: str = sim.call(
            "program.write", "s.ngc", "G21\nG0 X100\nG0 Y25.4\n"
        )
        sim.call("command.program_open", path)
        sim.call("command.auto", constant("AUTO_RUN"), 3)
        clock.now += 100.0
        self.assertEqual(work(sim)[:2], [0.0, 1.0])

    def test_abort(self) -> None:
        """Abort stops where the tool is."""
        sim, clock = ready()
        sim.call("command.mdi", "G0 X3")
        clock.now = 1.0
        sim.call("command.abort")
        clock.now = 5.0
        self.assertEqual(work(sim)[0], 1.0)
        self.assertEqual(sim.stat("interp_state")["interp_state"], 1)

    def test_set_origin_here(self) -> None:
        """`G10 L20 P1` makes the tool read the values given."""
        sim, clock = ready()
        sim.call("command.mdi", "G0 X1 Y1")
        clock.now = 10.0
        sim.call("command.mdi", "G10 L20 P1 X0 Y0 Z0")
        self.assertEqual(work(sim), [0.0, 0.0, 0.0])

    def test_jog(self) -> None:
        """A jog moves one axis by its increment, within the travel."""
        sim, clock = ready("MODE_MANUAL")
        sim.call("command.jog", constant("JOG_INCREMENT"), False, 0, 1.0, 0.5)
        clock.now = 1.0
        self.assertEqual(
            sim.stat("actual_position")["actual_position"][0], 0.5
        )
        sim.call("command.jog", constant("JOG_INCREMENT"), False, 2, 1.0, 0.5)
        self.assertEqual(messages(sim), ["jog of Z past its limit"])


class TestHMIMachine(unittest.TestCase):
    """The machine panel's back end on the simulator (#S4)."""

    def test_runs_a_program(self) -> None:
        """Start, origin, open and run, through `HMIMachine`."""
        clock: Clock = Clock()
        shop: dict[str, object] = shops.read(hmi_machine.SHOP_FILE)
        sim: SimulatedController = SimulatedController(
            sim_machine(shops.machine_named(shop, hmi_machine.SHOP_MACHINE)),
            clock,
        )
        machine: hmi_machine.HMIMachine = hmi_machine.HMIMachine(
            False, controller=sim
        )
        machine.start()
        machine.set_work_origin((6.0, 4.5, -10.0))
        with tempfile.TemporaryDirectory() as directory:
            program: Path = Path(directory) / "p.ngc"
            program.write_text(
                "G20 G90\n(MSG, Insert T04)\nM0\nT4 M6 G43 H4\n"
                "M3 S1000\nG0 X1 Y1 Z0.1\nG1 Z-0.1 F6\nG0 Z1\nM5\nM2\n",
                encoding="utf-8",
                newline="\n",
            )
            machine.open(str(program))
        machine.run(0)
        clock.now += 1.0
        status: hmi_machine.HMIStatus = machine.status()
        self.assertEqual(status.state, "paused")
        self.assertEqual(status.messages, ["Insert T04"])
        machine.resume()
        clock.now += 0.1
        status = machine.status()
        self.assertEqual((status.state, status.tool), ("running", 4))
        self.assertTrue(status.spindle)
        clock.now += 60.0
        status = machine.status()
        self.assertEqual(status.state, "idle")
        self.assertEqual(
            [round(value, 4) for value in status.position], [1.0, 1.0, 1.0]
        )


class TestServe(unittest.TestCase):
    """The simulator on the bridge's protocol, for the watcher (#g71)."""

    def test_watcher_follows(self) -> None:
        """`sim_linuxcnc.Simulator(port)` reads it and can abort it."""
        sim, clock = ready()
        with socket.socket() as unused:
            unused.bind(("localhost", 0))
            port: int = unused.getsockname()[1]
        server: SimServer = serve(sim, port)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        watcher: sim_linuxcnc.Simulator = sim_linuxcnc.Simulator(port)
        sim.call("command.mdi", "G0 X2 Y1")
        clock.now = 1.0
        watcher.stat.poll()
        x, y, _ = watcher.work_position()
        self.assertGreater(x, 0.0)
        self.assertLess(x, 2.0)
        self.assertEqual(watcher.stat.motion_line, 0)
        watcher.stop()
        clock.now = 10.0
        watcher.stat.poll()
        self.assertEqual(watcher.work_position()[:2], (x, y))
        self.assertIsNone(watcher.errors.poll())


class TestAcceleration(unittest.TestCase):
    """Moves speed up and slow down, blending at gentle corners (#g83)."""

    def test_move_seconds(self) -> None:
        """A trapezoid, a triangle, and none without acceleration."""
        self.assertAlmostEqual(move_seconds(3.0, 1.0, (0.0, 0.0), 0.0), 3.0)
        # 0.1 s up, 0.1 s down (0.05 in each), 9.9 in at 1 in/s.
        self.assertAlmostEqual(move_seconds(10.0, 1.0, (0.0, 0.0), 10.0), 10.1)
        # Too short to reach 10 in/s: up to 1 in/s and down again.
        self.assertAlmostEqual(
            move_seconds(0.01, 10.0, (0.0, 0.0), 100.0), 0.02
        )
        # Entering and leaving at full speed: no time lost.
        self.assertAlmostEqual(move_seconds(2.0, 1.0, (1.0, 1.0), 10.0), 2.0)

    def test_corner_factor(self) -> None:
        """Straight on keeps the speed; a right angle stops; 60 degrees
        keeps half."""
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0)
        east: Move = Move(origin, (1.0, 0.0, 0.0), 1.0, 1)
        on: Move = Move((1.0, 0.0, 0.0), (2.0, 0.0, 0.0), 1.0, 2)
        north: Move = Move((1.0, 0.0, 0.0), (1.0, 1.0, 0.0), 1.0, 2)
        sixty: Move = Move(
            (1.0, 0.0, 0.0), (1.5, math.sqrt(3.0) / 2.0, 0.0), 1.0, 2
        )
        self.assertAlmostEqual(corner_factor(east, on), 1.0)
        self.assertAlmostEqual(corner_factor(east, north), 0.0)
        self.assertAlmostEqual(corner_factor(east, sixty), 0.5)

    def test_only_motion(self) -> None:
        """Lines read early are moves alone."""
        self.assertTrue(only_motion("G1 X1 Y2 F10"))
        self.assertTrue(only_motion("G2 X1 Y1 I0.5 J0 (a corner)"))
        self.assertTrue(only_motion("(a comment)"))
        self.assertFalse(only_motion("M3 S1000"))
        self.assertFalse(only_motion("T1 M6 G43 H1"))
        self.assertFalse(only_motion("(MSG, Insert T05)"))
        self.assertFalse(only_motion("G81 X1 Z-1 R0.1 F6"))

    def test_rest_to_rest_and_blended(self) -> None:
        """A rapid from rest to rest loses its speeding up and slowing
        down; two moves straight on lose it only once."""
        clock: Clock = Clock()
        sim: SimulatedController = SimulatedController(
            dataclasses.replace(MACHINE, acceleration=10.0), clock
        )
        sim.call("command.state", constant("STATE_ESTOP_RESET"))
        sim.call("command.state", constant("STATE_ON"))
        sim.call("command.home", -1)
        sim.call("command.mode", constant("MODE_AUTO"))
        # 3 in at 1 in/s: 3.1 s.
        self.assertAlmostEqual(run(sim, clock, "G0 X3\n"), 3.1, delta=0.02)
        # 1 in and 1 in straight on at 1 in/s: 2.1 s, not 2.2.
        self.assertAlmostEqual(
            run(sim, clock, "G1 X4 F60\nG1 X5\n"), 2.1, delta=0.02
        )
        # At a right angle it stops between: 2.2 s.
        self.assertAlmostEqual(
            run(sim, clock, "G1 X6 F60\nG1 Y1\n"), 2.2, delta=0.02
        )


if __name__ == "__main__":
    unittest.main()
