# 6.12 Tutorials Across the Whole GUI

(Draft by Claude, 2026-12-04, from the user's discussion in `T.d~8`
#g10-#g19; the user's to revise.)

The tutorial player, today built for the outline editor (narration,
[Backward]/[Forward]/[Pause], the drawn mouse and pointer), is
generalized across the whole program, so that any part of the GUI
can be taught by showing it.

* A tutorial runs in a second `scraftcam` in a window of its own, on
  a scratch copy in its own directory, driven over MCP: it can not
  touch the user's shop or notes, and a crash leaves the user's GUI
  up.
* Each step is one GUI action with a caption; the program does it
  and the user watches.  A drawn pointer glides to where each action
  happens, and a drawn mouse lights its buttons and wheel, over every
  window.
* [Backward] is that instance's own [Undo]; failing that, start over
  and replay to the step before.
* Tutorials are made by doing: a recorded run of the GUI, with
  captions added, is the tutorial, and it replays without a screen
  as a test.
* The first one is the first-run example: a part being milled, with
  only [Next] to press (stage 1 of the user's path, `T.d~8`).

## Done When

* The outline tutorial and the first-run example both play this way,
  and each replays as a test.
