# Summary of `T.gc` GUI Cleanup

Done 2026-11-24 (#S1-#S6): the old programs' leftovers went (the
HMI uses `gui/prompt.py`, `lcnc_hmi.py` became `machine_panel.py`,
dead `run.py` flags removed), every panel's content in inner tabs,
the outline editor split, tests grouped by what they need, and all
four checkers clean over the package.  Closed 2026-12-15 (#s68, to
trim the startup context) with these left, not lost: #622 widget
tests sorted from MCP recordings; #619 `window.py`, `views.py` split
where it helps; #623 prompts at the exact part; the documents
(#616-#618) are `T.d~3`'s.  Details in `Context.md`.

Tags: `T.d~3`, `T.t~5`, `T.g~1`.
