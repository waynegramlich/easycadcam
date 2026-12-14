# LLM Agent Context Log

Made 2026-12-13; squeezed 2026-12-13 17:55 (first time).  The file
before this squeeze, with every batch of the refactor logged (#S1-#S8,
the moves, the fixes, the lessons), is `hg cat -r 57ebcdc01cd1
layeredtree/TASKS/5_Testing/Context.md`.  Issue numbers: this side's
counter, `layeredtree/TASKS/Issue_Counter.md` (a letter and two digits,
next #q15).  How Claude works here: rule 6 (Claude Code Session Rules,
now with "a workaround is an issue" and "Refactors": audit first, in
scope, done means done).

## Resume Here (2026-12-13 17:55, before the user's `/clear`)

* Next, agreed (#q14): the **audit** (~15 min, no code): every generic
  feature still only in `easycadcam` that `layeredtree`'s tests need
  (the coverage worklist, base hooks that refuse or do nothing),
  each blocker a numbered issue, asked all at once.  Then, agreed:
  * #S10 #q09: `python3 -m layeredtree.example` takes `--mcp PORT
    [--wait] [--headless]` as `easycadcam` does (`early.open_early()`,
    `window.run(mcp_port=)`), so `exposed/client.start()` is
    testable (~15 min, `layeredtree` only).
  * #S11 #q04: the base `App.new_shop()` makes an empty tree (its
    directory and root file, named; an application hook for extras
    such as units), so [Add Tree] works in the base (~30 min,
    `BOTH=1`).
  * #S12 #q08: generic copying moves into `layeredtree` (a file or
    directory to the same relative path in one's own tree, refused
    when a different file is there, one Undo; `easycadcam` keeps
    templates, `.kind.toml`, ids); then the tree's drag and drop is
    testable (~45-60 min, `BOTH=1`, the `easycadcam` clone paused).
  * The user wants a short summary and estimate before the go ahead.
* #q12 (agreed): inside a refactor, changes that let tests reach code
  are done without asking (now rule 6's "In scope").
* Open, the user's: #q06 an angle dimension at offset 0 divides by
  zero (`dimension_diagram._angle()`); #S9 (#o55) delete or test
  `easycadcam`'s code nothing runs (`tool_models.py` 839 lines,
  `scraftpybind_generate.py` 327, `demo_linuxcnc.py`, `setters.py`,
  `jaw_plate.py`, `sim_move.py`, `stop_linuxcnc.py`, `parallel.py`,
  `kurt_vise.py`, `vise_setup.py`); #o95-#o97 on Claude's defaults
  (90% target; `easycadcam` paused per round; the guard with the full
  suites only).
* Flaky once: `test_tab_bar.PanelTest.test_long_message_shortened`.

## The Audit (2026-12-13, after the `/clear`)

* From the 17:14 data (`scratch/coverage/*/*.cov`, only this
  checkout's paths; the `easycadcam` data also holds the other
  clone's and a release scratch clone's files).  1202 lines only
  `easycadcam`'s suites reach.  Asked, all at once: #q15 misplaced
  shop code (catalog ignores, `outline_defaults()`,
  `next_unique_id()`, `UNITS`) to `easycadcam`; #q16 machines in the
  base (a stand-in in the example); #q17 panel fields and sketches
  (moved into `ShopPanel`); #q18 dimensions made only by `CADEditor`
  (tests load a diagram with them); #q19 `solid_corners()` to
  `easycadcam`; #q20 `release.py` tested on a scratch repository;
  #q21 a recording on the example; #q22 the base's pop-up dialogs
  break `R.ldr` (later).  Plus the agreed #q09, #q04, #q08.
* #S10 done (not committed): `layeredtree/example/__main__.py`
  takes `--mcp PORT [--wait]` (`early.open_early()` before Qt, the
  GUI's modules imported in the functions; `start_tree()`: the tree
  `start` named, else the example's).  Test
  `layeredtree/tests/fast/test_example_mcp.py` (3, pass; not yet
  mutation-checked).  Found: MCP `open_shop` exists only in
  `easycadcam/program/gui/shop_exposed.py` though `App.open_shop()`
  is generic, so `client.start(gui=True, outline=TREE)` fails on the
  example: move it to `window_exposed` with #S11 (`BOTH=1`).
* #S10's tests mutation-checked (5 killed).  The `easycadcam` clone
  paused (`SHARED_NOTES.md`, clean at `673790a`).
* #S11 done (not committed, `BOTH=1`): the base `App.new_shop()` makes
  the tree (its directory, `fill_new_tree()` writes the root file,
  `format` and `name`), checks units against `App.UNITS_CHOICES`
  (none in the base; `ShopApp`'s `("in", "mm")`, "" the first);
  `ShopApp.fill_new_tree()` adds the shop's directories and
  `shop.toml`; `layeredtree.gui.app.UNITS` gone; [Add Tree]'s dialog
  shows units only when there are choices; `make_first_shop()` passes
  "".  MCP `open_shop` moved to `window_exposed` (from
  `shop_exposed`).  Tests `layeredtree/tests/qt/test_new_tree.py`
  (3), `test_example_mcp.test_start_a_tree`; `easycadcam`'s
  `test_window_exposed.test_registered` updated; mutation-checked.
  Seen too: `app.py` also holds `CATALOGS`, `CONTROLLERS`,
  `MACHINES`, `NEW_AXES`, `NEW_MACHINE_KINDS` (shop words, for #q15).
* #S12 done (not committed, `BOTH=1`): `layeredtree/copying.py`
  (`tree_title()`, `drop_files()`: a file, or every file under a
  directory but `_`/`.` ones, plus `Application.copy_brings()`;
  `files_problem()` = `place_problem()` (same tree, read only, gone,
  `Application.copy_problem()`) or `contents_problem()` (one there and
  different refuses all; all there "Already here, the same.");
  `written()`; `copy_files()` records origins in `_copies.toml`).
  `App.copy_targets()`, `drop_problem()`, `copy_items()`,
  `copy_item()` moved from `ShopApp` into the base, which calls
  `files_problem()`, `files_written()`, `copy_files()`; `ShopApp`
  overrides those three with `easycadcam`'s `copying` (templates,
  kinds).  `Application.can_copy()` default: anything in a tree.
  Tests `layeredtree/tests/fast/test_copying.py` (4),
  `layeredtree/tests/qt/test_tree_drop.py` (3: Pat followed with
  `add_source()`, the drag data kept alive or Qt segfaults);
  mutation-checked.  `layeredtree` fast 509 and Qt 318 pass;
  `easycadcam` fast 403 and its copy and drop Qt tests pass.
* #q15 done (not committed, `BOTH=1`): moved from
  `layeredtree/gui/app.py` into `easycadcam/program/gui/shop_app.py`:
  `CONTROLLERS`, `NEW_MACHINE_KINDS`, `NEW_AXES`, `MACHINES`,
  `CATALOGS`, `IGNORE_LINES`, `IGNORE_FILES`, `ignores_needed()`,
  `add_ignores()`, `outline_defaults()`, `next_unique_id()`;
  `Window.offer_ignores()` is `shop_dialogs.offer_ignores(window)`.
  `test_gui_catalogs` points at `shop_app`.
* #q19 changed (to tell the user): `Geometry.solid_corners()` is
  plain geometry (polygons' corners and circles' centers), only its
  name says "solid", so it stays in the base, tested there
  (`test_diagram_file.test_solid_corners`, mutation-checked).
* #q23 (asked, blocks #q17a): the base `Panel` (`views.py`) holds
  much more shop UI than the fields and sketches: the catalog's
  [Pages] (`catxtract`), the outline tabs, the `machines/` summary;
  the fields are filled only by `ShopPanel` (`show_fields_tab()` is
  a no-op in the base).  Moving the fields alone leaves a half split;
  the whole split is #k82/#j89 (the `App`/`Panel` redesign, the
  user's).  Claude: skip #q17a here, measure after the stand-ins.
* #q18 done (not committed): the base view never made nor placed
  a drawing's dimension items (only `OutlineView` did), and its
  `dimension_reattached()` raised `NotImplementedError`: now
  `GeometryView.make_handles()` calls `make_dimensions()` (imported
  in the method: `dimension_items` imports `geometry_editor`),
  `place_handles()` places their circles, `dimension_reattached()`
  is `refresh(handles=True)` (the choice kept).  Finishes #m58
  (dimensions are the base's); diagrams with no dimensions show
  nothing new.  Test `layeredtree/tests/qt/test_dimension_drags.py`
  (5: each kind's middle circle, an end dropped on a corner or on
  nothing, a mark's box, a letter; scene mouse events called
  directly), mutation-checked.  `easycadcam`'s outline tests pass
  but `test_outline_exposed.test_editors` after `test_diagram_panel`
  (#o70, known).
* #q21 done (not committed): `layeredtree/tests/fast/
  test_steps_markdown.py` (7: a recording of the sample calls
  written and read back, bad trailers, `-->`, calls, `Player`'s
  mismatches, failures, backward), mutation-checked.  Found and
  fixed: a step with no narration of its own is written as a bare
  `*`, which the reader dropped (merged into the next step's
  section); `recording_from_markdown()` now takes `*` alone.
* #q20 done (not committed): `layeredtree/tests/fast/
  test_release_toy.py` (6: a toy package in a scratch git repository
  released by the real dry run, `release.APP` patched to it and
  `stale_documents()` stubbed (it runs the application's
  `docs_html`); the PyPI copy's links, a removed page, the version
  module, a wheel gaining a file, differences and descriptions),
  mutation-checked.  Found: the base's `release.py` needs
  `readme_renderer`, pinned only in `easycadcam`'s `pins.toml`: now
  in `layeredtree/data/pins.toml` too.
* #q16a done (not committed, `BOTH=1`): the base
  `Panel.show_machine()` did nothing (only `ShopPanel` showed a
  machine): now the base shows it (title, the controls in a
  "Machine" tab), with the hook `Panel.machine_header()` (none in the
  base; `ShopPanel`'s `MachineTab`, its `show_machine()` gone).  Test
  `layeredtree/tests/qt/test_machine_stand_in.py` (3: a stand-in
  `MachineControl`, the example's `fruit/apple.md` named the mill by
  a patched `machine_name()`; opened by its file, brought forward,
  not connected, a maker, busy keeps the GUI open, [Stop All]),
  mutation-checked.  `easycadcam`'s `test_machine_panel`,
  `test_gui_window` pass.
* Full suites with coverage (both sides, every group OK):
  `layeredtree` 89% (2235 missed of 20796; mark raised 86 -> 88),
  `easycadcam` 72% (6066 of 21916).  90% needs ~160 lines more.
* Next: the commit (`BOTH=1`, asked); then #q17a or #q23 (asked); then #q17a or #q23, then the example's stand-ins
  (#q16a, #q18, #q20, #q21), suites, notes, commit.

## Where It Stands

* `layeredtree`'s own suites: 44% (morning) -> 87% (17:14; 2733
  missed of 20680); mark 86 (`layeredtree/tests/coverage.toml`).
  Fast 501, Qt 312 tests.  `easycadcam`'s own: 72% (6058 missed),
  mark 71, every group OK (17:16).  Done when `layeredtree` >= 90%.
* Measure: `python3 -m layeredtree.example coverage` and `python3 -m
  easycadcam coverage` (every group offscreen, programs a test starts
  counted, fails under the part's mark); `--worklist
  scratch/coverage/easycadcam/easycadcam.cov` lists `layeredtree`
  lines only `easycadcam`'s tests reach.  `layeredtree/coverage_run.py`.
* Bench: `layeredtree/tests/qt_app.py` (`example_window()`,
  `unwrapped()`, `pat_tree()`, `garage()`), `layeredtree/tests/pat.py`
  (Pat's tree and notes), `layeredtree/tests/scratch_dir.py`; the
  example's guide page has three paragraphs (tests highlight its
  words).
* Fixed along the way: the base panel shows documents and the path
  line; the generic mark New and Changed is `layeredtree`'s; #q07
  `App.seen_of()` re-reads its file whenever it has one (Undo of a
  hide); a crash from `test_page_only` leaving a dialog alive.
* Renumbered (two digits only): #o100-#o108 are #q01-#q09.

## Mind

* Qt suites need `QT_QPA_PLATFORM=offscreen` (else segfaults on the
  user's Wayland session).  The two parts' tests never share a
  process.  After a move or a change to the example's content, run
  `layeredtree`'s whole Qt group (`-X faulthandler`) and load both
  sides' groups.
* Mutation checks: a script `mut.py TEST FILE OLD NEW ...` in the
  scratchpad (gone at a `/clear`'s new session: rewrite it: replace,
  run with a 120 s timeout, a hang counts as killed, restore in
  `finally`; a killed run leaves `FILE.bak`).
* Take an `hg` checkpoint before any state-changing `git` command
  (`stash` included).
