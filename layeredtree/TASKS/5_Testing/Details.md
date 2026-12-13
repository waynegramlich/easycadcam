# 5 Testing

(Draft by Claude, 2026-12-13, from the user's agreement to `T.ge~4`
#o49-#o57; the user's to revise.)

How well the tests cover the code, measured with `coverage.py`, and,
in the long term, `layeredtree` tested by its own tests.  Not
started now: this task holds the plan and what is known, for when it
is taken up.

## Why

* Today `layeredtree`'s own tests cover 42% of `layeredtree`; all
  the suites together cover 91%.  The rest is covered only by
  `easycadcam`'s tests (mostly its Qt suite).
* When the two parts become separate packages (the Split Project
  Rules), each must prove itself alone: a change to `layeredtree`
  must not need `easycadcam`'s suites to be caught.

## What It Holds

* **Measuring**: `coverage.py` only (`trace` dropped, #o57), pinned
  in `easycadcam/data/pins.toml`.  A script runs the suites under it
  and reports per part and per module (#o56).  Code run in a second
  process measured too (#o54).
* **Migrating**: the generic GUI's tests rewritten on
  `layeredtree.example`, a module at a time, the least covered
  first, or whenever a generic module is touched anyway.  The
  example grows the schemas, layers, notes, views and diagrams the
  tests need, and so shows how an application is built.
* **What stays**: `easycadcam` keeps the tests of its own code and
  of its hooks and subclasses of `layeredtree`
  (`EasycadcamApplication`, `CADEditor`, `ValuesTable`, ...).
  Generic tests duplicated on both sides are trimmed only once the
  `layeredtree` side covers the same lines.
* **Loose ends**: the table editor's tests in a suite group (#o53);
  code never run, dead or untested (#o55).

## Done When

* `layeredtree`'s own suites cover about as much of `layeredtree`
  as all the suites together do today (about 90%).
* Coverage is measured by one command with the full suites, and
  the table editor's tests run with them.
