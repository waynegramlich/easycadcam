# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed 2026-12-15 13:15 (sixth time) and
13:40 (seventh, #s54: the Built sections and the code map).  The
file before, with them, is `hg cat -r be1f62102382
layeredtree/TASKS/4_Geometry_Editor/Context.md`; before that
`a8ed42434ceb`, `c0d4879663cc`, `50b0f23c3b34` (#S15-#S19),
`69b018f39de9`, `6cfd82b4fabe`, `e24ff45c5c62`.  Issue numbers: this
side's counter, `TASKS/Issue_Counter.md` (#s series; next
#s52).  Steps are #Sn, new each round.

## Resume Here (2026-12-15 13:15, before the user's `/clear`)

* 2026-12-15 evening: the top directory's clean out (#s75-#s91)
  moved to `T.pr~6`, worked on before this task.
* 2026-12-15 14:00: the startup context trimmed (#s52-#s74; the
  commit's message says what changed).
* Committed and pushed (one `BOTH=1` commit): #s40, #s42, #s49 (see
  The Tests' Frozen Guide), the notes of #s33-#s51, the PyPI task
  `T.pr~6`.  `easycadcam` is still paused (told in `SHARED_NOTES.md`).
* Next, the user's order: close the open issues below that block
  the light and dark images (#s46, #s47; then build #s33-#s45), and
  only then the older dogfooding issues (#s19-#s32).
* Waiting on the user: #s46 (the CAD editor's [SVG] tab: a, keep it
  (Claude's pick), or b, [Light Image] alone, `BOTH=1`); #s47 (move
  the guide's `diagrams/` to the new layout: a sources to
  `_diagrams/`, b seven links in five pages, c `pages.md` and
  `filters.md`'s text (Claude drafts), d the shipped filter "Hide
  diagram drawings" hides `_diagrams/`); #s50 (a link to a section's
  page selects the section, `/(tree)`, `/(layers)`: intended?).
* #s69 (to talk over with the user): whether more of this task's
  decisions (the editor's layout, the tab rows, binding's details) or
  of `T.d~3`'s belong in the design rules (`R.ldr`, from
  `layeredtree/guide/building/design_rules.md`).
* Open, not blocking: #s44 (a link to an image elsewhere needs
  `<!-- SVG OK -->` before it, else the checker reports it: agreed,
  later); #s51 (one `easycadcam` coverage run gave 66%, the next 86%:
  the Qt group's data lost once).
* The user will bring all the documentation up to snuff later (a long
  job); their guide edits no longer break tests (#s42).
* Older, after the above: #s19 `gui_guide`'s name (and off at first);
  #s20 "not under version control" said of an off shop; #s21
  `python3 -m layeredtree.example -h` opens the GUI; #s27 `docs_html`
  under the example's identity writes `.html` into the example's
  trees; #s28 Views has two pages (Claude: merge into the guide's);
  #s32 `qt.svg` "Cannot open guide/diagrams/..." once, not
  reproduced; #s09 tutorials; the tour of the new editors
  (#S11/#q75), ending the pause.
* The GUI: `python3 -m layeredtree.example drive start --gui --shown
  --port 8766`; start it only for a new version to try; exit code 0
  is the user's [Exit].  The user edits pages in Emacs.

## Light and Dark Images (agreed 2026-12-15, not yet built)

* 2026-12-16, resumed (the user): #s47 agreed (a-d).  #s46: the
  tabs are [Light Preview] [Dark Preview], not [Light Image] [Dark
  Image] ("SVG" is not the right word); open: #u16 (the clash with
  the page's Preview), #u17 (the CAD editor's tabs).
* #u17 agreed: the CAD editor's [SVG] becomes [Light Preview] alone.
* #u16 agreed: [Show in Page] in the diagram editor (#u16a: no
  `: NAME`); the page owning the diagram (#u16b); the window with
  its tab raised, else its tab opened in the current window
  (#u16c); the page chosen, "Preview" ticked (#u16d); the image
  wholly in view, else its top (#u16e); the window takes focus, the
  pointer stays (#u16f); the desktop's scheme only (#u16g).
* #u18 decided 2026-12-16 (the user changed their mind): a button's
  label never changes but for translation; a changing text may follow
  the last button of a row (`[Edit]: Markdown`).  `R.ldr`'s Buttons
  rewritten (`design_rules.md`, refreshed).  Buttons to change: #u19
  [Edit: X] (`doc_viewer.py` `EditButton`), #u20 [Hide]/[Unhide]
  (`views.py`), #u21 [Delete]/[Undelete] (`notes_manager.py`), #u22
  [Add]/[Make] (`window.py`, the shop dialog), #u23 `easycadcam`'s
  [New KIND] (`shop_panel.py`), #u24 #s45c's [New Diagram].
* #u19-#u22 agreed (2026-12-16): [Edit] last on the page bar,
  ": Markdown"/": Diagram" after it; "Hidden" and "Deleted" check
  boxes; [Add Shop], the line under it saying added or made.  #u23
  (`easycadcam`'s [New]: KIND, left to it by a note) agreed.
* Time (the user: too much testing?): about 115 min coding, 63
  writing tests, 52 running them, 45 checkers and commits.  Open:
  #u25 decided: mutation checks batched at the round's end (#S9); #u26 full
  suites as now (background); #u27 commits ~3 min; #u28 one test per
  behaviour, edge cases when a bug shows.
* Commits too slow (the user): #u30 agreed and #u31 kept (`R.vcr`,
  `R.ccsr` changed, `aicontexts` `7afccc8`); #u29 (one yes for a
  round's commits) not taken: each commit is still asked.
* Progress (2026-12-16 09:50): #S1 `15a7ae9`, #S2+#S3 `98fb094`
  (#u32 a: the filter selector `drawing = true`, so Tidy keeps a new
  diagram), #S4 `44e3e22`; #S5-#S8 built (`layeredtree/pictures.py`:
  `<picture>` rewrite, `scheme_images()` for the Preview,
  `missing_diagrams()`, `owning_page()`; [New Diagram] over the
  Preview, MCP `preview_new_diagram`; [Show in Page] in the diagram
  editor, `Window.show_in_page()`), committed as one after both
  suites.  Next: #S9 (the user's tour, mutation checks), #S10.
* 2026-12-16 11:50, round done (the user: all in one go, 2.5 h from
  11:22): #S10 `480c45f`; #S11 `5fc7b72` (#u35 agreed: overriding
  #s34/#s36, every diagram has both drawings, no [Dark Image]; #u35b1
  the rewrite at each pass, GUI and `pre-commit`; #u35c the block's
  comment line); #S12 (#u34b-d): the audit (a probe clicking every
  control shown) found 49 unrecorded (the diagram editor's 41 tabs
  and buttons, the Preview's bar, the top line, a form's [×]); now
  recorded (`recorded_actions.py`; new calls `editor_mouse`,
  `editor_wheel`, `preview_button`; editors named as made,
  `geometry_editor.MADE`), `tests/qt/test_recorded_everything.py`
  failing on any control not recorded.  Left: #u36 (a hang seen once
  in the probe, clicking the editor's [Draw] tab in a recorded run,
  not reproduced in 5 runs since); #u37 (a one-open row's tab
  circles and drags not recorded); `easycadcam`'s side by a note.
* #S5-#S8 committed (`06cef21`).  #S9 (tour, 10:54): every
  mutation survivor got a case (one dead check dropped).  From the
  tour: #u33 agreed (a): a click on the open (green) tab of a
  one-open row does nothing, quietly, its tooltip saying why
  (`OneOpen.tip()`, `R.ldr` Tabs).  #u34 agreed (a-d): every GUI
  action is done through its MCP call and recorded as that call
  (replays to find bugs; tutorials), a test finding any that is not
  (`R.ldr` Seeing and Doing); today only `window.py` records (19
  actions): the editors, their tabs and the CAD editor record
  nothing.  #S10 = the tour's fixes (#u33, the survivors' cases,
  #u34a's rule).  #S11 = #u34, in sub-steps: #S11a audit (#u34b, the
  list to the user before fixing), #S11b the failing test (#u34c, in
  the MCP audit), #S11c... the fixes area by area (#u34d), estimated
  after the audit; `easycadcam`'s by a note.
