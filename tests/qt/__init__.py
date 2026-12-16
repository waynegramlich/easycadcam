"""The layered tree GUI's Qt tests (`T.ge~4` #m67), offscreen.

`PySide6` lives in `~/.easycadcam/packages/` (`layeredtree.packages`),
so it is put on `sys.path` here, before any test imports it.
"""

from layeredtree import filters
from layeredtree.packages import require

require("PySide6")

# A new window's first view is Tidy, as in `easycadcam`'s Qt tests;
# the program's own (Documentation) is tested on purpose.
filters.FIRST_VIEW = "Tidy"
