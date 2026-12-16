"""The `@override` decorator on every Python we run (#j91).

`typing.override` came in Python 3.12, and 3.11 is our floor.  `mypy`
(run as for 3.11) reads `typing_extensions.override`, which it ships;
at run time 3.12 on has `typing.override`, and 3.11 a decorator that
changes nothing.  With `mypy`'s `explicit-override` (`pyproject.toml`),
every method that replaces a base class's says so: renaming a hook in
`Application` names each application method that no longer replaces
it.
"""

import sys
from collections.abc import Callable
from typing import TYPE_CHECKING, TypeVar

# The decorated function's own type, kept.
Function = TypeVar("Function", bound=Callable[..., object])

if TYPE_CHECKING:
    from typing_extensions import override
elif sys.version_info >= (3, 12):
    from typing import override
else:
    # Function `override()`:
    def override(method: Function) -> Function:
        """Return the method unchanged (Python 3.11).

        Arguments:
        * `method` (`Function`): The method.

        Returns:
        * (`Function`): The same method.
        """
        return method


__all__ = ["override"]
