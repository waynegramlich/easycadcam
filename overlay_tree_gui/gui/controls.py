"""A running thing's controls, as a panel shows them (`T.g~6` #j79g):
a machine today.  The GUI knows a machine only through these, so it
needs no controller to start; the application makes them (scraftcam's
HMI, `machine_panel.HMI`).  A window holding one that is busy refuses
to close, and [Stop All] stops every one.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtWidgets import QWidget  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


# Class `Report`:
@dataclass(frozen=True, slots=True)
class Report:
    """What an active machine's entry shows of its job (#154).

    Attributes:
    * `program` (`str`): The program loaded (its file's name), or ""
      with none.
    * `done` (`float`): How far along it is, from 0.0 to 1.0.
    * `progress` (`str`): Where it is, e.g. "line 120 of 697  9:30
      left", or "".
    * `plan` (`str`): The tool cutting now and the next few, with
      their times, or "".

    Constructor:
    * `Report(program, done, progress, plan)`
    """

    # Constructor arguments:
    program: str = field(init=True)
    done: float = field(init=True)
    progress: str = field(init=True)
    plan: str = field(init=True)


# Function `no_report()`:
def no_report() -> Report:
    """Return a report of no program: a control's default `report`.

    Returns:
    * (`Report`): No program, nothing done.
    """
    return Report("", 0.0, "", "")


# Class `MachineControl`:
@dataclass(frozen=True, slots=True)
class MachineControl:
    """A machine's controls, as a panel shows them (step 5, #52).

    The HMI (`scraftcam.program.hmi.machine_panel.HMI`) is one; the
    GUI knows it only through these, so that it needs no LinuxCNC to start.

    Attributes:
    * `name` (`str`): The machine's name, as its file's `name`.
    * `widget` (`QWidget`): The controls, filling the panel (#59).
    * `busy` (`Callable[[], str]`): Why nothing may close yet (the
      machine runs, or its spindle is on), or `""` (#56).
    * `stop` (`Callable[[], None]`): Stops the machine at once.
    * `due` (`Callable[[], Due | None]`): When the operator is next
      needed (#102); `None` with no program.
    * `report` (`Callable[[], Report]`): Its program, progress and next
      tools (#154).

    Constructor:
    * `MachineControl(name, widget, busy, stop, due, report)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    widget: QWidget = field(init=True)
    busy: Callable[[], str] = field(init=True)
    stop: Callable[[], None] = field(init=True)
    due: Callable[[], "Due | None"] = field(init=True)
    report: Callable[[], Report] = field(init=True, default=no_report)


# Class `Due`:
@dataclass(frozen=True, slots=True)
class Due:
    """When a machine next needs its operator (#102, #103).

    Attributes:
    * `what` (`str`): What then: a tool (`T05`), or `end`.
    * `left` (`float`): Minutes until then (0 when waiting now).
    * `span` (`float`): Minutes from the one before to it.
    * `waiting` (`bool`): True when it waits for the operator now.

    Constructor:
    * `Due(what, left, span, waiting)`
    """

    # Constructor arguments:
    what: str = field(init=True)
    left: float = field(init=True)
    span: float = field(init=True)
    waiting: bool = field(init=True)


# Function `is_active()`:
def is_active(control: MachineControl) -> bool:
    """Tell whether a machine is active: a program loaded, or running.

    Paused, or waiting for its operator, counts (#154).

    Arguments:
    * `control` (`MachineControl`): The machine.

    Returns:
    * (`bool`): True if it is active.
    """
    return bool(control.busy() or control.report().program)
