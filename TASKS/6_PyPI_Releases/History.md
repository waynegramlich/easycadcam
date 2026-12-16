# History of `T.pr~6`

(Written by Claude, 2026-12-15, at the user's request, so that the
discussion behind `Details.md` is never squeezed out.  Not loaded at
startup.  The session's every word: `~/.claude_transcripts/
2026-12-15_13:44_layeredtree.md`.)

## 2026-12-15: Cleaning Out the Top Directory (#s75-#s91)

The user: clean up the top directory; refactor `layeredtree/`'s
contents into it; leave `easycadcam/` alone (later lifted: it is
paused, so anything it needs may be done to it).  The long term plan
is to split `easycadcam` off; until then it is the only real customer
and stays in this tree.

**#s75, the package needs its own directory.**  `import layeredtree`
finds a directory named `layeredtree` (with `__init__.py`) inside a
directory on `sys.path`; so the package can not be the repository's
top itself.  Moving the code up would have made `easycadcam/` part of
the `layeredtree` package, the base holding the application.  The
user had never seen a package's name repeated as a subdirectory:
almost every project has it (`django/django/`, `numpy/numpy/`, or
`src/requests/`); an installed package shows only the inner directory
(in `site-packages/`).  The outer one holds what does not ship
(`pyproject.toml`, `README.md`, tests, notes, CI); a wheel takes only
the inner.  Only a one-module project (`six.py`) sits at the top
alone.  So the task became emptying the top of all but what the
release needs.

**#s76** `TASKS/`, `ISSUES/` up beside `RULES/` (agreed).  **#s78**
the guide and the example stay in the package: package data the GUI
reads.  **#s80** the leftovers (agreed).  **#s81** dot files,
`git_hooks/`, `.github/` stay: git, GitHub and Claude Code read them
only at the top.  **#s82** the launchers dropped (agreed), then
brought back by #s89f.  **#s83** `ruff.toml`, `mypy.ini`, `.pylintrc`
folded into `pyproject.toml` (agreed).  **#s84** `CLAUDE.md` stays at
the top rather than `.claude/CLAUDE.md` (agreed).

**#s79, oriented to the `layeredtree` release.**  Claude first said
`pyproject.toml`, `README.md`, `LICENSE` stay `easycadcam`'s (the
only thing published, bundling `layeredtree`).  The user: keep the
tree oriented to releasing `layeredtree`; assume `easycadcam` gone by
then.  So the top's `pyproject.toml` becomes `layeredtree`'s, and
`easycadcam`'s packaging lives inside `easycadcam/` (#s88).

**#s86, GitHub.**  The repository is public (4 stars, no issues),
named `easycadcam`.  Claude: rename it `layeredtree` now (GitHub
redirects old URLs); at the split, not a GitHub fork (a fork stays
tied to its parent, and an application is not a variant of its
framework; Claude believes GitHub refuses a fork into the owner's own
account, not checked), but a new empty `easycadcam` repository given
`easycadcam`'s history (`git filter-repo`).  Once a new repository
takes the old name the redirects stop, so every URL in the tree and
both clones' remotes are changed at the rename.  The user approved
the rename, to be done once every blocking issue is discussed.

**#s87, the mails.**  Every push ran the `documents` workflow, and
all of the last 30 runs failed (`RuntimeError: The application is
already 'easycadcam'.`), against the testing policy's #q32a (never on
push).  The user: fix it.

**#s77, tests out of the package; the daily release check.**  The
user wanted to stop guessing what a release for PyPI or test.pypi.org
needs, checked once a day.  Claude: the useful check installs the
built wheel into a fresh virtual environment and runs the suites
against it, which catches package data left out and code reading the
checkout; that works only with the tests outside the package (else
they ship, or import the checkout's `layeredtree/`, hiding the
installed one).  So `tests/` moves to the top (the usual layout).
Tools: `uv build`, `uvx twine check` (its `readme_renderer` also
answers #s39).  The check fits this task, which takes over the
cleanup's issues from `T.ge~4`.  The user agreed.

**#s88-#s91, no second refactor at the split.**  The user: when
`easycadcam` splits off, no other major refactor.  Claude: shape
`easycadcam/` now as its future repository's top (#s88:
`easycadcam/easycadcam/` the package, its own `tests/`, `pyproject.
toml`; #s88b the table editor's own `TASKS/` and `tests/`, Claude's
pick to fold them into `easycadcam`'s; #s88c run from `easycadcam/`;
#s88d `easycadcam.tests.` becomes `tests.`; #s88e one `BOTH=1`
commit, before the rest).  The user: get it over with sooner rather
than later.  #s89: `easycadcam` uses `layeredtree` as a dependency,
not bundled (agreed); #s90 its own frozen guide, and only what is in
`layeredtree`'s wheel; #s91 a dev venv or not.

**#s89, Running.**  The user wants both parts to run from GitHub's
`.zip`, unpacked, with `python3 NAME.py`, the program fetching from
PyPI what it needs.  Claude: `layeredtree`'s zip works already
(`packages.require()`, standard library only); `easycadcam`'s alone,
after the split, lacks `layeredtree`, and the fetcher lives in
`layeredtree`: so a small bootstrap in `easycadcam` (#s89b: an
importable `layeredtree`, else the checkout's sibling, else the
pinned wheel from PyPI); `layeredtree` its own `pins.toml` (#s89a,
today `packages.py` reads the application's); `easycadcam`'s
`pyproject.toml` declares `layeredtree` for `pip` users (#s89c); the
daily check covers every path (#s89d).  No dev venv, then (#s91).
The launchers come back (#s89f).

**#s89e, the zipapp.**  GitHub's `.zip` is not a zipapp (its files
are inside `NAME-main/`).  The user: never preclude one;
`--generate-zipapp` on the unpacked `.zip` does all the work, with
the standard library's `zipapp`.  The user's fear: a dependency that
is not pure Python.  Claude: a zipapp can not load compiled
extensions anyway; PySide6 and `ctranslate2` are fetched per platform
at run time into `~/.NAME/packages/`, never bundled, so the zipapp
stays pure Python and runs anywhere; our own code is pure Python
today (no `.c`, `.so`).  The danger is a dependency bundled or
installed instead of fetched, or our own code growing a compiled
part; the rule forbids both.  The cost: in a `.pyz` the shipped trees
are not directories, so they are copied out to `~/.NAME/` once per
version.

**#s89g, the rule.**  The user wanted it visible at every startup:
the design rules' new Running section (`R.ldr`), pre-approved by the
user.
