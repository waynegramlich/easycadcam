# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed 2026-12-15 13:15 (sixth time) and
13:40 (seventh, #s54: the Built sections and the code map).  The
file before, with them, is `hg cat -r be1f62102382
layeredtree/TASKS/4_Geometry_Editor/Context.md`; before that
`a8ed42434ceb`, `c0d4879663cc`, `50b0f23c3b34` (#S15-#S19),
`69b018f39de9`, `6cfd82b4fabe`, `e24ff45c5c62`.  Issue numbers: this
side's counter, `TASKS/Issue_Counter.md` (#s series; next
#s52).  Steps are #Sn, new each round.

## Resume Here (2026-12-16 12:30, before the user's `/clear`)

Squeezed again (#8); the file before: `hg cat -r 82e37d9506bf
TASKS/4_Geometry_Editor/Context.md` (the round's step-by-step log,
#u16-#u32 in full).  Issue counter: next #u44.

* Done today, all pushed: #S1 `15a7ae9` (fixed button labels,
  `R.ldr` Buttons, #u18-#u23); #S2+#S3 `98fb094` (`_diagrams/`
  layout, dark palette, filter `drawing = true` #u32); #S4 `44e3e22`;
  #S5-#S8 `06cef21` (`<picture>` rewrite `layeredtree/pictures.py`,
  Preview follows the desktop, [New Diagram] over the Preview for a
  missing diagram, [Show in Page] #u16); #S10 `480c45f` (#u33: a click
  on the open green tab does nothing, its tooltip says why; #u34a rule
  in `R.ldr`); #S11 `5fc7b72` (#u35: every diagram always has
  `NAME.svg` and `NAME.dark.svg`, no [Dark Image]; each image of a
  diagram becomes a `<picture>` block with the comment line at every
  pass, GUI and `pre-commit`; overrides #s34/#s36); #S12 `c5ee654`
  (#u34b-d: every control's click recorded; new calls `editor_mouse`,
  `editor_wheel`, `preview_button`; `tests/qt/test_recorded_everything.py`).
* `easycadcam` still PAUSED; notes for it in `SHARED_NOTES.md`
  (#u23, #u34).  The tour's GUI (process 572645) runs old code.

### Agreed, to build next (the user, 2026-12-16)

* #u40: the testing rules are a guide page,
  `layeredtree/guide/building/testing_rules.md`, loaded as `R.ltr`
  (as `R.ldr`, `R.ldr2`); a pointer line in `1_GUI/Details.md`
  (the user agreed).  #u41: move #u34a's rule there from `R.ldr`.
* #u39e-n (all into the testing rules): e semantic targets, never
  pixels or widget internals; f check what MCP reports, never
  screenshots; g no `sleep`, timers patched; h a hang guard: each
  module's typical run time kept per machine in the part's home,
  limit 5x it (30 s floor), where it hung printed, slow ones
  reported; i a flaky test is a numbered issue, fixed or shown as not
  run, never retried; j logic in no-Qt modules (`fast`); k one window
  per Qt test class; l groups run in parallel, coverage combined; m
  during a step only the tests covering changed modules; n window
  sizes varied only daily.
* #u38 (semantic gestures, replacing #u42's pixels): g one gesture
  call (grab, drop, bound), working whatever the replaying screen's
  zoom, origin and scale; h a recording names the node once by its
  tree path (`/(guide)/using/trees`, not a file path), then names
  relative to it (`Box 1/Corner V3`), replacing handle numbers; i
  each circle names its part (`Corner V3`, `Edge V3-V4`, `Middle Box
  1`, `Label 2`, `Arrow 1 end 2`); Empty's form still open (from the
  origin, Claude's pick, or x%/y%); j drops in drawing units from the
  origin; k the replay checks itself and stops saying why; l pans and
  zooms recorded as what the view shows (needed for tutorials); m
  `click`/`drag` become forms of it, one test at three sizes; n both
  editors, and the tutorials (same infrastructure).
* #u43: a names never reused (counter in the file; taken as agreed);
  b recording format 3, the old `/tmp/*.rec` deleted (in #S20); c
  [Names] shows shapes', labels', arrows' names; d cost accepted.
* Waiting on the user: #s50 (a link to a section's page selects
  `/(tree)` or `/(layers)`: a keep, b select the page's own node,
  Claude's pick); the go-ahead and time limit for Block A.
* Open: #u36 (a hang once, clicking the editor's [Draw] tab in a
  recorded run, not reproduced); #u37 (tab circles and drags not
  recorded); #s44, #s19-#s32 older (see Open, Not Yet Planned).

### Block A (2026-12-16 12:38-15:08, the user's limit 2 h 30)

* #S13 `5eb4db2`: `testing_rules.md` as `R.ltr`, #u41 moved, pointer
  in `1_GUI/Details.md`; #u47 fixed (`docs_html` made the front copy
  before the trees were written: two runs needed).
* #S14: `layeredtree/hang_guard.py` (stdlib only, run as a file with
  `-P`, so any install runs it): each module under 5x its median of
  the last 5 runs (floor 30 s, 300 s never timed), `faulthandler`
  prints where it hung, `coverage_run.ended()` says `hung in
  FILE:LINE (NAME)`; slow modules reported.  Times in the part's home
  `test_times/GROUP.toml` (`release_check`: `INSTALL_GROUP.toml`).
* #S15: `coverage_run.run_parallel()` (`Job`, `Run`): the groups at
  once, coverage and `release_check`.  `layeredtree` ~5 min,
  `easycadcam` 9.5 min (its `qt` 569 s).
* #S16: `python3 -m APPLICATION affected [--list] [FILE...]`
  (`layeredtree/affected_tests.py`): changed files (git) -> test
  modules, by coverage contexts (`dynamic_context = test_function`,
  now on) else by name; each group's modules in one guarded process.
* #S17 replaced (#u48): the Qt tests' slowness was a leak, not window
  making: `close_every_window()`'s `deleteLater()` never ran (no
  event loop); 30,000 widgets alive after `test_tab_bar`;
  `test_tab_looks` 2 s alone, 50 s after the others.  Fixed in
  `tests/qt_app.py` (`sendPostedEvents(DeferredDelete)`), test
  `tests/qt/test_qt_app.py`; `easycadcam`'s bench has the same leak
  (a note for it).  #u48b open: the rule "one window per Qt class".
* #S18: #u36 not reproduced in 10 guarded runs (15 in all); the
  guard now names where it hangs.  #u49: `test_tab_bar.LeastWidthTest`
  "That window is closed" once, in the parallel run before the leak
  fix; passed 3 times since.

### The Plan (agreed blocks; estimates)

| Step | What | Min |
|---|---|---|
| #S13 | testing rules page draft, #u41 move, pointer, notes | 15 |
| #S14 | hang guard with per-machine run times (#u39h) | 20 |
| #S15 | parallel runs, coverage combined (#u39l) | 30 |
| #S16 | affected tests command (#u39m) | 30 |
| #S17 | one window per Qt class, five slowest (#u39k) | 30 |
| #S18 | hunt #u36 under the guard | 10 |
| #S19 | stable names, format 1.5, node paths (#u38h, #u43a,c) | 35 |
| #S20 | gesture call, self-checks, format 3 (#u38g,i-k, #u43b) | 50 |
| #S21 | view actions, click/drag via gestures, 3 sizes (#u38l,m) | 30 |
| #S22 | tutorials on gestures (#u38n) | 30 |
| #S23 | record tab circles and drags (#u37) | 15 |
| #S24 | #s21 (`-h` opens the GUI), #s50 | 25 |
| #S25 | the user's tour; batched mutation checks | 30 |
| #S26 | tour fixes, survivors, full suites, notes, commit | 20 |

Blocks: A #S13-#S18 (~2 h 15), B #S19-#S23 (~2 h 40), C
#S24-#S26 (~1 h 15).  Commits after #S13, #S15, #S17, #S18, #S19,
#S21, #S23, #S26.

### Light and Dark Images (built 2026-12-16)

Every diagram's source is `_diagrams/NAME.diagram.toml` beside its
page; `NAME.svg` and `NAME.dark.svg` are written beside the page.
The editor's tabs [Light Preview] [Dark Preview] (look only), [Show
in Page] (#u16); the CAD editor's [Light Preview] (#u17).  #s39
(`<picture>` on PyPI) is `T.pr~6`'s.

## The Tests' Frozen Guide (built 2026-12-15, #s40-#s43, #s49)

* `tests/guide/` is a frozen copy of the GUI's guide
  (`LAYEREDTREE_GUIDE`); only property tests read the user's guide
  (`test_page_titles`, `test_docs_html`, the release dry run).
* A page outside it that a test reads carries "Used by the NAME test
  suite." (#s49, `md_comments.used_by()`, `test_used_by`).
* #s43: before a commit touching a guide, run the tests that read
  the guides.

## Decided (2026-12-14, in force)

(Tabs, modes, choosing, binding, halos and messages are in the design
rules, `R.ldr`; the full text that was here: `hg cat -r be1f62102382`
of this file.  #s69: whether more of this belongs there.)

* The editor (#q50-#q80): entered from the page bar's [Edit: Diagram]
  (or [Edit: Mechdraw]); read top down: mode tabs, the open mode's
  controls, one message line, the drawing.  Order and last mode kept
  per user and editor kind (#q63, #q73).  The CAD editor's row:
  [Drawing] [SVG] [Most Common] [Draw] [View] (#q79); the diagram
  editor's: [SVG] [Most Common] [Draw] [Ink] [Fill] [View] [Letters].
  Undo, Redo, Delete, Fit on the tab line (#q68).
* Binding details (#q86-#q99, #s03-#s08): an edge anchor is its two
  corners and how far along (a shared edge belongs to neither);
  `locate()` reaches `REACH_PIXELS` (6); a shape's parent is its own
  `on` (diagram 1.3, outline 7.2).  Cases not foreseen in what
  stretches (#q93 A): each a numbered issue, a failing test first.
  One foundation for both editors, CAD adopting it now (#q94-#q95).

## Where Things Are

(The full map: `hg cat -r be1f62102382` of this file.)

* No Qt: `layeredtree/tab_policy.py`, `kept_tabs.py`,
  `drawing/anchors.py`, `drawing/bindings.py`, `drawing/values.py`,
  `drawing/spots.py`, `geometry_file.py`.
* Qt: `layeredtree/gui/geometry_editor.py` (`GeometryView`,
  `GeometryEditor`), `gui/mode_tabs.py`, `gui/panel_tabs.py`,
  `gui/message_line.py`, `gui/tab_bar.py`, `gui/editor_exposed.py`
  (MCP); CAD: `easycadcam/program/gui/outline_editor.py`
  (`OutlineView`, `CADEditor`), `outline_file.py`.
* Tests: `tests/qt/test_diagram_editor.py`,
  `tests/fast/test_bindings.py`, `test_diagram_file.py`;
  `easycadcam/tests/qt/test_outline_editor.py`,
  `test_cad_choosing.py`.

## How Claude Works Here (this task)

* Dogfooding (2026-12-14, the user writes `layeredtree`'s docs in
  the GUI): bring the GUI up and say nothing about where things are;
  the user finds them alone (finding them is part of the test).
* The user gives a chunk of steps and a time limit (wall clock by
  `date`); a commit and push after each step (`git pull --rebase`
  first), the transcript script after each commit; `Context.md`
  brought up to date at the round's end and before a `/clear`
  (`R.vcr`, `R.ccsr`, 2026-12-16).
* Each step: basic tests with the code.  Mutation checks batched in
  one step at the round's end (#u25), in a scratch `git worktree`,
  while the user tours (the scratchpad `mut.py TEST[,TEST2] FILE OLD
  NEW`, gone at a new session: replace once, run `python3 -B` with a
  120 s timeout, restore in `finally`); survivors get a case, or dead
  code goes.  Both parts' full suites (`python3 -m layeredtree.example
  coverage`, `python3 -m easycadcam coverage`, ~10 min, in the
  background) before a commit that changes shared behaviour or
  formats.
* Known in the suites: `easycadcam`'s `solidcraft` group fails
  (#q46), `lcnc` not run here; coverage `layeredtree` 90%,
  `easycadcam` 86%.  A pre-existing pylint finding:
  `test_outline_editor.py:1911` W0621 (`strip`).
* Drafting scripts in the scratchpad and applying them is fast; a
  `ruff format` run reflows code, so re-read before patching again.
  The two parts' tests never share a process.

## Open, Not Yet Planned

* #j67 the GUI exits unseen (found exited three times on 2026-12-14).
* #q49 `test_tab_bar.PanelTest.test_long_message_shortened`, flaky.
* #o70 `test_outline_exposed.test_editors` after `test_diagram_panel`
  in one run; #o74 a long label hides its issue mark in a narrow tree.
* #m76 CAD labels and arrows (no buttons; its `.svg` leaves them
  out); #m77, #m82 views turning features on and off; #m98 the Keep
  rule for whole layers; #q70 the letters table under the drawing
  (Claude's pick, kept).
* The tour items of 2026-12-13 not yet seen by the user: the
  Preview's bar, links, Back/Forward, [Edit], the renamed buttons
  (#o58-#o63).
