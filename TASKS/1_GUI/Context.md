# LLM Agent Context Log

Reopened 2026-12-16 (#u63) as `layeredtree`'s GUI task, when
`T.ge~4` closed; squeezed then (fifteenth time).  The files before:
this one's, last squeezed 2026-12-09, `hg cat -r f8e18dacafec
TASKS/1_GUI/Context.md` (and the older ones it names); `T.ge~4`'s,
with every step of 2026-12-10 to 2026-12-16, `hg cat -r f8e18dacafec
TASKS/4_Geometry_Editor/Context.md`.  Issue numbers: this side's
counter, `TASKS/Issue_Counter.md`.  Steps are #Sn, new each round.

## Resume Here (2026-12-16)

* Everything is committed and pushed.  Full suites at `bd2b349`:
  `layeredtree` 91%, all pass; `easycadcam` 87%, `solidcraft`
  failing (#q46), `lcnc` not run.
* Moved to `T.t~5` on closing `T.ge~4`: #u56 (Qt modules slower in
  their whole group; its steps #S30, #S32), the flaky #q49 and #o70.
* Next, the user's to choose: #S27 the user's tour; the open items
  below.

## Open

From `T.ge~4` (2026-12-16):

* #j67 the GUI exits unseen (found exited three times on 2026-12-14).
* #o74 a long label hides its issue mark in a narrow tree.
* #m98 the Keep rule for whole layers.
* #s69 whether more of the editors' decisions belong in `R.ldr`.
* The tour items of 2026-12-13 not yet seen by the user: the
  Preview's bar, links, Back/Forward, [Edit], the renamed buttons
  (#o58-#o63).
* #u53 the `affected` failure itself, not seen again (watch the kept
  logs, `scratch/affected/logs/`); #u49 watched, never failed again.
* Pre-existing pylint: `layeredtree/gui/window.py:578` R0912.
* `easycadcam`'s, in the shared note (#u60): #m76 CAD labels and
  arrows, #m77 and #m82 views turning features on and off, #q70 the
  letters table under the drawing.

From this task's notes of 2026-12-09 (not checked since; the
details are in `f8e18dacafec`): #k75 "(2 new)" on every example item;
#k48 the Important count always in a label, its switch removed
(agreed, ~15 min); #S4/#m12 Designs as a view; #k69 overriding a
shipped view in place; #k49 hits in hidden nodes; #k71 the Views
text; #k82/#j89 the `App`/`Panel` redesign (the user's); #h19 a
stray `ValueError` from `copying.item_state()`; #j87 one Qt
segmentation fault; #j74 `gui.fields`.

## The Split

* `layeredtree` never imports an application
  (`test_split_boundary`); `identity.py` (`Identity`, `use()`,
  `current()`), `application.py` (`Application`, the hooks, each with
  a generic default); `easycadcam`'s `EasycadcamApplication`.  The
  hooks' design: `Split_Hooks.md` beside this file; the module
  inventory of the split, history: `Split_Inventory.md`.
* An interface change pauses the `easycadcam` clone and is committed
  to both parts at once (`R.spr`, `BOTH=1 git commit`).

## The Drawing Editors (built in `T.ge~4`, 2026-12-10 to 12-16)

* `GeometryEditor` (`layeredtree/gui/geometry_editor.py`, with
  `GeometryView`); `DiagramEditor`; `easycadcam`'s `CADEditor`
  (`easycadcam/easycadcam/program/gui/outline_editor.py`, with
  `OutlineView`).  Tabs, modes, choosing, binding, halos and messages
  are the design rules (`R.ldr`).
* Entered from the page bar's [Edit: Diagram] (or [Edit: Mechdraw]);
  read top down: mode tabs, the open mode's controls, one message
  line, the drawing.  Order and last mode kept per user and editor
  kind (#q63, #q73).  The CAD editor's row: [Drawing] [SVG] [Most
  Common] [Draw] [View] (#q79); the diagram editor's: [SVG] [Most
  Common] [Draw] [Ink] [Fill] [View] [Letters].  Undo, Redo, Delete,
  Fit on the tab line (#q68).
* Binding (#q86-#q99, #s03-#s08): an edge anchor is its two corners
  and how far along (a shared edge belongs to neither); `locate()`
  reaches `REACH_PIXELS` (6); a shape's parent is its own `on`
  (since diagram 1.3, outline 7.2).  A case not foreseen in what stretches
  (#q93 A): a numbered issue, a failing test first.
* Light and dark: a diagram's source is `_diagrams/NAME.diagram.toml`
  beside its page; `NAME.svg` and `NAME.dark.svg` beside the page,
  shown by a `<picture>` block.  Tabs [Light Preview] [Dark Preview]
  (look only), [Show in Page] (#u16); the CAD editor's [Light
  Preview] (#u17).  #s39 (`<picture>` on PyPI) is `T.pr~6`'s.
* Presses in a drawing editor are recorded as `gesture` steps, in
  tutorials too; a one-open tab's circle and drag as
  `editor_tab_choose`/`_move`, `panel_tab_choose`/`_move`; editors
  write only a real change (#u51).

## Where Things Are

* No Qt: `layeredtree/tabs.py`, `tab_policy.py`, `kept_tabs.py`,
  `filters.py`, `schema.py`, `geometry_file.py`, `drawing/anchors.py`,
  `drawing/bindings.py`, `drawing/values.py`, `drawing/spots.py`.
* Qt: `layeredtree/gui/window.py` (`Window`), `gui/views.py`
  (`Panel`, `TreeView`), `gui/tree.py`, `gui/tree_preview.py`,
  `gui/tab_bar.py`, `gui/mode_tabs.py`, `gui/panel_tabs.py`,
  `gui/message_line.py`, `gui/geometry_editor.py`; MCP:
  `gui/window_exposed.py`, `gui/editor_exposed.py`.
* Tests: `tests/qt/test_diagram_editor.py`, `test_tab_bar.py`;
  `tests/fast/test_bindings.py`, `test_diagram_file.py`;
  `easycadcam/tests/qt/test_outline_editor.py`,
  `test_cad_choosing.py`.  The tests' frozen guide: `tests/guide/`
  (only property tests read the real one; a page outside it that a
  test reads says "Used by the NAME test suite.", #s49).  Before a
  commit touching a guide, run the tests that read guides (#s43).

## How Claude Works Here

* Dogfooding (2026-12-14): the user writes `layeredtree`'s docs in
  the GUI.  Bring the GUI up and say nothing about where things are;
  finding them is part of the test.  Tours on the user's screen:
  `python3 -m layeredtree.example drive start --gui --shown`.
* The user gives a chunk of steps and a time limit (wall clock by
  `date`); a commit and push after each step (`git pull --rebase`
  first), the transcript script after each commit; this file brought
  up to date at the round's end and before a `/clear`.
* Every bug found gets a test that reproduces it first, seen
  failing, then the fix.  During a step only `affected` runs
  (`python3 -m layeredtree.example affected`, and `python3 -m
  easycadcam affected` in `easycadcam/`); both parts' full suites
  (`coverage`, ~10 min, in the background) before a commit that
  changes shared behaviour or formats; mutation checks batched at
  the round's end (`R.ltr`; the how is in `T.t~5`'s Mind).
* No test puts a window on the user's screen.  Questions are
  numbered, with the real range of answers; GUI choices ranked by
  clarity.  No memory files of Claude's own: a lasting rule goes to
  a rule or a `Context.md`.
* Drafting scripts in the scratchpad and applying them is fast; a
  `ruff format` run reflows code, so re-read before patching again.
