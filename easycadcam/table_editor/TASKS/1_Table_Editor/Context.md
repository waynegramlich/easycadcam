# LLM Agent Context Log

Made 2026-12-10.  Issue numbers from `easycadcam/TASKS/Issue_Counter.md`
(#n).  The plan, agreed: #S1 table and formulas (no Qt); #S2 `qt.py`
scaffolding, the view and the stand-alone window; #S3 the circles,
selection, moves, Undo; #S4 the user tries it.

## Done

* #S1 (2026-12-10): `formulas.py` (`parse()`, `evaluate()`,
  `Reference`; `@` is `ast.MatMult`), `table.py` (`Table`: `from_csv()`,
  `to_csv()`, `load()`, `save()`, `check_column()`, `check_row()`,
  `values()`, `problem()`, `move_rows()`, `move_columns()`, `moved()`,
  `History`); tests `tests/test_table.py`, mutation-checked.
* Decided by Claude in #S1 (the user's to confirm): a cell that is
  not a number or formula is text (a note), a problem only in a
  checked row or column, or when a formula names it.  Renaming a
  label a formula uses is refused (it would break the formula);
  rewriting the formulas on a rename is for later.

## Running

* `python3 -m unittest easycadcam.table_editor.tests.test_table`
  (from the top directory).
