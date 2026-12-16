"""A simulated LinuxCNC, in Python, on every platform (`T.cps~3.5`).

`SimulatedController` answers the calls the machine panel makes of
LinuxCNC (`controller.Controller`, in LinuxCNC's vocabulary, #g65),
and runs the G-code `easycadcam` writes (#g61): `G0`-`G3` (arcs by
`I`, `J` in the XY plane), the drilling cycles `G73`, `G81`, `G83`
(`G98`, `G99`, `G80`), `G4`, `G10 L2`/`L20 P1`, `G17`, `G20`, `G21`,
`G40`, `G43`, `G49`, `G54`, `G61`, `G64`, `G90`, `G91`, `G94`, `M0`-
`M9`, `M30`, `F`, `S`, `T` and `(MSG, ...)`.  Anything else stops the
program, naming the line.

Time is length / feed (#g62a): no acceleration, no blending.  Rapids
go at the controller's `max_velocity` (else the machine's
`preferences.rapid_speed`).  The machine's travel
and rapid rate come from the shop's machine file (#g66a).  Time comes
from a clock it is given, so tests run in simulated time.

Machine coordinates are inches: X and Y from 0 to their travel, Z
from minus its travel up to 0, and home at (0, 0, 0), as
`lcnc/sim/lcnc_sim.ini` has them.
"""

import json
import math
import re
import socketserver
import threading
import time
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from layeredtree.overrides import override

from . import shops
from .controller import Controller
from .plot import arc_points

# The protocol of `serve_linuxcnc` this answers as.
PROTOCOL: int = 2

# The `linuxcnc` constants the machine panel uses, by name.
CONSTANTS: dict[str, int] = {
    "AUTO_PAUSE": 1,
    "AUTO_RESUME": 2,
    "AUTO_RUN": 0,
    "AUTO_STEP": 3,
    "INTERP_IDLE": 1,
    "INTERP_PAUSED": 3,
    "INTERP_READING": 2,
    "INTERP_WAITING": 4,
    "JOG_CONTINUOUS": 1,
    "JOG_INCREMENT": 2,
    "JOG_STOP": 0,
    "MODE_AUTO": 2,
    "MODE_MANUAL": 1,
    "MODE_MDI": 3,
    "NML_ERROR": 1,
    "NML_TEXT": 2,
    "NML_DISPLAY": 3,
    "OPERATOR_DISPLAY": 13,
    "OPERATOR_ERROR": 11,
    "OPERATOR_TEXT": 12,
    "RCS_DONE": 1,
    "RCS_ERROR": 3,
    "RCS_EXEC": 2,
    "STATE_ESTOP": 1,
    "STATE_ESTOP_RESET": 2,
    "STATE_OFF": 3,
    "STATE_ON": 4,
}

# LinuxCNC's stat vectors have nine places (X Y Z A B C U V W).
PLACES: int = 9

# The joints (and axes) simulated: X, Y, Z.
JOINTS: int = 3

# Where programs written with `program.write` are said to be.
PROGRAMS: str = "/easycadcam_simulator/programs"

# A `G73` retracts this far between pecks; a `G83` comes back down to
# this far above the bottom of the last peck (inches).
PECK_CLEARANCE: float = 0.01

# A G-code word: a letter and a number.
WORD: re.Pattern[str] = re.compile(r"([A-Za-z])\s*([-+]?(?:\d+\.?\d*|\.\d+))")

# A comment, in parentheses.
COMMENT: re.Pattern[str] = re.compile(r"\(([^)]*)\)")

# The G codes accepted and ignored: the plane, cutter compensation
# off, path control, feed per minute.
IGNORED_G: frozenset[float] = frozenset((17.0, 40.0, 54.0, 61.0, 64.0, 94.0))

# The drilling cycles.
CYCLES: frozenset[float] = frozenset((73.0, 81.0, 83.0))

# The four corners of a vector.
Vector = tuple[float, float, float]


# Class `SimMachine`:
@dataclass(frozen=True, slots=True)
class SimMachine:
    """What the simulator needs of a machine.

    Attributes:
    * `name` (`str`): The machine's name.
    * `low` (`Vector`): The lowest X, Y and Z it reaches (inches).
    * `high` (`Vector`): The highest X, Y and Z (inches).
    * `rapid` (`float`): How fast a rapid goes (inches per minute):
      the controller's `max_velocity`, else `preferences.rapid_speed`.
      No move goes faster.
    * `acceleration` (`float`): How fast a move speeds up and slows
      down (inches per second per second): the controller's
      `max_acceleration`; 0 for none (a move at full speed at once).

    Constructor:
    * `SimMachine(name, low, high, rapid, acceleration)`
    """

    # Constructor arguments:
    name: str = field()
    low: Vector = field()
    high: Vector = field()
    rapid: float = field()
    acceleration: float = field(default=0.0)


# Function `sim_machine()`:
def sim_machine(machine: dict[str, object]) -> SimMachine:
    """Return what the simulator needs of a shop's machine.

    Arguments:
    * `machine` (`dict[str, object]`): The machine, from `shops.read()`.

    Returns:
    * (`SimMachine`): Its travel and rapid rate.

    Raises:
    * `ValueError`: If it has no X, Y and Z travel, or no rapid rate.
    """
    # The travel of each axis.
    travel: dict[str, float] = {}
    axes: list[dict[str, object]] = cast(
        list[dict[str, object]], machine.get("axes", [])
    )
    axis: dict[str, object]
    for axis in axes:
        travel[str(axis.get("letter", ""))] = shops.measure(
            axis.get("travel"), shops.LENGTH
        )
    missing: list[str] = [letter for letter in "XYZ" if letter not in travel]
    if missing:
        raise ValueError(
            f'machine "{machine.get("name")}" has no travel for '
            + ", ".join(missing)
        )

    # The rapid rate: the controller's top speed, as LinuxCNC rapids
    # (#g68), else the speed the run time estimates use.
    controller: dict[str, object] = cast(
        dict[str, object], machine.get("controller", {})
    )
    preferences: dict[str, object] = cast(
        dict[str, object], machine.get("preferences", {})
    )
    rapid: float = shops.measure(
        controller.get("max_velocity", preferences.get("rapid_speed")),
        shops.FEED,
    )

    # The acceleration, as LinuxCNC's (#g83).
    acceleration: float = (
        shops.measure(controller["max_acceleration"], shops.ACCELERATION)
        if "max_acceleration" in controller
        else 0.0
    )
    return SimMachine(
        str(machine.get("name", "")),
        (0.0, 0.0, -travel["Z"]),
        (travel["X"], travel["Y"], 0.0),
        rapid,
        acceleration,
    )


