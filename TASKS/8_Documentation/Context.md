# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-06 10:00 (fourteenth time).
The history is in `hg` and `git`: the file before this squeeze, with
this morning's steps in full, is `hg cat -r 97b5c90644c3
TASKS/8_Documentation/Context.md`; the 2026-12-05 evening's run log
`hg cat -r d0ef7792cef0 ...`; the 2026-12-04 notes discussion `hg cat
-r af9c02742479 ...`.  Issue numbers are shared by every task; the
next is in `TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-06 13:50; resume here after `/clear`)

* #S9-#S12 built, committed, pushed (last `15daa44`); the user's tour
  of #S12: "working pretty well".  The GUI is not running.
* Open, the user mulling (asked, not answered), templates and
  instances: The Layout already has `tools/drill/` (template: outline,
  `.kind.toml`, `README.md`) with `instances/NAME/` children, and a
  copy brings the template (`copying.copy_targets()`,
  `with_templates()`).  #i95 the tree shows the machinery: show
  "Drill" with its drills under it, no `instances` level, the
  template's files in its panel (Claude's proposal).  #i96 the two
  shops' templates differ (today refused): 1 use the destination's
  if every letter the drill sets exists there (recommended), 2 bring
  the sender's as `drill (Pat)`, 3 refuse.  #i97 a template copied
  without its drills via [Copy to ▸] on its panel.  #i98 the words
  "template"/"instance" kept out of an end user's sight.  The user
  will clarify the real issues after `/clear`.

## Earlier Today (12:20)

* #S9 (`daabe34`) and #S10 (`cd34cee`) built, tested, committed and
  pushed; #S11's deletions (switch row, hover region, `one_tree.py`)
  went with them.  #S11's suites run, then a tour (the user presses).
* Left from #i39-#i70 (new, for the user): #i71 Important's and
  Other's children are their issue files, not italic pointers to the
  nodes (#i68); #i72 an unticked layer's name lacks its issue summary
  (#i56); #i73 tabs from an unticked layer are not greyed (#i56);
  #i74 a followed notes layer has no panel, so no [Update Source]
  [Remove Source] in the GUI (MCP `layer_source` still works); #i75
  Preview's tick is kept only through the saved layout (the
  `(preview)` tab), not as a setting of its own (#i43).
* Tour (12:30): #i76 the layers' boxes ignored clicks (`DragCircles`
  shifts rows by `ROW_ROOM`; its `editorEvent()` now shifts too) and
  #i77 a box click opened a tab (`TreeView.box_clicked`): fixed,
  `test_box_clicked`.  #i78 (the user): hover-to-preview goes; with
  Preview ticked a click on a node shows it in the preview tab (no own
  tab; Keep makes it), unticked a click opens its tab as now; Qt's
  tooltips stay.  Hovering failed because any up or down movement
  changed the view at once (the user).  Agreed (#i78a): a node with a
  tab of its own is previewed too, Keep greyed.  Built 12:55:
  `Window.preview_click()` (recorded as `select`); the hover timers,
  `tree_hovered()`, `preview_settled()`, MCP `tree_hover` and
  `Call.TREE_HOVER` gone.  #i79: `measure.region_of()` knows the
  preview tab.
* Old: #i29 spelling (needs a dictionary); #i30 a reload's check of
  one's own shop ~0.2 s; #i31 fixed (the preview tests patch the
  held buttons); #h87, #h88; a surviving mutation in
  `TreeView.open_issues()`.
* A GUI from the morning's tour may still run on port 8765 (home
  `scratchpad/tour2/.scraftcam` of the session before); it runs old
  code: stop it before the next tour.

## #S12, Circles Select, Drags Make Tabs (decided 13:00, built 13:40)

* Built: `window.SELECTION` (global, ordered), `selection_now()`,
  `show_selection()`, `clear_selection()`; `Window.node_circle()`
  (recorded `node_select`), `toggle_selected()`, `drag_selection()`,
  `show_selected()` ("N selected", ✕ = `CLEAR_SELECTION`, Escape);
  `TreeView.circle_at()`, `circle_press`, `click_taken`,
  `paths_data()`, `selection`, `on_circle`; `TabBar.on_selection_drag`
  (a selected tab drags the selection as nodes);
  `tab_bar.one_undo()`/`DROP_KEY` (one [Undo] per drop); Keep gone
  (`Tabs.keep()`, MCP `tab_keep`).  MCP `node_select`, `selection`,
  `selection_clear`.  Tests: `test_tree_preview` (`test_circle_selects`,
  `test_selection_dragged`, `test_tree_drag_to_bar`).

