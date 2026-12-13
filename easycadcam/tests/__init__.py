"""The test suites.

`PySide6` lives in `~/.easycadcam/packages/`, so it is put on
`sys.path` here, before any suite runs, and each suite imports it at
its top like any other package.  `easycadcam` is imported first: it
names itself as the GUI's application (`layeredtree.identity`).
"""

import easycadcam  # noqa: F401  (names the application)
from layeredtree import clone, launches
from layeredtree.packages import require

# No test puts an editor, Emacs or a browser on the screen (#j92).
launches.block()

# Shipped files stay read only in the tests, whichever clone they run
# in (`T.ge~4` #o66a).
clone.allow_checkout_edits(False)

require("PySide6")
