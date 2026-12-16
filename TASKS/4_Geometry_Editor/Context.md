# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed nine times, last 2026-12-16
13:15.  The file before the last squeeze (Block A step by step):
`hg cat -r 64a537f68b62 TASKS/4_Geometry_Editor/Context.md`; before
that `82e37d9506bf` (#u16-#u32), `be1f62102382` (Built sections, code
map), `a8ed42434ceb`, `c0d4879663cc`, `50b0f23c3b34`, `69b018f39de9`,
`6cfd82b4fabe`, `e24ff45c5c62`.  Issue numbers: this side's counter,
`TASKS/Issue_Counter.md` (next #u51).  Steps are #Sn, new each round.

## Resume Here (2026-12-16 13:15, before the user's `/clear`)

* Pushed today: #S1-#S12 (buttons, `<picture>` dark drawings, open
  tab does nothing, every action recorded; up to `c5ee654`); Block A
  12:38-13:12: #S13 `5eb4db2` (`R.ltr` = `layeredtree/guide/
  building/testing_rules.md`; #u47 `docs_html` front copy), #S14-#S18
  `be1694e` (`hang_guard.py`, groups at once via
  `coverage_run.run_parallel()`, `affected` command
  (`affected_tests.py`, coverage contexts on), the Qt bench's widget
  leak fixed (#u48), #u36 not reproduced in 15 runs).
* Full suites at `be1694e`: `layeredtree` all pass, 91%, 3.4 min;
  `easycadcam` 87%, `solidcraft` failing (#q46), `lcnc` not run,
  9.5 min.
* `easycadcam` still PAUSED; its notes in `SHARED_NOTES.md` (#u23,
  #u34, `R.ltr`, the leak #u48 in its `tests/qt_app.py`).

### Waiting on the user

* #u50: go-ahead for #S19+#S20 (~85 min; 1 h 56 of Block A's limit
  left at 13:12), or Block B whole.
* #u48b: replace `R.ltr`'s "one window per Qt test class" (#u39k)
  with "every widget a test makes is deleted before the next; one
  window per class only where a profile shows the window is the cost"
  (Claude's pick; window making is ~0.7 s, the leak was the cost).
* #s50 (a link to a section's page selects `/(tree)` or
  `/(layers)`: a keep, b select the page's own node, Claude's pick).
* #u45: `uv` 0.13.15 -> 0.13.16 not updated (`mypy` 2.5.0 done).

### Open

* #u49: `test_tab_bar.LeastWidthTest.test_least_width` "That window
  is closed" once (parallel run, before the leak fix); passed 4 times
  since.  A flaky test is an issue (`R.ltr`): watch.
* #u36: a hang once in a recorded run against the live GUI (MCP),
  clicking the editor's [Draw] tab; next: a recorded run against the
  GUI.  #u37: tab circles and drags not recorded (#S23).

### Agreed, to build next (Block B and C)

* #u38 semantic gestures: g one gesture call (grab, drop, bound),
  working whatever the replaying screen's zoom, origin and scale; h a
  recording names the node once by its tree path
  (`/(guide)/using/trees`), then names relative to it (`Box 1/Corner
  V3`), replacing handle numbers; i each circle names its part
  (`Corner V3`, `Edge V3-V4`, `Middle Box 1`, `Label 2`, `Arrow 1 end
  2`), Empty's form open (from the origin, Claude's pick, or x%/y%);
  j drops in drawing units from the origin; k the replay checks
  itself and stops saying why; l pans and zooms recorded as what the
  view shows; m `click`/`drag` become forms of it, one test at three
  sizes; n both editors and the tutorials.
* #u43: a names never reused (counter in the file); b recording
  format 3, the old `/tmp/*.rec` deleted (#S20); c [Names] shows
  shapes', labels', arrows' names; d cost accepted.

| Step | What | Min |
|---|---|---|
| #S19 | stable names, format 1.5, node paths (#u38h, #u43a,c) | 35 |
| #S20 | gesture call, self-checks, format 3 (#u38g,i-k, #u43b) | 50 |
| #S21 | view actions, click/drag via gestures, 3 sizes (#u38l,m) | 30 |
| #S22 | tutorials on gestures (#u38n) | 30 |
| #S23 | record tab circles and drags (#u37) | 15 |
| #S24 | #s21 (`-h` opens the GUI), #s50 | 25 |
| #S25 | the user's tour; batched mutation checks (Block A's new tests too) | 30 |
| #S26 | tour fixes, survivors, full suites, notes, commit | 20 |

Commits after #S19, #S21, #S23, #S26.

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
