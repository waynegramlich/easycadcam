# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-06 19:30 (sixteenth time).
The history is in `hg` and `git`: the file before this squeeze, with
the Filtered Views steps #S1-#S6 built item by item, is `hg cat -r
12bb631f8427 TASKS/8_Documentation/Context.md`; before that
`dbfc13bdfe2c` (#S9-#S12 of the last round, #i39-#i98),
`97b5c90644c3`, `d0ef7792cef0`, `af9c02742479`.  Issue numbers are
shared by every task; the next is in `TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-06 19:30; resume here after `/clear`)

* Filtered Views #S1-#S6 built, tested, committed and pushed
  (`8bb7836`..`966bf98`, and this squeeze).  The user's first look:
  "behaving as expected.  I can live with this."  The GUI is not
  running.
* Next: the user's GUI tour of #j16, #j17, #j20-#j25 (interrupted;
  the list with how to try each is below), then #j19.
* #j19 (the user: fix after the tour): six test files fail the same
  at `69aead8`, before this round, so not ours: `test_doc_icons`
  (`test_press_beside_selects`), `test_gui_layout` (`test_round_trip`,
  `test_snapshot`, `test_windows_come_back`), `test_gui_recorder`
  (`test_record_and_replay`), `test_note_bar` (`test_manager`,
  `test_two_notes`), `test_page_find` (`test_no_trail_of_tabs`),
  `test_play_tutorial` (`test_play`).
