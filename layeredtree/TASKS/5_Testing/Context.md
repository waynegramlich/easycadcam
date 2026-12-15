# LLM Agent Context Log

Made 2026-12-13; squeezed 2026-12-13 22:45 (third time).  The file
before this squeeze, with the evening round (#S1-#S8, #q37-#q48)
logged step by step, is `hg cat -r 51b92a0d8461 layeredtree/TASKS/
5_Testing/Context.md`; before that `7e8c4f702c08`, `57ebcdc01cd1`.
Issue numbers: this side's counter, `layeredtree/TASKS/
Issue_Counter.md` (next #q49).  How Claude works here: rule 6 (Claude
Code Session Rules: a workaround is an issue; refactors: audit first,
in scope, done means done).

## Resume Here (2026-12-13 22:45, before the user's `/clear`)

* Everything is committed and pushed (`a8265d5` #S1-#S4, `BOTH=1`;
  then #q44, #S5-#S8).  The `easycadcam` clone is not paused; it is
  told in `SHARED_NOTES.md` (the source buttons moved, the parked list,
  #q46).
* FIRST, tomorrow (the user asked): remind the user of #q46-#q48, then
  of #q37-#q42 (the user's, #q45), each in a line:
  * #q46 (`easycadcam`'s): the `solidcraft` group is broken here: the
    stale `~/.local/bin/solidcraft-cli` (#m62) starts the AppImage at
    the old `projects/scraftcam/` place, so `HAVE_SOLIDCRAFT` is true
    and every session dies (77 errors); 8 rotted tests (a read of the
    moved `program/geometry.py`; `corner_rounding_mill` has no
    `radius`).
  * #q47: the Layers, Tree and Designs sections carry a red "?" page
    (`/(layers)/README.md`) that can never be written.
  * #q48: `easycadcam`'s mark (71) raised to ~85 once #q46 is fixed.
  * #q37 delete `Application.page_text()` (no caller); #q38 the shop's
    hooks in the base (`page_copy_*`, `new_tool*`, `copy_comparison`,
    `settle_copy`, [New Machine], [New Catalog], `open_dialog`,
    `open_doc()`'s `make_page()` branch) moved to `easycadcam`; #q39
    [Add Shop], [Copy Shop] shown by the base `Panel` (as the source
    buttons now are); #q40 [Edit TOML File] on a Markdown page; #q41
    `test_mcp_audit` missed [▶ Play]'s MCP call; #q42 a survivor: the
    undo passing over a notes file (needs a note in the example).
* Also pending: the daily run on the first session of 2026-12-14
  (`CLAUDE.md`).  Then more of `window.py` (285 missed), `views.py`
  (219), `app.py` (116) from a fresh worklist; much of what is left
  is shop code (#q38) or reached only through machines
  (`mark_active`: `machine_name()` is "" in the base).
* The `easycadcam` side's own: SolidCraft fetched into the shared
  `~/.easycadcam/solidcraft/` (#m62), #q34, #q28, #q46.
* Left alone (#q30): deleting `tools.py`, `cutter_models.py` is a
  refactor; audit first, when the user asks.  Open, the user's: #q06
  (`dimension_diagram._angle()` divides by zero at offset 0).
* Known: #o70 (`test_outline_exposed.test_editors` after
  `test_diagram_panel`); flaky once
  `test_tab_bar.PanelTest.test_long_message_shortened`.

## The Evening Round (2026-12-13 21:07-22:45, done)

* #S1 (#q31): `coverage_run.parked_of()`, `parked_lines()`;
  `[[parked]]` (`module`, `why`) in `easycadcam/tests/coverage.toml`.
* #S3: MCP `preview_play` (`PreviewPane.player`).
* #S4, #q44 (`window.py`): tests in `test_window_tour`
  (`WindowActionsTest`: Next New, undo focus, Edit TOML File, first
  tree, edit page, unwritten page, close refused) and
  `test_follow_pat.test_source_buttons`.  Moved (in scope):
  `show_source_button()` from `ShopPanel` to the base `Panel`, whose
  `_show_node()` calls `_show_edit_row()`.  Bug fixed: the built-in
  [Edit] of a page other than the one shown edited its directory's
  `README.md`; now the page's own node.
* #S5, #S6: [New Diagram]; copy and remove a tree (MCP `copy_shop`),
  the History kept.
* #S7: every group runs (`unittest discover -v`); `outcome()`: a group
  whose tests all skip is "not run: WHY (N)", never a failure.
* #S8: `layeredtree` 90%, mark 88 -> 90; `easycadcam` 86%, mark 71.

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
    (#q24); the result noted here.  Last daily run: 2026-12-15 (SolidCraft
    0.64.0 -> 0.65.0 in `untracked/solidcraft/`, the old one kept as
    `untracked/solidcraft-0.64.0/`; `layeredtree` 90%, `easycadcam`
    86%; `lcnc` not run, `solidcraft` failing as before (#q46).
    Three failures come from the user's unsaved Emacs edit of
    `layeredtree/guide/using/README.md`: its lock file `.#README.md`
    (`test_page_titles`), and its contents edited by hand
    (`test_docs_html.ShippedTest`, the release dry run).  Three are
    real, from the guide's new titles committed in `6eec2a9` with only
    targeted tests run: `test_example_tree.test_runs_alone` (no
    "Trees"), `BackForwardTest`, `DocumentationTest.test_first_start`
    (a section's page now comes first, #s22-#s26).)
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

* `layeredtree`'s own suites 90% (2055 missed of 20866), mark 90;
  `easycadcam`'s 86% (3097 of 21413), mark 71 (#q48); `lcnc` not run
  here, `solidcraft` failing (#q46) (2026-12-13 22:41).
* Measure: `python3 -m layeredtree.example coverage`, `python3 -m
  easycadcam coverage` (every group offscreen, those that can not
  run here reported as not run, programs a test starts counted, fails
  under the part's mark; reports in
  `scratch/coverage/PART/report.txt`); `--worklist scratch/coverage/
  easycadcam/easycadcam.cov` lists `layeredtree` lines only
  `easycadcam`'s tests reach (`layeredtree/coverage_run.py`).
* Done that morning and afternoon (44% -> 89%): the generic GUI
  tested on `layeredtree.example`; #S10 the example takes `--mcp PORT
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
* Coverage data is per source text: after editing a module, its
  missed lines from older data are nonsense (`analysis2()` parses the
  file as it is now); measure again first.
* A mutation can make files where the test runs: a test making trees
  runs from a scratch directory (`contextlib.chdir`); check `git
  status` for strays after mutating.
