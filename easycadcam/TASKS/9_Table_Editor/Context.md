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

* #S2 (2026-12-10): `qt.py` (the scaffolding, #n23: `require()`,
  `colors`, `override`, `application()`), `view.py` (`TableModel`:
  row 0 and column 0 are the labels, every change saved at once,
  `undo()`/`redo()`; `CellDelegate`: red while wrong, Enter refused,
  leaving reverts; `TableWindow`, its status line saying the
  problem; `open_table(path, setup)`), `__main__.py`; tests
  `tests/test_view.py`.  `tests/__init__.py` imports `qt` so that
  PySide6 is on the path (ruff's `--fix` reorders imports).

* #S3 (2026-12-10): in `view.py`, `Line` (`ROW`, `COLUMN`), every
  label's circle drawn by `CellDelegate.paint()` (the tabs' look:
  hollow, filled when selected, `colors().handle`), `TableView`'s
  mouse handling (`circle_at()`, `gap_at()`, the marker, `held`:
  `pressed` is Qt's signal), `TableModel.toggle()`, `move()` (moved
  selected ones stay selected; moving an unselected one clears its
  kind's selection); tests in `tests/test_view.py`, mutation-checked.

* #S4 prepared (2026-12-10): `example.csv` (end mills: formulas,
  `OAL@"1/4 in"`, a quoted note) and `example.py` (checkers: D, R,
  LOC, OAL above zero; Flutes a whole number 1-8), copied to
  `~/.easycadcam/table_editor_example.csv` before opening.  Waiting
  for the user to try it.  The fast suite passes (585 tests).

## Second Round (2026-12-10, #n26 and #n28-#n32; 15:37-15:47)

* #S1: `CLAUDE.md` loads the task's notes (#n32a, `d0c0447`, made
  in the `layeredtree` checkout).
* #S2: `formulas.renamed()` and `Label`: only the names change, the
  rest kept as typed; bare when a plain word, else quoted (#n31).
* #S3: `Table.rename_changes()`, `rename()`; `problem()` takes a
  label as renamed in the formulas too; the model's `setData()`
  uses `rename()`, one Undo (#n30).
* #S4: in `view.py`, `rename_notice()`, `ask_update()` (the pop-up,
  [Update All] or [Undo]); `CellDelegate.check()` says the count
  (#n28); `setModelData()` asks on Enter or leaving, never for a
  red name; `asking` stops a second pop-up (#n29).  Tests:
  `RenameTest` (the real dialog too), mutation-checked.  Offscreen,
  nothing commits again after [Undo], so the editor's text is not
  reset.
* #S5: these notes; the fast suite passes (587 tests).  Waiting
  for the user's tour.
* Mind: run tests with `python3 -B` when mutating (a stale `.pyc`
  hid one), and give `unittest` module names, never paths.

## Decided by the User (2026-12-10)

* #n25: text cells are notes by default (as built).
* #n26: renaming a label that formulas use pops up "Rename needs NN
  additional changes to remain consistent.  [Update All] or
  [Undo]?" (wording may change).  [Update All] rewrites the
  formulas; [Undo] puts the old label back.  Built (#S4).
* Claude's defaults for #n26, kept by the user: #n28 not red
  while typing such a rename, the status line saying the count;
  #n29 the pop-up on Enter or on leaving the cell, Escape reverts
  without asking; #n30 rename and rewrites are one Undo; #n31 a
  name that is not a plain word is written quoted (`"Flute
  count"*2`).
* #n27: 6 significant digits, agreed.  #n32a: the line
  `@easycadcam/table_editor/TASKS/Startup.md` goes in `CLAUDE.md`,
  from the `layeredtree` clone.  A tour after the next session.

## Running

* `python3 -m unittest easycadcam.table_editor.tests.test_table
  easycadcam.table_editor.tests.test_view` (from the top directory).
* `python3 -m easycadcam.table_editor FILE.csv`;
  `python3 -m easycadcam.table_editor.example`.
