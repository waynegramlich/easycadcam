# LLM Agent Context Log

Made 2026-12-04 (Pending), from `T.d~8` #g10-#g19.  Issue numbers
are shared by every task; the next is in `TASKS/Issue_Counter.md`.

## Where It Came From

* `T.d~8`'s user path (its `Context.md`, "The user's path"): 1.
  first run, a click-through example mills a part, read only from
  the package; 2. exploring and private notes; 3. [Start My Shop];
  4. [Add Source].  This task serves stage 1, and teaches the rest.
* The user (#g10): a multi-tab tutorial in the outline editor's
  style is a heavy lift, and a newcomer should not have to learn
  tutorial controls first.  Then (#g10, later): drive a separate
  instance; undo/redo there; show the mouse and cursor as an
  overlay; merge with what exists (not yet tried by the user).

## The Design As Discussed (#g15-#g19)

* #g15: the user's GUI starts a second `easycadcam.run` (its own
  home and scratch copy of the shop, its own MCP port), which plays
  the tutorial on itself, the caption and buttons along its bottom.
  Closing its window ends the tutorial.
* #g16: [Backward] = that instance's [Undo]; if a step is not
  restored exactly, restart and replay to the step before (slower,
  always right), which also exposes an Undo bug (`T.d~8` #g11:
  Undo/Redo must work every time).
* #g17: `gui/tutorial_mouse.py`'s `Pointer` and `MouseFigure` (now
  only over the outline editor's view, fed by `MouseWatcher`) move up
  to one overlay per window: a see-through widget over the window,
  ignoring the mouse (Qt's `WA_TransparentForMouseEvents`).  Wayland
  forbids moving the real cursor, so a drawn one is the only way.
  Each MCP call must say where on the screen it acts (a button's
  center, a tree row, a tab); calls that use `button.click()` rather
  than `QTest` mouse events need that added.
* #g18: the whole GUI's runs are already recorded
  (`/tmp/easycadcam_*.rec`, TOML, `gui/gui_recorder.py`,
  `gui/recorded_actions.py`); a recorded run plus captions is a
  tutorial, and replays headless as a test (`T.mi~7`'s aim).
* #g19: start from the outline tutorial's pieces
  (`gui/tutorial.py`, `gui/narration.py`, `gui/tutorial_mouse.py`,
  `exposed/steps.py`'s `Player`), generalized, not replaced; the
  outline tutorial becomes one tutorial among others.  The first-run
  example: forward only, [Next] alone, a fresh scratch copy each run.

## Open

* `T.d~8` #g13: showing "a part being milled" from a fresh PyPI
  install, with no SolidCraft or LinuxCNC: a. a pure-Python path
  plot (`easycadcam/plot.py` draws paths to HTML; recommended first),
  b. the full machine when installed, c. a recorded run (goes
  stale).  #g14: whether stage 1 must be in the first PyPI release.
* Tutorial recordings today: `NAME.steps.md` (`T.mi~7`: steps as
  `* ` bullets with `<!-- do: CALL -->`) versus the GUI's `.rec`
  TOML; pick one form.
* `T.d~8` #c52, #c75, #c76: tutorial pages carry a box saying the
  GUI plays them, and [▶ Play] beside the page.
