# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-16 21:15 (eighteenth time,
before the user's `/clear`).  The file before this squeeze:
`hg cat -r 215c189ad437 TASKS/3_Documentation/Context.md`; before
that `980c92a06ce4` (as `layeredtree/TASKS/...`), `12bb631f8427`,
`dbfc13bdfe2c`, `97b5c90644c3`, `d0ef7792cef0`, `af9c02742479`.
Issue numbers: this side's counter, `TASKS/Issue_Counter.md`.  How
Claude works here: `T.g~1`'s `Context.md` (closed, still read),
How Claude Works Here; the rules `R.ldr2`, `R.ltr`.

## Resume Here (2026-12-17 08:35)

* Reopened 2026-12-16 for the documentation work.  Done today
  (`125bde1` and the commit after it): each part's front page is its
  package's `README.md` (`layeredtree/README.md`,
  `easycadcam/easycadcam/README.md`), shown at the Tree's root and
  the Guide node, copied to the repository's top for GitHub and, in
  a release, to `PYPI.md` with absolute links (#u65-#u78, #u83,
  #u84).  `docs-before-cleanup` tags the state before; the
  hand-written pages are saved in `untracked/saved_docs/2026-12-16/`
  (`MANIFEST.md`, #u79-#u81).  #u90: `affected` refuses an installed
  part.
* Done 2026-12-17 (#u82, #u85-#u99): a collection's top
  `SCHEMA.toml` has `[contents]` (`schema.Contents`): `enable`,
  `missing_only`, `nag_unlinked`, `nag_missing_readme`, `nag_stub`;
  a key left out, or no table, is false.  It replaces the options
  planned in each page's fence (#u82, #u85, #u86, #u91) and answers
  #u88, #u89 (a fence is added where `[contents]` is enabled and
  there is something to list) and #u92 (nags).
  * The fence stays one line; its list is one level deep
    (`doc_contents.children()`, `linked()`, `unlinked()`).  Fences in
    collections without `[contents]` (the example shop) are still
    kept up to date, never added.
  * The front pages list their guide's pages
    (`docs_html.front_listing()`, #u87).
  * Nags: `layeredtree/nags.py`, Other issues with `Issue.nag`,
    marked while the issue layers are off (#u95), only where
    `read_only()` gives no reason (#u94), found afresh at each check.
  * Overriding `[contents]` further down: not yet; one there is
    reported as ignored.  `format` stays "1.0", as for `[sections]`.
  * On in `layeredtree/guide/` and EZ's guide; its nags (11 today in
    `layeredtree`'s) are the user's to mend by linking the pages.

* Done 2026-12-17 (#w06-#w08): the design, documentation and testing
  rules have one copy each, the guide's `building/*_rules.md`, which
  `CLAUDE.md` loads itself; the `RULES/` copies (`R.ldr`, `R.ldr2`,
  `R.ltr`, now only names for those pages) and the frozen guides'
  are gone.  At the split, `easycadcam`'s `CLAUDE.md` must load them
  from `layeredtree`'s guide, wherever it is then.
* Done 2026-12-17 (#w01-#w05): the example keeps settings in
  `~/.tree_example/settings.toml` (never a clone's `.state/`), so its
  GUI checks its layers and shows the nags.  Hover text goes to the
  message line (`layeredtree/gui/hover_text.py`, one watcher on the
  application; `MessageLine.show_hint()`, `leave_hint()`): the
  window's, or a drawing editor's own.  Terms, the user's: a *nag* is
  about the table of contents; *hover text* is what shows when the
  pointer is parked on something.

* 2026-12-18 (#w10-#w64): the terms the documentation uses are
  settled: a *workspace* of *sources*, each of a *flavor*,
  *compatible*, *read-only* or *read/write*; "directory".  The code
  change and the decisions: `T.was~7`.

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
  `switch_layer()`, settings `hidden_layers`; MCP `layer_switch`,
  `layer_switches`.
* Checks: `layeredtree/overlay/checks.py`,
  `easycadcam/easycadcam/program/shop_checks.py`, `python3 -m easycadcam
  check_layers [DIR...]`; issues `layeredtree/issues.py`; notes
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