# Function `move_seconds()`:
def move_seconds(
    length: float, speed: float, ends: tuple[float, float], accel: float
) -> float:
    """Return how long a straight move takes, speeding up from its
    entry speed to `speed` and slowing to its exit speed (a trapezoid,
    or a triangle when it is too short to reach `speed`).

    Arguments:
    * `length` (`float`): How far (inches).
    * `speed` (`float`): Its cruising speed (inches per second).
    * `ends` (`tuple[float, float]`): Its entry and exit speeds, at
      most `speed`.
    * `accel` (`float`): The acceleration (inches per second per
      second); 0 for none.

    Returns:
    * (`float`): Seconds.
    """
    if length <= 0.0 or speed <= 0.0:
        return 0.0
    if accel <= 0.0:
        return length / speed
    entry, leave = ends
    speeding: float = (speed**2 - entry**2) / (2.0 * accel)
    slowing: float = (speed**2 - leave**2) / (2.0 * accel)
    if speeding + slowing <= length:
        return (
            (speed - entry) / accel
            + (speed - leave) / accel
            + (length - speeding - slowing) / speed
        )

    # Too short to reach `speed`: up to a peak, then down.
    peak: float = math.sqrt((2.0 * accel * length + entry**2 + leave**2) / 2.0)
    if peak < max(entry, leave):
        return 2.0 * length / (entry + leave)
    return (peak - entry) / accel + (peak - leave) / accel


# Function `corner_factor()`:
def corner_factor(first: "Move", second: "Move") -> float:
    """Return how much of its speed a path keeps through the corner
    between two moves: 1 straight on, 0 (a stop) at a right angle or
    sharper, the cosine of the turn between (as LinuxCNC's blending,
    roughly).

    Arguments:
    * `first` (`Move`): The move into the corner.
    * `second` (`Move`): The move out of it.

    Returns:
    * (`float`): From 0 to 1.
    """
    into: list[float] = [
        b - a for a, b in zip(first.start, first.end, strict=True)
    ]
    out: list[float] = [
        b - a for a, b in zip(second.start, second.end, strict=True)
    ]
    lengths: float = math.hypot(*into) * math.hypot(*out)
    if lengths <= 0.0:
        return 0.0
    turn: float = sum(a * b for a, b in zip(into, out, strict=True)) / lengths
    return max(0.0, turn)


# The simulated machines, by name: a machine panel opened again finds
# its machine as it left it, as LinuxCNC keeps its state.
MACHINES: dict[str, "SimulatedController"] = {}


# Function `for_machine()`:
def for_machine(machine: dict[str, object]) -> "SimulatedController":
    """Return the simulator of a shop's machine, made the first time.

    Arguments:
    * `machine` (`dict[str, object]`): The machine, from `shops.read()`.

    Returns:
    * (`SimulatedController`): Its simulator.

    Raises:
    * `ValueError`: If the machine has no travel or rapid rate.
    """
    name: str = str(machine.get("name", ""))
    if name not in MACHINES:
        MACHINES[name] = SimulatedController(sim_machine(machine))
    return MACHINES[name]


# Class `Move`:
# A move's data, and its progress, held together.
@dataclass(slots=True)
class Move:  # pylint: disable=too-many-instance-attributes
    """A straight move, or a dwell (`start` equal to `end`).

    Attributes:
    * `start` (`Vector`): Where it starts (machine, inches).
    * `end` (`Vector`): Where it ends.
    * `speed` (`float`): How fast (inches per second), before the
      feed override; for a dwell, 0.
    * `line` (`int`): Its program line (from 1; 0 for MDI).
    * `rapid` (`bool`): True for a rapid (not overridden).
    * `seconds` (`float`): For a dwell, how long; else 0.
    * `radius` (`float`): For a piece of an arc, its radius (inches);
      0 for a straight move.
    * `duration` (`float`): How long it takes (seconds), set when it
      starts (`SimulatedController._plan()`); -1 before.
    * `elapsed` (`float`): How long it has run (seconds).

    Constructor:
    * `Move(start, end, speed, line, rapid, seconds, radius)`
    """

    # Constructor arguments:
    start: Vector = field()
    end: Vector = field()
    speed: float = field()
    line: int = field()
    rapid: bool = field(default=False)
    seconds: float = field(default=0.0)
    radius: float = field(default=0.0)

    # Remaining attributes (alphabetized):
    duration: float = field(init=False, default=-1.0)
    elapsed: float = field(init=False, default=0.0)

    # Method `Move.length()`:
    def length(self) -> float:
        """Return how long it is (inches; seconds for a dwell).

        Returns:
        * (`float`): Its length.
        """
        if self.seconds:
            return self.seconds
        return math.dist(self.start, self.end)

    # Method `Move.at()`:
    def at(self) -> Vector:
        """Return where it is now.

        Returns:
        * (`Vector`): The point as far along as its time (evenly in
          time: near enough while it speeds up and slows down).
        """
        if self.duration <= 0.0:
            return self.end if self.duration == 0.0 else self.start
        fraction: float = min(1.0, self.elapsed / self.duration)
        x, y, z = (
            start + (end - start) * fraction
            for start, end in zip(self.start, self.end, strict=True)
        )
        return (x, y, z)


# On an arc, LinuxCNC's planner splits the acceleration: this share
# of it sideways (speed squared over the radius), and this share along
# the arc, to speed up and slow down (`tp.h`'s `TP_ACC_RATIO_NORMAL`
# and `TP_ACC_RATIO_TANGENTIAL`, #g83).
ARC_NORMAL: float = math.sqrt(3.0) / 2.0
ARC_TANGENTIAL: float = 0.5

