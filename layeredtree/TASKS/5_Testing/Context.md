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
