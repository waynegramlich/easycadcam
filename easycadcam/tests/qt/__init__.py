"""The qt tests (`T.gc~6.10` #622, #686).

They were written for Tidy as the view of a new window, and keep it:
a window's first view is set here, before `gui.window` takes it
(`T.ge~4` #m92: the program's is Documentation, tested on purpose in
`test_views_gui.DocumentationTest`).
"""

from layeredtree import filters

filters.FIRST_VIEW = "Tidy"
