# LLM Agent Context Log

Opened 2026-12-15 for the top directory's clean out and the daily
release check (#s75-#s91, moved here from `T.ge~4`).  Issue numbers:
`TASKS/Issue_Counter.md`.  Decisions: `Details.md`; why:
`History.md`.

## Resume Here (2026-12-15 17:15, before the user's `/clear`)

* The user's chunk: #S3 in 5.5 hours, from 16:20 to 21:50 (wall
  clock by `date`); a `git pull --rebase`, commit and push between
  steps, the transcript script after each commit.
* Done and pushed: #S1 (`cae4f2b`), #S2 (`c2265c5`, The Audit
  below), #S3a (`60db99e`), #S3b (this commit; what it built:
  `git show --stat HEAD` and its message).  #u03: the move's `hg`
  checkpoint grew `.hg/store` 3.4 MB (moved files stored anew);
  the user said commit, taken as the growth intended.
* #S3c done (2026-12-15 17:20, #s85): `sim_linuxcnc --out`
  defaults to `~/.easycadcam/sim_positions.txt`; `show_demo`'s logs
  go to `~/.easycadcam/show/`, `install_linuxcnc`'s downloads to
  `~/.easycadcam/linuxcnc/` (spelled out: it runs alone, Windows'
  Python too); `TestHeadlessProgram` runs in a scratch directory
  with a scratch `demo.ngc` and checks nothing else is written there
  (mutation-checked).  `demo.py` prints to stdout (the user's `>`
  chooses the file): unchanged.  The old `~/.cache/scraftlinuxcnc/`
  and `~/.cache/easycadcam/` are left alone (downloads are fetched
  again).
