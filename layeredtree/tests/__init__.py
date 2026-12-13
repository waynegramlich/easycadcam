"""The layered tree GUI's own tests.

They run with the GUI's own example application
(`layeredtree.example`), never `easycadcam`, so that a test needing
`easycadcam` is found at once (the Split Project Rules).
"""

import layeredtree.example  # noqa: F401  (names the application)
from layeredtree import clone, launches

# No test puts an editor, Emacs or a browser on the screen (#j92).
launches.block()

# Shipped files stay read only in the tests, whichever clone they run
# in (`T.ge~4` #o66a).
clone.allow_checkout_edits(False)
