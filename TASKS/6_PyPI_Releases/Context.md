# LLM Agent Context Log

Opened 2026-12-15 for the top directory's clean out and the daily
release check (#s75-#s91, moved here from `T.ge~4`).  Issue numbers:
`TASKS/Issue_Counter.md`.  Decisions: `Details.md`; why:
`History.md`.  Squeezed 2026-12-15 17:50 (first time): the file
before, with #S3c-#S4 told step by step and the audit's found items,
is `hg cat -r 9420b1fc5eed TASKS/6_PyPI_Releases/Context.md`.

## Resume Here (2026-12-15 17:50)

* Done and pushed: #S1 `cae4f2b`, #S2 `c2265c5` (the audit), #S3a
  `60db99e`, #S3b `28bbf3f`, #S3c `d99ef86`, #S4 `1db7af4` (what each
  built: its commit message).
* Next: #S6 (#S5 done: the suites as known, `layeredtree` 91%,
  `easycadcam` 86%).  The user gives each chunk of steps a time limit (wall
  clock by `date`); a `git pull --rebase`, commit and push between
  steps, the transcript script after each commit.
* Waiting on the user: #u04 (the Split Project Rules redraft,
  `Split_Project_Rules_Draft.md` beside this file, replaces
  `../aicontexts/rule_sources/Split_Project_Rules.md` once approved,
  then `aic` refreshes `R.spr`); #u02 (below).
* The `easycadcam` clone is still paused; `SHARED_NOTES.md` tells it
  what #S3c-#S4 changed (rerun `setup_clone.sh` for its `.mcp.json`).

## The Steps Left

* #S5 built (2026-12-15 18:40-19:00, #s79, #s83, #s89c, #s89f, #s95,
  #u05): the top `pyproject.toml` (`layeredtree`, its version from
  `layeredtree/version.py`, the script `layeredtree` =
  `example.__main__:console`, the checkers' settings);
  `easycadcam/pyproject.toml` declares `layeredtree` and holds its
  checkers' settings (`mypy_path` its own top first, then `..`);
  `mypy.ini`, `.pylintrc`, both `ruff.toml` gone; 26 pre-existing
  import orders in `easycadcam` fixed (`test_release.py` keeps its
  order: `isort: skip_file`); the example's identity names
  `layeredtree/guide/README.md` its front page, so the top
  `README.md` is made from it; `layeredtree/tested_calls.py` writes
  the shipped `data/tested_calls.toml`, kept current by
  `tests/qt/test_tested_calls.py`, read by `easycadcam`'s
  `test_mcp_audit` (#u05); both release dry runs ready (`--worktree`).
  `packages.py` already read its own pins (#s89a done).  #s27 found
  done (the example's `.html` committed).
* #S6 (#s89d-e, #s98), about 2.5-3 h: the daily release check (`uv
  build`, `uvx twine check`, a fresh venv, a `git archive` `.zip`,
  `.pyz`, the wheel just built served by `--find-links`),
  `--generate-zipapp`; `CLAUDE.md`'s daily run line.
* #S7 (#s80, #u06), about 45 min: delete `demo.ngc`,
  `sim_positions.txt`; the Shars files to `untracked/`;
  `README.md.old` out of git; `post-commit` also cleans
  `easycadcam/build/` and deletes files before empty directories (its
  `find -delete` warns); #u06 pylint R0801, duplicate code between
  `tests/qt/test_diagram_editor.py` and `test_message_line.py`
  (pre-existing; a shared helper in `tests/qt_app.py`).
* #S8 (#s86, approved), about 30 min: `gh repo rename layeredtree`
  (confirm with the user right before), the URLs (the front page's
  link to `layeredtree`'s guide too), both clones' remotes; a note in
  `SHARED_NOTES.md`.

## How to Run Here

* Each part from its own top, its checkers' settings in its
  `pyproject.toml` (#S5): plain `ruff check`, `ruff format`, `mypy`,
  `pylint`; tests `python3 -m unittest tests.GROUP...`.
* Both suites ~10 min (`python3 -m layeredtree.example coverage` at
  the top, `python3 -m easycadcam coverage` in `easycadcam/`), in the
  background, before a `BOTH=1` commit that changes shared code.
* Mutation script: `/tmp/claude_scratch/mut.py TEST[,TEST2] FILE OLD
  NEW` (rewrite it if gone); never while a suite runs.  `ruff --fix`
  re-sorts imports: `tests/__init__.py` and the package's
  `__init__.py` keep their order (`isort: skip_file`).
* Known in the suites: `layeredtree` 91%, every group passes;
  `easycadcam` 86%, `lcnc` not run, `solidcraft` 8 failures and 77
  errors (#q46), 11 `qt` skips (#u02).

## Open Issues

* #u02: 11 `qt` tests (`test_catalog_pdf`, `test_gui_catalogs`) skip,
  "pdfplumber or pypdfium2 missing": `pdfplumber` was never fetched
  into this cache, and the tests only look whether it imports.  Not
  caused here; to raise with the user.
* #s97 (agreed): no real `easycadcam` release before the split; its
  dry run builds from a scratch repository of `easycadcam/` alone.
* #u07 (#S5): the checkers keep the 3.11 floor (`target-version`,
  `python_version`) though both parts need 3.13 (the design rules'
  Running): with 3.13, ruff's `UP` rules ask for the new type
  parameter syntax (PEP 695) in about 20 places, and
  `overrides.py`'s 3.11 shim goes.  To raise with the user (a small
  refactor of its own).
* #s96 built in #S3b (`docs_html` once per part, each writing only
  trees inside its top); whether the example's trees' `.html` are
  committed (`T.ge~4` #s27) to check in #S5.
* `~/.claude_transcripts/` is a git repository (no remote); new
  transcripts are not committed by themselves.
