# Testing Rules

(Drafted by Claude, 2026-12-16, `T.ge~4` #u39, #u40, from `T.t~5`'s
Testing Policy, #q24-#q36, and #u39e-n; the user's to rewrite.)

How every application built on `layeredtree`, and `layeredtree`
itself, is tested.  This is the rules' only copy: `CLAUDE.md`
loads this page itself, and notes and comments call it `R.ltr`.

## Why

Refactors go on for a long time; good suites make them easier and
safer, and keep the code from rotting.  What prevents rot, in order:

* Suites that actually run: a group that can not run here is
  reported as not run, never silently skipped.
* Suites run regularly against changing dependencies.
* Tests that check behaviour: every new test is mutation-checked.
* Coverage, only as a proxy.  Each part's mark (`tests/
  coverage.toml`) is a ratchet: raised after a round, never lowered.

## What a Test Checks

* Every action in the GUI can also be done over MCP.  It is done
  through its MCP call and recorded as that call, so that any session
  can be replayed to find and fix a problem (and played as a
  tutorial).  An action with no recorded call is a bug, which a test
  finds.
* A GUI test names its targets semantically (a node's tree path, a
  button's label, a corner's name), never by pixels or widget
  internals.
* It checks what MCP reports, never screenshots.
* A GUI test is an `ActingTest` (`layeredtree/gui/acting.py`): it acts
  by MCP calls (`act()`), and checks what each changed and what the GUI
  then shows (`gui_state`), so that a failure shows the difference.
* Logic lives in modules without Qt, tested in the `fast` group; the
  Qt tests check only what needs Qt.
* Before refactoring a module below its part's mark, tests pinning
  what it does today come first.  When polishing the GUI breaks a
  test, fix it or delete it.

## Time

* No `sleep` in a test: timers are patched, and a test waits for an
  event, never for time.
* A hang guard: each test module's typical run time is kept per
  machine in the part's home; a module running over 5 times it (30
  seconds at least) is stopped, printing where it hung.  Modules much
  slower than usual are reported.
* A flaky test is a numbered issue, fixed or shown as not run; never
  retried until it passes.

## Running

* Every widget a test makes is deleted before the next test; one
  window per Qt test class, made once and reset between tests,
  only where a profile shows the window is the cost.
* The groups run in parallel, their coverage combined.
* During a step, only the tests covering the changed modules run;
  every group runs before a commit that changes shared behaviour or
  formats, and daily.
* Window sizes are varied only in the daily run.
* Every test run's output is kept in the part's `scratch/`, the
  newest few runs only, emptied by the daily run, so that a failure
  seen once can be read.
* Mutation checks are batched in one step at a round's end, in a
  scratch `git worktree`; a survivor gets a case, or the dead code
  goes.
