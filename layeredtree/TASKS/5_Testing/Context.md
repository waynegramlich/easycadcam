# LLM Agent Context Log

Made 2026-12-13; squeezed 2026-12-13 (second time).  The file before
this squeeze, with the audit, #S10-#S12 and #q15-#q21 logged step by
step and the user's answers #q24-#q36, is `hg cat -r 7e8c4f702c08
layeredtree/TASKS/5_Testing/Context.md`; before that `57ebcdc01cd1`.
Issue numbers: this side's counter, `layeredtree/TASKS/
Issue_Counter.md` (next #q46).  How Claude works here: rule 6 (Claude
Code Session Rules: a workaround is an issue; refactors: audit first,
in scope, done means done).

## Resume Here (2026-12-13 21:30, the evening round)

* The plan (agreed 21:05): #S1 #q31 parked; #S2 the worklist; #S3
  base hooks; #S4 `window.py`; #S5 `views.py`; #S6 `app.py`; #S7
  `SKIPPED` groups reported as not run; #S8 suites with coverage,
  marks raised, notes, the `easycadcam` clone told.  The `easycadcam`
  side's own: SolidCraft fetched into `~/.easycadcam/solidcraft/`
  (#m62), #q34, #q28.
* Done (#S1-#S4, 21:07-21:27, committed with `BOTH=1`):
  * #S1: `coverage_run.parked_of()`, `parked_lines()`; `[[parked]]`
    (`module`, `why`) in `easycadcam/tests/coverage.toml`, left out of
    the report (`--omit`) and listed under it.
  * #S2: the 19:42 data was fresh; worklist: `window.py` 156 only
    `easycadcam`'s reach / 225 none, `views.py` 116/122, `app.py`
    64/62, `geometry_file.py` 63/39, `window_exposed.py` 46/61.
  * #S3: base hooks that do nothing: `page_text()` has no caller
    (#q37); the shop's hooks reachable only through `ShopPanel`
    (#q38).  MCP `preview_play` (`PreviewPane.player`): the base's
    player refuses, said (`test_views_gui.PreviewPlayTest`).
  * #S4: `test_window_tour` `test_next_new` (fresh marks are only the
    library's and followed sources', never one's own tree),
    `test_undone_focus`, `test_edit_toml`, `test_first_tree` (runs
    from a scratch cwd: a mutation once made `Your_Shop_Please_Rename/`
    at the repository's top); `test_follow_pat.test_source_buttons`.
    Moved (in scope): `show_source_button()` from `ShopPanel` to the
    base `Panel`, whose `_show_node()` now calls `_show_edit_row()`;
    `easycadcam`'s tests patch `layeredtree.gui.views.SOURCES_DIRECTORY`.
* Open, the user's (tomorrow, #q45): #q37 delete `page_text()`;
  #q38 the shop's hooks in the base (`page_copy_*`, `new_tool*`,
  `copy_comparison`, `settle_copy`, [New Machine], [New Catalog],
  `open_dialog`) to `easycadcam`; #q39 [Add Shop], [Copy Shop] shown
  by the base; #q40 [Edit TOML File] on a Markdown page; #q41
  `test_mcp_audit` missed [▶ Play]; #q42 a survivor: the undo
  passing over a notes file (needs a note in the example's tree).
* Next (#q44 agreed): more of `window.py` (`open_doc`, `edit_page`,
  `closeEvent`, `add_panel`), then #S5-#S8.
* Left alone (#q30): deleting `tools.py`, `cutter_models.py` is a
  refactor (the program imports `Point`, `KeepOut`, `MM_PER_INCH`,
  `register_cutters`, ... from them; `tool_models.py` needs both);
  audit first, when the user asks.
* Open, the user's: #q06 an angle dimension at offset 0 divides by
  zero (`dimension_diagram._angle()`).
* Known: #o70 (`test_outline_exposed.test_editors` after
  `test_diagram_panel`, an editor left open); flaky once
  `test_tab_bar.PanelTest.test_long_message_shortened`.

## Testing Policy (agreed with the user, 2026-12-13, #q24-#q36)

Why: refactors will go on for a long time; good suites make them
easier and safer, and keep the code from rotting.

* What prevents rot, in order: suites that actually run (a group that
  can not run here is reported as not run, never silently skipped);
  run regularly against changing dependencies; tests that check
  behaviour (every new test mutation-checked); coverage only as a
  proxy.  Code always grows, so each part's mark (`tests/
  coverage.toml`) is a ratchet: raised after a round, never lowered.
  90% is not a goal in itself.
* Focus: `layeredtree`'s own coverage first.  GUI tests are written
  against MCP calls and what the user sees, not widget internals;
  when polishing the GUI breaks them, fix or delete them.  Before
  refactoring a module below its part's mark, tests pinning what it
  does today come first.
* Hooks in the base that do nothing or refuse hid three bugs in
  #S10-#S12 (the dimension drop, a bare `*` step, a machine never
  shown): look for them first.
* Runs:
  * Daily (#q32b, #q36, in the top-level `CLAUDE.md`): the
    `layeredtree` clone, at the first session of each new day in
    California time, every group of both parts with coverage, in the
    background, SolidCraft fetched first if a newer release is out
    (#q24); the result noted here.  Last daily run: 2026-12-13.
  * Weekly at most (#q29): the suites against the newest pinned
    packages (PySide6 first), saying what breaks before a pin moves.
  * GitHub (#q32a): a workflow run only when the user asks, at most
    daily; never on push.
* Parked, kept but out of the coverage numbers (#q31, #q33):
  `setters.py`, `jaw_plate.py` (assemblies, later), `stop_linuxcnc.py`
  (until the CNC view is reworked), `sim_move.py`, `demo_linuxcnc.py`.
* Kept and to be tested: `tool_models.py` (to be generalized),
  `scraftpybind_generate.py` (#q34).  `sim_controller.py`, the cross
  platform simulator, stays tested (93%).

## Where It Stands

* `layeredtree`'s own suites 89% (2235 missed of 20796), mark 88;
  `easycadcam`'s 72% (6066 of 21916), mark 71; every group that ran
  passed (`solidcraft`, `lcnc` not run: `coverage_run.SKIPPED`).
* Measure: `python3 -m layeredtree.example coverage`, `python3 -m
  easycadcam coverage` (every group offscreen but `SKIPPED`, programs a
  test starts counted, fails under the part's mark; reports in
  `scratch/coverage/PART/report.txt`); `--worklist scratch/coverage/
  easycadcam/easycadcam.cov` lists `layeredtree` lines only
  `easycadcam`'s tests reach (`layeredtree/coverage_run.py`).
* Done since the morning (44% -> 89%): the generic GUI tested on
  `layeredtree.example`; #S10 the example takes `--mcp PORT
  [--wait]`; #S11 new trees in the base (`App.new_shop()`,
  `fill_new_tree()`, `UNITS_CHOICES`), MCP `open_shop` the base's;
  #S12 generic copying (`layeredtree/copying.py`; `ShopApp` overrides
  `files_problem()`, `files_written()`, `copy_files()`); #q15 shop
  code moved to `easycadcam/program/gui/shop_app.py`; #q18 the base
  view makes and places dimensions; #q21 recordings; #q20 the release
  dry run on a toy; #q16a the base panel shows a machine
  (`machine_header()` the hook).  #q17a left to #k82/#j89 (#q23);
  `solid_corners()` stays in the base (#q19).
* Bench: `layeredtree/tests/qt_app.py` (`example_window()`,
  `unwrapped()`, `pat_tree()`, `garage()`), `layeredtree/tests/pat.py`
  (Pat's tree and notes; follow it with `add_source()` to see it in
  the tree), `layeredtree/tests/scratch_dir.py`,
  `layeredtree/tests/fast/test_early.free_port()`.

## Mind

* Qt suites need `QT_QPA_PLATFORM=offscreen` (else segfaults on the
  user's Wayland session).  The two parts' tests never share a
  process.  After a move or a change to the example's content, run
  `layeredtree`'s whole Qt group (`-X faulthandler`).
* Keep a `QMimeData` in a variable while its drag event lives: Qt
  does not own it, and a temporary segfaults.
* Scene mouse events can be called directly
  (`QGraphicsSceneMouseEvent(kind)`, `setScenePos()`): see
  `test_dimension_drags.mouse()`.
* Mutation checks: a script `mut.py TEST FILE OLD NEW` in the
  scratchpad (gone at a new session: rewrite it: replace once, run
  with `python3 -B` and a 120 s timeout, a hang counts as killed,
  restore in `finally`).
* `ls` is aliased to `ls -l`; use `\ls` in scripts.
* Take an `hg` checkpoint before any state-changing `git` command.
