# 8 Documentation

(Draft by Claude, 2026-11-24, from the user's #651; the user's to
revise.)

The documents are put off until the code is much further along
(#635); this task holds them, and reminders are added to its
`Context.md` as they come up.

* `README.md` and `scraftcam/gui/README.md` describe the one GUI
  (#616, #617); stale program names (#618).
* `SHOP_DIR/README.md`, generated, indexes the shop (#464).
* `Tool_Models.md` comes from the outline files (`T.tfo~6.5`).
* Tutorials made from recordings (`T.mi~7` #544, #564).
* An operator document for a machine run (`T.parj~5`).

## Requirements

(Drafted by Claude, 2026-12-02, from the user's answers #c42-#c78,
#a70-#a74; the user's to revise.  The design choices behind them
are in `Context.md`.)

### Readers

* The same documents are read in four places: the GUI's viewer;
  GitHub (the `.md` files); any browser on Linux, Windows or macOS
  (the generated `.html`, no plugin needed, from `file://` too); and
  PyPI (the front page only).
* PyPI's front page reads on its own: its links and images are
  absolute, to that release's tag on GitHub (#c77).
* A browser that can not open hidden directories (snap Firefox)
  still works: the GUI's [Open in Browser] copies the `.html` to a
  visible directory first (#c78).

### Releases on PyPI

(Agreed 2026-12-02, #d01.)

* A release is one tagged git commit, built and uploaded unchanged:
  nothing is added, rewritten or generated at upload time.
* The package is a carefully filtered subset of that commit, chosen
  by `pyproject.toml` (itself in the commit): the code, the example
  shop, the schemas and `docs/`, whose `.md` and committed `.html`
  go in byte for byte.  Task notes, tests and catalog files stay on
  GitHub only.
* The only files added are the build's own bookkeeping, as in every
  Python package (`METADATA`, `WHEEL`, `RECORD`,
  `entry_points.txt`, `top_level.txt`).
* The front page is a short top-level `README.md`, committed like
  any other file and uploaded as it is: GitHub and PyPI show the
  same text.  Its links (and any images) are absolute, to that
  release's tag (#c77), set by the release's own commit.
  `docs/README.md` stays the Guide's root, with relative links.

### Sources

* The `.md` files are the only ones written by hand.  Each `.html`
  is generated beside its `.md` (`markdown-it-py`) and committed;
  both ship in the package (#c56-#c58).
* A `pre-commit` hook kept in the repository regenerates the `.html`,
  and a test (run by CI too) fails when one is out of date (#c59).
* CommonMark plus tables only; images are our own `.svg`; HTML
  comments are the only HTML (#c71); headings anchored by GitHub's
  rule.  No symbolic links (#c45).
* File names are lower case with `_`; only `README.md` and
  `SUMMARY.md` have capitals (#a73).

### Structure and Navigation

* `docs/` mirrors the tree we ship: the Guide, the kinds and the
  structure above them.  A kind's page lives once, at the example
  shop's relative place (`docs/shop/tools/drills/README.md`) (#c48,
  #c49).
* Order is alphabetical, directories before files, unless a
  directory's `_order.toml` names some first (#c69, #c72); the GUI's
  tree uses the same rule (#c70).
* `SUMMARY.md` is generated from the directories, never edited; page
  titles come from each page's first heading (#c66).
* Each directory's `README.md` has a generated table of contents
  near its front, between `<!-- Auto generated table of contents
  starts here. -->` and the matching "ends here" comment: two levels,
  each directory as "Tools (3 sections, 12 pages)" (#c67, #c68,
  #c73).
* Each `.html` has [Home] [Up] [Prev] [Next] and its path, top and
  bottom (#c47).
* The generator reruns when a page or an `_order.toml` is added,
  changed, removed or renamed; editor files (`*~`, `#*#`) are
  skipped (#a70).

### Every Node Documented

* Every tree node we ship has its page from the first start; after
  that, the user's own nodes are up to them (#c48).
* The tree shows one document icon per node: three lines when the
  page is written, a red "?" when it is not; a badge shows a closed
  lock (ours, read only) or an open lock (the user's) (#c61).
* A page generated from the software (fields, letters, drawing)
  counts as not yet written until hand-written text is added above
  it (#c44).

### The User's Own Pages

* Shipped pages are read only.  A user copies a page into their own
  shop with its kind's template, a complete copy whose update state
  is shown like any copy's (#c60, #c62).
* An item may have its own page beside its `.toml`, its kind's page
  linked at its top.  Clicking a red "?" makes the page from a
  template (the item's `description`, its `notes` copied once, the
  kind's fields) and opens it for editing (#c42, #c43, #c74).
* Documenting must be really, really easy.  Pages are edited in the
  user's own editor (Emacs, Vim and VS Code supported), else in a
  plain built-in [Edit] tab; the editor is asked for once, from
  `$VISUAL`/`$EDITOR` and what is installed, and kept in
  `~/.scraftcam/` (#c63, #c64).
* The GUI regenerates a shop's out-of-date `.html` at startup (#c65).

### Tutorials and Machines

* The GUI may do more than the other readers (play tutorials, show
  live machines, search), but every page reads sensibly without it.
* Readers must know that the GUI plays tutorials step by step: a box
  at the top of every tutorial page says so; kind pages and tables of
  contents link to their tutorials, generated from the kinds each
  tutorial declares; the GUI has [▶ Play] (#c52, #c75, #c76).
