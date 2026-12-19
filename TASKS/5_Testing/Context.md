# LLM Agent Context Log

Made 2026-12-13; squeezed 2026-12-13 22:45 (third time) and
2026-12-15 (fourth, #s56: before it, `be1f62102382`).  The file
before this squeeze, with the evening round (#S1-#S8, #q37-#q48)
logged step by step, is `hg cat -r 51b92a0d8461 layeredtree/TASKS/
5_Testing/Context.md`; before that `7e8c4f702c08`, `57ebcdc01cd1`.
Issue numbers: this side's counter, `TASKS/Issue_Counter.md`
(next #q49).  How Claude works here: rule 6 (Claude
Code Session Rules: a workaround is an issue; refactors: audit first,
in scope, done means done).

## Resume Here (2026-12-16)

* Moved here from `T.ge~4` when it closed (#u58, #u59):
  * #u56 (agreed): a Qt module runs 3-6x slower in its whole group
    than alone (`test_diagram_editor` 35 s vs 8 s).  #S30: profile
    why, then fix or report (~40 min; `easycadcam`'s side is likely
    its unfixed #u48 leak in `tests/qt_app.py`, theirs, paused);
    #S32: mutation checks of what #S30 adds, full suites, notes,
    commit (~30 min).
  * #q49 `test_tab_bar.PanelTest.test_long_message_shortened`,
    flaky; #o70 `test_outline_exposed.test_editors` fails after
    `test_diagram_panel` in one run.
  * Known: `easycadcam`'s `solidcraft` group fails (#q46), `lcnc`
    not run here; a pre-existing pylint finding,
    `easycadcam/tests/qt/test_outline_editor.py:1911` W0621.

## Before (2026-12-15)

* Squeezed 2026-12-15 (#s56); the round of 2026-12-13 and its
  reminders are in `hg cat -r be1f62102382` of this file.
* Open, the user's: #q37 delete `Application.page_text()`; #q38 the
  shop's hooks in the base moved to `easycadcam`; #q39 [Add Shop],
  [Copy Shop] shown by the base `Panel`; #q40 [Edit TOML File] on a
  Markdown page; #q41 `test_mcp_audit` missed [▶ Play]; #q42 a
  survivor (undo over a notes file); #q47 a red "?" on the sections
  (partly #s22-#s26); #q48 `easycadcam`'s mark to ~85 after #q46;
  #q06 `dimension_diagram._angle()` divides by zero at offset 0;
  #q30 deleting `tools.py`, `cutter_models.py` (a refactor).
* `easycadcam`'s: #q46 (the `solidcraft` group fails: the stale
  `~/.local/bin/solidcraft-cli`, rotted tests), #m62, #q34, #q28.

* 2026-12-16 (`T.ge~4` #S13-#S18): the policy below is now the rule
  `R.ltr` (`layeredtree/guide/building/testing_rules.md`), kept here
  as history.  Built: the hang guard (`layeredtree/hang_guard.py`,
  times in the part's home `test_times/`), groups at once, `python3
  -m APPLICATION affected [--list]`, coverage records each line's
  test; the Qt bench's widget leak fixed (#u48; `easycadcam`'s by a
  note).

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
* Mutation checks batched (2026-12-16, `T.ge~4` #u25): a round's
  steps write basic tests and code; every new test is mutation-checked
  in one step at the round's end, in a scratch `git worktree`, while
  the user tours the GUI.
* Hooks in the base that do nothing or refuse hid three bugs in
  #S10-#S12 (the dimension drop, a bare `*` step, a machine never
  shown): look for them first.
* Runs:
  * Daily (#q32b, #q36, in the top-level `CLAUDE.md`): the
    `layeredtree` clone, at the first session of each new day in
    California time, every group of both parts with coverage, in the
    background, SolidCraft fetched first if a newer release is out
    (#q24); the result noted here.  Last daily run: 2026-12-19 (SolidCraft
    0.68.0 fetched into `untracked/solidcraft/`, checksum OK;
    `layeredtree` 91%, `qt` failing in all four runs (coverage, venv,
    zip, pyz): `test_selection_dragged`, a flag an earlier test left
    on, the test mended the same day;
    `easycadcam` 87%, `fast` failing, and in its zip (the frozen
    guide's `.html`, #w70), `lcnc` not run (`EASYCADCAM_LINUXCNC` not
    set), `solidcraft` failing (#q46: 8 failures, 77 errors); the rest
    of both release checks pass).
  * The daily run also runs each part's release check (`T.pr~6`
    #S6, `release_check`: wheel, venv, `.zip`, `.pyz`).
  * The daily run first empties both parts' `scratch/` (the
    `affected` logs and old coverage, `T.ge~4` #u53, the user
    2026-12-16): nothing there outlives a day.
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

* `layeredtree` 91% (mark 90), `easycadcam` 87% (mark 71, #q48);
  full runs ~3.4 min and ~9.5 min (2026-12-16).
* Measure: `python3 -m layeredtree.example coverage`, `python3 -m
  easycadcam coverage` (reports in `scratch/coverage/PART/
  report.txt`; `--worklist` lists `layeredtree` lines only
  `easycadcam`'s tests reach; `layeredtree/coverage_run.py`).
* Bench: `tests/qt_app.py`, `tests/pat.py`,
  `tests/scratch_dir.py`.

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
* `pkill -f PATTERN` from a Bash call matches that call's own shell
  and kills it: stop processes by PID.
* Take an `hg` checkpoint before any state-changing `git` command.
* Coverage data is per source text: after editing a module, its
  missed lines from older data are nonsense (`analysis2()` parses the
  file as it is now); measure again first.
* A mutation can make files where the test runs: a test making trees
  runs from a scratch directory (`contextlib.chdir`); check `git
  status` for strays after mutating.
