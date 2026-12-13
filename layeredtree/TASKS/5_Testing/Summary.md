# Summary of `T.t` Testing

Made 2026-12-13 to hold the test coverage plan, then closed at the
user's request until it is taken up (reopen with `aic t open T.t`
from `layeredtree/`; its `Context.md` has everything).  Decided:
`coverage.py` only, `trace` dropped (#o57; `coverage_from_trace.py`
to be removed or replaced by a `coverage.py` script).  The long term
plan: `layeredtree`'s own tests cover 42% of it, all suites 91%, so
the generic GUI tests are to be rewritten on `layeredtree.example`,
least covered first (`gui/window.py`, `gui/views.py`,
`gui/window_exposed.py`, `gui/app.py`), `easycadcam` keeping tests
of its hooks and subclasses.  Not done, still open: #o53 the table
editor's tests in no suite group; #o54 subprocesses unseen; #o55
code never run; #o56 always measure with the full suites.

Tags: `T.ge~4`, `T.t~5`.
