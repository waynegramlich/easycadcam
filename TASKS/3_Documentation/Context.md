# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-16 21:15 (eighteenth time),
its Resume Here again 2026-12-18 19:25.  The file before this squeeze:
`hg cat -r 215c189ad437 TASKS/3_Documentation/Context.md`; before
that `980c92a06ce4` (as `layeredtree/TASKS/...`), `12bb631f8427`,
`dbfc13bdfe2c`, `97b5c90644c3`, `d0ef7792cef0`, `af9c02742479`.
Issue numbers: this side's counter, `TASKS/Issue_Counter.md`.  How
Claude works here: `T.g~1`'s `Context.md` (closed, still read),
How Claude Works Here; the rules `R.ldr2`, `R.ltr`.

## Resume Here: Links Between Sources (2026-12-19)

* The user's round #S1-#S9 (agreed 2026-12-19, commits `f57b52b` to
  the end of the day's): a page writes `[views](/LT/using/views.md)`;
  `LT` is named in its source's `SOURCE.toml` (`url`, `[neighbors]`,
  format 1.2).  Short in one's files, the published address in git (a
  git filter).  [Open in Browser] opens the page on a port of the GUI
  (EZ 8770, the example 8771, else any free one).  The rules: `R.ldr2`,
  "Links Between Sources"; for writers: the guide's `trees.md`.
* Where the code is: `neighbor_links.py` (the two forms, no identity),
  `neighbor_pages.py` (where a link leads here), `doc_server.py` (the
  port; `show()` from `App.serve_sources()`), `link_filter.py` (the
  filter, `check`, `shorten`), `doc_check.broken()`,
  `gui/doc_viewer.py` (`here()`, `BrowseButton`).  `doc_browser.py` is
  gone.
