"""`layeredtree`: a generic GUI over a tree of layered directories.

Split out of `easycadcam` (`T.g~6` The Split): this package never
imports `easycadcam` (`easycadcam/tests/fast/test_split_boundary.py`).  The
application built on it names itself first, with `identity.use()`.

The GUI's own pages, about the tree, tabs, layers, notes and filters,
are in `guide/` (`GUIDE`), a pages layer each application ships
beside its own Guide (`T.g~6` #S8, #j36).
"""

from pathlib import Path

# The GUI's own pages (read without the application's identity).
GUIDE: Path = Path(__file__).resolve().parent / "guide"