# The G codes a line of motion alone may have (#g83).
MOTION_G: frozenset[float] = frozenset(
    (0.0, 1.0, 2.0, 3.0, 17.0, 40.0, 54.0, 61.0, 64.0, 90.0, 91.0, 94.0)
)


# Function `only_motion()`:
def only_motion(line: str) -> bool:
    """Tell whether a line is only motion: moves and their modes, no
    M, S, T, dwell, origin, cycle or message, which stop the machine
    first (so the simulator may read it early, #g83).

    Arguments:
    * `line` (`str`): The line.

    Returns:
    * (`bool`): True when it is.
    """
    try:
        found: list[tuple[str, float]]
        comments: list[str]
        found, comments = words(line)
    except ProgramError:
        return False
    if any(comment.upper().startswith("MSG,") for comment in comments):
        return False
    return all(
        letter in "XYZIJF" or (letter == "G" and value in MOTION_G)
        for letter, value in found
    )


# Class `ProgramError`:
class ProgramError(Exception):
    """A line the simulator can not run (the message says why)."""


# Function `words()`:
def words(line: str) -> tuple[list[tuple[str, float]], list[str]]:
    """Split a line of G-code into its words and comments.

    Arguments:
    * `line` (`str`): The line.

    Returns:
    * (`tuple[list[tuple[str, float]], list[str]]`): Its words (upper
      case letter, number), in order, and its comments.

    Raises:
    * `ProgramError`: If something on it is not a word.
    """
    comments: list[str] = COMMENT.findall(line)
    code: str = COMMENT.sub(" ", line).split(";", 1)[0]
    found: list[tuple[str, float]] = [
        (letter.upper(), float(number))
        for letter, number in WORD.findall(code)
    ]
    if WORD.sub("", code).strip():
        raise ProgramError(f"can not read {line.strip()!r}")
    return found, comments


