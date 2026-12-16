# LLM Agent Context Log

Opened 2026-12-15 for the top directory's clean out and the daily
release check (#s75-#s91, moved here from `T.ge~4`).  Issue numbers:
`TASKS/Issue_Counter.md`.  Decisions: `Details.md`; why:
`History.md`.  Squeezed 2026-12-15 20:50 (third time): the file
before is `hg cat -r 2dc6c7717660 TASKS/6_PyPI_Releases/Context.md`
(#S5, #u02, #u07 in full); before that `9420b1fc5eed`.

## Resume Here (2026-12-15 20:50, before the user's `/clear`)

* Done and pushed: #S1-#S6 (what each built: its commit's message;
  #S6 is the commit after `9a6df44`).
* Next: #S7, then #S8.  The user gives each chunk of steps a time
  limit (wall clock by `date`); a `git pull --rebase`, commit and
  push between steps, the transcript script after each commit.
* The `easycadcam` clone is still paused; `SHARED_NOTES.md` tells it
  what changed for it.
* Nothing waits on the user.

## The Release Check (#S6, built 2026-12-15)

* `python3 -m layeredtree.example release_check` at the top,
  `python3 -m easycadcam release_check` in `easycadcam/` (`--worktree`
  for uncommitted work, `--groups G,...`; ~10 and ~15 min): the part
  as its own repository, `uv build`, `uvx twine check`, the base's
  wheel too for an application; then `venv`, `zip`, `pyz`, each
  running `fast` and `qt` offscreen.  Files in `~/.NAME/release_check/`
  (outside any repository: a tree inside one hid a bug).  Part of the
  daily run (`CLAUDE.md`).
* Tests of an install run from the part copied without its package
  and launcher; `tests.INSTALLED`, `tests.PACKAGE` (both sides) and
  `tests.EXAMPLE_EDITABLE` (`easycadcam`: the example shop is
  editable only with the untracked `.allow_edits`) keep tests reading
  the package they import, never the checkout's files.
* `--generate-zipapp=FILE` (#u08; `layeredtree/zipapps.py`; a command
  word may carry `=VALUE`, `commands.word()`): the `.pyz` copies its
  package once per content digest into `~/.NAME/zipapp/DIGEST16/`.
* Flaky once: `test_tab_bar.LeastWidthTest.test_least_width` ("That
  window is closed", the `venv` path; passed alone), like #q49.

## The Steps Left

* #S7 (#s80, #u06, #u02), about 1 h: delete `demo.ngc`,
  `sim_positions.txt`; the Shars files to `untracked/`;
  `README.md.old` out of git; `post-commit` also cleans
  `easycadcam/build/` and deletes files before empty directories (its
  `find -delete` warns); #u06 pylint R0801 between
  `tests/qt/test_diagram_editor.py` and `test_message_line.py` (a
  shared helper in `tests/qt_app.py`), and the pre-existing
  `gui/recorded_actions.py` R0916, `drawing/geometry.py` W0621
  (`left`) and `gui/app.py` R0914 (`App` method near line 1314);
  #u02 `pdfplumber`'s pin (`easycadcam/data/pins.toml`, today
  `"pdfplumber>=0.11" = []`) given an exact version and SHA-256
  digests (`python3 -m layeredtree.packages pdfplumber==X.Y ...`, run
  under an application's identity); `coverage` and `readme_renderer`
  in `layeredtree/data/pins.toml` likewise.
* #S8 (#s86, approved), about 30 min: `gh repo rename layeredtree`
  (confirm with the user right before), the URLs (both
  `pyproject.toml`s' `[project.urls]`, the front page's link to
  `layeredtree`'s guide), both clones' remotes; a note in
  `SHARED_NOTES.md`.

## How to Run Here

* Each part from its own top, its checkers' settings in its
  `pyproject.toml`: plain `ruff check`, `ruff format`, `mypy`,
  `pylint`; tests `python3 -m unittest tests.GROUP...`.  Python 3.13
  syntax (#u07), but `easycadcam`'s generated `scraftpybind.py` (3.11,
  ruff's `per-file-target-version`).  A `type` alias is not its value
  at run time: `get_args(ALIAS.__value__)`.
* Both suites ~10 min (`python3 -m layeredtree.example coverage` at
  the top, `python3 -m easycadcam coverage` in `easycadcam/`), in the
  background, before a `BOTH=1` commit that changes shared code; the
  release checks too when packaging or paths change.
* Release dry runs: `python3 -m layeredtree.example release 0.1.0
  --dry-run --worktree` at the top, `python3 -m easycadcam release
  ...` in `easycadcam/`.  `python3 -m layeredtree.tested_calls`
  remakes `layeredtree`'s shipped list of tested calls (#u05).
* Mutation script: `/tmp/claude_scratch/mut.py TEST[,TEST2] FILE OLD
  NEW` (rewrite it if gone: replace once, `python3 -B -m unittest`,
  120 s timeout, restore in `finally`); set `QT_QPA_PLATFORM=offscreen`
  for Qt tests; check `git status` for strays after.  `ruff --fix`
  re-sorts imports: files that must keep their order say `# isort:
  skip_file`.
* A guide page changed: `python3 -m layeredtree.example docs_html
  layeredtree/guide`; the design rules page's copy: `echo y | aic r
  refresh R.ldr`.
* Known in the suites: `layeredtree` 91%, every group passes;
  `easycadcam` 86%, `lcnc` not run, `solidcraft` 8 failures and 77
  errors (#q46).

## Open Issues

* #s97 (agreed): no real `easycadcam` release before the split; its
  dry run builds from a scratch repository of `easycadcam/` alone.
* `~/.claude_transcripts/` is a git repository (no remote); new
  transcripts are not committed by themselves.