(#i80-#i85, Claude's circle-promotes plan, superseded by #i86-#i94.)

* Preview ☐ only shows the preview tab: the node clicked last.  Keep
  goes.  A row click with Preview unticked opens its tab as now
  (#i86.1).
* A tree row's circle, like a tab's, is clicked to select (sticky);
  another click unselects.  Plain filled circles, no numbers; nodes
  land in the order clicked (#i87.2).
* One global selection: tree nodes and tabs, from every window; a
  node and its tab are one (#i91).  No dimming: a drop that can not
  take all of it refuses before release, saying why (#i92.1).
* A drag from a selected circle carries the whole selection, from an
  unselected one only that node (#i88, assumed 1, as #c26).  Dropped
  on a tab bar: tabs there, existing tabs moved (#i89.1); on the
  desktop: a new window; on a shop: all copied, all or nothing, one
  [Undo] (#i90.1, "how people will shop").
* Every window's top line: "N selected ✕" (✕, Escape or a drop
  clears it, #i93.1).  Selecting is not an action: no [Undo] (#i94).

## As Built (#S9-#S10, 2026-12-06 noon)

* Preview tab: `tabs.PREVIEW`, `Tab.is_preview()`, `is_glued()`,
  `TabWindow.preview_place()`, `first_free()`; `Tabs.set_preview()`,
  `keep_problem()`, `keep()` (`ALREADY_OPEN`).  `gui/tree_preview.py`
  is the tab's view only (`hovered()`, `settled()`, `show_node()`,
  `stop()`).  `Window.preview_box`, `preview_toggle()`, `tab_keep()`,
  `preview_title()`, `tab_widget()`; `TabBar.keep_box`, `on_keep`,
  `glued`, `make_closer()`; theme `preview_tab`.  MCP
  `preview_toggle`, `tab_keep`; `tree_hover` "" keeps the node.
* Top level: `App.top_layers()`; `tree.whole_tree(layers, design)`,
  `guide_node()`, `layer_node()`, `notes_layer_node()`; `Node.switch`;
  `TreeView` `SWITCH_ROLE`, `box_changed()` (deferred `on_switch`),
  `SHOW_IN_TREE` line.  [Add Source] on the top line (`ADD_SOURCE`).
  MCP `layer_switch` ticks a top node's box (`top_boxes()`);
  `overlay.switches` holds `UPDATE`, `REMOVE`.

## #S9-#S11 as Decided (2026-12-06, #i39-#i70)

* The preview is a tab, read only (scrolls, nothing edits, links
  inert): a lookout, never the node's tab, so #0 (one tab per node in
  every window, #b08) does not apply to it.
  * "Preview ☐" on the tree tab's line ([Prev New] [Next New] [Clear
    New]) opens it, glued right of the tree tab, not draggable; teal
    with the tree's dark blue outline; the tab reads "Preview: NAME ☐
    Keep ×" (#i42, #i48, #i58).
  * It shows the node the pointer rests on (the same pause); leaving
    the tree keeps the last (#i40a).  Contents change, widths never.
  * Ticking Keep makes it the node's own tab (ordinary colours, the
    box and "Keep" gone) and a new preview opens in its place,
    Preview still ticked (#i62).  Keep is greyed when the node already
    has a tab: "Already open: click its tab" (#i61).
  * Its × unticks Preview (#i60).  Preview's state is kept across
    restarts (#i43).  The hover region, its width squeezing and
    restoring go (`show_preview()`, `hide_preview()`,
    `give_preview_room_back()`; #i44); its page and "No documentation
    present" plus issue lines stay.
* Every layer a top node that never goes (#i49, #i50, #i53a, #i54):
  * Each shop and each notes layer: one's shops, Private Notes
    (mine), Important, Other, followed shops, followed notes,
    Internal, the Guide, the example shop, scraftcam's notes; then the
    design (no box) (#i55).  Nothing mixed: content is shared only by
    copying (drag a node onto one's shop).  `gui/one_tree.py`'s
    merging goes; `short_names()` may go too.
  * A checkbox before the name (Qt's item check state, tooltip "Show
    this layer"), and a line "☑ Show in Tree" at the tree's top
    (#i58, #i59, #i63).  Standard layers ticked at first; new ones
    ticked.  Kept as `hidden_layers` in the settings (#i43).
  * Unticked: the name and its issue summary, no triangle; its notes
    and items leave the pages and tree; tabs from it stay, greyed
    (#i56); a previewed node's layer unticked: "No documentation
    present" (#i69).
  * Notes layers' children are the pages they note; Important's and
    Other's, the nodes with issues: pointers, italic, opening the
    node's one tab (#i68).
  * [Add Source] on the top line beside [Add Shop]; Update and Remove
    on a followed layer's own panel ([Update Source], [Remove
    Source]); the switch row (`gui/layer_switches.py`) goes (#i57).
* MCP: `tree_hover`, `preview_toggle`, `tab_keep`, `layer_switch`
  ticking a top node's box (#i70); the audit routes the Keep box and
  the tree's boxes.
* Steps: #S9 the preview tab; #S10 the top level as layers; #S11 the
  switch row and hover region deleted, tests, suites, then a tour.

## As Built This Morning (where the code is)

* Checks: `program/overlay/checks.py` (`Issue`, `Severity`,
  `Report`, `walk()`, `name_checks()`, `check_layers(layers, hooks,
  checked)`); `program/shop_checks.py` (`CHECKS`: refused or
  unreadable `.toml` by each kind's own format, no template, origin
  gone, notes in a shop, orphaned/detached notes, missing
  `README.md`, stale `.html`); `python3 -m
  scraftcam.program.check_layers [DIR...]`.
* Issues: `program/issues.py` (`node_page()`, `write_issues()` into
  `~/scraftcam/issues/important/` and `other/`, `broken()`,
  `Checker` caching read-only layers); `App.check_layers()` at each
  `reload_tree()`, `App.issue_places`, `node_issues()`.
* Node notes: `notes.Note.node`; `node_notes()` (own, then layers in
  order, alphabetically), shown numbered under the title
  (`with_notes()`, `under_title()`); `notes.home_layers()`:
  Important, Other, Internal (`~/scraftcam/internal/`) read before
  the followed.
* Switches: `program/overlay/switches.py` (`HIDDEN_LAYERS`, `MINE`,
  `FIXED_COLORS`, `color_of()`, `Switch`); `App.switches()`,
  `switch_layer()` (reloads the tree); settings `hidden_layers` (an
  old `hidden_notes` read as it); MCP `layer_switches`,
  `layer_switch`, `layer_source`, `layer_add_source`.
* Tree: `whole_tree()` returns a holder (`TOP_PATH`, never shown):
  shops (`App.tree_shops()`, `one_tree()`), Private Notes
  (`NOTES_PATH`, `notes_node()`, `App.private_notes()`), the Guide
  (`ROOT_PATH`, kind ROOT), the design.  `Node.layer` greys another
  layer's nodes.  Marks: `TreeView.mark()`, `labelled()`, `remark()`,
  `show_issues()`, `on_mark()`, `open_issues()`; MCP `issue_mark`.
  `Window.issue_lines()` -> `Panel.issue_lines`,
  `TreePreview.lines_of`.  The tree's page icons are gone
  (`DOC_ROLE` kept for `doc_page`).  [Add Shop] on the top line.
* Tests: fast `test_layer_checks`, `test_node_notes`, `test_issues`,
  `test_one_tree`, `test_settings`; Qt `test_issue_layers`,
  `test_layer_switches`, `test_issue_marks`, `test_top_level`;
  `qt_app.pat_garage()`, `qt_app.unwrapped()` skips Guide and
  Private Notes.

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

## Decided Earlier (still in force)

* Layers (Details.md "### Layers"): every tree a layer; only the
  user's shop and notes are written; names follow Windows' rules,
  case ignored; every TOML says `format = "N.M"`; `python3 -m
  scraftcam`; `scraftcam/` = `program/`, `layers/`, `data/`.
* Notes (#e86-#f36, Details.md "#### Notes"): Markdown, shown in the
  page after their paragraph between `***` lines, never written into
  it; one blue (`#3a78e0`); followed layers in their colours, "Note
  (NAME):"; [Private Notes] makes a note from highlighted words or
  opens the manager; the note editor tab ("Notes: PAGE"); sealing
  (#f14).  Asked, not answered: #f34 ("Note:" kept out of the left
  side, recommended), #f36b ("18 private notes" line, recommended);
  #f35 [Delete Note], #f36 the manager's list as a summary.
* Pages: a `README.md` per node, links only down; `.md` the source,
  `.html` generated and committed; search by glob; the [Edit] tab
  and the user's own editor (Emacs first).  Releases (#d01): one
  tagged commit uploaded unchanged; nothing uploaded yet.
* Later: #e62 (Emacs not raised on KDE Wayland), #f29 (an outer
  scroll bar on short panels), #f27 a stray `ValueError` traceback in
  Qt tests (`own.toml` not under `example_shop`), the shipped pages
  (#S14 of an earlier round), #e47 record searches, #d27 a page's
  link back up.

## Reminders (documents to bring up to date)

* #616-#618: `README.md`'s "Trying It", `scraftcam/gui/README.md`,
  stale `show_demo.py` and `lcnc_hmi.py` names.
* For shop owners: The Layout; outline letters as keys; per-tool
  `.svg`s; outlines and assemblies; layers, switches and issues.
* Snap Firefox can not open hidden directories; Vim and Emacs save
  by renaming; `markdown-it-py` needs `.enable("table")`.
