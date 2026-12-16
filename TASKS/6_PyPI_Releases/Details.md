# 6 PyPI Releases

(Draft by Claude, 2026-12-15, at the user's request (#s39); widened
the same day to the top directory's clean out and the daily release
check (#s75-#s91); the user's to revise.  The discussion behind each
decision: `History.md` beside this file.)

Make this repository `layeredtree`'s home, ready to release, with
`easycadcam` a guest shaped like the repository it will split into,
so that the split is a copy (`git filter-repo --subdirectory-filter
easycadcam/`), not another refactor.  Stop guessing whether a release
works: prove it every day.

## Decided

* The top directory serves the `layeredtree` release, as if
  `easycadcam/` were gone (#s75, #s79): `layeredtree/` (the package,
  only what ships), `pyproject.toml` (`name = "layeredtree"`, its own
  `layeredtree/version.py`, the checkers' settings folded in, #s83),
  `README.md` (generated from `layeredtree/guide/README.md`, #s79b),
  `LICENSE`, `CLAUDE.md` (#s84), `TASKS/`, `ISSUES/` (moved up, the
  Split Project Rules redrafted, #s76), `RULES/`, `tests/` (out of
  the package, #s77), `git_hooks/`, `layeredtree.py` (#s89f), the dot
  files.
* `easycadcam/` is shaped like its own repository's top (#s88):
  `easycadcam/easycadcam/` the package, `tests/`, `TASKS/`, `ISSUES/`,
  `README.md`, `pyproject.toml`, `easycadcam.py`; run from there,
  with the same commands as after the split.
* `easycadcam` uses `layeredtree` only as an outside customer: a
  dependency, not bundled; only what is in `layeredtree`'s wheel; its
  own frozen guide (#s89, #s90).
* Running (#s89, the design rules' Running section): `python3
  NAME.py` from an unpacked GitHub `.zip`, `--generate-zipapp`,
  `pip install`; everything beyond the standard library fetched from
  PyPI by the program, `layeredtree` itself by a small bootstrap in
  `easycadcam` (#s89b); each part its own `pins.toml` (#s89a); no
  dev venv (#s91).
* `easycadcam` writes nothing into the directory it runs from (#s85).
* Leftovers (#s80): `demo.ngc`, `sim_positions.txt` deleted; the Shars
  catalog files to `untracked/`; `README.md.old` out of git.
* GitHub (#s86): the repository renamed `layeredtree` (approved, done
  once every blocking issue is discussed), its URLs changed in the
  tree and both clones' remotes; at the split, a new `easycadcam`
  repository (not a GitHub fork) gets `easycadcam`'s history.  The
  `documents` workflow runs only when asked, its error fixed (#s87).

## The Daily Release Check

Part of the first test run of the day (`T.t~5`): build both parts'
sdists and wheels (`uv build`), `twine check` them, install them into
a fresh virtual environment, unpack a `git archive` `.zip` and run it
with plain `python3`, generate and run each `.pyz`, and run the `fast`
and offscreen `qt` groups against each.  No upload; test.pypi.org
only when the user asks.

## Issues Collected

* #s39: whether PyPI's `readme_renderer` keeps `<picture>`,
  `<source>` (dark images, #s33-#s38) on the front page.
* #k81: `layeredtree` on PyPI (deferred: no PyPI for now).

## Done When

* The top holds only what the `layeredtree` release needs, and
  `easycadcam/` only what its own repository will.
* The daily release check passes for both parts on all paths.
* The repository is named `layeredtree` on GitHub, and no workflow
  sends mail on a push.
