"""`layeredtree`: a generic GUI over a tree of layered directories.

Split out of `easycadcam` (`T.g~6` The Split): this package never
imports `easycadcam` (`easycadcam/tests/fast/test_split_boundary.py`).  The
application built on it names itself first, with `identity.use()`.

The GUI's own pages, about the tree, tabs, layers, notes and filters,
are in `guide/` (`GUIDE`), a pages layer each application ships
beside its own Guide (`T.g~6` #S8, #j36).
"""

import os
from pathlib import Path

# The GUI's own pages (read without the application's identity); the
# test suites give their frozen copy instead, to the programs they
# start too, so that the user's edits never break a test (`T.ge~4`
# #s42).
GUIDE: Path = Path(
    os.environ.get("LAYEREDTREE_GUIDE", "")
    or Path(__file__).resolve().parent / "guide"
)