# Class `SimulatedController`:
# The state of a LinuxCNC is large, and kept flat as `linuxcnc.stat`.
class SimulatedController(  # pylint: disable=too-many-instance-attributes
    Controller
):
    """A simulated LinuxCNC (see the module's docstring).

    Attributes:
    * `machine` (`SimMachine`): The machine simulated.
    * `clock` (`Callable[[], float]`): The time now (seconds).
    * `absolute` (`bool`): True for `G90`, False for `G91`.
    * `cycle` (`tuple[float, float, float, float] | None`): The drilling
      cycle in effect: its `G` code, `R`, bottom `Z` and `Q` (work
      units), or `None`.
    * `cycle_start` (`float`): The work Z when the cycle started.
    * `exit_speed` (`float`): The speed the last move planned leaves
      at (inches per second): the next one's entry speed.
    * `feed` (`float`): The feed (inches per minute).
    * `file` (`str`): The program open.
    * `flood` (`bool`): True when flood coolant is on.
    * `g5x` (`list[float]`): The G54 offset (inches).
    * `held_error` (`str`): An error found reading ahead, said when
      its line's turn comes; "" for none.
    * `homed` (`bool`): True once homed.
    * `inches` (`bool`): True for `G20`, False for `G21`.
    * `last` (`float`): When the simulation was last brought up to
      date.
    * `lines` (`list[str]`): The program's lines.
    * `messages` (`deque[tuple[int, str]]`): Messages not yet polled.
    * `mdi_queue` (`deque[str]`): MDI lines not yet run.
    * `mist` (`bool`): True when mist coolant is on.
    * `mode` (`int`): The task mode (`MODE_*`).
    * `motion` (`float`): The motion mode (0 to 3).
    * `moves` (`deque[Move]`): The moves not yet finished.
    * `next_line` (`int`): The program's next line to read (from 0).
    * `override` (`float`): The feed override.
    * `paused` (`bool`): True while paused.
    * `position` (`Vector`): Where the tool is (machine, inches).
    * `programs` (`dict[str, str]`): Programs written, by path.
    * `retract_r` (`bool`): True for `G99`, False for `G98`.
    * `running` (`bool`): True while a program runs.
    * `selected` (`int`): The tool selected by `T`.
    * `spindle` (`float`): The spindle's speed (negative for `M4`).
    * `spindle_on` (`bool`): True when it turns.
    * `spindle_speed` (`float`): The `S` word last given.
    * `state` (`int`): The task state (`STATE_*`).
    * `tool` (`int`): The tool in the spindle.
    * `tool_lengths` (`dict[int, float]`): The tool table's lengths.
    * `tool_offset` (`float`): The tool length offset (inches).
    * `tool_table` (`str`): The tool table's text.
    """

    # Method `SimulatedController.__init__()`:
    def __init__(
        self,
        machine: SimMachine,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Make a machine in E-stop, not homed, at home.

        Arguments:
        * `machine` (`SimMachine`): The machine.
        * `clock` (`Callable[[], float]`): The time now (seconds); a
          test gives its own.
        """
        self.machine: SimMachine = machine
        self.clock: Callable[[], float] = clock
        self.lock: threading.RLock = threading.RLock()
        self.absolute: bool = True
        self.cycle: tuple[float, float, float, float] | None = None
        self.cycle_start: float = 0.0
        self.exit_speed: float = 0.0
        self.feed: float = 0.0
        self.file: str = ""
        self.flood: bool = False
        self.g5x: list[float] = [0.0, 0.0, 0.0]
        self.held_error: str = ""
        self.homed: bool = False
        self.inches: bool = True
        self.last: float = clock()
        self.lines: list[str] = []
        self.messages: deque[tuple[int, str]] = deque()
        self.mdi_queue: deque[str] = deque()
        self.mist: bool = False
        self.mode: int = CONSTANTS["MODE_MANUAL"]
        self.motion: float = 0.0
        self.moves: deque[Move] = deque()
        self.next_line: int = 0
        self.override: float = 1.0
        self.paused: bool = False
        self.position: Vector = (0.0, 0.0, 0.0)
        self.programs: dict[str, str] = {}
        self.retract_r: bool = False
        self.running: bool = False
        self.selected: int = 0
        self.spindle: float = 0.0
        self.spindle_on: bool = False
        self.spindle_speed: float = 0.0
        self.state: int = CONSTANTS["STATE_ESTOP"]
        self.tool: int = 0
        self.tool_lengths: dict[int, float] = {}
        self.tool_offset: float = 0.0
        self.tool_table: str = ""

    # Method `SimulatedController.close()`:
    @override
    def close(self) -> None:
        """Nothing to let go: the machine keeps its state."""

    # Method `SimulatedController.busy()`:
    def busy(self) -> bool:
        """Tell whether a program or MDI line is being run.

        Returns:
        * (`bool`): True while running (paused too).
        """
        return self.running or bool(self.moves) or bool(self.mdi_queue)

    # Method `SimulatedController.advance()`:
    def advance(self) -> None:
        """Bring the simulation up to the clock's time."""
        now: float = self.clock()
        seconds: float = max(0.0, now - self.last)
        self.last = now
        try:
            self._run_for(seconds)
        except ProgramError as error:
            self._fail(str(error))

    # Method `SimulatedController._run_for()`:
    def _run_for(self, seconds: float) -> None:
        """Run the machine for a while.

        Arguments:
        * `seconds` (`float`): How long.

        Raises:
        * `ProgramError`: If a line can not be run.
        """
        while not self.paused:
            # Read lines until there is a move, or nothing more.
            if not self.moves:
                if not self._read_next():
                    return
                continue

            # Go along the first move as far as the time allows.
            move: Move = self.moves[0]
            if move.duration < 0.0:
                self._plan(move)
            needed: float = move.duration - move.elapsed
            if needed > seconds:
                move.elapsed += seconds
                self.position = move.at()
                return
            seconds -= needed
            move.elapsed = move.duration
            self.position = move.end
            self.moves.popleft()

    # Method `SimulatedController._speed()`:
    def _speed(self, move: Move) -> float:
        """Return a move's cruising speed: its own, the feed override
        on a feed, never over the machine's top speed (as LinuxCNC).

        Arguments:
        * `move` (`Move`): The move.

        Returns:
        * (`float`): Inches per second.
        """
        speed: float = move.speed * (1.0 if move.rapid else self.override)

        # On an arc, the sideways acceleration (speed squared over the
        # radius) is held to its share of the machine's (#g83).
        if move.radius > 0.0 and self.machine.acceleration > 0.0:
            speed = min(
                speed,
                math.sqrt(
                    ARC_NORMAL * self.machine.acceleration * move.radius
                ),
            )
        return min(speed, self.machine.rapid / 60.0)

    # Method `SimulatedController._plan()`:
    def _plan(self, move: Move) -> None:
        """Set a move's duration as it starts: it enters at the speed
        the move before left at, and leaves at what the corner with
        the next move allows (0, a stop, when there is none yet: a
        line that is not only motion stops the machine, #g83).

        Arguments:
        * `move` (`Move`): The first move, starting now.

        Raises:
        * `ProgramError`: If a line read ahead can not be run.
        """
        if move.seconds:
            move.duration = move.seconds
            self.exit_speed = 0.0
            return
        if len(self.moves) == 1:
            self._read_ahead()
        speed: float = self._speed(move)
        leave: float = 0.0
        if len(self.moves) > 1 and not self.moves[1].seconds:
            following: Move = self.moves[1]
            leave = corner_factor(move, following) * min(
                speed, self._speed(following)
            )
        entry: float = min(self.exit_speed, speed)
        move.duration = move_seconds(
            move.length(),
            speed,
            (entry, leave),
            self.machine.acceleration
            * (ARC_TANGENTIAL if move.radius > 0.0 else 1.0),
        )
        self.exit_speed = leave

    # Method `SimulatedController._read_ahead()`:
    def _read_ahead(self) -> None:
        """Read the program's next lines early while they are only
        motion, until one gives a move: the corner with it sets how
        fast the move now starting may leave.

        Raises:
        * `ProgramError`: If a line can not be run.
        """
        while (
            self.running
            and not self.mdi_queue
            and len(self.moves) < 2
            and self.next_line < len(self.lines)
            and only_motion(self.lines[self.next_line])
        ):
            number: int = self.next_line + 1
            self.next_line += 1
            try:
                self._execute(self.lines[number - 1], number, moving=True)
            except ProgramError as error:
                # Said when the moves before it are done.
                self.held_error = str(error)
                return

    # Method `SimulatedController._read_next()`:
    def _read_next(self) -> bool:
        """Read the next MDI or program line (the moves are done).

        Returns:
        * (`bool`): True if a line was read.

        Raises:
        * `ProgramError`: If it can not be run.
        """
        if self.held_error:
            held: str = self.held_error
            self.held_error = ""
            raise ProgramError(held)
        if self.mdi_queue:
            self._execute(self.mdi_queue.popleft(), 0, moving=True)
            return True
        if not self.running:
            return False
        if self.next_line >= len(self.lines):
            self.running = False
            return False
        number: int = self.next_line + 1
        self.next_line += 1
        self._execute(self.lines[number - 1], number, moving=True)
        return True

    # Method `SimulatedController._fail()`:
    def _fail(self, message: str) -> None:
        """Stop everything and say why.

        Arguments:
        * `message` (`str`): Why.
        """
        self.messages.append((CONSTANTS["NML_ERROR"], message))
        self._abort()

    # Method `SimulatedController._abort()`:
    def _abort(self) -> None:
        """Stop at once where the tool is."""
        self.moves.clear()
        self.mdi_queue.clear()
        self.exit_speed = 0.0
        self.held_error = ""
        self.running = False
        self.paused = False
        self.cycle = None

    # Method `SimulatedController._work()`:
    def _work(self, axis: int) -> float:
        """Return where the tool is on an axis, in work units.

        Arguments:
        * `axis` (`int`): 0, 1 or 2.

        Returns:
        * (`float`): The work coordinate.
        """
        offset: float = self.g5x[axis] + (self.tool_offset if axis == 2 else 0)
        return (self.position[axis] - offset) / self._scale()

    # Method `SimulatedController._scale()`:
    def _scale(self) -> float:
        """Return inches per work unit.

        Returns:
        * (`float`): 1 for `G20`, 1/25.4 for `G21`.
        """
        return 1.0 if self.inches else 1.0 / 25.4

    # Method `SimulatedController._machine()`:
    def _machine(self, axis: int, work: float) -> float:
        """Return a work coordinate as a machine coordinate.

        Arguments:
        * `axis` (`int`): 0, 1 or 2.
        * `work` (`float`): The work coordinate.

        Returns:
        * (`float`): The machine coordinate (inches).
        """
        offset: float = self.g5x[axis] + (self.tool_offset if axis == 2 else 0)
        return work * self._scale() + offset

    # Method `SimulatedController._target()`:
    def _target(
        self, given: dict[str, float], start: Vector
    ) -> tuple[Vector, list[float]]:
        """Return where a move's words send the tool.

        Arguments:
        * `given` (`dict[str, float]`): The line's words, by letter.
        * `start` (`Vector`): Where the tool is (machine).

        Returns:
        * (`tuple[Vector, list[float]]`): The machine point, and the
          work point.
        """
        work: list[float] = []
        axis: int
        letter: str
        for axis, letter in enumerate("XYZ"):
            here: float = (start[axis] - self._machine(axis, 0.0)) / (
                self._scale()
            )
            value: float | None = given.get(letter)
            if value is None:
                work.append(here)
            elif self.absolute:
                work.append(value)
            else:
                work.append(here + value)
        x, y, z = (self._machine(axis, work[axis]) for axis in range(3))
        return (x, y, z), work

    # Method `SimulatedController._add()`:
    def _add(
        self, end: Vector, line: int, *, rapid: bool, radius: float = 0.0
    ) -> None:
        """Add a straight move from where the last move ends.

        Arguments:
        * `end` (`Vector`): Where it goes (machine).
        * `line` (`int`): Its line.
        * `rapid` (`bool`): True for a rapid, else at the feed.
        * `radius` (`float`): For a piece of an arc, its radius
          (inches); 0 for a straight move.

        Raises:
        * `ProgramError`: If it leaves the travel, or has no feed.
        """
        axis: int
        for axis in range(3):
            if not (
                self.machine.low[axis] - 1e-9
                <= end[axis]
                <= self.machine.high[axis] + 1e-9
            ):
                raise ProgramError(
                    f"line {line}: {'XYZ'[axis]} {end[axis]:.4f} is outside "
                    "the machine's travel (invalid params in linear command)"
                )
        if not rapid and self.feed <= 0.0:
            raise ProgramError(f"line {line}: a feed move with no feed (F)")
        start: Vector = self.moves[-1].end if self.moves else self.position
        speed: float = (self.machine.rapid if rapid else self.feed) / 60.0
        self.moves.append(
            Move(start, end, speed, line, rapid=rapid, radius=radius)
        )

    # Method `SimulatedController._end()`:
    def _end(self) -> Vector:
        """Return where the moves so far end.

        Returns:
        * (`Vector`): The last move's end, or where the tool is.
        """
        return self.moves[-1].end if self.moves else self.position

    # Method `SimulatedController._execute()`:
    def _execute(  # pylint: disable=too-many-branches,too-many-statements
        self, text: str, line: int, *, moving: bool
    ) -> None:
        """Run one line of G-code: its settings, then its moves.

        Arguments:
        * `text` (`str`): The line.
        * `line` (`int`): Its number (from 1; 0 for MDI).
        * `moving` (`bool`): False to take only its modes, as for the
          lines before a run's start.

        Raises:
        * `ProgramError`: If it can not be run.
        """
        # The words: G and M may repeat, the others are taken once.
        found: list[tuple[str, float]]
        comments: list[str]
        try:
            found, comments = words(text)
        except ProgramError as error:
            raise ProgramError(f"line {line}: {error}") from error
        g_codes: list[float] = [
            value for letter, value in found if letter == "G"
        ]
        m_codes: list[float] = [
            value for letter, value in found if letter == "M"
        ]
        given: dict[str, float] = {
            letter: value for letter, value in found if letter not in "GM"
        }

        # Messages, then feed, speed and tool.
        comment: str
        for comment in comments:
            if moving and comment.upper().startswith("MSG,"):
                self.messages.append(
                    (CONSTANTS["OPERATOR_DISPLAY"], comment[4:].strip())
                )
        if "F" in given:
            self.feed = given["F"] * self._scale()
        if "S" in given:
            self.spindle_speed = given["S"]
            if self.spindle_on:
                self.spindle = math.copysign(given["S"], self.spindle or 1.0)
        if "T" in given:
            self.selected = int(given["T"])

        # The M codes before the moves.
        code: float
        for code in m_codes:
            match code:
                case 6.0:
                    self.tool = self.selected
                case 3.0 | 4.0:
                    self.spindle_on = True
                    self.spindle = self.spindle_speed * (
                        1.0 if code == 3.0 else -1.0
                    )
                case 5.0:
                    self.spindle_on = False
                    self.spindle = 0.0
                case 7.0:
                    self.mist = True
                case 8.0:
                    self.flood = True
                case 9.0:
                    self.mist = False
                    self.flood = False
                case 0.0 | 1.0 | 2.0 | 30.0:
                    pass
                case _:
                    raise ProgramError(f"line {line}: M{code:g} is not known")

        # The G codes that set modes.
        motion: float | None = None
        for code in g_codes:
            if code in IGNORED_G:
                continue
            match code:
                case 0.0 | 1.0 | 2.0 | 3.0 | 73.0 | 81.0 | 83.0:
                    motion = code
                case 4.0:
                    if moving:
                        self.moves.append(
                            Move(
                                self._end(),
                                self._end(),
                                0.0,
                                line,
                                seconds=given.get("P", 0.0),
                            )
                        )
                    given = {}
                case 10.0:
                    self._g10(given, line)
                    return
                case 20.0:
                    self.inches = True
                case 21.0:
                    self.inches = False
                case 43.0:
                    number: int = int(given.get("H", self.tool))
                    self.tool_offset = self.tool_lengths.get(number, 0.0)
                    given.pop("H", None)
                case 49.0:
                    self.tool_offset = 0.0
                case 80.0:
                    self.cycle = None
                case 90.0:
                    self.absolute = True
                case 91.0:
                    self.absolute = False
                case 98.0:
                    self.retract_r = False
                case 99.0:
                    self.retract_r = True
                case _:
                    raise ProgramError(f"line {line}: G{code:g} is not known")

        # The moves.
        if moving:
            self._moves(motion, given, line)
        elif motion is not None and motion not in CYCLES:
            self.motion = motion

        # The program's end, or a pause.
        for code in m_codes:
            if code in (2.0, 30.0) and line:
                self.running = False
                self.next_line = len(self.lines)
            elif code in (0.0, 1.0) and moving and line:
                self.paused = True

    # Method `SimulatedController._g10()`:
    def _g10(self, given: dict[str, float], line: int) -> None:
        """Set G54 by `G10 L2 P1` (to values) or `L20 P1` (so the tool
        reads them).

        Arguments:
        * `given` (`dict[str, float]`): The line's words.
        * `line` (`int`): Its number.

        Raises:
        * `ProgramError`: If it is not one of those.
        """
        kind: float = given.get("L", 0.0)
        if kind not in (2.0, 20.0) or given.get("P", 0.0) != 1.0:
            raise ProgramError(f"line {line}: only G10 L2 P1 and L20 P1")
        axis: int
        letter: str
        for axis, letter in enumerate("XYZ"):
            value: float | None = given.get(letter)
            if value is None:
                continue
            if kind == 2.0:
                self.g5x[axis] = value * self._scale()
            else:
                self.g5x[axis] = (
                    self._end()[axis]
                    - (self.tool_offset if axis == 2 else 0.0)
                    - value * self._scale()
                )

    # Method `SimulatedController._moves()`:
    def _moves(
        self, motion: float | None, given: dict[str, float], line: int
    ) -> None:
        """Add a line's moves: its motion, or the cycle's next hole.

        Arguments:
        * `motion` (`float | None`): The line's motion code, if any.
        * `given` (`dict[str, float]`): The line's words.
        * `line` (`int`): Its number.

        Raises:
        * `ProgramError`: If a move can not be made.
        """
        if motion in CYCLES:
            assert motion is not None
            if not self.absolute:
                raise ProgramError(f"line {line}: a drilling cycle in G91")
            self.cycle = (
                motion,
                given.get("R", 0.0),
                given.get("Z", 0.0),
                given.get("Q", 0.0),
            )
            self.cycle_start = self._work(2)
            self._hole(given, line)
            return
        if motion is None and self.cycle is not None:
            if "X" in given or "Y" in given:
                self._hole(given, line)
            return
        if motion is not None:
            self.cycle = None
            self.motion = motion
        if not any(letter in given for letter in "XYZ"):
            return

        # A straight move, or an arc as short straight moves.
        start: Vector = self._end()
        end: Vector
        end, _ = self._target(given, start)
        if self.motion in (2.0, 3.0):
            center: tuple[float, float] = (
                start[0] + given.get("I", 0.0) * self._scale(),
                start[1] + given.get("J", 0.0) * self._scale(),
            )
            radius: float = math.dist(start[:2], center)
            point: list[float]
            for point in arc_points(
                list(start), list(end), center, int(self.motion)
            )[1:]:
                self._add(
                    (point[0], point[1], point[2]),
                    line,
                    rapid=False,
                    radius=radius,
                )
            return
        self._add(end, line, rapid=self.motion == 0.0)

    # Method `SimulatedController._hole()`:
    def _hole(self, given: dict[str, float], line: int) -> None:
        """Add the moves that drill one hole of the cycle in effect.

        Arguments:
        * `given` (`dict[str, float]`): The hole's words.
        * `line` (`int`): Its number.

        Raises:
        * `ProgramError`: If a move can not be made.
        """
        assert self.cycle is not None
        code: float
        retract: float
        bottom: float
        peck: float
        code, retract, bottom, peck = self.cycle
        top: float = max(self.cycle_start, retract)
        clear: float = retract if self.retract_r else top

        # Over the hole, at the higher of where it is and R.
        # A line is read only when the moves before it are done.
        start: Vector = self._end()
        if self._work(2) < retract:
            self._add(
                (start[0], start[1], self._machine(2, retract)),
                line,
                rapid=True,
            )
        xy: dict[str, float] = {
            letter: value for letter, value in given.items() if letter in "XY"
        }
        over: Vector
        over, _ = self._target(xy, self._end())
        self._add(over, line, rapid=True)
        self._add(
            (over[0], over[1], self._machine(2, retract)), line, rapid=True
        )

        # Down, in pecks for `G73` and `G83`.
        depth: float = retract
        step: float = peck if code != 81.0 and peck > 0.0 else retract - bottom
        nudge: float = PECK_CLEARANCE / self._scale()
        while depth > bottom + 1e-9:
            depth = max(bottom, depth - step)
            self._add(
                (over[0], over[1], self._machine(2, depth)), line, rapid=False
            )
            if depth <= bottom + 1e-9:
                break
            if code == 83.0:
                self._add(
                    (over[0], over[1], self._machine(2, retract)),
                    line,
                    rapid=True,
                )
                self._add(
                    (over[0], over[1], self._machine(2, depth + nudge)),
                    line,
                    rapid=True,
                )
            elif code == 73.0:
                self._add(
                    (over[0], over[1], self._machine(2, depth + nudge)),
                    line,
                    rapid=True,
                )

        # Back up.
        self._add(
            (over[0], over[1], self._machine(2, clear)), line, rapid=True
        )

    # Method `SimulatedController.call()`:
    @override
    def call(  # pylint: disable=too-many-return-statements,too-many-branches
        self, name: str, *args: Any
    ) -> Any:
        """Run one call, as `serve_linuxcnc` would.

        Arguments:
        * `name` (`str`): The call (`command.mdi`, `ping`, ...).
        * `args` (`Any`): Its arguments.

        Returns:
        * (`Any`): The call's result.

        Raises:
        * `ValueError`: If the call is not known.
        """
        with self.lock:
            return self._call(name, args)

    # Method `SimulatedController._call()`:
    def _call(  # pylint: disable=too-many-return-statements
        self, name: str, args: tuple[Any, ...]
    ) -> Any:
        """Run one call, the lock held (see `call()`).

        Arguments:
        * `name` (`str`): The call.
        * `args` (`tuple[Any, ...]`): Its arguments.

        Returns:
        * (`Any`): The call's result.

        Raises:
        * `ValueError`: If the call is not known.
        """
        self.advance()
        values: list[Any] = [_value(argument) for argument in args]
        if name.startswith("command."):
            self._command(name.removeprefix("command."), values)
            return None if name != "command.wait_complete" else 1
        match name:
            case "ping":
                return {
                    "protocol": PROTOCOL,
                    "version": "easycadcam simulator",
                }
            case "constants":
                return dict(CONSTANTS)
            case "stat":
                return self.stat(*(values[0] if values else []))
            case "program.write":
                path: str = f"{PROGRAMS}/{values[0]}"
                self.programs[path] = str(values[1])
                return path
            case "program.read":
                return self._program_text(str(values[0]))
            case "tool_table.write":
                self.tool_table = str(values[0])
                return f"{PROGRAMS}/tool.tbl"
            case "ini.find":
                if values[:2] == ["TRAJ", "MAX_LINEAR_VELOCITY"]:
                    return str(self.machine.rapid / 60.0)
                return None
            case "error_channel.poll":
                return list(self.messages.popleft()) if self.messages else None
            case _:
                raise ValueError(f"the simulator has no call {name!r}")

    # Method `SimulatedController._program_text()`:
    def _program_text(self, path: str) -> str:
        """Return a program's text, written here or in a file.

        Arguments:
        * `path` (`str`): Its path.

        Returns:
        * (`str`): Its text.

        Raises:
        * `OSError`: If there is no such program.
        """
        if path in self.programs:
            return self.programs[path]
        return Path(path).read_text(encoding="utf-8")

    # Method `SimulatedController._command()`:
    def _command(  # pylint: disable=too-many-branches
        self, name: str, values: list[Any]
    ) -> None:
        """Run a `linuxcnc.command` method.

        Arguments:
        * `name` (`str`): The method.
        * `values` (`list[Any]`): Its arguments, constants resolved.

        Raises:
        * `ValueError`: If the method is not known.
        """
        on: bool = self.state == CONSTANTS["STATE_ON"]
        match name:
            case "state":
                # Only out of E-stop may it be turned on.
                wanted: int = int(values[0])
                if wanted == CONSTANTS["STATE_ON"] and (
                    self.state == CONSTANTS["STATE_ESTOP"]
                ):
                    self.messages.append((CONSTANTS["NML_ERROR"], "in E-stop"))
                    return
                self.state = wanted
                if wanted != CONSTANTS["STATE_ON"]:
                    self._abort()
            case "mode":
                if not self.busy():
                    self.mode = int(values[0])
            case "teleop_enable" | "wait_complete" | "load_tool_table":
                if name == "load_tool_table":
                    self._load_tools()
            case "home":
                if on and not self.busy():
                    self.homed = True
                    self.position = (0.0, 0.0, 0.0)
            case "mdi":
                self._mdi(str(values[0]))
            case "program_open":
                if not self.busy():
                    self.file = str(values[0])
                    self.lines = self._program_text(self.file).splitlines()
            case "auto":
                self._auto(int(values[0]), values[1:])
            case "abort":
                self._abort()
            case "feedrate":
                self.override = float(values[0])
            case "jog":
                self._jog(values)
            case _:
                raise ValueError(f"the simulator has no command.{name}")

    # Method `SimulatedController._ready()`:
    def _ready(self, mode: str) -> bool:
        """Tell whether the machine is on, homed and in a mode.

        Arguments:
        * `mode` (`str`): The mode's name (`MODE_MDI`, ...).

        Returns:
        * (`bool`): True when it is; else a message says why not.
        """
        problem: str = ""
        if self.state != CONSTANTS["STATE_ON"]:
            problem = "the machine is not on"
        elif not self.homed:
            problem = "the machine is not homed"
        elif self.mode != CONSTANTS[mode]:
            problem = f"not in {mode}"
        if problem:
            self.messages.append((CONSTANTS["NML_ERROR"], problem))
        return not problem

    # Method `SimulatedController._mdi()`:
    def _mdi(self, text: str) -> None:
        """Start (or queue) an MDI line.

        Arguments:
        * `text` (`str`): The line.
        """
        if self.running or not self._ready("MODE_MDI"):
            return
        self.mdi_queue.append(text)
        self.advance()

    # Method `SimulatedController._auto()`:
    def _auto(self, kind: int, rest: list[Any]) -> None:
        """Run, pause or resume the open program.

        Arguments:
        * `kind` (`int`): `AUTO_RUN`, `AUTO_PAUSE` or `AUTO_RESUME`.
        * `rest` (`list[Any]`): For `AUTO_RUN`, the line to start at
          (from 1; 0 for the start).
        """
        if kind == CONSTANTS["AUTO_PAUSE"]:
            self.paused = self.busy()
        elif kind == CONSTANTS["AUTO_RESUME"]:
            self.paused = False
            self.advance()
        elif kind == CONSTANTS["AUTO_RUN"]:
            if self.busy() or not self._ready("MODE_AUTO"):
                return
            start: int = max(1, int(rest[0]) if rest else 1)
            try:
                number: int
                for number in range(1, min(start, len(self.lines) + 1)):
                    self._execute(self.lines[number - 1], number, moving=False)
            except ProgramError as error:
                self._fail(str(error))
                return
            self.next_line = start - 1
            self.running = True
            self.paused = False
            self.advance()

    # Method `SimulatedController._jog()`:
    def _jog(self, values: list[Any]) -> None:
        """Jog one axis by an increment (`JOG_INCREMENT` only).

        Arguments:
        * `values` (`list[Any]`): The kind, the joint flag, the axis,
          the speed (inches per second) and the distance.
        """
        if values[0] != CONSTANTS["JOG_INCREMENT"] or self.busy():
            return
        if not self._ready("MODE_MANUAL"):
            return
        axis: int = int(values[2])
        end: list[float] = list(self.position)
        end[axis] += float(values[4])
        if not self.machine.low[axis] <= end[axis] <= self.machine.high[axis]:
            self.messages.append(
                (
                    CONSTANTS["NML_ERROR"],
                    f"jog of {'XYZ'[axis]} past its limit",
                )
            )
            return
        self.moves.append(
            Move(self.position, (end[0], end[1], end[2]), float(values[3]), 0)
        )

    # Method `SimulatedController._load_tools()`:
    def _load_tools(self) -> None:
        """Read the tool table's lengths (`T` and `Z` on each line)."""
        self.tool_lengths = {}
        line: str
        for line in self.tool_table.splitlines():
            found: dict[str, str] = {
                letter.upper(): number
                for letter, number in WORD.findall(line.split(";", 1)[0])
            }
            if "T" in found:
                self.tool_lengths[int(float(found["T"]))] = float(
                    found.get("Z", "0")
                )

    # Method `SimulatedController.stat()`:
    @override
    def stat(self, *names: str) -> dict[str, Any]:
        """Read the state, as `linuxcnc.stat` has it.

        Arguments:
        * `names` (`str`): The attributes; none means all.

        Returns:
        * (`dict[str, Any]`): Their values, by name.

        Raises:
        * `ValueError`: If one is not known.
        """
        with self.lock:
            self.advance()
            everything: dict[str, Any] = self._everything()
        if not names:
            return everything
        unknown: list[str] = [name for name in names if name not in everything]
        if unknown:
            raise ValueError(f"the simulator's stat has no {unknown}")
        return {name: everything[name] for name in names}

    # Method `SimulatedController._everything()`:
    def _everything(self) -> dict[str, Any]:
        """Return every attribute `stat()` knows.

        Returns:
        * (`dict[str, Any]`): Their values, by name.
        """

        def nine(values: Sequence[float]) -> list[float]:
            return list(values) + [0.0] * (PLACES - len(values))

        moving: Move | None = self.moves[0] if self.moves else None
        speed: float = 0.0
        if moving is not None and not self.paused and not moving.seconds:
            speed = self._speed(moving)
        interp: str = (
            "INTERP_PAUSED"
            if self.paused
            else "INTERP_READING"
            if self.busy()
            else "INTERP_IDLE"
        )
        return {
            "actual_position": nine(self.position),
            "axis": [
                {
                    "min_position_limit": self.machine.low[axis],
                    "max_position_limit": self.machine.high[axis],
                    "velocity": self.machine.rapid / 60.0,
                }
                for axis in range(JOINTS)
            ],
            "current_line": moving.line if moving else 0,
            "current_vel": speed,
            "estop": int(self.state == CONSTANTS["STATE_ESTOP"]),
            "file": self.file,
            "flood": int(self.flood),
            "g5x_offset": nine(self.g5x),
            "g92_offset": nine([]),
            "gcodes": [
                int(self.motion * 10),
                200 if self.inches else 210,
                900 if self.absolute else 910,
                980 if not self.retract_r else 990,
            ],
            "homed": [int(self.homed)] * JOINTS + [0] * (PLACES - JOINTS),
            "interp_state": CONSTANTS[interp],
            "joints": JOINTS,
            "mist": int(self.mist),
            "motion_line": moving.line if moving else 0,
            "paused": self.paused,
            "position": nine(self.position),
            "spindle": [
                {
                    "enabled": int(self.spindle_on),
                    "speed": self.spindle,
                    "direction": int(math.copysign(1, self.spindle))
                    if self.spindle
                    else 0,
                }
            ],
            "task_mode": self.mode,
            "task_state": self.state,
            "tool_in_spindle": self.tool,
            "tool_offset": nine([0.0, 0.0, self.tool_offset]),
        }


# Class `SimServer`:
class SimServer(socketserver.ThreadingTCPServer):
    """Serves a simulator on `serve_linuxcnc`'s JSON protocol, so that
    a program outside the GUI (`sim_linuxcnc --watch --bridge PORT`,
    moving the tool in SolidCraft) follows it as it would LinuxCNC.

    Attributes:
    * `controller` (`SimulatedController | None`): What answers.
    """

    allow_reuse_address = True
    daemon_threads = True
    controller: "SimulatedController | None" = None


# Class `SimHandler`:
class SimHandler(socketserver.StreamRequestHandler):
    """Answers the request lines of one connection."""

    # Method `SimHandler.handle()`:
    @override
    def handle(self) -> None:
        """Answer each line until the client closes the connection."""
        assert isinstance(self.server, SimServer)
        controller: SimulatedController | None = self.server.controller
        assert controller is not None
        line: bytes
        for line in self.rfile:
            reply: dict[str, Any] = {}
            # Nothing a client sends may stop the server.
            try:
                request: Any = json.loads(line)
                reply["id"] = request.get("id")
                reply["result"] = controller.call(
                    str(request.get("call")), *request.get("args", [])
                )
            # pylint: disable-next=broad-exception-caught
            except Exception as error:  # noqa: BLE001
                reply["error"] = {
                    "type": type(error).__name__,
                    "message": str(error),
                }
            self.wfile.write(f"{json.dumps(reply)}\n".encode())
            self.wfile.flush()


# Function `serve()`:
def serve(controller: "SimulatedController", port: int) -> SimServer:
    """Serve a simulator on a port of `localhost`, on a thread.

    Arguments:
    * `controller` (`SimulatedController`): The simulator.
    * `port` (`int`): The port (`serve_linuxcnc`'s is 5008).

    Returns:
    * (`SimServer`): The server; `shutdown()` stops it.

    Raises:
    * `OSError`: If the port is in use.
    """
    server: SimServer = SimServer(("localhost", port), SimHandler)
    server.controller = controller
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# Function `_value()`:
def _value(argument: Any) -> Any:
    """Return an argument with a constant (`{"constant": NAME}`) resolved.

    Arguments:
    * `argument` (`Any`): The argument.

    Returns:
    * (`Any`): Its value.

    Raises:
    * `ValueError`: If it names an unknown constant.
    """
    if isinstance(argument, dict) and set(argument) == {"constant"}:
        name: str = str(argument["constant"])
        if name not in CONSTANTS:
            raise ValueError(f"the simulator has no constant {name}")
        return CONSTANTS[name]
    return argument
