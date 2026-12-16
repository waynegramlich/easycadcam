# LLM Agent Context Log

Opened 2026-12-15 for the top directory's clean out and the daily
release check (#s75-#s91, moved here from `T.ge~4`).  Issue numbers:
`layeredtree/TASKS/Issue_Counter.md`.  Decisions: `Details.md`; why:
`History.md`.

## Resume Here (2026-12-15, before the user's `/clear`)

* Every blocking issue is discussed and answered (`Details.md`, the
  why in `History.md`); the design rules' Running section is in
  `R.ldr`.  Committed and pushed.
* The user said: go do the coding.  The steps, agreed in order, each a
  `git pull --rebase`, commit and push (`BOTH=1` where both parts
  change, both full suites green first):
  * #S1 (#s87), done 2026-12-15: `documents.yml` `workflow_dispatch`
    only; the error came from both parts' tests in one process (and
    two modules moved to `layeredtree`): one step per part now.  Not
    yet run on GitHub (only when the user asks).
  * #S2, done 2026-12-15: the audit (rule 6); its issues, #s93-#u01,
    in The Audit below, all picks approved.
  * #S3, in chunks: #S3a done 2026-12-15 16:35 (#s93
    `Identity.checkout()`, `release.part_copy()`; #s89a pins: the
    application's table, else `layeredtree`'s own); #S3b the move;
    #S3c no writes into the current directory (#s85).
  * #S3 (#s88, #s89a-b, #s90, #s85): `easycadcam/easycadcam/` the
    package; `easycadcam/tests/` (`easycadcam.tests.` becomes
    `tests.`; the table editor's tests in `tests/table_editor/`, its
    `TASKS/` a child item of `easycadcam/TASKS/`); the bootstrap;
    `layeredtree/data/pins.toml` beside `easycadcam`'s; its own
    frozen guide; `easycadcam/easycadcam.py`; no writes into the
    current directory (demo `--output`, `sim_positions.txt`,
    `show_demo`'s `~/.cache`, a test).  Run from `easycadcam/`.
  * #S4 (#s76, #s77): `TASKS/`, `ISSUES/` to the top; `tests/` to the
    top; the Split Project Rules redrafted for the user; `CLAUDE.md`.
  * #S5 (#s79, #s83, #s89c, #s89f): both `pyproject.toml`s (the top
    `layeredtree`'s, checkers folded in; `easycadcam`'s declaring
    `layeredtree`), `layeredtree/version.py`, the top `README.md`
    generated from the guide's, `layeredtree.py` starting the
    example, both release dry runs.
  * #S6 (#s89d-e): the daily release check (`uv build`, `uvx twine
    check`, fresh venv, `git archive` zip, `.pyz`), `--generate-
    zipapp` with the shipped trees copied out; `CLAUDE.md`'s daily
    run line.
  * #S7 (#s80): delete `demo.ngc`, `sim_positions.txt`; the Shars
    files to `untracked/`; `README.md.old` out of git.
  * #S8 (#s86, approved): `gh repo rename layeredtree`, the URLs in
    the tree, both clones' remotes, the description; a note in
    `SHARED_NOTES.md`.
* `~/.claude_transcripts/` is a git repository (no remote), first
  commit `8b04b36`; new transcripts are not committed by themselves.
* Seen: `python3 -m layeredtree.example docs_html` writes `.html` into
  the example's trees (#s27); regenerate a guide page's `.html` some
  other way (the `pre-commit` hook) and check `git status`.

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
* #u02 (found in #S3a's run): 11 `qt` tests (`test_catalog_pdf`,
  `test_gui_catalogs`) skip, "pdfplumber or pypdfium2 missing":
  `pdfplumber` was never fetched into this cache, and the tests only
  look whether it imports.  Not caused here; to raise with the user.
