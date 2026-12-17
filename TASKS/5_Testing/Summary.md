# Summary of `T.t` Testing

Made 2026-12-13 to raise `layeredtree`'s own coverage, which was 42%
of it.  Reached 2026-12-16: `layeredtree`'s own suites cover 91%
(mark 90), `easycadcam`'s 87% (mark 71).  Built: `python3 -m
APPLICATION coverage` over every group, the table editor's included
(`coverage_run.py`); the hang guard (`hang_guard.py`); `affected`;
both parts' `release_check`; the daily run (`CLAUDE.md`).  The
policy became the rule `R.ltr`.  Closed 2026-12-16 by the user,
moving on to documentation; the daily run goes on, its result noted
in `Context.md` ("Last daily run"), read there though closed.

Left open (in `Context.md`): #u56 Qt modules 3-6x slower in their
whole group (#S30, #S32 planned); #q49, #o70 flaky; #q46 the
`solidcraft` group fails (`easycadcam`'s); #q48 its mark to ~85;
#q37-#q42, #q47, #q06, #q30.  Reopen with `aic t open T.t`.

Tags: `T.ge~4`, `T.g~1`, `T.pr~6`.