* To try (the user's answers to be recorded here):
  * #j16: an item stays its `.toml` node, its other files as
    children (e.g. "Drill (1/8in cobalt)" with its `.svg`); or the
    strict form, a directory node with the `.toml` a child?
  * #j17: Hide Templates also hides `*.outline.svg` and
    `README.html`: keep?
  * #j20: filters apply only to shops, not the Guide, notes, design.
  * #j21: Hide Templates alone: the drills directly under
    `tools/drill/`, `instances/` gone.
  * #j22: all four ticked: `tools/drill/` goes; an already empty
    directory stays.
  * #j23: Hide Instances, search a word only in a tool's
    `README.md`: "Also N hidden by Hide Instances", [Next Hit]
    skips it, the link unticks.
  * #j24: ticks per window, kept with the layout across restarts;
    or one global setting?
  * #j25: a hidden node's New/Changed ● on its nearest shown
    ancestor (hard by hand).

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
  `easycadcam/layers/filters/` (read only); the user's later in
  `~/easycadcam/filters/`; never in a shop.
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
* Code: `program/filters.py` (`read_filters()`, `apply()` pure,
  returning `Filtered`: the copy, `hidden_by`, `marks_to`);
  `gui/tree.py` (`Kind.OTHER`, `all_entries()`, `filters_node()`,
  `carry_fresh()`); `gui/window.py` (`filters_on`,
  `filtered_roots()`, `switch_filter()`, `hidden_nodes()`,
  `hidden_hits()`, `untick_for_search()`, `issue_counts()`); MCP
  `filter_switch`, `filter_switches`, `filter_boxes`.  Tests
  `tests/fast/test_filters.py`, `tests/qt/test_filter_switches.py`.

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
  `LAYEREDTREE_APP=easycadcam python3 -m layeredtree.check_layers [DIR...]`; issues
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
  tests.GROUP.test_FILE.CLASS.test_NAME`); compare failures with an
  older commit in a `git worktree` in the scratchpad.
* Tests run are the ones for the work at hand: the test files of
  the modules changed and of the modules importing them.  A full
  suite (`fast` or `qt`) only after asking, each time, even when a
  plan names it; never `lcnc` or `solidcraft` (the user,
  2026-12-07).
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
  easycadcam`; `easycadcam/` = `program/`, `layers/`, `data/`.  Every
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

* #616-#618: `README.md`'s "Trying It", `easycadcam/gui/README.md`,
  stale `show_demo.py` and `lcnc_hmi.py` names.
* For shop owners: The Layout; outline letters as keys; per-tool
  `.svg`s; outlines and assemblies; layers, switches and issues;
  filters.
* Snap Firefox can not open hidden directories; Vim and Emacs save
  by renaming; `markdown-it-py` needs `.enable("table")`.

## Tour of 2026-12-07 (GUI on a scratch home, recording `/tmp/easycadcam_2026-12-07_12:31.rec`)

* #j16 looked at; the user's reactions: the Important/Other top
  nodes are grey clutter (#j42-#j44 asked); filtered out things
  should simply not be shown; grey for read only is confusing
  (notes attach anywhere); the tree's first level should be the
  layers.  Claude's proposals #j45-#j49 (in the transcript): layers
  as the top level, no mixing; no grey, refused actions greyed
  instead; Filters off the tree; the issues layers as mirrors; one
  place for the layer boxes.  Tour paused on these.
* Decided (the user, 2026-12-07): #j45 the tree's first level is
  the layers, each only its own files, no mixing (#i17, #i20.1,
  #i27 go).  #j46 no grey for read only: the refused action
  ([Edit]) is greyed, saying why.  #j47 Filters stays a top node,
  labelled `(filters)`; a layer's top node `(layer)` or
  `(overlay)` (#j50 asks).  #j48 unticking a layer hides all under
  its top node and its marks elsewhere; the switch row goes.  #j49
  issues layers mirror the shop; Important, Other, Internal
  unticked at first start; `!` is to mark real issues (#j51: the
  missing-`README.md` flood).  The recording had 5 steps (select,
  tab_close, 3 window_resize).  GUI stopped.
* Decided: #j50 a layer's top node reads `NAME (layer TYPE)`, TYPE
  the kind of the layer's first node, `TYPE?` when its first-level
  nodes differ.  #j51 missing `README.md` goes to Internal; later,
  perhaps a filter describes what an issue is.  Asked: #j52 notes
  keyed by layer and path; #j53 issue mirrors start with the layer.
  Steps proposed #S0a-#S0g (in the transcript), not yet agreed.
* Decided: #j52 notes per layer (`notes/LAYER/path`); #j53 issue
  mirrors start with the layer.  #S0a-#S0g approved (the user,
  2026-12-07); estimates: a 40, b 15, c 20, d 20, e 30, f 30 (suites
  in the background), g the tour plus #j19 ~30.  Stop points after
  #S0a, #S0c, #S0e, #S0f.
* #S0a done (2026-12-07 13:22-13:32): layers were already the top
  level, nothing mixed (#i49-#i55); so #S0a was the labels.
  `tree.layer_label()`, `layer_node(..., types, title=)`,
  `app.layer_types()`: `NAME (layer TYPE)`, a shop by its
  `shop.toml` name ("Garage (layer shop)", the example shop "Home
  shop (layer shop)"), the Guide "guide (layer pages)", notes and
  issues "(layer notes)"; the read only and role words left the
  label (#j46).  "Filters (filters)" always.  Test
  `tests/fast/test_layer_label.py`; `qt_app.unwrapped()` skips
  notes and pages layers by label.  Known #j19 failures unchanged.
* #S0b done (13:42-13:47): the tree's grey for other layers is gone
  (`OTHER_LAYER_COLOR`); `program/page_locks.py` (`page_lock()`,
  `LOCKED_TREES`, filled by `App.lock_trees()`: issues, Internal,
  followed notes) greys the page viewer's [Edit] with why, beside
  the package and sources (`is_read_only()`).  Tests
  `tests/fast/test_page_locks.py`, `test_doc_viewer.test_edit_button`,
  `test_issue_layers`.
* #S0c done (13:47-13:51): the switch row was already gone (boxes on the top
  nodes, #i58).  `settings.FIRST_HIDDEN` (Important, Other,
  Internal) when the file has no `hidden_layers`; the writer always
  writes it, `[]` too.  `App.node_issues()` drops an issue whose
  severity's layer is off (#j48).  Tests: `test_settings
  .test_first_hidden`; `test_issue_marks`, `test_layer_switches`,
  `test_followed_layers` updated.
* #S0d done (13:53-13:59): `Severity.INTERNAL` (`Report.internal()`);
  missing `README.md` is Internal; `notes.severity_tree()` writes
  Internal's to `~/easycadcam/internal/` (the checker now owns that
  tree; it is no longer checked itself; `home_layers()` keeps its
  switch).  `tree.mirror_children()`: a notes layer shows as the
  tree it notes (a directory's `README.md` notes are its node).
  The first level is still the notes keys (`shop`, `guide`); it
  becomes the layer names with #S0e's per-layer keys (#j52, #j53).
  Test `tests/fast/test_notes_mirror.py`; fast suite 680 OK.
* #S0e done (14:00-14:05): notes per layer (#j52): `notes.page_key()` keys a
  shop's page `LAYER/...` (the shop directory's name, its layer's);
  `page_paths()` and `shop_checks.pages_for()` read it, an older
  `shop/...` key still standing for every shop's.  Issues follow
  (`issues.node_page()`), so the issue mirrors start with the layer
  names (#j53).  Private Notes is a mirror too (`notes_node(tree,
  orphans)`).  The user's real notes tree held only `_seen.toml`:
  nothing to move.  A shop named `guide` would collide with the
  Guide's key (not handled).
* #S0f done (14:07-14:16): the refusal (the user): `notes.reserved_shop_name()`
  (`guide`, `shop`, case ignored) refused by `app.copy_problem()`
  ([New Shop], [Copy Shop]) and flagged Important by
  `shop_checks.reserved_name()`; tests `test_reserved_names.py`,
  `test_layer_checks.test_reserved_shop_name`.  Docstrings of
  `notes.py`, `issues.py` brought up to date.  The whole Qt and fast
  suites running.  `T.d~8` Details.md "One Tree and the Switches"
  still describes the mixing (#i17, #i27): the user's to revise.
  Suites (14:08-14:15): fast 684 OK; Qt 685, failing only the known
  #j19 files, plus `test_note_bar.test_new_note_shown`, which passes
  alone and in its own file (order dependent: add it to #j19).
* #S0g tour (14:18, recording `/tmp/easycadcam_2026-12-07_14:18.rec`):
  #j54 a "Layers" node holding every layer, collapsible; #j55 a
  horizontal line between it and Filters; #j56 where the design goes
  (proposed in the transcript).
* Agreed #j54-#j56: `Layers (layers)`, a line, `Filters (filters)`,
  a line, `Designs (designs)` holding each open design ("plate
  (design)"); whether Designs shows with none open is asked (#j56).
* #j56.1 (the user): Designs always shown; `Designs (none)` with
  none open.  #j57: a filter for the Designs section (Claude
  proposes "Hide Designs", ticked hides the section and its line;
  unticked at first start); filters then reach a top section, not
  only shops (#j20).
* #j57 agreed: "Hide Designs" (ticked hides the section and its
  line; unticked at first start).  GUI stopped for the fix chunk.
* #S0g fixes done (14:35-14:47): #j54-#j57 built.  `tree.layers_node()`,
  `designs_node()`, `rule_node()` (`Kind.RULE`, no label, no flags,
  drawn as a line by `DragCircles.paint()`, `RULE_ROLE`);
  `Window.filtered_roots()` makes the sections; `filters.Section`,
  `Hide.section`, `hidden_sections()`; the package's
  `hide_designs.filter.toml`.  `window_exposed.top_boxes()` finds the
  boxes anywhere; the layers open at first fill.  Tests
  `test_top_sections.py`, `test_filters`, `test_top_level.test_order`;
  `qt_app.unwrapped()` reads the sections.
* Tour 14:47 (`/tmp/easycadcam_2026-12-07_14:47.rec`): #j58 a
  filter's Preview shows its README.md, else its `.filter.toml`;
  #j59 the `.toml` fallback for every node without a page; #j60
  where a filter's page lives (proposed in the transcript).
* #j58-#j60 done (14:57-15:08): the shipped filters each in a directory
  (`layers/filters/hide_pages/hide_pages.filter.toml`), read by
  `read_filters()` one level down or loose; `layers/filters/README.md`
  (Claude's first draft, the user's to revise); the Filters node's
  `page` is it, a filter's its directory's `README.md`.  The Preview
  shows a node's own file's text when it has no page
  (`TreePreview.text`, `file_of`, `Window.preview_file()`).  Tests
  `test_tree_preview.test_filters_and_files`,
  `test_filters.test_directories`.
  The full Qt run caught `test_issue_marks.test_lines_and_press`
  (the Preview now shows a file's text, its issues above it); the
  targeted runs had missed it: they should include every test using
  what changed (here `preview.`), found by `grep`, not only imports.
* Tour 15:07 (`/tmp/easycadcam_2026-12-07_15:07.rec`): #j61 the
  "☑ Show in Tree" line (#i63's legend) is a puzzle now; #j62 a
  layer that can not open says why (off, empty, all filtered);
  #j63 the tree has no surprises: every state says itself.
* #j61 agreed (the user): remove the "☑ Show in Tree" line.
* #j61-#j63 done (15:27-15:32): the "☑ Show in Tree" line removed;
  `tree.LayerState` (off, empty, all filtered out), `mark_layer()`,
  `state_tip()`: `layer_node()` marks off and empty,
  `Window.filtered_roots()` all filtered out; the rule "No surprises
  in the tree" in `T.g~6` Details.md (Claude's draft).  Tests
  `test_layer_label.LayerStateTest`,
  `test_top_level.test_all_filtered_out`.
* Tour 15:32 (`/tmp/easycadcam_2026-12-07_15:32.rec`): #j64 order
  Filters, Layers, Designs (the user); #j65 Filters closed at first;
  #j66 its label (the user: "(filters are controlled here)"; Claude:
  a count, "(2 of 5 on)").
* #j64-#j66 done (15:46-15:49): Filters first (`filtered_roots()`),
  closed at first (`TreeView.fill()`), labelled `Filters (N of M
  on)` (`filters_node()`).  Next: the rest of the tour, then #j19.
* Tour 15:55 (`/tmp/easycadcam_2026-12-07_15:55.rec`): #j67 the GUI
  exited unseen after a start (cause unknown); #j68 search in
  Preview leaves a trail of tabs (#h20, `test_no_trail_of_tabs`,
  with #j19).  The user: #j16, #j17, #j24 wait for pages: with a
  `README.md` a node's `.toml` would not be shown first.  #j69 a
  `README.md` per filter (proposed).
* #j69 done (16:20-16:24): 55 drafted pages, each starting `<!--
  Created by Claude 2026-12-07_HH:MM -->`: 49 in the example shop
  (items from their own `.toml`, meanings from the kinds' letters
  tables, by a one-off generator not kept; `instances/` pages
  listing their tools), the 5 filters and `guide/tool_models/` by
  hand; their `.html` generated.  Tests updated: `test_gui_tree`
  (`instances/` shows its page), `test_tree_preview`,
  `test_issue_layers` (a new directory for the missing page).
  #j16, #j17, #j24 parked until the pages are judged.
* Tour 16:25 (`/tmp/easycadcam_2026-12-07_16:25.rec`): the drafted
  pages "good enough" (the user).  #j70 their `.svg` drawings do not
  show; #j71 (#j16 answered) a node's `README.md` takes precedence
  over its `.toml` everywhere; #j22 fine; #j72 (#j23) [Next]/[Prev]
  tick Preview and step in it, no tabs (with #j68).
* #S0 closed (the user, 2026-12-07 16:35: "working reasonably
  well"; the fine-tooth comb later).  Deferred, numbers kept: #j70
  page `.svg`s not shown; #j71 README.md before `.toml` everywhere;
  #j72 + #j68 search steps in the Preview, no tabs; #j19 the known
  failing Qt tests; #j67 the GUI exiting unseen; #j24, #j25 covered
  by tests only; #j17 fine.  Next: the split, #S1 the inventory
  (`T.g~6` Context.md, The Split).
* #j19 done (16:42-16:49), but `test_page_find.test_no_trail_of_tabs`,
  which tests the old rule (#e46) that #j72 replaces: left failing
  until #j72 is built.  Stale tests: `test_doc_icons` (press past
  the row's circle, #i87), `test_gui_layout` (tabs open right of the
  tree tab, #g88q; the tree tab glued first, #g88t),
  `test_gui_recorder` (the tree tab can not be dragged).  Real bugs
  fixed: `restore()` dropped a tab whose file exists without a node;
  [▶ Play] opened far left, now `Window.open_after_focus()`; Esc in
  the note editor, the notes manager and the guide row was taken by
  the window's Esc shortcut (#i87): `notes_manager.claims_escape()`.
