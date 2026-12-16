# LLM Agent Context Log

Opened 2026-12-15 for the top directory's clean out and the daily
release check (#s75-#s91, moved here from `T.ge~4`).  Issue numbers:
`TASKS/Issue_Counter.md`.  Decisions: `Details.md`; why:
`History.md`.  Squeezed 2026-12-15 20:50 (third time): the file
before is `hg cat -r 2dc6c7717660 TASKS/6_PyPI_Releases/Context.md`
(#S5, #u02, #u07 in full); before that `9420b1fc5eed`.

## Resume Here (2026-12-15 22:00, before the user's `/clear`)

* Done and pushed: #S1-#S8, #u14, #u15 (what each built: its
  commit's message; the last is `5465612`).
* Next (the user's): #u12 at tomorrow's daily run, the first proving
  `layeredtree` alone (#u15) and the `venv` path on a fresh wheel:
  when both parts' release checks pass on every path, write
  `Summary.md` and close this task.  Then #u13: back to `T.ge~4`
  (#s46, #s47, #s50 wait on the user).
* The user gives each chunk of steps a time limit (wall clock by
  `date`); a `git pull --rebase`, commit and push between steps, the
  transcript script after each commit.
* The `easycadcam` clone is still paused (its remote already set to
  the renamed repository); `SHARED_NOTES.md` tells it what changed.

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

* #S7 done 2026-12-15 21:19-21:25 (its commit's message says what):
  the leftovers gone or in `untracked/` (the Shars files in
  `untracked/shars/`), the top `.gitignore`'s stale entries dropped;
  `post-commit` cleans both parts' `build/`, `*.egg-info/` and
  `scratch/` (files, then empty directories); #u06 pylint clean
  (`tests/qt_app.scratch_top()`, `App.package_layers()`); #u02 every
  package pinned by digest with its whole dependency closure
  (resolved by `uv pip compile --universal --python-version 3.13`,
  digests by `layeredtree.packages.pins()` under the example's
  identity).
* #S8 done 2026-12-15 21:33-21:36: the repository renamed
  `waynegramlich/layeredtree`; both clones' remotes; `layeredtree`'s
  `[project.urls]`, the front page's link to its guide; told in
  `SHARED_NOTES.md`.  The release dry run's links name it.

* #u14 (2026-12-15 21:39): `layeredtree`'s `fast` and `qt` pass in
  a clone with `easycadcam/` deleted, 90% as with it.  #u15: the
  release check (and the release) copy a part without its guests
  (`release.guests()`: directories below it with a `pyproject.toml`
  of their own), so the daily run proves `layeredtree` alone.
  Its first run found the `venv` path testing a stale wheel (`uv`'s
  cache keeps an older build of the same version): `--no-cache`.
  #u12 (close after a passing daily run), #u13 (then `T.ge~4`).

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

* #u11 (agreed 2026-12-15): `easycadcam`'s own GitHub URLs (its
  `pyproject.toml`, its guide's `git clone`, the example shop's
  `#:schema` lines) name its future repository; left as they are
  (GitHub redirects the old name until the split).
* #s97 (agreed): no real `easycadcam` release before the split; its
  dry run builds from a scratch repository of `easycadcam/` alone.
* `~/.claude_transcripts/` is a git repository (no remote); new
  transcripts are not committed by themselves.
