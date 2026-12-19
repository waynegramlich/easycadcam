# LLM Agent Context Log

Made 2026-11-23 (#485-#505); squeezed 2026-12-18 late evening, before
the user's `/clear`.  The file before, with the round's plan, its audit
(#y06-#y14) and what was logged: `hg cat -r c9020d80ca96
TASKS/2_MCP_Interface/Context.md`; older history `git show
9b863cc:TASKS/7_MCP_Interface/Context.md`.  Issue numbers:
`TASKS/Issue_Counter.md`.

## Resume Here

* Nothing is half done.  The round "MCP for Debugging" (#S1-#S16, `git
  log cd901ee^..`) is done and reviewed by the user; so are #y23, #y26
  and #w95 (`45a87b5`).  The user was too tired for the rest, and puts
  it off to the next day.
* For the user, at the next GUI tour (recorded, so that it can be
  debugged):
  * #y32 a window's tabs fill their bar, leaving a few pixels between
    them to click: there [✕] and Escape let everything go.  Claude
    recommends leaving it.
  * #y33 the one-open rows keep 24 pixels free at their end (`EMPTY`,
    `gui/mode_tabs.py`); in a drawing editor the rest of the line,
    right of the buttons always shown, does nothing.  Claude recommends
    leaving it.
  * #w72 and #w79 (`T.was~7`): the names [Add Tree] and [Add Source],
    and their place on [Sources].
  * The wording Claude added to the design rules (Tabs: chosen tabs).
  * Then whether this task can be closed ("Done When", `Details.md`).
* Watched: #y30 `easycadcam`'s `qt` group crashed once at exit, after
  its last test; deferred by the user unless seen again.
* #y28: the shipped tutorial `move_a_corner.steps.md` will be deleted
  anyway (the user).
* Not done: mutation checks of `45a87b5` (#y23, #y26, #w95), and of
  `editor_exposed`, `window.py`, `server.py`, `client.py`, `exposed.py`
  and half of `window_exposed.py`.  Known failures: the frozen guide's
  `.html` (#w70, the user's) and `solidcraft` (#q46).

## Decided in the Round (still in force)

* A recording (format 4) keeps the full state at start and end, each
  step's change, and both areas' states at each focus change (#y02);
  `replay` stops at the first difference or refused step (#y24);
  widths, heights and scrolling are compared only when every window
  starts as large as recorded (#y25).
* Calls name the state wanted (`on`), moves name every tab; they may
  change their arguments, no aliases, until released (#y03).
* Every group of both parts runs only now and then; else `affected`
  (#y04).  `easycadcam`, paused, is changed alongside (#y16).
* Tests that act on the GUI are `ActingTest`s; those that already used
  the exposed calls, of one widget with no window, or that must use the
  mouse or keys stay as they are (#y17, #y27).
* How it works, for the user: the guide's `building/recording.md`.  An
  application's commands run only through it: `python3 -m APPLICATION
  drive|recording|...` (#y31).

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
  format 4), `recorded_actions.py` (the person's clicks as calls),
  `recorder.py`, `narration.py`, `tutorial.py`, `tutorial_mouse.py`;
  `layeredtree/tested_calls.py` writes `data/tested_calls.toml`.
* `easycadcam`: `program/gui/outline_exposed.py`, `shop_exposed.py`;
  `tests/steps/move_a_corner.steps.md`; `tests/qt/test_mcp_audit.py`.
* Driving: `python3 -m layeredtree.example --mcp PORT --wait`, then
  `python3 -m layeredtree.example drive call NAME key=value --port
  PORT` (first `start home=DIR`).  Use
  scratch copies (editors save every change); never `pkill -f` an
  editor; `ls` is aliased, use `\ls` in scripts.

## Open (older)

* #569 `find corner`; #571 two old recordings no longer load; #559
  more targets; #650 pseudo time; #539 `faster_whisper` types; later
  #542, #543, #546, #553-#556, #561, #501, #508, #514, #516; #715,
  #764 a stray machine-panel timer traceback.