* The user's chunk now: #S3c and #S4, 3 hours from 17:15 (to 20:15).
* #S4 (2026-12-15 17:20-17:45, #s76, #s77, #s99), not yet
  committed: `layeredtree/tests`, `TASKS`, `ISSUES` moved to the top
  (`tests.` imports, `parents[N]` one less, `test_doc_images` reads
  the frozen guide, `coverage_run.tests_of(top)` without fallback);
  `CLAUDE.md` and the open items' live paths; `.mcp.json` untracked,
  written by `setup_clone.sh` (new `test_setup_clone`), this clone's
  `settings.local.json` enables `layeredtree`; `side_guard.sh` gives
  the top `README.md` to `layeredtree`; `easycadcam/.claude/agents/`.
  The Split Project Rules redraft for the user:
  `Split_Project_Rules_Draft.md` beside this file (to replace
  `../aicontexts/rule_sources/Split_Project_Rules.md` once
  approved, #u04).  The suites: `layeredtree` all groups pass,
  91%; `easycadcam` 86%, `qt` passes once `test_mcp_audit` found
  `layeredtree`'s moved tests (#u05), `solidcraft` (#q46) and `lcnc`
  as before.  Pre-existing: pylint R0801 between
  `tests/qt/test_diagram_editor.py` and `test_message_line.py`.
* Then #S4-#S8 as below; Left for #S4/#S5 is in #S3b's notes.
* Run `easycadcam` from `easycadcam/` (tests `tests.GROUP...`;
  `mypy`: `MYPYPATH=.:.. mypy --config-file ../mypy.ini --strict`,
  `.` first, else the top's `tests` shadows `easycadcam`'s (#s95);
  `pylint`: `PYTHONPATH=.. pylint --rcfile ../.pylintrc`); both
  suites ~10 min (`python3 -m layeredtree.example coverage` at the
  top, `python3 -m easycadcam coverage` in `easycadcam/`), before a
  `BOTH=1` commit only.  The mutation script is
  `/tmp/claude_scratch/mut.py TEST[,TEST2] FILE OLD NEW` (rewrite it
  if gone).  `ruff --fix` re-sorts imports: `tests/__init__.py` and
  the package's `__init__.py` keep their order (`isort: skip_file`).
* Known in the suites: `layeredtree` 91%; `easycadcam` 86%, `lcnc`
  not run, `solidcraft` 8 failures and 77 errors (#q46), 11 `qt`
  skips (#u02); a segfault at the `qt` group's exit, after `OK`,
  once, run alone with `-X faulthandler` (not in the suite runs).

## The Steps

* #S1-#S3c done (above); #S4 built and tested, to commit.
* #S4 (#s76, #s77): `TASKS/`, `ISSUES/` to the top; `tests/` to the
  top (`coverage_run.tests_of()`'s fallback goes); the Split Project
  Rules redrafted for the user; `CLAUDE.md`; #s99 (`.mcp.json`).
* #S5 (#s79, #s83, #s89c, #s89f): both `pyproject.toml`s (the top
  `layeredtree`'s, checkers folded in per part; `easycadcam`'s
  declaring `layeredtree`), `layeredtree/version.py`, the top
  `README.md` from the guide's, both release dry runs.
* #S6 (#s89d-e, #s98): the daily release check (`uv build`, `uvx
  twine check`, fresh venv, `git archive` zip, `.pyz`,
  `$LAYEREDTREE_WHEELS`), `--generate-zipapp`; `CLAUDE.md`'s daily
  run line.
* #S7 (#s80): delete `demo.ngc`, `sim_positions.txt`; the Shars
  files to `untracked/`; `README.md.old` out of git.
* #S8 (#s86, approved): `gh repo rename layeredtree`, the URLs (the
  front page's link to `layeredtree`'s guide too), both clones'
  remotes; a note in `SHARED_NOTES.md`.
* `~/.claude_transcripts/` is a git repository (no remote); new
  transcripts are not committed by themselves.

## The Audit (#S2, 2026-12-15)

Issues raised to the user, each with Claude's pick; every pick
approved by the user, 2026-12-15 16:20:

* #s93 `Identity.project` means both the part's top and the
  checkout's (`.clone.toml`, `.state/`, `release.scratch_copy()`'s
  `git clone`, `editable_in_checkout`).  After #S3 `easycadcam`'s is
  `easycadcam/`: its GUI loses the clone's port and state, its
  release dry run fails.  Pick: a new `Identity.checkout`, found by
  walking up to `.git`; `project` stays the part's top.
* #s94 Paths in a part's files count from that part's own top: the
  77 files inside `easycadcam/` naming `easycadcam/program/...` stay
  right unchanged; only top files (`CLAUDE.md`, `.gitignore`, hooks,
  workflows) say `easycadcam/easycadcam/`.  Old notes stay as history.
* #s95 Two top-level packages named `tests` (the top's and
  `easycadcam/tests/`): fine apart, but one `mypy`/`pylint` run over
  both sees a duplicate module.  Pick: checkers run per part from its
  top with its own config (with #s83); `coverage_run.groups()` reads
  `project / "tests"`.
* #s96 The `pre-commit` hook runs one `python3 -m easycadcam
  docs_html` for both parts (it writes `layeredtree`'s guide too, as
  `gui_guide`).  Pick: one run per part, `easycadcam`'s skipping trees
  outside its top; the example's trees get their `.html` committed
  like the example shop's, closing #s27.
* #s97 Tags (`vX.Y.Z`) and the front page's absolute links
  (`raw/vX.Y.Z/PATH`) collide while both parts share a repository.
  Pick: no real `easycadcam` release before the split; its dry run
  builds from a scratch repository made of `easycadcam/` alone (a
  rehearsal of the split).
* #s98 `layeredtree` is not on PyPI (#k81 deferred), yet #s89b's last
  fallback and the daily check's venv and `.zip` paths for
  `easycadcam` need it.  Pick: the daily check serves the wheel just
  built (`pip --find-links`, the bootstrap pointed at it); PyPI or
  test.pypi only when the user says.
* #s99 `.mcp.json` is tracked, names `easycadcam` at port 8765 (the
  other clone's); this clone serves 8766, so the server never
  connects here.  Pick: `setup_clone.sh` writes an untracked
  `.mcp.json` named by side, at the clone's port; `easycadcam/` gets
  its own `.claude/` (`step-worker` names `easycadcam`).
* #u01 The table editor's `1_Table_Editor` (tag `te`, suspended)
  becomes `easycadcam/TASKS/9_Table_Editor`, keeping its tag; its
  collection's `AI_Contexts_Rules.md` and `Startup.md` go.

Found, done within the steps, no decision needed:

* #S3: `easycadcam/__main__.py:51` puts the top on `sys.path` (the
  bootstrap goes there); about 12 tests count `parents[3]` to the top
  (use one `TOP` in `tests/__init__.py`); `.gitignore`'s two
  `easycadcam/` paths; `probe_linuxcnc.yml`; the frozen guide read
  through `layeredtree.__file__` (#s90).
* #S4: `side_guard.sh` lets the `easycadcam` side change the top
  `README.md` (to drop: it becomes `layeredtree`'s, #s79b);
  `CLAUDE.md`'s "`~/.easycadcam/` holds all we write" (the example
  writes `~/.tree_example/`); `aic` works with `TASKS/`, `ISSUES/`
  and `RULES/` side by side (tried in a scratch copy).
* #S5: `mypy.ini`, `.pylintrc`, `packages.py`'s docstring name
  `~/.easycadcam/packages/`; `layeredtree/data/pins.toml` exists
  already (#s89a half done: `packages.py` still reads the
  application's).
* `post-commit`: also clean `easycadcam/build/`; its `find -delete`
  warns on directories holding newer files (delete files, then empty
  directories).
* #u04 (#S4): the Split Project Rules redraft
  (`Split_Project_Rules_Draft.md`) waits for the user's approval
  before it replaces the rule's source in `aicontexts`.
* #u05 (#S4): `easycadcam`'s `test_mcp_audit` searches
  `layeredtree`'s own tests (found beside `layeredtree`'s package,
  in the checkout) for each call's name; after the split they are
  not there (not in the wheel).  Before the split: the audit counts
  only `easycadcam`'s tests and the calls it exposes, or
  `layeredtree` ships a list of the calls its tests cover.
* #u02 (found in #S3a's run): 11 `qt` tests (`test_catalog_pdf`,
  `test_gui_catalogs`) skip, "pdfplumber or pypdfium2 missing":
  `pdfplumber` was never fetched into this cache, and the tests only
  look whether it imports.  Not caused here; to raise with the user.
