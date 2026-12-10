"""A table editor for `.csv` files of numbers and formulas (`T.te~1`).

Everything of the table editor is in this directory, its tasks too
(`TASKS/`), so that it can move to `layeredtree` later.  It never
imports `easycadcam`; only `qt.py` touches `layeredtree`, as
scaffolding until the move (#n23).

* `formulas.py`: a cell's formula, read and evaluated (no Qt).
* `table.py`: the table, its `.csv`, checkers, moves and undo (no Qt).
* `qt.py`: PySide6 and the GUI's colours (the scaffolding).
* `view.py`: the table's window.
* `__main__.py`: `python3 -m easycadcam.table_editor FILE.csv`.
* `example.py`, `example.csv`: a table of end mills with checkers,
  to try it on (`python3 -m easycadcam.table_editor.example`).
"""
