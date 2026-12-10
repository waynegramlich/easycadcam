"""Time one program on LinuxCNC and on our simulator, line by line.

`easycadcam`'s simulator (`sim_controller.py`) times a move by its
length over its feed (`T.cps~3.5` #g62a); LinuxCNC also accelerates,
blends corners and polls.  This runs a program on both, through the
machine panel's back end (`HMIMachine`), records when each line
starts, and sums the time by kind of move (rapids, feeds, arcs,
short feeds), so that where the two differ is seen, not guessed
(#g82).  The test program is a small part: a square with rounded
corners and a pocket halfway in, written by `CNC` as any part is.

```
python3 -m easycadcam.program.lcnc.time_compare [--speed 1 10]
```

LinuxCNC must be installed (its `lcnc` box running); this starts
`serve_linuxcnc` and stops it.  `easycadcam/tests/lcnc/test_time_compare.py`
runs it as a test, about once a week.
"""

import argparse
import itertools
import math
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from layeredtree.drawing.geometry import Corner, RoundedPolygon

from .. import places
from ..controller import Controller, LinuxCNCController
from ..gcode import CNC
from ..hmi.hmi_machine import SHOP_FILE, SHOP_MACHINE, HMIMachine
from ..plot import command_moves, read_gcode
from ..shops import cnc_machine, machine_named, read
from ..sim_controller import SimulatedController, sim_machine
from ..tooling.shop_registries import use_shop
from .lcnc_client import BridgeClient

# The end mill that cuts the test part, and what it cuts.
END_MILL: str = "1/4 in 2 flute carbide end mill"
MATERIAL: str = "6061 aluminum"

# The work origin (machine inches), well inside the travel.
ORIGIN: tuple[float, float, float] = (4.0, 3.0, -6.0)

# How often each run is sampled (seconds, real or simulated).
TICK: float = 0.01

# A feed move shorter than this (inches) is "short": where LinuxCNC's
# acceleration should show.
SHORT: float = 0.1

# How long a run may take, in all (real seconds).
RUN_LIMIT: float = 600.0


# Function `rounded_square()`:
def rounded_square(
    name: str, low: float, high: float, radius: float
) -> RoundedPolygon:
    """Return a square with rounded corners, 0.1 in deep.

    Arguments:
    * `name` (`str`): Its name.
    * `low` (`float`): Its lowest X and Y (inches).
    * `high` (`float`): Its highest X and Y (inches).
    * `radius` (`float`): Its corners' radius (inches).

    Returns:
    * (`RoundedPolygon`): The square.
    """
    return RoundedPolygon(
        name,
        [
            Corner(low, low, radius),
            Corner(high, low, radius),
            Corner(high, high, radius),
            Corner(low, high, radius),
        ],
        0.0,
        -0.1,
    )


# Function `square_program()`:
def square_program() -> str:
    """Return the test part's program: a 1 in pocket with 1/8 in
    corners, halfway into a 2 in square with 1/4 in corners, both
    0.1 in deep, on the example shop's mill.

    Returns:
    * (`str`): The G-code.
    """
    shop: dict[str, object] = read(SHOP_FILE)
    use_shop(shop)
    cnc: CNC = CNC(
        "time_compare square", cnc_machine(shop, SHOP_MACHINE, MATERIAL)
    )
    cnc.change_tool(cnc.machine.named(END_MILL).number)
    cnc.pocket(rounded_square("Pocket", 0.5, 1.5, 0.125), -0.1, 0.1)
    cnc.profile(rounded_square("Square", 0.0, 2.0, 0.25), -0.1, 0.1)
    cnc.finish()
    return cnc.gcode()


# Class `LineKind`:
@dataclass(frozen=True, slots=True)
class LineKind:
    """What a program line does, for grouping its time.

    Attributes:
    * `kind` (`str`): `rapid`, `feed`, `short feed`, `arc`, or `other`
      (no move: settings, tool changes, the spindle).
    * `length` (`float`): How far it moves (inches).

    Constructor:
    * `LineKind(kind, length)`
    """

    # Constructor arguments:
    kind: str = field()
    length: float = field()


# Function `line_kinds()`:
def line_kinds(text: str) -> dict[int, LineKind]:
    """Return what each line of a program does.

    Arguments:
    * `text` (`str`): The program.

    Returns:
    * (`dict[int, LineKind]`): By line number, from 1.
    """
    kinds: dict[int, LineKind] = {
        number: LineKind("other", 0.0)
        for number in range(1, len(text.splitlines()) + 1)
    }
    for move in command_moves(read_gcode(text)):
        length: float = sum(
            math.dist(start, end)
            for start, end in zip(move["pts"], move["pts"][1:], strict=False)
        )
        kind: str = (
            "rapid"
            if move["g"] == 0
            else "arc"
            if move["g"] in (2, 3)
            else "short feed"
            if length < SHORT
            else "feed"
        )
        number: int = move["line"] + 1
        old: LineKind = kinds[number]
        kinds[number] = LineKind(
            kind if old.kind == "other" else old.kind, old.length + length
        )
    return kinds


