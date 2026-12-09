# LLM Agent Context Log

Made 2026-11-24 from `T.og~6.9` (closed); squeezed again 2026-12-02
(history in `hg` and `git`: `git show
9b863cc:TASKS/6.10_GUI_Cleanup/Context.md`).  Issue numbers are
shared by every task; the next is in `TASKS/Issue_Counter.md`.

## Done (#S1-#S6, 2026-11-24)

* All four checkers clean over `easycadcam/` and `tests/`; every
  suppression fixed or given its reason; `pylint -j 4` misses
  `duplicate-code`, so check it with `-j 1`.  ruff's defaults
  include `BLE`, `TRY`, `SIM`.
* #S1: `lcnc/probe_batch.py` gone; shared `plot.py` steps,
  `geometry.draw_segments()`, `scraftpybind.connect_cli()`,
  `outline_cuts.cut_pieces()`.
* #S2: the HMI uses `gui/prompt.py` (#613: `prompt.UNATTENDED` for
  headless runs); `hmi/lcnc_hmi.py` renamed `hmi/machine_panel.py`
  (#614).
* #S3: dead `run.py` flags gone (`--lcnc-port`, `--design`, #621,
  #685); flags are for Claude only (#607).
* #S4 (#586, #684): every panel's content is in inner tabs, the bar
  always shown ([Fields] or the panel's own, [Outline], [Pages],
  [Machines], [Guide]; now [Page] and [Edit] too, `T.d~8`).
* #S5 (#637): `gui/outline_editor.py` split: the letters table in
  `gui/outline_letters.py`.
* #S6 (#686): tests grouped by what they need: `tests/fast`, `qt`,
  `solidcraft`, `lcnc` (`python3 -m unittest tests.GROUP.test_NAME`).

## Left

* #622: sort widget tests from MCP recordings (`tests/recordings/`)
  and the end-to-end suite; #650 (pseudo time) moved to `T.mi~7`.
* #619: other large modules (`window.py`, `views.py`) split where
  it helps.
* Deferred: #635 documents (`T.d~8`, #616-#618); #623 prompts at the
  exact part, and [Pages] with a real PDF (until more tools use the
  catalog).

## Order (#634, #680)

This task, then `T.toasl~6.8` #S1, then `T.sa~6.11`, then
`T.toasl~6.8` #S2 on.
