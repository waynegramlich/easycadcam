# LLM Agent Context Log

Made 2026-12-13 from `T.ge~4`'s Coverage Experiment (#o49-#o57,
2026-12-12 21:15-22:30), whose notes stay there too.  Issue numbers:
this side's counter, `layeredtree/TASKS/Issue_Counter.md`.  Steps are
#Sn, new each round.  How Claude works here: `T.g~1` Context.md, How
Claude Works Here (targeted tests per step, full suites at a round's
end, every new test mutation-checked, fakes first on `PATH`).

## Resume Here (2026-12-13)

* Nothing built yet; the user: the migration is the long term plan,
  "eventually (but not now)".  Open, in a likely order:
  * #o57 (agreed): drop `trace`; remove
    `easycadcam/tests/coverage_from_trace.py` or replace it by a
    `coverage.py` script (Claude's default: replace, which also
    settles #o56).  The file is `easycadcam`'s: a `BOTH=1` commit
    from this clone, or a note to the other clone
    (`~/public_html/SHARED_NOTES.md`).
  * #o56: always measure with the full suites (Claude recommends;
    not yet answered).
  * #o53: `easycadcam/table_editor/tests/` (2 modules) is in no
    suite group; the full suites never run it.  Its own collection
    (`easycadcam/table_editor/TASKS/`) is `easycadcam`'s.
  * #o54: subprocesses unseen (~10 min to set up).
  * #o55: code never run (below).
  * The migration itself (below), a module at a time.

## The Experiment (2026-12-12, `T.ge~4` #o49-#o51)

* Both tools ran the suites; every test passed under both.
* Times (seconds; plain / `trace` / `coverage.py`):
  * `layeredtree/tests/fast`: 7 / 22 / 12.
  * `easycadcam/tests/fast`: 80 / 929 / 83 (`trace` ~12x).
  * `layeredtree/tests/qt`: - / - / 6.
  * `easycadcam/tests/qt`: 517 / not run (~1.5-2 hours guessed) /
    539 (~4%).
* `trace`'s faults: it stops writing results on PySide6's made-up
  file `signature_bootstrap.py` (a wrapper keeping only files in
  the repository got round it); it lists only modules imported, so
  a module never imported is missing rather than 0%; it counts
  docstrings as lines not run.  Its one extra, counts per line, is
  a profiler's job.  The user (2026-12-13): no reason to keep it
  (#o57).
* `coverage.py` 7.18.0, installed by `packages.require` into
  `~/.easycadcam/packages/cpython-314/coverage` (pinned in
  `easycadcam/data/pins.toml`).

## How It Was Run (the scratchpad scripts, lost on a reboot)

From the top directory, for each group (fakes first on `PATH`, Qt
offscreen):

```sh
export PATH=FAKEBIN:$PATH QT_QPA_PLATFORM=offscreen
export PYTHONPATH=$HOME/.easycadcam/packages/cpython-314/coverage
python3 -B -m coverage run --data-file=OUT/GROUP.covdata \
    --source=layeredtree,easycadcam \
    -m unittest discover -s GROUP -t .
python3 -m coverage combine --keep --data-file=OUT/all.covdata \
    OUT/*.covdata
python3 -m coverage report --data-file=OUT/all.covdata \
    --omit='*/tests/*' --sort=cover
python3 -m coverage html --data-file=OUT/all.covdata \
    --omit='*/tests/*' -d scratch/coverage
```

* GROUP: `layeredtree/tests/fast`, `layeredtree/tests/qt`,
  `easycadcam/tests/fast`, `easycadcam/tests/qt` (also `release`;
  `solidcraft` and `lcnc` can not run here).  The two parts can not
  share one `unittest` process (each names its own application).
* `layeredtree`'s own: combine only its two groups, report with
  `--include='layeredtree/*'`.
* Name report files apart from the data file: `F.*` beside `F` is
  read as more data.
* FAKEBIN: a directory of no-op stand-ins (`#!/bin/sh` `exit 0`):
  `code`, `emacs`, `firefox`, `gvim`, `konsole`, `vim`, `xdg-open`.
* The HTML report of all four suites is in `scratch/coverage/`
  (`index.html`; `git_hooks/post-commit` removes day-old `scratch/`
  files, so it will be gone).

## Results (2026-12-12, at `2db82a0`)

* All four suites: `layeredtree` 91% (20172 statements, 1790
  missed), `easycadcam` 69%, both 79% (42067 lines).
* `layeredtree`'s own suites (fast: 38 modules, qt: 2) cover 42%
  of `layeredtree` (11792 missed): about 10000 statements are
  covered only by `easycadcam`'s tests.
* The largest gaps (statements, `layeredtree`'s own % -> all %,
  statements covered only from `easycadcam`):

  | Module | Stmts | Own | All | Gap |
  |---|---|---|---|---|
  | `gui/window.py` | 2431 | 16% | 87% | 1730 |
  | `gui/views.py` | 1525 | 20% | 92% | 1096 |
  | `gui/window_exposed.py` | 828 | 0% | 92% | 764 |
  | `gui/app.py` | 730 | 22% | 90% | 494 |
  | `notes.py` | 504 | 22% | 95% | 366 |
  | `gui/dimension_items.py` | 380 | 0% | 91% | 344 |
  | `drawing/geometry.py` | 689 | 50% | 99% | 335 |
  | `gui/tab_bar.py` | 470 | 26% | 95% | 325 |
  | `gui/doc_viewer.py` | 423 | 23% | 95% | 303 |
  | `drawing/dimensions.py` | 391 | 24% | 98% | 292 |
  | `gui/note_bar.py` | 390 | 16% | 90% | 288 |
  | `gui/tree.py` | 503 | 44% | 98% | 268 |
  | `drawing/dimension_diagram.py` | 271 | 0% | 98% | 266 |
  | `filters.py` | 488 | 54% | 95% | 200 |
  | `gui/note_edit.py` | 233 | 16% | 99% | 192 |
  | `exposed/steps.py` | 273 | 25% | 95% | 192 |
  | `docs_html.py` | 217 | 20% | 97% | 166 |
  | `gui/prompt.py` | 262 | 22% | 80% | 153 |
  | `drawing/values.py` | 273 | 44% | 99% | 150 |
  | `gui/narration.py` | 141 | 0% | 94% | 133 |

  Then, each under 120: `gui/geometry_editor.py` (86% own),
  `gui/tree_preview.py`, `gui/notes_manager.py`, `sources.py`,
  `gui/tutorial_mouse.py`, `gui/page_edit.py`, `gui/recorder.py`,
  `gui/recorded_actions.py`, `drawing/geometry_file.py`,
  `doc_contents.py`, `issues.py`, `gui/gui_recorder.py`,
  `schema.py`, `gui/tutorial.py`, `gui/page_find.py`,
  `doc_check.py`, `settings.py`, `gui/measure.py`,
  `gui/undo_bar.py`, `exposed/client.py`; 107 modules in all.
* The top four (window, views, window_exposed, app) are about 40%
  of the gap: the GUI's window, tree and MCP calls, tested today
  through `easycadcam`'s shops.
* #o54, run in a second process, so unseen: `drive_editor.py`,
  `early.py`, `example/__main__.py` (0%), `release.py` (25%).
  `coverage.py` follows subprocesses with its `patch = subprocess`
  setting (or `COVERAGE_PROCESS_START`), then `combine`.
* #o55, `easycadcam` code never run: `tooling/tool_models.py` (839
  lines), `setters.py`, `jaw_plate.py` (old models, `T.tfo`'s to
  replace), `scraftpybind_generate.py`, `demo_linuxcnc.py`.  The
  SolidCraft and LinuxCNC suites can not run here, so dead or
  untested is unknown.

