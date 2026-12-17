# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-16 21:15 (eighteenth time,
before the user's `/clear`).  The file before this squeeze:
`hg cat -r 215c189ad437 TASKS/3_Documentation/Context.md`; before
that `980c92a06ce4` (as `layeredtree/TASKS/...`), `12bb631f8427`,
`dbfc13bdfe2c`, `97b5c90644c3`, `d0ef7792cef0`, `af9c02742479`.
Issue numbers: this side's counter, `TASKS/Issue_Counter.md`.  How
Claude works here: `T.g~1`'s `Context.md` (closed, still read),
How Claude Works Here; the rules `R.ldr2`, `R.ltr`.

## Resume Here (2026-12-16 21:00, the user paused)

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
* Next (agreed, to code in a fresh session, the user checking):
  the table of contents fence (#u82, #u85-#u89, #u91, #u92).  The
  opening comment documents itself; options are a Markdown list:

  ```
  <!-- Auto generated table of contents starts here.  The list below,
  up to the "ends here" comment, is generated: do not edit it.  Move
  this pair of comments anywhere in the page.

  * enable=on ; off: no list here.
    * missing_only=off ; on: leave out what this page already links to.
    * ignore_all_child_dirs=off ; on: leave out every child directory.
    * ignore=NAME.md ; leave out this page (one line each).
    * ignore_child_dir=NAME ; leave out this child directory (one line each).
  -->
  ```

  * The list: the `.md` pages beside the page and each child
    directory's `README.md`, one level deep (no second level unless
    the user asks).  `missing_only=on`: an entry the page's text
    links to (`x.md`, `./x.md`, `x.md#part` alike) is left out; the
    leftovers nag the writer to link them; none left, empty list.
  * `docs_html` keeps the option lines current (new options added as
    `off`, descriptions rewritten, the user's values kept); an
    unknown option, a bad value, or an `ignore` naming nothing is a
    problem.  Old one-line fences become the block on the next run,
    `enable=on`, the rest off.  The fingerprint rule stays.
  * #u88/#u89: a fence is added only to a page with child nodes,
    those with an "appropriate" `.toml` (not yet defined by the
    user); until then `docs_html` adds no fence on its own.
  * The front pages (`layeredtree/README.md` and EZ's) get a fence
    filled from the guide that names them as its Tree page, links
    prefixed (`guide/`, `layers/guide/`), probably `missing_only=on`.
  * Open: #u92 an unlinked child also reported by `check_layers` as
    an Other issue, or the list alone.
  * The tests' frozen guides keep their old Tree page by design.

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
