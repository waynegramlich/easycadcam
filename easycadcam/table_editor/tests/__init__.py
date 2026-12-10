"""The table editor's tests (`T.te~1`).

`python3 -m unittest easycadcam.table_editor.tests.test_NAME`, from
the top directory; `test_table` needs no Qt, `test_view` draws
offscreen.  `qt` is imported here, so that PySide6 is on `sys.path`
before any test imports it.
"""

from .. import qt  # noqa: F401  (puts PySide6 on `sys.path`)