## The Migration (the plan, agreed 2026-12-13; not now)

* Rewrite, do not move: `easycadcam`'s tests reach the generic code
  through tools, shops and the outline editor; on the `layeredtree`
  side the same behaviour is driven through `layeredtree.example`.
* Order: the least covered by `layeredtree`'s own first (the table
  above), measured again before each round; and opportunistically,
  a `layeredtree` test whenever a generic module is changed.
* The example grows what the tests need (schemas, layers, notes,
  views, diagrams): `layeredtree/example/` holds `application.py`,
  `guide/`, `tree/`, `__main__.py` (`python3 -m
  layeredtree.example`, `--check`).
* Helpers: `layeredtree/tests/qt_app.py` (42 lines: the offscreen
  `QApplication`, `process_events()`, `close_every_window()`) is
  the base; `easycadcam/tests/qt_app.py` (340 lines) has
  `example_window()`, `garage_window()`, `unwrapped()` and shop
  helpers, whose generic parts (a window on a scratch home, the
  tree's rows) are what the `layeredtree` side will need first.
* `layeredtree/tests/__init__.py` imports `layeredtree.example`
  (names the application) and calls `launches.block()`; a test
  needing `easycadcam` fails at once there.
* What `easycadcam`'s tests use of `layeredtree` (2026-12-13,
  imports counted in `easycadcam/tests/{fast,qt}`): `overrides` 66,
  `gui` 39, `gui.app` 23, `gui.views` 19, `gui.tree` 18, `exposed`
  16, `notes` 13, `drawing.geometry` 13, `settings` 9; 67 of the 72
  Qt modules import `layeredtree`.
* `easycadcam` keeps the tests of its hooks and subclasses; a
  duplicated generic test there is trimmed only when the
  `layeredtree` side covers the same lines (checked with coverage).
* Cost to expect: the Qt suites (~7.5 min today) grow while tests
  are duplicated.
* The tests live in `layeredtree/` and `easycadcam/`; a new test on
  the `layeredtree` side is this clone's, one on the other side the
  `easycadcam` clone's (`R.spr`).

## Test Layout (2026-12-13)

* `layeredtree/tests/`: `fast/` (38 modules), `qt/` (2:
  `test_diagram_editor`, `test_letters_table`).
* `easycadcam/tests/`: `fast/` (55), `qt/` (72), `solidcraft/`
  (16), `lcnc/` (3), `release/` (1, runs with the full suites),
  `steps/` (recordings, no modules); helpers `qt_app.py`,
  `scratch_dir.py`, `flat_plate.py`, `solidcraft_checks.py`,
  `coverage_from_trace.py` (#o57).
* `easycadcam/table_editor/tests/`: `test_table`, `test_view`, in
  no group (#o53).
* Run: `python3 -m unittest PART.tests.GROUP.test_NAME`; a whole
  group `python3 -m unittest discover -s PART/tests/GROUP -t .`.