# Function `line_times()`:
def line_times(
    controller: Controller,
    program: Path,
    speed: float,
    clock: Callable[[], float],
    tick: Callable[[], None],
) -> dict[int, float]:
    """Run a program from its start, and time each line.

    Arguments:
    * `controller` (`Controller`): What runs it.
    * `program` (`Path`): The program's file.
    * `speed` (`float`): The feed override.
    * `clock` (`Callable[[], float]`): The controller's time now.
    * `tick` (`Callable[[], None]`): Lets `TICK` pass.

    Returns:
    * (`dict[int, float]`): Seconds spent on each line (by number,
      from 1), the time from when it is first seen running to when
      the next line is; pauses (`M0`) are resumed at once.

    Raises:
    * `TimeoutError`: If it runs longer than `RUN_LIMIT`.
    * `RuntimeError`: If the controller reports a problem.
    """
    machine: HMIMachine = HMIMachine(False, controller=controller)
    machine.start()
    machine.set_work_origin(ORIGIN)
    machine.open(str(program))
    machine.set_speed(speed)
    machine.run(0)

    # Sample the line running until the program has run and ended.
    starts: list[tuple[int, float]] = []
    end: float = time.monotonic() + RUN_LIMIT
    while sample(machine, starts, clock):
        if time.monotonic() > end:
            raise TimeoutError("the program never ended")
        tick()
    starts.append((0, clock()))

    # Each line's time: to the next line seen.
    times: dict[int, float] = {}
    for (line, start), (_, after) in itertools.pairwise(starts):
        times[line] = times.get(line, 0.0) + after - start
    return times


# Function `sample()`:
def sample(
    machine: HMIMachine,
    starts: list[tuple[int, float]],
    clock: Callable[[], float],
) -> bool:
    """Note the line running, if new; resume a pause.

    Arguments:
    * `machine` (`HMIMachine`): The machine, running a program.
    * `starts` (`list[tuple[int, float]]`): Each line seen and when,
      added to.
    * `clock` (`Callable[[], float]`): The controller's time now.

    Returns:
    * (`bool`): False once the program has run and ended.

    Raises:
    * `RuntimeError`: If the controller reports a problem.
    """
    controller: Controller | None = machine.lcnc
    assert controller is not None
    stat: dict[str, object] = controller.stat(
        "motion_line", "interp_state", "paused"
    )
    line: int = int(str(stat["motion_line"]))
    if line and (not starts or starts[-1][0] != line):
        starts.append((line, clock()))
    if stat["interp_state"] == machine.constants["INTERP_IDLE"]:
        # Idle before it began: the run has not started yet.
        return not starts
    if stat["paused"]:
        machine.resume()
    # Errors stop it; the operator's messages (a tool swap) do not.
    errors: set[int] = {
        machine.constants["NML_ERROR"],
        machine.constants["OPERATOR_ERROR"],
    }
    message: object = controller.call("error_channel.poll")
    if isinstance(message, list) and message and message[0] in errors:
        raise RuntimeError(f"the controller says: {message[1]}")
    return True


# Class `SimClock`:
class SimClock:
    """The simulator's clock, moved by `tick()` (simulated time).

    Attributes:
    * `now` (`float`): The time (seconds).
    """

    # Method `SimClock.__init__()`:
    def __init__(self) -> None:
        """Start at 0."""
        self.now: float = 0.0

    # Method `SimClock.__call__()`:
    def __call__(self) -> float:
        """Return the time.

        Returns:
        * (`float`): It.
        """
        return self.now

    # Method `SimClock.tick()`:
    def tick(self) -> None:
        """Let `TICK` pass."""
        self.now += TICK


# Function `simulated_times()`:
def simulated_times(program: Path, speed: float) -> dict[int, float]:
    """Time a program's lines on our simulator, in simulated time.

    Arguments:
    * `program` (`Path`): The program.
    * `speed` (`float`): The feed override.

    Returns:
    * (`dict[int, float]`): Seconds per line (see `line_times()`).
    """
    clock: SimClock = SimClock()
    machine: dict[str, object] = machine_named(read(SHOP_FILE), SHOP_MACHINE)
    simulator: SimulatedController = SimulatedController(
        sim_machine(machine), clock
    )
    return line_times(simulator, program, speed, clock, clock.tick)


# Function `pause()`:
def pause() -> None:
    """Let `TICK` pass, in real time."""
    time.sleep(TICK)


# Function `linuxcnc_times()`:
def linuxcnc_times(program: Path, speed: float) -> dict[int, float]:
    """Time a program's lines on LinuxCNC, in real time.

    `serve_linuxcnc` must be running (`linuxcnc_server()`).

    Arguments:
    * `program` (`Path`): The program.
    * `speed` (`float`): The feed override.

    Returns:
    * (`dict[int, float]`): Seconds per line (see `line_times()`).
    """
    controller: Controller = LinuxCNCController()
    try:
        return line_times(controller, program, speed, time.monotonic, pause)
    finally:
        controller.close()


