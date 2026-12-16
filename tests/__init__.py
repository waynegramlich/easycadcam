"""The layered tree GUI's own tests.

They run with the GUI's own example application
(`layeredtree.example`), never `easycadcam`, so that a test needing
`easycadcam` is found at once (the Split Project Rules).
"""

import os
from pathlib import Path

import layeredtree

# The tests read a frozen copy of the GUI's guide, never the one the
# user edits (`T.ge~4` #s42); the programs they start too.  Set before
# the application names its layers.
FROZEN_GUIDE: Path = Path(__file__).resolve().parent / "guide"
layeredtree.GUIDE = FROZEN_GUIDE
os.environ["LAYEREDTREE_GUIDE"] = str(FROZEN_GUIDE)

# pylint: disable-next=wrong-import-position
import layeredtree.example  # noqa: E402  (names the application)

# pylint: disable-next=wrong-import-position
from layeredtree import clone, kept_tabs, launches  # noqa: E402

# The repository's top, and whether the package tested is installed
# elsewhere (the daily release check's `venv` and `pyz`, `T.pr~6`
# #S6): tests of the repository itself are skipped then.
TOP: Path = Path(__file__).resolve().parent.parent
INSTALLED: bool = Path(layeredtree.__file__).resolve().parents[1] != TOP

# No test puts an editor, Emacs or a browser on the screen (#j92).
launches.block()

# Shipped files stay read only in the tests, whichever clone they run
# in (`T.ge~4` #o66a).
clone.allow_checkout_edits(False)

# No test keeps the drawing editors' tabs in the user's state
# (`T.ge~4` #q63).
kept_tabs.FILE = None
