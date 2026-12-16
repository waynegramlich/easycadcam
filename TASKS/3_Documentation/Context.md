# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-09 14:30 (seventeenth
time).  The file before this squeeze, with the Filtered Views round
and the 2026-12-07 tour (#S0a-#S0g, #j16-#j72) logged step by step,
is `hg cat -r 980c92a06ce4 layeredtree/TASKS/3_Documentation/
Context.md`; before that `12bb631f8427`, `dbfc13bdfe2c`,
`97b5c90644c3`, `d0ef7792cef0`, `af9c02742479` (as
`TASKS/8_Documentation/Context.md`).  Issue numbers: this side's
counter is `layeredtree/TASKS/Issue_Counter.md`.  How Claude works
here: `T.g~1` Context.md, How Claude Works Here.

## Resume Here (2026-12-09 14:30)

* Nothing of this task's is in progress.  The Filtered Views of
  2026-12-06 were replaced by Schemas, Filters and Views (`T.g~1`
  `Details.md`); the tree's top sections changed again 2026-12-09
  (`T.g~1` Context.md: Views, Layers, Tree, Designs).
* Open, the user's:
  * #j70 a page's `.svg` drawings do not show in the Preview; #j71 a
    node's `README.md` takes precedence over its `.toml` everywhere.
  * #i96 two shops' templates differ on a copy: refused today;
    Claude recommended using the destination's when every letter
    exists there.
  * #i71 Important's and Other's children are issue files, not
    pointers; #i72 an unticked layer lacks its issue summary; #i73
    tabs from an unticked layer not greyed; #i74 no panel for a
    followed notes layer (MCP `layer_source` works); #i75 Preview's
    tick only via the saved layout; #i29 spelling; #i30 a reload's
    check ~0.2 s; #h87, #h88; a surviving mutation in
    `TreeView.open_issues()`.
  * Notes: asked, not answered: #f34, #f36b, #f35, #f36.
  * `T.d~3` Details.md "One Tree and the Switches" still describes
    the mixing (#i17, #i27) that #j45 removed: the user's to revise.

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
  `easycadcam/program/shop_checks.py`, `python3 -m easycadcam
  check_layers [DIR...]`; issues `layeredtree/issues.py`; notes
  `layeredtree/notes.py`.
* Pages: `layeredtree/docs_html.py`, `doc_contents.py`,
  `doc_check.py` (`python3 -m easycadcam doc_check`); the guides
  `easycadcam/layers/guide/` and `layeredtree/guide/`; the
  generated `easycadcam/docs/Shops.md`, `Tool_Models.md`.
* Layout on disk: `easycadcam/program/item_dirs.py` (`INSTANCES`,
  `TEMPLATED`, `item_file()`); copying `easycadcam/program/
  copying.py`.

## Reminders (documents to bring up to date)

* #616-#618: `easycadcam/program/gui/README.md`, stale
  `show_demo.py` and `lcnc_hmi.py` names.
* For shop owners: The Layout; outline letters as keys; per-tool
  `.svg`s; outlines and assemblies; layers, switches and issues;
  views and filters; the words "tool" and "tool kind" (#m13).
* Snap Firefox can not open hidden directories (files for it go in
  the checkout's `scratch/`, cleaned of day-old files at each
  commit); Vim and Emacs save by renaming; `markdown-it-py` needs
  `.enable("table")`.
