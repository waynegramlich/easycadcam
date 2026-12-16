"""The `@override` decorator (#j91), from `typing` (3.12 on; our floor
is 3.13, `T.pr~6` #u07).

Kept as a module of its own so that every `from
layeredtree.overrides import override` goes on working.  With
`mypy`'s `explicit-override` (`pyproject.toml`), every method that
replaces a base class's says so: renaming a hook in `Application`
names each application method that no longer replaces it.
"""

from typing import override

__all__ = ["override"]
