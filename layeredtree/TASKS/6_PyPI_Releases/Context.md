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
  * #S1 (#s87): `documents.yml` `workflow_dispatch` only; fix its
    `RuntimeError: The application is already 'easycadcam'.`
  * #S2: the audit (rule 6): every path string into what moves
    (`CLAUDE.md`, `git_hooks/side_guard.sh`, `identity`, `docs_html`,
    the guides' maps, tests, `coverage.toml`, workflows,
    `.gitattributes`' comment); surprises go to the user as numbered
    issues before any file moves.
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
* Also waiting on the user: the transcripts' repository
  (`~/.claude_transcripts/`, `git init` done, all staged, no remote):
  its first commit grew `.git/` 3.0 MB, over the 2 MB rule, so it was
  undone; commit once the user says the growth is intended.
* Seen: `python3 -m layeredtree.example docs_html` writes `.html` into
  the example's trees (#s27); regenerate a guide page's `.html` some
  other way (the `pre-commit` hook) and check `git status`.
