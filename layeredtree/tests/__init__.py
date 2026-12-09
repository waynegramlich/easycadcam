"""The layered tree GUI's own tests.

They run with the GUI's own example application
(`layeredtree.example`), never `easycadcam`, so that a test needing
`easycadcam` is found at once (the Split Project Rules).
"""

import layeredtree.example  # noqa: F401  (names the application)
from layeredtree import launches

# No test puts an editor, Emacs or a browser on the screen (#j92).
launches.block()
