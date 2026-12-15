"""The test suites.

`PySide6` lives in `~/.easycadcam/packages/`, so it is put on
`sys.path` here, before any suite runs, and each suite imports it at
its top like any other package.  `easycadcam` is imported first: it
names itself as the GUI's application (`layeredtree.identity`).
"""

import os
from pathlib import Path

import layeredtree

# The tests read `layeredtree`'s frozen copy of its guide, never the
# one the user edits (`T.ge~4` #s42); the programs they start too.
# Set before the application names its layers.
FROZEN_GUIDE: Path = Path(layeredtree.__file__).resolve().parent / (
    "tests/guide"
)
layeredtree.GUIDE = FROZEN_GUIDE
os.environ["LAYEREDTREE_GUIDE"] = str(FROZEN_GUIDE)

# pylint: disable-next=wrong-import-position
import easycadcam  # noqa: E402,F401  (names the application)

# pylint: disable-next=wrong-import-position
from layeredtree import clone, identity, kept_tabs, launches  # noqa: E402

# pylint: disable-next=wrong-import-position
from layeredtree.packages import require  # noqa: E402

# The package named its layers before these lines ran (it is this
# package's parent): its copy of the GUI's guide is moved here.
identity.move_shipped("gui_guide", FROZEN_GUIDE)

# No test puts an editor, Emacs or a browser on the screen (#j92).
launches.block()

# Shipped files stay read only in the tests, whichever clone they run
# in (`T.ge~4` #o66a).
clone.allow_checkout_edits(False)

# No test keeps the drawing editors' tabs in the user's state
# (`T.ge~4` #q63).
kept_tabs.FILE = None

require("PySide6")
