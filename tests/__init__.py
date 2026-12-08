"""The test suites.

`PySide6` lives in `~/.scraftcam/packages/`, so it is put on
`sys.path` here, before any suite runs, and each suite imports it at
its top like any other package.  `scraftcam` is imported first: it
names itself as the GUI's application (`overlay_tree_gui.identity`).
"""

import scraftcam  # noqa: F401  (names the application)
from overlay_tree_gui import launches
from overlay_tree_gui.packages import require

# No test puts an editor, Emacs or a browser on the screen (#j92).
launches.block()

require("PySide6")
