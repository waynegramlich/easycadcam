"""The test suites, run from the part's top (`easycadcam/`, `T.pr~6`
#s88): `python3 -m unittest tests.GROUP.test_NAME`.

`PySide6` lives in `~/.easycadcam/packages/`, so it is put on
`sys.path` here, before any suite runs, and each suite imports it at
its top like any other package.  `easycadcam` is imported first: it
finds `layeredtree` (`easycadcam.bootstrap`) and names itself as the
GUI's application (`layeredtree.identity`).
"""

# isort: skip_file
# (The order is the point: the frozen guide is named before
# `easycadcam` finds `layeredtree`, which reads it, `T.pr~6` #s90.)

import os
from pathlib import Path

# The part's top, holding the package and these suites.
TOP: Path = Path(__file__).resolve().parent.parent

# The tests read their own frozen copy of `layeredtree`'s guide, never
# the one the user edits (`T.ge~4` #s42), nor one inside `layeredtree`
# (#s90); the programs they start too.  Set before `layeredtree` is
# imported, which reads it.
FROZEN_GUIDE: Path = Path(__file__).resolve().parent / "layeredtree_guide"
os.environ["LAYEREDTREE_GUIDE"] = str(FROZEN_GUIDE)

# pylint: disable=wrong-import-position,wrong-import-order
import easycadcam  # noqa: E402  (names the application)

from layeredtree import clone, kept_tabs, launches  # noqa: E402
from layeredtree.packages import require  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The package the suites test: the part's own, or one installed
# elsewhere (the daily release check's `venv` and `pyz`, `T.pr~6`
# #S6), whose part's top holds no package; tests of the repository
# itself (its launcher) are skipped then.
PACKAGE: Path = Path(str(easycadcam.__file__)).resolve().parent
INSTALLED: bool = PACKAGE.parent != TOP

# The example shop is editable only in a developer's checkout holding
# its `.allow_edits` (`T.toasl~6.8` #717), never in git: a label
# saying so says it only then (`T.pr~6` #S6).
EXAMPLE_EDITABLE: str = (
    ", editable"
    if (PACKAGE / "layers" / "example_shop" / ".allow_edits").is_file()
    else ""
)

# No test puts an editor, Emacs or a browser on the screen (#j92).
launches.block()

# Shipped files stay read only in the tests, whichever clone they run
# in (`T.ge~4` #o66a).
clone.allow_checkout_edits(False)

# No test keeps the drawing editors' tabs in the user's state
# (`T.ge~4` #q63).
kept_tabs.FILE = None

require("PySide6")
