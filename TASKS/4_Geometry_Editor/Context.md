# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed ten times, last 2026-12-16
18:25.  The file before the last squeeze (#S22-#S26, #u51-#u56 step
by step): `hg cat -r 04b73b1bcd4a TASKS/4_Geometry_Editor/
Context.md`; before that `64a537f68b62`, `82e37d9506bf`,
`be1f62102382` (Built sections, code map), `a8ed42434ceb`,
`c0d4879663cc`, `50b0f23c3b34`, `69b018f39de9`, `6cfd82b4fabe`,
`e24ff45c5c62`.  Issue numbers: this side's counter,
`TASKS/Issue_Counter.md` (next #u57).  Steps are #Sn, new each round.

## Resume Here (2026-12-16 18:25, before the user's `/clear`)

* Session of 15:44 (the user's limit 20:10).  Done and pushed today:
  #S19-#S26 (`b7cb041`, `a9901e3`, `55a3f6b`, `fcff199`) and the
  fixes #u51, #u53, #u54 (the commit after this squeeze); `git log`
  says what each did.  Full suites at that commit: layeredtree 91%
  all pass; easycadcam 87%, `solidcraft` failing (#q46), `lcnc` not
  run.
* In force from this session: drawing editors' presses are
  `gesture` steps in tutorials too; a one-open tab's circle and drag
  are recorded (`editor_tab_choose`/`_move`, `panel_tab_choose`/
  `_move`); a link selects the page's own node (#s50b); editors
  write only real changes (#u51); `affected` keeps its own times
  (`test_times/affected_GROUP.toml`, #u55) and its logs
  (`scratch/affected/logs/`, newest 5, #u53); the daily run empties
  both parts' `scratch/` first (the user, #u53).
* Pre-existing pylint: `layeredtree/gui/window.py:578` R0912.

### Next

| Step | What | Min |
|---|---|---|
| #S30 | #u56: profile why a Qt module runs 3-6x slower in its whole group than alone (`test_diagram_editor` 35 s vs 8 s; `easycadcam`'s side likely its unfixed #u48 leak in `tests/qt_app.py`, theirs, paused), then fix or report | 40 |
| #S32 | mutation checks of what #S30 adds, full suites, notes, commit | 30 |
| #S27 | the user's tour, when they ask | - |

(#S28 #u54, #S29 #u53, #S31 #u51 were done before the `/clear`.)

### Open

* Waiting on the user: the `R.ltr` line for #u53, "Every test
  run's output is kept in the part's `scratch/`, the newest few runs
  only, emptied by the daily run, so that a failure seen once can be
  read."
* #u56 (agreed, #S30); #u53 the failure itself, not seen again
  (watch the kept logs); #u49 watched, never failed again.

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
* During a step, `python3 -m layeredtree.example affected` (and
  `python3 -m easycadcam affected` in `easycadcam/`) runs only the
  tests the changed files reach (`R.ltr`).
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
