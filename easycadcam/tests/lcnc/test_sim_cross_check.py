"""Our simulator against LinuxCNC, one program through both (#g63).

Run only with `EASYCADCAM_LINUXCNC` set (LinuxCNC installed, as for
`test_lcnc_end_to_end`): it starts `serve_linuxcnc`, runs a short
program through `HMIMachine` on LinuxCNC (in real time) and on
`SimulatedController` (in simulated time), and compares where each
ends and how long each took.
"""

import os
import subprocess
import tempfile
import time
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

from easycadcam.program import shops
from easycadcam.program.hmi import hmi_machine
from easycadcam.program.sim_controller import SimulatedController, sim_machine
from easycadcam.tests.lcnc.test_lcnc_end_to_end import (
    start_server,
    stop_server,
)
from layeredtree.overrides import override

# The program: a tool change, a rapid, slow feeds (so that LinuxCNC's
# acceleration is a small part of the time), an arc and a drilled hole.
PROGRAM: str = """G20 G90 G17
T1 M6 G43 H1
M3 S1000
G0 X0 Y1 Z0.1
G1 Z-0.05 F10
G1 X2 F20
G3 X2 Y3 I0 J1
G0 Z0.1
G98 G81 X1 Y2 Z-0.2 R0.1 F10
G80
G0 Z1
M5
M2
"""

# The work origin (machine inches).
ORIGIN: tuple[float, float, float] = (4.0, 3.0, -6.0)

# How near the two ends must be (inches), and how far apart the times
# may be (a fraction of LinuxCNC's): ours leaves out acceleration.
NEAR: float = 0.001
TIME_SHARE: float = 0.25

# How long LinuxCNC may take, in all (seconds).
RUN_TIME: float = 120.0


# A clock moved by hand, for the simulator.
class Clock:  # pylint: disable=too-few-public-methods
    """A clock the test moves by hand."""

    def __init__(self) -> None:
        self.now: float = 0.0

    def __call__(self) -> float:
        return self.now


def run(
    machine: hmi_machine.HMIMachine,
    program: Path,
    tick: Callable[[], None],
) -> hmi_machine.HMIStatus:
    """Start, set the origin, and run a program to its end.

    Arguments:
    * `machine` (`hmi_machine.HMIMachine`): The machine.
    * `program` (`Path`): The program.
    * `tick` (`Callable[[], None]`): Lets time pass between polls.

    Returns:
    * (`hmi_machine.HMIStatus`): The last status.
    """
    machine.start()
    machine.set_work_origin(ORIGIN)
    machine.open(str(program))
    machine.run(0)
    end: float = time.monotonic() + RUN_TIME
    status: hmi_machine.HMIStatus = machine.status()
    started: bool = status.state != "idle"
    while not started or status.state != "idle":
        if time.monotonic() > end:
            raise TimeoutError(f"the program never ended: {status}")
        if status.messages:
            raise AssertionError(f"messages: {status.messages}")
        tick()
        status = machine.status()
        started = started or status.state != "idle"
    return status


@unittest.skipUnless(
    os.environ.get("EASYCADCAM_LINUXCNC"), "EASYCADCAM_LINUXCNC is not set"
)
class TestCrossCheck(unittest.TestCase):
    """The simulator ends where LinuxCNC does, in about its time."""

    server: ClassVar[subprocess.Popen[bytes]]

    @classmethod
    @override
    def setUpClass(cls) -> None:
        """Start LinuxCNC's server."""
        cls.server = start_server()

    @classmethod
    @override
    def tearDownClass(cls) -> None:
        """Shut LinuxCNC down."""
        stop_server(cls.server)

    def test_same_end_about_the_same_time(self) -> None:
        """One program: the same end, times within `TIME_SHARE`."""
        with tempfile.TemporaryDirectory() as directory:
            program: Path = Path(directory) / "cross_check.ngc"
            program.write_text(PROGRAM, encoding="utf-8", newline="\n")

            # LinuxCNC, in real time.
            real: hmi_machine.HMIMachine = hmi_machine.HMIMachine(False)
            started: float = time.monotonic()
            real_end: hmi_machine.HMIStatus = run(
                real, program, lambda: time.sleep(0.05)
            )
            real_seconds: float = time.monotonic() - started

            # Ours, in simulated time.
            clock: Clock = Clock()
            shop: dict[str, object] = shops.read(hmi_machine.SHOP_FILE)
            sim: SimulatedController = SimulatedController(
                sim_machine(
                    shops.machine_named(shop, hmi_machine.SHOP_MACHINE)
                ),
                clock,
            )
            ours: hmi_machine.HMIMachine = hmi_machine.HMIMachine(
                False, controller=sim
            )

            def tick() -> None:
                clock.now += 0.05

            sim_end: hmi_machine.HMIStatus = run(ours, program, tick)

        # The same end, the same tool; about the same time.
        for axis in range(3):
            self.assertAlmostEqual(
                sim_end.position[axis], real_end.position[axis], delta=NEAR
            )
        self.assertEqual(sim_end.tool, real_end.tool)
        self.assertAlmostEqual(
            clock.now, real_seconds, delta=TIME_SHARE * real_seconds
        )


if __name__ == "__main__":
    unittest.main()
