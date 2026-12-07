# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-06 16:42 (fifteenth time).
The history is in `hg` and `git`: the file before this squeeze, with
#S9-#S12 (the preview tab, layers as top nodes, circles select,
#i39-#i98) in full, is `hg cat -r dbfc13bdfe2c
TASKS/8_Documentation/Context.md`; earlier, `97b5c90644c3` (this
morning's steps), `d0ef7792cef0` (2026-12-05 evening),
`af9c02742479` (2026-12-04 notes).  Issue numbers are shared by
every task; the next is in `TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-06 16:42; resume here after `/clear`)

* Filtered Views decided (#i99-#j15) and its steps #S1-#S6 accepted
  by the user (estimates 4.5-7 h in all).  #S1 done 2026-12-06
  16:55: `shop_children()` lists every entry; new `Kind.OTHER`
  (`other_node()`, panel text or size); an item stays its `.toml`
  node, its directory's other files its children (#j16, Claude's
  choice, for the tour: the strict form would be a directory node
  with the `.toml` a child).  #S2-#S3 done 16:59:
  `program/filters.py` (`read_filter()`, `read_filters()`, `apply()`
  on any node with `path`, `kind`, `children`, returning `Filtered`:
  the copy, `hidden_by` path -> filter name for #S5, `marks_to` path
  -> nearest shown ancestor for the marks); the four in
  `scraftcam/layers/filters/`; Hide Templates also hides
  `*.outline.svg` and `README.html` (Claude's reading of #j05);
  `tests/fast/test_filters.py`.  #S4 done 17:09: `Window.filters`,
  `filters_on` (from `ticked_at_first`; kept as `filters` in the
  layout, `snapshot()`/`restore()`), `filtered_roots()` filters each
  SHOP top node only (not the Guide, notes, design) and adds
  `tree.filters_node()` last; `issue_counts()` moves a hidden node's
  issues up (`marks_to`); `switch_filter()` recorded as
  `Call.FILTER_SWITCH`; `TreeView.on_filter`, `views.FILTER_ROLE`;
  MCP `filter_switch`, `filter_switches`; "TREE (filtered)".
  Recordings get the ticks from the layout they start from (#j15).
  `tree.all_entries()` adds what `ordered()` leaves out
  (`_order.toml`, editors' backups), for #S1's one to one.  Tests
  `tests/qt/test_filter_switches.py`; `qt_app.unwrapped()` skips
  Filters.  #S5 and #j18 done 17:15: the search scans hidden nodes
  after the shown (`Window.hidden_nodes()`), takes their hits out of
  stepping (`hidden_hits()`) and says them under the count
  (`SearchRow.hidden`, "Also N hidden by <link>"; a click unticks,
  `untick_for_search()`); `tree.carry_fresh()` puts a hidden node's
  New/Changed on its nearest shown ancestor (`Node.fresh_hidden`).
  #S6 17:25: `fast` and `qt` suites run file by file (6 min); two
  failures were ours (a panel's issue lines now include its hidden
  nodes', `issue_lines()`; the tree tab test knows "TREE
  (filtered)"), fixed.  #j19: six files fail the same at `69aead8`,
  before this round, so not ours: `test_doc_icons`
  (`test_press_beside_selects`), `test_gui_layout` (3),
  `test_gui_recorder` (`test_record_and_replay`), `test_note_bar`
  (2), `test_page_find` (`test_no_trail_of_tabs`),
  `test_play_tutorial` (`test_play`).  Left: the user's tour
  (#j16, #j17 to judge there).
* Last round's #S9-#S12 built, committed, pushed (`15daa44`); the
  user's tour: "working pretty well".  The GUI is not running.
* #i95-#i98 (templates and instances in the tree, copying between
  differing templates) are superseded by Filtered Views, except #i96
  (two shops' templates differ on a copy: today refused; Claude
  recommended using the destination's when every letter exists
  there), still open.
* Left from earlier (for the user): #i71 Important's and Other's
  children are issue files, not pointers (#i68); #i72 an unticked
  layer lacks its issue summary; #i73 tabs from an unticked layer not
  greyed; #i74 no panel for a followed notes layer (MCP
  `layer_source` works); #i75 Preview's tick only via the saved
  layout; #i29 spelling; #i30 a reload's check ~0.2 s; #h87, #h88; a
  surviving mutation in `TreeView.open_issues()`.

## Filtered Views (decided 2026-12-06, #i99-#j15)

* The unfiltered tree is the files and directories one to one:
  `instances/`, `README.md`, `.kind.toml`, an item's own files, `_`
  files, a catalog's `pages/` all shown (#i99, #j08).
* A filter hides nodes in the view only; nothing on disk changes.
  A directory a filter leaves with nothing visible is not shown; one
  already empty still is (#j06).  Four shipped:
  * Hide Templates: a template directory's outline, `.kind.toml`,
    `README.md` and its `instances/` node; the tools lifted under
    the template directory, which stays (#j05).
  * Hide Instances: the tools (so `instances/` goes too).
  * Hide Bookkeeping: `*.kind.toml`, `_*.toml`, `*.html`, `*~`,
    `#*#`, pruned (#j09).  Ticked at first start.
  * Hide Pages: `README.md` (its directory and the Preview show it,
    #j10).  Ticked at first start (#j11, #j12).
* Format, `NAME.filter.toml`: `format`, `name`, `description`,
  `ticked_at_first`, `[[hide]]` tables with `node_type` (a
  `StrEnum`: template, instance) or `glob`, and `children` = "lift"
  or "prune"; more keys later (`kind`).  The package's in
  `scraftcam/layers/filters/` (read only); the user's later in
  `~/scraftcam/filters/`; never in a shop.
* GUI: a "Filters" top node, each filter a child with a checkbox (as
  the layer boxes); its name opens its `.toml`.  While any is ticked
  the tree tab reads "TREE (filtered)" and the node `Filters
  (NAMES)`.  Ticks per window, kept with its layout (#j07, Claude's
  choice; the user may want one global setting).
* Search covers everything; a hit on a hidden node names its filter,
  with a link to untick it (#j13).  Issue and new/changed marks of a
  hidden node go to its nearest shown ancestor (#j14).  MCP
  `filter_switch`, recorded; a recording sets every box at its
  start (#j15, the user may revisit).
* Steps (this round; each tested, mutation-checked, checkers clean,
  committed and pushed):
  * #S1 the default view one to one: `gui/tree.py`
    `shop_children()`'s hiding goes (`instances/` lifting at its
    `INSTANCES` branch, `.kind.toml`, `_` files, `README.md`,
    catalog `pages/`); an item is its directory (its `.toml`,
    `.svg`, `README.md` as children); tests counting nodes fixed.
  * #S2 `program/filters.py` (`NodeType`, `Children`, `Filter`,
    `read_filter()`, `format` checked); the four in
    `scraftcam/layers/filters/`; fast tests.
  * #S3 `filters.apply(tree, filters)` (pure, no Qt): hide, lift,
    prune, emptied directories; marks to the nearest shown ancestor;
    fast tests.
  * #S4 the GUI: the "Filters" node and boxes, ticks per window
    (first start from `ticked_at_first`), "TREE (filtered)",
    `Filters (NAMES)`; MCP `filter_switch`, recordings set every
    box; Qt tests, the audit.
  * #S5 search over hidden nodes.
  * #S6 suites (background), these notes, a tour.

## Where the Code Is

* Tree: `gui/tree.py` (`whole_tree()` returns a holder, `TOP_PATH`:
  shops via `App.tree_shops()`, Private Notes `NOTES_PATH`, the
  Guide `ROOT_PATH`, the design; `shop_children()`,
  `about_directory()`; `Node.layer`, `Node.switch`); `TreeView`
  (`SWITCH_ROLE`, `box_changed()`, `mark()`, `open_issues()`,
  `circle_at()`).  Layer switches: `program/overlay/switches.py`,
  `App.switches()`, `switch_layer()`, settings `hidden_layers`;
  MCP `layer_switch`, `layer_switches`.
* Layout on disk: `program/item_dirs.py` (`INSTANCES`, `TEMPLATED`,
  `item_file()`); copying `program/copying.py` (`copy_targets()`,
  `with_templates()`).
* Checks: `program/overlay/checks.py`, `program/shop_checks.py`,
  `python3 -m scraftcam.program.check_layers [DIR...]`; issues
  `program/issues.py`; node notes `notes.node_notes()`.
* Preview tab and selection (#S9-#S12): `tabs.PREVIEW`,
  `gui/tree_preview.py`, `Window.preview_click()`,
  `window.SELECTION`, `Window.node_circle()`, `drag_selection()`;
  MCP `preview_toggle`, `node_select`, `selection`,
  `selection_clear`.
* Tests: fast `test_layer_checks`, `test_node_notes`, `test_issues`,
  `test_one_tree`, `test_settings`; Qt `test_issue_layers`,
  `test_layer_switches`, `test_issue_marks`, `test_top_level`,
  `test_tree_preview`; `qt_app.pat_garage()`, `qt_app.unwrapped()`
  skips Guide and Private Notes.

## How Claude Works Here (the user)

* With no blockers, finish every step of the plan, GUI ones too,
  before stopping; the user tries the GUI all at once (2026-12-05).
* Steps are #Sn, new each round, timed with `date`; each step's
  tests written and mutation-checked in a scratch copy, the four
  checkers clean, `hg` checkpoint, commit and push ("git
  msg/commit/push" without asking, this task's rule).
* Bug tests run alone (`python3 -m unittest
  tests.GROUP.test_FILE.CLASS.test_NAME`); full suites only when the
  plan says (in the background); compare failures with an older
  commit in a `git worktree` in the scratchpad.
* GUI choices are put to the user ranked by clarity; the user often
  goes off on tangents during tours.  Claude's text in the user's
  documents goes in `<!-- ... -->` or is marked as Claude's.
* The user writes pages in Emacs; Claude never regenerates pages
  while the user edits; the `pre-commit` hook regenerates `.html`.
* Issue numbers: move `TASKS/Issue_Counter.md` on as numbers are
  given out, not afterwards.

## Decided Earlier (still in force)

* Layers (Details.md "### Layers"): every tree a layer; only the
  user's shop and notes are written; names follow Windows' rules,
  case ignored; every TOML says `format = "N.M"`; `python3 -m
  scraftcam`; `scraftcam/` = `program/`, `layers/`, `data/`.  Every
  layer a top node with its box; content shared only by copying.
* Preview (#i78, #i86-#i94): Preview ☐ shows the node clicked last
  in a glued tab; a row's circle selects (one global selection,
  tree and tabs); a drag carries the selection: to a bar as tabs, to
  the desktop a new window, to a shop copied all or nothing, one
  [Undo]; "N selected ✕" on every top line; selecting is no action.
* Notes (#e86-#f36, Details.md "#### Notes"): Markdown, shown in the
  page after their paragraph between `***` lines, never written into
  it; one blue (`#3a78e0`); followed layers in their colours, "Note
  (NAME):"; sealing (#f14).  Asked, not answered: #f34, #f36b, #f35,
  #f36.
* Pages: a `README.md` per node, links only down; `.md` the source,
  `.html` generated and committed; the [Edit] tab and the user's own
  editor (Emacs first).  Releases (#d01): one tagged commit uploaded
  unchanged; nothing uploaded yet.
* Later: #e62 (Emacs not raised on KDE Wayland), #f29, #f27 a stray
  `ValueError` traceback in Qt tests, the shipped pages, #e47 record
  searches, #d27 a page's link back up.

## Reminders (documents to bring up to date)

* #616-#618: `README.md`'s "Trying It", `scraftcam/gui/README.md`,
  stale `show_demo.py` and `lcnc_hmi.py` names.
* For shop owners: The Layout; outline letters as keys; per-tool
  `.svg`s; outlines and assemblies; layers, switches and issues;
  filters.
* Snap Firefox can not open hidden directories; Vim and Emacs save
  by renaming; `markdown-it-py` needs `.enable("table")`.
