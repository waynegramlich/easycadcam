# Summary of `T.pr` PyPI Releases

The top directory now serves the `layeredtree` release as if
`easycadcam/` were gone (its package, `tests/`, `TASKS/`, `ISSUES/`,
`pyproject.toml`, generated front page, `layeredtree.py`), and
`easycadcam/` is shaped like its own future repository's top, run
from there, using `layeredtree` only as an outside customer (a
bootstrap fetches it).  Each part runs with plain `python3 NAME.py`
from an unpacked `.zip`, as a `.pyz` (`--generate-zipapp=FILE`), or
`pip install`ed; everything beyond the standard library is fetched
from PyPI, pinned by digest, into the part's home.  The daily
release check (`release_check`: wheel and sdist, `twine check`, a
fresh venv, GitHub's `.zip`, the `.pyz`, each running `fast` and
`qt`) proves it, leaving out a part's guests so `layeredtree` is
proven alone.  The repository is `waynegramlich/layeredtree`; the
`documents` workflow runs only when asked.  Closed 2026-12-16 (#u12)
after the first daily run where both parts passed on every path.

Left open: #s39 (`<picture>` on PyPI's front page), #k81 (no PyPI
upload for now), #u11 (`easycadcam`'s URLs name its future
repository), #s97 (no `easycadcam` release before the split).

Tags: `T.ge~4`, `T.t~5`.