# Function `linuxcnc_server()`:
@contextmanager
def linuxcnc_server() -> Iterator[subprocess.Popen[bytes]]:
    """Run `serve_linuxcnc` (LinuxCNC in its box) for a `with` block.

    Yields:
    * (`subprocess.Popen[bytes]`): The server, answering.

    Raises:
    * `OSError`: If it does not answer within two minutes.
    """
    top: Path = places.PROJECT
    with subprocess.Popen(
        [sys.executable, "-u", "-m", "easycadcam.program.lcnc.serve_linuxcnc"],
        cwd=top,
        stdout=subprocess.DEVNULL,
    ) as server:
        try:
            end: float = time.monotonic() + 120.0
            while True:
                try:
                    with BridgeClient(timeout=5.0):
                        break
                except OSError:
                    if time.monotonic() > end or server.poll() is not None:
                        raise
                    time.sleep(0.2)
            yield server
        finally:
            if server.poll() is None:
                try:
                    with BridgeClient(timeout=10.0) as lcnc:
                        lcnc.call("shutdown")
                    server.wait(timeout=60.0)
                except (OSError, subprocess.TimeoutExpired):
                    server.kill()


# Class `Comparison`:
@dataclass(frozen=True, slots=True)
class Comparison:
    """One kind of move's time on both controllers.

    Attributes:
    * `kind` (`str`): The kind (`LineKind.kind`).
    * `lines` (`int`): How many lines of it.
    * `length` (`float`): How far they move in all (inches).
    * `ours` (`float`): Their seconds on our simulator.
    * `linuxcnc` (`float`): Their seconds on LinuxCNC.

    Constructor:
    * `Comparison(kind, lines, length, ours, linuxcnc)`
    """

    # Constructor arguments:
    kind: str = field()
    lines: int = field()
    length: float = field()
    ours: float = field()
    linuxcnc: float = field()


# Function `compare()`:
def compare(
    kinds: dict[int, LineKind],
    ours: dict[int, float],
    linuxcnc: dict[int, float],
) -> list[Comparison]:
    """Sum both runs' times by kind of move.

    Arguments:
    * `kinds` (`dict[int, LineKind]`): What each line does.
    * `ours` (`dict[int, float]`): Our simulator's seconds per line.
    * `linuxcnc` (`dict[int, float]`): LinuxCNC's seconds per line.

    Returns:
    * (`list[Comparison]`): One per kind, then `total`.
    """
    names: list[str] = ["rapid", "feed", "short feed", "arc", "other"]
    found: list[Comparison] = []
    name: str
    for name in [*names, "total"]:
        lines: list[int] = [
            line
            for line, kind in kinds.items()
            if name in (kind.kind, "total")
            and (line in ours or line in linuxcnc)
        ]
        found.append(
            Comparison(
                name,
                len(lines),
                sum(kinds[line].length for line in lines),
                sum(ours.get(line, 0.0) for line in lines),
                sum(linuxcnc.get(line, 0.0) for line in lines),
            )
        )
    return found


# Function `table()`:
def table(speed: float, rows: list[Comparison]) -> str:
    """Return a comparison as a Markdown table.

    Arguments:
    * `speed` (`float`): The feed override it was run at.
    * `rows` (`list[Comparison]`): From `compare()`.

    Returns:
    * (`str`): The table, a heading line first.
    """
    out: list[str] = [
        f"At {speed:g}x:",
        "",
        "| Kind | Lines | Inches | Ours (s) | LinuxCNC (s) | LinuxCNC/ours |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    row: Comparison
    for row in rows:
        ratio: str = f"{row.linuxcnc / row.ours:.2f}" if row.ours else "-"
        out.append(
            f"| {row.kind} | {row.lines} | {row.length:.2f} | "
            f"{row.ours:.2f} | {row.linuxcnc:.2f} | {ratio} |"
        )
    return "\n".join(out) + "\n"


# Function `main()`:
def main(arguments: list[str] | None = None) -> int:
    """Time the test part at each speed asked for, on both, and print
    the comparison.

    Arguments:
    * `arguments` (`list[str] | None`): The command line's arguments.

    Returns:
    * (`int`): The exit status.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description="Time a program on LinuxCNC and on our simulator."
    )
    parser.add_argument(
        "--speed",
        type=float,
        nargs="+",
        default=[1.0, 10.0],
        help="feed overrides to run at (default: 1 10)",
    )
    parser.add_argument(
        "--program",
        type=Path,
        help="a G-code file (default: the test square)",
    )
    options: argparse.Namespace = parser.parse_args(arguments)
    text: str = (
        options.program.read_text(encoding="utf-8")
        if options.program
        else square_program()
    )
    with linuxcnc_server(), tempfile.TemporaryDirectory() as directory:
        program: Path = Path(directory) / "time_compare.ngc"
        program.write_text(text, encoding="utf-8", newline="\n")
        speed: float
        for speed in options.speed:
            ours: dict[int, float] = simulated_times(program, speed)
            theirs: dict[int, float] = linuxcnc_times(program, speed)
            print(table(speed, compare(line_kinds(text), ours, theirs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
