# LLM Agent Context Log

Made 2026-11-23 (#485-#505); squeezed 2026-12-18 19:25, before the
user's `/clear`.  The file before: `hg cat -r 2c52b8366a5f
TASKS/2_MCP_Interface/Context.md`; older history `git show
9b863cc:TASKS/7_MCP_Interface/Context.md`.  Issue numbers:
`TASKS/Issue_Counter.md`.

## Resume Here

* #S2-#S16 done 2026-12-18, unattended, each step committed and
  pushed (`git log cd901ee^..`).  Reviewed by the user the same day:
  #y24, #y25, #y27, #y31 accepted; #y28 the tutorial will be deleted
  anyway; #y30 deferred unless seen again.
* #y26 fixed (a second recording in a minute ends `_2.rec`); #y23 fixed
  (the open [Preferences] follows [Undo] and [Redo]).
* #w95 done (2026-12-18): chosen tabs get the halo and stay chosen when
  dropped (a selection copied into a tree still clears); a click on a
  row's empty space lets them go, recorded as `selection_clear`,
  `workspace_tabs_let_go`, `panel_tabs_let_go`, `editor_tabs_let_go`.
  Left, for the user:
  * #y32 a window's tabs fill their bar, leaving only a few pixels
    between them: there [✕] and Escape are what let everything go.
  * #y33 the one-open rows keep 24 pixels free at their end (`EMPTY`,
    `gui/mode_tabs.py`); in a drawing editor the rest of the line,
    right of the buttons always shown, does nothing.
* How it works, for the user: the guide's `building/recording.md`.  For
  tests: `ActingTest` (`gui/acting.py`).

## Round: MCP for Debugging (reopened 2026-12-18)

Why: the user's tour of the Workspace tab (`T.was~7`) could not be
debugged from its recording (#w92-#w99): no starting state, a no-op
click looks like a change, a circle click does not say chosen or let
go, a move does not say which tabs went, and the example served no
MCP.  Accurate recordings serve both debugging tours and tutorials.

Decided (the user, 2026-12-18):
* #y01 this task.  #y02 a step records what changed; the full state at
  start and end; at every input focus change (window, tab, panel,
  drawing editor) the states of the area left and the area entered.
* #y03 calls may change their arguments, no aliases (until released).
* #y04 long runs (every group of both parts) only at #S7, #S10 and
  #S16; else `affected`.
* #y14-#y17 below.  #w95 after this round (~40 min): a click on a tab
  row's empty space lets every chosen tab go; chosen tabs stay chosen
  after a drop and get the halo, as in the drawing editors.

Replanned 2026-12-18 19:20 (#y14-#y17): the whole Qt test rewrite
(#y14), in four sessions, each after a `/clear` (#y15); `easycadcam`,
paused, changed alongside for every interface change (#y16, the
user); tests that check no GUI action (drawing, files) change only
where they act on the GUI or read its state (#y17).

| Step | What | Hours |
|---|---|---|
| #S1 | Reopen; audit the recorded calls (done 19:12) | 0.5 |
| #S2 | `gui_state`: the whole GUI, or one area (window, tab, panel, editor); logic without Qt, `fast` tests | 1.2 |
| #S3 | The example serves MCP on the clone's port when run from a clone; `drive state` | 0.5 |
| #S4 | Recording format 4: full state at start and end, each step's change (no-ops marked), both areas' states at each focus change | 1.1 |
| #S5 | Calls name the state wanted (`*_tab_choose(name, on)`, moves name every tab), all four tab rows; every call returns what changed | 1.0 |
| #S6 | Replay checks each step, stopping at the first difference, shown with its area | 0.75 |
| #S7 | The example keeps its layout; long run 1 | 0.3 |
| #S8 | Test helpers (act through MCP, check `gui_state`, show differences); a line in `R.ltr`; two pilot modules | 1.0 |
| #S9 | LT tabs: `tab_bar`, `tab_looks`, `mode_tabs`, `panel_tabs`, `tabs_random_gui`, `tab_recording`, `workspace_tabs` (~2,600 lines) | 1.25 |
| #S10 | LT windows and tree: `window_*`, `gui_window`, `gui_layout`, `top_level`, `gui_tree`, `tree_*`, `layer_switches`, `source_choices`, `new_tree`, `example_*`, `run`, `gui_app` (~3,000); long run 2 | 1.3 |
| #S11 | LT pages, notes, messages: `doc_*`, `page_*`, `note_bar`, `notes_place`, `follow_pat`, `message_line`, `prompt`, `issue_*`, `views_gui`, small ones (~3,900) | 1.5 |
| #S12 | LT recording and editors: `recorded_*`, `gui_recorder`, `recorder`, `narration`, `tested_calls`, `diagram_editor`, `dimension*`, `letters_table`, the rest (~5,000) | 1.7 |
| #S13 | Shipped recordings to format 4 by replay; `test_recorded_everything` checks every step's change | 0.5 |
| #S14 | EZ GUI: `gui_window`, `gui_app`, `tab_bar`, `window_*`, tree, pages, panels, machines, catalogs, `mcp_audit`, `steps`, `play_tutorial` (~7,000) | 2.0 |
| #S15 | EZ editors and HMI: `outline_*`, `cad_choosing`, `assembly_*`, `attachments`, tool outlines, `hmi_*`, the rest (~9,400) | 2.0 |
| #S16 | Every group of both parts, mutation checks, a guide page on recording and replay, the shared note | 1.0 |
| | Total (17.6 h; 17.1 h left) | 17.6 |

### Logged while the user was away (2026-12-18 19:43 on; to review)

* #y23 a GUI bug: [Undo] of a preference writes the file back, but an
  open [Preferences] sub-tab still shows what was undone
  (`Window.editor_field`); its check left out of
  `test_workspace_tabs.test_preferences`.
* #y24 choice (#S6): a refused step now ends a replay, as a difference
  does (before, it went on).
* #y25 choice (#S6): widths, heights and scrolling are compared only
  when every window starts as large as it was recorded; a start that
  differs is told, and the replay goes on.
* #y26 a recording is named to the minute: a second run in the same
  minute overwrites the first's (`gui_recorder.NAME_FORMAT`).
* #y27 choice (#S9-#S15, from #y17): tests that already act by the
  exposed calls (`window_exposed.NAME()`, `exposed.call()`) keep them;
  those that acted by widgets or `Window` methods, or read the state
  from them, now use `ActingTest`.  Left as they were: tests of one
  widget with no window (no `gui_state` there), and those that must
  use the mouse or keys (recording a person, drags, typing).
* #y28 choice (#S13): the one shipped recording,
  `easycadcam/tests/steps/move_a_corner.steps.md`, is a tutorial, whose
  own format (2) already keeps and checks every step's state: left as
  it is.  No `.rec` is shipped.
* #y29 long run 1 (20:23, `5771f88`): `layeredtree` passes, 91%;
  `easycadcam` 76%, failing: `fast` `test_docs_html.test_up_to_date`
  (the frozen guide's `.html`, the user's, #w70); `qt` one test, from
  #S5, fixed at #S13; `solidcraft` could not start in a fresh clone
  (`.gitignore`'s `solidcraft` hid its `__init__.py`, now added; #q46
  remains).
* #y30 the same run: the `easycadcam` `qt` group crashed at exit, after
  its last test (`destroyQCoreApplication`); not in the 15:10 log.
  Not seen again in long runs 2 (20:39, `46d3894`) and 3 (21:13,
  `a23282c`): watched.  In both, `layeredtree` passes (91%) and
  `easycadcam` (87%) fails only the two known ones of #y29, the frozen
  guide and `solidcraft` (#q46); `lcnc` not run here.
* #y31 choice (#S16): putting a recording's layout in a scratch home
  could not be run at all (`python3 -m layeredtree.gui.gui_recorder`
  fails, no application named): now `python3 -m APPLICATION recording
  layout FILE HOME`.  `easycadcam`'s docs named `exposed.client`, which
  fails the same way: now `python3 -m easycadcam drive`.
* Mutation checks (#S16), what still survives is equivalent (dataclass
  flags, settling calls) or can not occur: `gui_states` 2 of 62,
  `replays` 7 of 77, `gui/state` 9 of 103, `acting` 5 of 18,
  `gui_recorder` 9 of 109, `recorded_actions` 0 of 31, `mode_tabs` 1 of
  7, `window_exposed` 2 of the 35 sampled (of 66).  Not checked:
  `editor_exposed`, `window.py`, `server.py`, `client.py`,
  `exposed.py`, the example's `__main__.py`.

Sessions: 1 = #S2-#S7 (4.85 h); 2 = #S8-#S11 (5.05 h); 3 =
#S12-#S14 (4.2 h); 4 = #S15-#S16 (3.0 h).  Long runs only at #S7,
#S10 and #S16 (#y04).

### #S1 Audit (2026-12-18 19:10)

47 recorded calls (`gui_recorder.Call`); 90 `@exposed` calls in
`gui/window_exposed.py`, 13 in `gui/editor_exposed.py`.  Gaps, each
for the step that closes it:

* #y06 (#S4, #S5) No outcome: every click call (`workspace_tab`,
  `panel_tab`, `editor_tab`, `tab_name`, `select`, `top_button`, ...)
  is recorded alike whether it changed anything or not (a click on
  the open one-open tab is no refusal, `OneOpen.click_problem()`).
* #y07 (#S5) Toggles with no target: `workspace_tab_choose`,
  `panel_tab_choose`, `editor_tab_choose`, `tab_select` (window
  tabs).  The switches already say `on` (`filter_switch`,
  `mark_switch`, `important_switch`, `preview_toggle`).
* #y08 (#S5) Moves that name one tab but take every chosen one:
  `workspace_tab_move`, `panel_tab_move`, `editor_tab_move`,
  `tab_drag`, `tab_to_desktop`.  (`node_to_tabs`, `node_to_desktop`
  take one node: fine.)
* #y09 (#S4) Relative calls whose result depends on the state before:
  `handle_drag` (`by`), `window_resize`, `editor_wheel`,
  `editor_view`, `gesture`: record the outcome too (widths, zoom,
  positions).
* #y10 (#S4) Not recorded at all: tree branches opened and closed
  (`Window.tree_opened()` only recounts), scrolling (tree, pages,
  panels), input focus changes, searches typed (#e47).  Wheel events
  are recorded only in drawing editors.
* #y11 (#S4, #S7) No starting state: a recording's `layout` is "" when
  layouts are not kept, and the example never keeps one
  (`App.keep_layout` set only by `easycadcam`'s `run.py`).
* #y12 (#S2) The state readers are scattered: `status()`, `tabs()`,
  `panel_state()` (`window_exposed.py`), `state(editor)`
  (`editor_exposed.py`, text).  `gui_state` gathers them; they
  become views of it.
* #y13 (#S6) Only `.steps.md` recordings (`exposed/steps.py`,
  `Player.mismatches()`) check an expected state per step, and only
  an editor's `state` text; `.rec` GUI recordings check nothing.
  One checker for both.  Only one `.steps.md` is shipped
  (`easycadcam/tests/steps/move_a_corner.steps.md`), no `.rec`.
* #y14 (answered: the whole rewrite, replanned above) #S8's size: 55 Qt modules in `layeredtree`
  (14,600 lines; 21 already call `window_exposed`), 57 in
  `easycadcam` (16,400): rewriting them all is ~9 hours, not 150
  minutes.  Recommended: #S8 makes the helpers and rewrites the
  modules that drive GUI actions (tabs, sub-tabs, windows, the
  tree's clicks, panels; ~15-20); the rest move over when next
  touched (`R.ltr`: fix it or delete it).  Else a third session.

## Decided Before (still in force)

* `@exposed.reads` / `.changes` functions (type hints and docstrings
  document them), three MCP tools `find`, `describe`, `call`, also
  called from `unittest`; gestures go through Qt (`QTest`); live
  objects by counted handles (#485-#488).  Nothing moves a real
  machine (#489).  Our own stdlib server (#492); one port per clone.
* A recording is the tutorial and the test; tests never need Claude
  (#517, #518).  Tutorials are `NAME.steps.md`, each step a `* `
  bullet with `<!-- do: CALL -->` (#520, #527); a step is one mouse
  operation (#545).  The whole GUI's runs are recorded too
  (`/tmp/APP_*.rec`, TOML, `gui/gui_recorder.py`).

## Where the Code Is

* `layeredtree/exposed/`: `exposed.py`, `server.py`, `qt_runner.py`,
  `handles.py`, `client.py`, `steps.py` (`Player`, `mismatches()`).
* `layeredtree/gui/`: `window_exposed.py` (the GUI's calls),
  `editor_exposed.py` (drawing editors), `gui_recorder.py` (`Call`,
  format 3), `recorded_actions.py` (the person's clicks as calls),
  `recorder.py`, `narration.py`, `tutorial.py`, `tutorial_mouse.py`;
  `layeredtree/tested_calls.py` writes `data/tested_calls.toml`.
* `easycadcam`: `program/gui/outline_exposed.py`, `shop_exposed.py`;
  `tests/steps/move_a_corner.steps.md`; `tests/qt/test_mcp_audit.py`.
* Driving: `python3 -m layeredtree.exposed.client start --gui --shown`,
  `call NAME key=value`, `stop`; the example takes `--mcp PORT`.  Use
  scratch copies (editors save every change); never `pkill -f` an
  editor; `ls` is aliased, use `\ls` in scripts.

## Open (older)

* #569 `find corner`; #571 two old recordings no longer load; #559
  more targets; #650 pseudo time; #539 `faster_whisper` types; later
  #542, #543, #546, #553-#556, #561, #501, #508, #514, #516; #715,
  #764 a stray machine-panel timer traceback.