* This round's steps (renumbered again 2026-12-16, #u25; each:
  basic tests, code, checkers, commit; estimates): #S1 fixed button
  labels #u19-#u23 (25 min); #S2 `_diagrams/` move #s47, #s45a (20);
  #S3 dark palette, `NAME.dark.svg` #s33, #s35 (20); #S4 [Light
  Preview] [Dark Preview], box, CAD [Light Preview] #s34, #s36, #s46,
  #u17, `BOTH=1`, both full suites first (30); #S5 `<picture>`
  rewrite #s36, #s37 (30); #S6 Preview follows the desktop #s38 (15);
  #S7 missing diagram #s45c, #u24 (20); #S8 [Show in Page] #u16 (30);
  #S9 the user's GUI tour while Claude runs every mutation check in a
  scratch `git worktree` (45); #S10 tour fixes, survivors' cases, full
  suites, commit (30).

* Files (#s33, #s45a): a diagram's source is
  `_diagrams/NAME.diagram.toml` in the page's directory; its images,
  `NAME.svg` (light) and `NAME.dark.svg`, are written beside the page,
  so the user types only `![LABEL](NAME.svg)`.  Program directories
  start with `_` (#s45: names starting with a letter are the user's;
  `:` is refused on Windows); `easycadcam`'s renamed when that change
  is made.  A rule for the design rules page once #s45 is built.
* The editor (#s34, #s36): [SVG] becomes [Light Image] [Dark Image];
  a box "Dark image" per diagram (in its `.diagram.toml`), on at
  first when the desktop is dark, off when light; [Dark Image] always
  shown, greyed while the box is off.  The dark image is made from
  the drawing with a dark palette (#s35).
* Pages (#s36, #s37): with the box ticked, the pass after a save
  (#s30) rewrites each `![LABEL](NAME.svg)` linking it into
  `<picture>` (`<source media="(prefers-color-scheme: dark)"
  srcset="NAME.dark.svg">`, `<img alt="LABEL" src="NAME.svg">`);
  unticked, the file goes and the blocks turn back.  Only `alt=` is
  edited by hand.  The exception is written in `T.d~3` Details.md.
* The Preview (#s38) rewrites a `<picture>` block to the image of the
  desktop's scheme (`gui/theme.py` `dark()`), switching with it.
* #s45c: a page's image with no diagram shows red "No diagram NAME"
  and [New Diagram: NAME] in the Preview.  #s45b (rewriting links to
  `_diagrams/`) dropped.  #s39 (PyPI's `readme_renderer` and
  `<picture>`) is in `T.pr~6`.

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