* Decided by the user: the GUI's port (#y34), no full addresses written
  by hand, reading in a browser only while the GUI runs.  Chosen by
  Claude, to be confirmed: `/LT/` is the top of the guide, so EZ's
  front page links to the guide's first page, not to "What are layered
  trees?" (#y36, #y37); notes are never served (#y38); a fixed port
  (#y40); no `serve_docs` command (#y41).  Replaced by what was built:
  #y35, #y42-#y48.
* Open:
  * #y49 are the committed `.html` files still needed?  Their only use
    is now reading without the GUI; Claude recommends dropping them
    (and #w70 with them).
  * At the split, `easycadcam`'s own repository has no `layeredtree/`
    at its top: its filter must be run another way (`python3 -m
    easycadcam ...`).
  * Copies made by the old button in `~/easycadcam/pages/` and
    `~/tree_example/pages/` are no longer used; the user may delete
    them.

## Before That (squeezed 2026-12-18 19:25)

* Done since the last squeeze (the file before: `hg cat -r
  2c52b8366a5f TASKS/3_Documentation/Context.md`; the commits say
  each step):
  * Front pages: each part's package `README.md`, copied to the top
    and, in a release, to `PYPI.md` (#u65-#u84); `docs-before-cleanup`
    tags the state before; the hand-written pages saved in
    `untracked/saved_docs/2026-12-16/`.
  * `[contents]` in a collection's `SCHEMA.toml` (`schema.Contents`:
    `enable`, `missing_only`, `nag_unlinked`, `nag_missing_readme`,
    `nag_stub`), one-level fences, nags (`layeredtree/nags.py`, Other
    issues), on in both guides (#u82, #u85-#u99).  Overriding it
    further down: not yet.
  * One copy of the design, documentation and testing rules, the
    guide's `building/*_rules.md`, loaded by `CLAUDE.md` (#w06-#w08);
    at the split `easycadcam`'s `CLAUDE.md` must load them from
    `layeredtree`'s guide.
  * Hover text on the message line (`gui/hover_text.py`, #w01-#w05).
  * The terms workspace and source (#w10-#w64, `T.was~7`); the
    documentation rules' "Workspaces and Sources" (#w89).
* The user's to mend: the nags `check_sources` reports in
  `layeredtree`'s guide (pages to link).
* Terms, the user's: a *nag* is about the table of contents; *hover
  text* is what shows when the pointer is parked on something.

## Open, Not Checked Since 2026-12-09

* #u64: this task's `Details.md` is out of date (its rules are now
  `R.ldr2`; "One Tree and the Switches" still describes the mixing
  #j45 removed): the user's to revise.
* #j70 a page's `.svg` drawings not shown in the Preview (likely
  fixed by the light and dark diagrams: check, then close); #j71 a
  node's `README.md` takes precedence over its `.toml` everywhere.
* #i96 two shops' templates differ on a copy (refused; Claude
  recommended the destination's when every letter exists there).
* #i71 Important's and Other's children are issue files, not
  pointers; #i72 an unticked layer lacks its issue summary; #i73
  tabs from an unticked layer not greyed; #i74 no panel for a
  followed notes layer; #i75 Preview's tick only via the saved
  layout; #i29 spelling; #i30 a reload's check ~0.2 s; #h87, #h88; a
  surviving mutation in `TreeView.open_issues()`.
* Notes: asked, not answered: #f34, #f36b, #f35, #f36.

## Decided (still in force)

* Layers (Details.md "### Layers"): every tree a layer, each its own
  top node, nothing mixed (#j45); only the user's shop and notes are
  written; names follow Windows' rules, case ignored; every TOML says
  `format = "N.M"`; content shared only by copying.  A layer's label
  `NAME (layer TYPE)`, its state said (off, empty, all hidden by the
  view, #j50, #j62).  No grey for read only: the refused action is
  greyed (#j46).
* Issues: Important, Other, Internal notes layers mirroring the shop,
  off at first (#j49, `settings.FIRST_HIDDEN`); missing `README.md`
  is Internal (#j51); notes and issues keyed per layer,
  `notes/LAYER/path` (#j52, #j53); shop names `guide`, `shop`
  refused (`notes.reserved_shop_name()`).
* Preview (#i78): see `T.g~1`.  Search covers everything; a hit in
  a hidden node names the filter hiding it (#j13).
* Notes: Markdown, shown after their paragraph between `***` lines,
  never written into the page; one blue (`#3a78e0`); followed layers
  in their colours, "Note (NAME):".
* Pages: a `README.md` per node, links only down; `.md` the source,
  `.html` generated and committed (`python3 -m easycadcam
  docs_html`, the `pre-commit` hook); a text rename inside a
  generated table of contents breaks its fingerprint
  (`doc_contents.fingerprint()`): recompute it.  The example shop's
  pages drafted by Claude 2026-12-07 ("good enough", the user).
* Releases (#d01): one tagged commit uploaded unchanged; nothing on
  PyPI yet; for now `easycadcam` downloads from GitHub
  (`easycadcam/layers/guide/downloading.md`).
* Later: #e62 (Emacs not raised on KDE Wayland), #f29, #f27 a stray
  `ValueError` traceback in Qt tests, #e47 record searches, #d27 a
  page's link back up.

## Where the Code Is

* Tree and sections: `layeredtree/gui/tree.py`, `gui/views.py`
  (`TreeView`), `gui/window.py`; layer switches
  `layeredtree/overlay/switches.py`, `App.switches()`,
  `switch_layer()`, settings `hidden_layers`; MCP `source_switch`,
  `source_switches`.
* Checks: `layeredtree/overlay/checks.py`,
  `easycadcam/easycadcam/program/shop_checks.py`, `python3 -m easycadcam
  check_sources [DIR...]`; issues `layeredtree/issues.py`; notes
  `layeredtree/notes.py`.
* Pages: `layeredtree/docs_html.py`, `doc_contents.py`,
  `doc_check.py` (`python3 -m easycadcam doc_check`); the guides
  `easycadcam/easycadcam/layers/guide/` and `layeredtree/guide/`;
  the front pages `layeredtree/README.md`,
  `easycadcam/easycadcam/README.md`; the generated
  `easycadcam/easycadcam/docs/Shops.md`, `Tool_Models.md`.
* Layout on disk: `easycadcam/easycadcam/program/item_dirs.py` (`INSTANCES`,
  `TEMPLATED`, `item_file()`); copying `layeredtree/copying.py`.

## Reminders (documents to bring up to date)

* #616-#618: `easycadcam/easycadcam/program/gui/README.md`, stale
  `show_demo.py` and `lcnc_hmi.py` names.
* For shop owners: The Layout; outline letters as keys; per-tool
  `.svg`s; outlines and assemblies; layers, switches and issues;
  views and filters; the words "tool" and "tool kind" (#m13).
* Snap Firefox can not open hidden directories (files for it go in
  the checkout's `scratch/`, cleaned of day-old files at each
  commit); Vim and Emacs save by renaming; `markdown-it-py` needs
  `.enable("table")`.
