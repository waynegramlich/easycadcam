# 1 Table Editor

(Draft by Claude, 2026-12-10, from the user's request and the
research of #n08-#n11; the user's to revise.)

Many mechanical designs need tables of numbers and formulas (sizes,
fits, hole patterns, feeds).  A table editor lets a user read, edit
and write them as `.csv` files in the GUI, without a spreadsheet
program on the side.  No free Qt package does this and fits our
PySide6 GUI (pyspread is PyQt6 and GPL; the rest are small apps, not
widgets), so it is built from Qt's own parts.

## Where It Lives

* Everything of this task is in `easycadcam/table_editor/`: the
  code, its tests (`table_editor/tests/`), and this collection
  (`table_editor/TASKS/`, run `aic` from `table_editor/`).  Nothing
  outside the directory is edited.
* It is expected to move to `layeredtree/` later, so it never
  imports `easycadcam`; a move is then a `git mv`.
* Scaffolding for now (#n23): one module, `table_editor/qt.py`, is
  the only one touching `layeredtree` (`packages.require()` for
  PySide6, and the tabs' circle look); every other module imports Qt
  from it.  On the move it is replaced by `layeredtree`'s own.

## What It Does

* A `QTableView` over a `QAbstractTableModel` of our own; reading
  and writing with Python's `csv` module.
* A cell holds a value or a formula; a formula is stored in the
  `.csv` as text starting `=` (e.g. `=D/2`), computed on load, so
  the file keeps its formulas.  Other programs see the formula's
  text, not its value.
* Formulas are evaluated by a small evaluator of its own (Python's
  `ast`, a safe subset: numbers, `+ - * / **`, parentheses, `math`
  functions, cell names).
* A formula names cells by their labels, never by place, so moves
  do not break it (agreed, #n22): a bare column label is the same
  row (`=D/2`); a column label and a row label is another row
  (`=D@"1/4 in"`).
* Values are plain numbers for now; units in cells (`1/4 in`) may
  come later.  The outline editor's
  evaluator (`program/gui/values.py`) is not used, since it depends
  on `easycadcam`; the two may be merged later on the `layeredtree`
  side.
* Changes are written at once and undone with Undo (the GUI's
  Design Rules: no [Save]).
* Labels: the `.csv`'s first row holds the column labels, its first
  column the row labels (agreed, #n20).

## Checkers (#n18)

* The base class takes checkers, each applied to a row or to a
  column, never to the labels.  A checker looks at one cell (with
  its row and column for context) and returns a problem, or nothing.
* Never written bad (agreed, #n21): while a cell has the focus, it
  shows red whenever its text is not correct, saying why; when the
  focus leaves it, a bad cell reverts to its previous valid value.
  Only valid values are written.

## Moving Rows and Columns (#n16, #n17)

* Consistent with the window tabs' circles (`layeredtree`'s
  `gui/tab_bar.py`, `DragCircle`): every row and every column has a
  yellow circle by its label, hollow when not selected, filled when
  selected.  A click toggles it; a press and move drags.
* Any rows (or any columns) may be selected, next to each other or
  not (agreed, #n17a, as with tabs); dragging a selected one takes
  every selected one, and they land side by side at the drop in
  their original order (three columns stay in their order).  One
  Undo undoes the move.

## For Now (#n19)

* Where the editor shows in the GUI is undecided; the tree is
  `layeredtree`'s, all Qt.  For now a stand-alone way to bring up a
  single table: a function opening one `.csv` in its own window, and
  a command line (`python3 -m easycadcam.table_editor FILE.csv`).

## Done When

* A `.csv` file can be opened, edited (values and formulas), and
  written back unchanged in what was not edited, and the editor has
  tests that run without a screen.
