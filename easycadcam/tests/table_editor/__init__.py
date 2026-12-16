"""The table editor's tests (`T.te~1`).

`python3 -m unittest tests.table_editor.test_NAME`, from the part's
top (`easycadcam/`, `T.pr~6` #u01); `test_table` needs no Qt, `test_view` draws
offscreen.  `qt` is imported here, so that PySide6 is on `sys.path`
before any test imports it.
"""

from easycadcam.table_editor import qt  # noqa: F401  (PySide6 on `sys.path`)
