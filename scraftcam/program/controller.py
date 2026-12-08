"""A machine's controller, as the machine panel sees it (`T.cps~3.5`).

`Controller` speaks LinuxCNC's vocabulary (#g65): `call()` runs a
`linuxcnc.command` method (`command.mdi`, ...) or one of the bridge's
own calls (`ping`, `constants`, `program.write`, ...), and `stat()`
reads `linuxcnc.stat`.  Two kinds stand behind it (#g60):

* `LinuxCNCController`: the real LinuxCNC, through `serve_linuxcnc`
  (Linux, or Windows through WSL).
* `sim_controller.SimulatedController`: ours, in Python, on every
  platform, timed by length / feed (#g62a).
"""

from abc import ABC, abstractmethod
from enum import StrEnum
from types import TracebackType
from typing import Any, Self

from overlay_tree_gui.overrides import override

from .lcnc.lcnc_client import PORT, BridgeClient


# Class `ControllerKind`:
class ControllerKind(StrEnum):
    """Which controller runs a machine.

    Attributes:
    * `SIMULATED`: Ours (`sim_controller.SimulatedController`).
    * `LINUXCNC`: LinuxCNC, through `serve_linuxcnc`.
    * `NONE`: None at all: calls are only recorded (a dry run).
    """

    SIMULATED = "simulated"
    LINUXCNC = "linuxcnc"
    NONE = "none"


# Class `Controller`:
class Controller(ABC):
    """A machine's controller, in LinuxCNC's vocabulary."""

    # Method `Controller.__enter__()`:
    def __enter__(self) -> Self:
        """Start a `with` block.

        Returns:
        * (`Self`): This controller.
        """
        return self

    # Method `Controller.__exit__()`:
    def __exit__(
        self,
        _kind: type[BaseException] | None,
        _error: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        """Close the controller at the end of a `with` block."""
        self.close()

    # Method `Controller.call()`:
    @abstractmethod
    def call(self, name: str, *args: Any) -> Any:
        """Run one call (`command.NAME`, `ping`, `program.write`, ...).

        Arguments:
        * `name` (`str`): The call.
        * `args` (`Any`): Its arguments; a constant is given as
          `lcnc_client.constant(NAME)`.

        Returns:
        * (`Any`): The call's result.
        """

    # Method `Controller.stat()`:
    @abstractmethod
    def stat(self, *names: str) -> dict[str, Any]:
        """Read the controller's state, as `linuxcnc.stat` has it.

        Arguments:
        * `names` (`str`): The attributes to read; none means all.

        Returns:
        * (`dict[str, Any]`): Their values, by name.
        """

    # Method `Controller.close()`:
    @abstractmethod
    def close(self) -> None:
        """Let the controller go (the machine keeps its state)."""


# Class `LinuxCNCController`:
class LinuxCNCController(Controller):
    """The real LinuxCNC, through `serve_linuxcnc`'s bridge.

    Attributes:
    * `client` (`BridgeClient`): The connection to the bridge.
    """

    # Method `LinuxCNCController.__init__()`:
    def __init__(self, host: str = "localhost", port: int = PORT) -> None:
        """Connect to `serve_linuxcnc`.

        Arguments:
        * `host` (`str`): The computer it is on.
        * `port` (`int`): Its port.

        Raises:
        * `OSError`: If it can not be reached.
        """
        self.client: BridgeClient = BridgeClient(host, port)

    # Method `LinuxCNCController.call()`:
    @override
    def call(self, name: str, *args: Any) -> Any:
        """Run one call on LinuxCNC (see `Controller.call()`).

        Arguments:
        * `name` (`str`): The call.
        * `args` (`Any`): Its arguments.

        Returns:
        * (`Any`): The call's result.
        """
        return self.client.call(name, *args)

    # Method `LinuxCNCController.stat()`:
    @override
    def stat(self, *names: str) -> dict[str, Any]:
        """Read LinuxCNC's `linuxcnc.stat` (see `Controller.stat()`).

        Arguments:
        * `names` (`str`): The attributes to read; none means all.

        Returns:
        * (`dict[str, Any]`): Their values, by name.
        """
        return self.client.stat(*names)

    # Method `LinuxCNCController.close()`:
    @override
    def close(self) -> None:
        """Close the connection to the bridge."""
        self.client.close()
