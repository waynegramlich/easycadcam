# 5 Testing

(Redrafted by Claude, 2026-12-16, `T.ge~4` #u63, when its first goal
was reached; the user's to revise.  The draft of 2026-12-13, a plan
to raise `layeredtree`'s own coverage from 42%: `git show
ad79850:TASKS/5_Testing/Details.md`.)

The upkeep of both parts' test suites, by the testing rules
(`R.ltr`, `layeredtree/guide/building/testing_rules.md`): the daily
run, the coverage marks, the test tools, and the suites' own
problems (slow, flaky or rotted tests).

## Reached (2026-12-16)

* `layeredtree`'s own suites cover 91% of it (mark 90), as much as
  all the suites together did; `easycadcam`'s cover 87% of it
  (mark 71).
* One command per part measures coverage with every group
  (`python3 -m layeredtree.example coverage`, `python3 -m easycadcam
  coverage`), the table editor's tests among them; the hang guard,
  `affected` and the release checks are built.

## What It Holds

* **The daily run** (`CLAUDE.md`): every group of both parts with
  coverage, both release checks, SolidCraft fetched if newer; the
  result noted in `Context.md`.
* **The marks**: each part's `tests/coverage.toml`, raised after a
  round, never lowered (#q48: `easycadcam`'s to ~85 after #q46).
* **The tools**: `coverage_run.py`, `hang_guard.py`, `affected`, the
  Qt bench (`tests/qt_app.py`), the mutation checks.
* **The suites' problems**: a group that does not run, a slow or
  flaky test, each a numbered issue until fixed.

## Done When

Not a task that ends: it stays Open while the parts are developed,
and is closed (or split into the two parts' own) when the
repositories split.
