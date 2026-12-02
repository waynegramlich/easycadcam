# LLM Agent Context Log

Squeezed 2026-12-01 (fourth time, before a commit): decisions in
force and where things stand; the history is in `hg` and `git`
(before: `git show 72b4ab2:TASKS/6_GUI/Context.md`).  Issue numbers
are sticky (code comments cite them); the next is in
`TASKS/Issue_Counter.md`.  Steps are #G1-#Gn (the user).

## Where It Stands (2026-12-01 20:15; resume here after `/clear`)

* #G1-#G18 built and committed (#G18 in the commit after `6a9cebe`;
  qt suite 547 green, 11 skipped).  #G18: #b59 redraw only
  `WINDOWS`; #b57 `PaneFocus` (an application filter on presses and
  focus-ins, ~1.8 us per event, measured), `Window.focus_pane()`;
  #b56 `TabBar.mark` (insertion marker), `show_strips()`/`STRIPS`
  ("Let go: new window" after `OUTSIDE_MS` outside; its test calls
  the timer's slot, as timers did not fire within the long suite);
  bars keyed by a counted `TabBar.number`, not `id()`; #b55
  `Panel.inner` in `Panel.scroller`; #b62 `gui/flow_layout.py`
  (`FlowLayout`, `ShownPageTabs`) for the outline editor's button
  tabs, least width 824 -> 203 px, `role_line` wraps.  Built, then
  replaced by the design below: #b58 (tabs over panes, hidden ones at
  the right end), #b60 (tabs out of view at the bar's ends), #b61
  (`scroll_to`), `LEAST_PANEL`, the sideways `Window.panes`.
* The tour of #G18 (18:51): R1 and R2 led to the redesign below; R3-R7
  not yet toured.  A tour GUI may still be running (port 8790, from
  the scratchpad): the user exits it.
* #G19b-#G19e built (20:14-20:31, hg only; qt suite 551 green):
  `tab_bar.ShortenedName` (`keep` letters, `shown()`), `least_width()`
  (the frame's `minimumSizeHint()`); `line_up()` one rule, tab i over
  span i; `window.ClosedStrip`, `Window.strips`, `strip_for()` (a
  closed tab's region; its pane hidden at the splitter's end);
  `theme.Colors.tree_tab`/`tree_focus`; `Window.set_least_widths()`
  (each open pane's minimum its tab's; the splitter's minimum the sum
  and handles, which the layout makes the window's); `Window.panes`,
  `scroll_to`, `LEAST_PANEL` gone.  Found: a window re-activated sent
  a FocusIn that moved the tab focus to the tree; now only presses and
  Tab/Shift+Tab focus-ins count (`window.user_chose()`, `USER_FOCUS`).
* #G19f done (20:33-20:35): all four checkers clean over the seven
  changed files; qt 551 and fast 490 green.  #b80 (pre-existing, from
  `fb23909`): `pylint -j 1` duplicate-code, the "Garage" shop set-up
  in `test_gui_window.py:689-698` and `test_tab_bar.py:607-616`; a
  shared helper in `tests/qt_app.py` would fix it.
* #G19 committed (`595e492`); its tour led to #b81-#b90.
* #G20b-#G20d built (21:20-21:32, hg only; qt 554 green):
  `views.GripHandle.set_movable()` (no width, no paint, no mouse),
  `Window.show_movable_handles()`; `window.SLIVER` (8), the tree's
  least width, `show_sliver()` (green, its contents hidden while
  narrower than its tab), `tree_overhang()` (its tab's room added to
  its open neighbours' least widths); `TabBar.tree_place`, `line_up()`
  centres the tree tab over a narrower region and pushes the others
  aside; the tree closed has no region (`boundary()`, `region_of()`),
  regions placed by a running count in `show_tabs()`.
* #G20e done 21:34.  The tour (21:40-22:30) found #b91 (immovable
  handles: a 2 px divider line, `views.DIVIDER`, painted darker) and
  #b92b (the tree closed: a green band a handle wide, its tab centred;
  `boundary()`/`region_of()` gone); then the insertion marker centred
  in the gap, and a drop level with the bar, beside it, lands at that
  end (`TabBar.take_drop()`, `Window.beside_bar()`).  The user: "very
  natural and very browser tab like".  qt 555, fast 490 green.
* Next: the commit (#G20f), then later: R1-R8 not all toured (#b56's
  strips on KDE Wayland, R8 light/dark).
* Tour notes: the user runs Kubuntu (KDE Plasma, Wayland);
  light/dark by `plasma-apply-colorscheme BreezeLight` / `BreezeDark`.
* Later, outside this task: #b48 Claude draws every tool template
  (`T.tfo~6.5`); #b47 "Outline" to become "2D editor", gradually.
  351 old files in the user's `~/.scraftcam/drive/` from earlier
  test runs, left for the user.

## Tabs Over Regions (agreed 2026-12-01 evening, #b64-#b79)

From the tour of #G18: the user's order of tabs is never changed,
whatever is hidden, narrow or scrolled.  This replaces #b58's
"hidden tabs at the right end", #b60a and #b50's sideways scroll bar.

* Tab i sits exactly over region i of the splitter, edges lined up,
  closed tabs included; the order never changes (#b66, #b70).
* A tab's least width: circle, eye, the name's first three letters
  and "..." (and "▶" when running), the X (#b64, #b65).  Longer
  names are shortened only when short of room.
* A closed tab's region is a strip exactly its least width, showing
  its name left to right, cut off (#b68).
* The tree tab: green (soft; darker with a bold edge when focused;
  light and dark; unlike the "Let go" green), no X, never closed;
  its least width circle, eye, "Tre..."; the tree scrolls inside
  itself (#b71, #b72).
* An open panel is at least its tab's least width; its content
  scrolls inside (#b55, #b69a); `LEAST_PANEL` goes (#b74).
* A new or reopened tab gets an equal share; the user adjusts with
  the splitter handles (#b73c).
* A window's minimum width is the sum of its regions' least widths
  (and the handles): it refuses to shrink below it and widens only as
  far as an action needs (a new tab, an eye opened, a tab dropped in,
  a layout restored), even past the screen: the user un-maximizes
  and moves it (#b74-#b79).  #b50 becomes: the program never shrinks
  or moves a window, and widens one only as far as an action needs.
* Several windows: each its own sum; a tab moved in widens the target
  if needed, the source never shrinks by itself (#b79).

## #G19 Steps (agreed 2026-12-01 20:10)

* #G19a this section and the counter (#b80); in the commit.
* #G19b `TabBar.least_width(place)` and names cut with
  `QFontMetrics.elidedText()`, never below three letters; tests.
* #G19c `line_up()`: tab i over region i, closed ones included; the
  #b58 right end, the #b60 ends, `MIN_TAB` and the scrolling on a tab
  click go; old tests rewritten.
* #G19d a closed eye collapses its pane to a strip (its name, cut
  off) instead of hiding it; the tree tab green, no X, never closed;
  `test_tab_looks` pictures, light and dark.
* #G19e least widths on every pane, the window's minimum the sum,
  set after every tab change; equal shares (`fit_tree()`); the
  sideways `Window.panes`, `scroll_to`, `scrolled_to()`,
  `stop_scrolling()` go; tests: shrinking stops, a new tab widens to
  exactly the minimum, a tab moved in widens the target, a restore.
* #G19f the checkers, the full qt suite, mutation checks, the MCP
  audit (the tree tab's eye goes).
* #G19g the tour (R1-R7 adjusted), fixes, the commit.

## The Tree and Handles (agreed 2026-12-01 21:00, #b81-#b90)

From the #G19g tour: a handle that can not move looked broken.

* #b86: a handle is shown only when it can move: an open region
  somewhere on each side of it; others are not drawn at all.
* #b84b: every tab but the tree exactly covers its region; a closed
  one its strip (its least width, its name); strips in a row side by
  side (#b85).
* The tree (green, may sit at any place in the order) is the one
  exception:
  * Open: squeezable from either side down to an 8 px green sliver
    (#b88a); narrower than its tab, the tab overhangs both neighbours
    equally, centred (#b89a).
  * Closed (its eye kept): no region; with open views on both sides,
    the handle between them sits under the middle of the tree tab;
    with one, that one takes the space under it.  Neighbouring strips
    keep their width and shift; the nearest open panel gives up the
    room (#b90a).  The user may change #b89/#b90 after trying them.
* #b82 (the handle "unstuck" after a resize) not reproduced; #b83
  (one open view always) stands unless the user says otherwise.

## #G20 Steps (proposed 2026-12-01 21:00)

* #G20a this section, the counter (#b91).
* #G20b handles: `GripHandle` drawn with no width, no grip and no
  mouse when it can not move (#b86), recomputed after every tab
  change; tests: tree open alone shows no handle; a strip between
  two open panels keeps both.
* #G20c the tree open: least width the sliver, its tab centred over
  it and its neighbours' tabs moved aside; the window's least width
  counts the tree tab; tests.
* #G20d the tree closed: no strip; its tab over the handle between
  its open neighbours, or over the one open neighbour; strips shift;
  tests, the random GUI test's invariant.
* #G20e the checkers, the qt and fast suites, mutation checks.
* #G20f the tour (R1-R8 and the tree), fixes, the commit.

## How Claude Works Here (the user, 2026-12-01)

* No memory files of Claude's own: a lasting rule is proposed for
  `aicontexts` or an existing `Context.md`.
* No yes/no questions and no question dialogs (`AskUserQuestion`):
  ask in the text, with the real range of answers, numbered.
* #0: EVERY GUI action gets an MCP call, built with it, so Claude
  tests by hand and in suites; `tests/qt/test_mcp_audit.py` fails on
  a shown button with no MCP route.
* Work in timed chunks (`date`), checkpoint in `hg` often; the user
  is a big fan of test suites; mutation-check new tests (break the
  code in a scratch copy, see the test fail).

## Decisions in Force

* Qt (PySide6 from `packages.require`), Linux (Wayland) and Windows,
  no macOS.  `python3 -m scraftcam.run`; with `--mcp PORT [--wait]`
  the MCP port opens before Qt (`early.py`, `start(home, shop)`).
* Never crash a machine: nothing closes while a machine runs.
* Design rules (`Details.md`): modeless; no [Save] (every change
  written at once); one Undo for the whole GUI ([Undo] [Redo] on the
  top line, MCP changes marked "(MCP)"); the tree shows real things;
  a refused action is greyed where it is, with why.
* Shop data: the user's directories under version control, one item
  a `.toml`, `shops.KINDS` the schema; `~/.scraftcam/` is a cache.
* Shops: every shop a root under "scraftcam > Shops" (own "(shop)",
  followed sources, the library, read only); copying by drag or
  [Copy to ▸], all or nothing, origins in `_copies.toml`, copy state
  and side-by-side compare in the panel; New/Changed flags, hiding;
  sources are archives or paths (no `git`).

* Older decisions still in force, kept in that earlier version's
  "Decisions in Force", "The Machine Panel" and "#G1"-"#G10"
  sections: the run flags, the command port, controllers as
  templates, sketch letters, the machine panel's strip and tabs,
  LinuxCNC 2.9's modes, History's format, sources and seen files.

## Tabs Like a Browser (agreed 2026-12-01)

* Each window: top line [Stop All], [Undo] [Redo] with what Undo
  would undo, the message, [Exit]; under it the tab bar, then the
  tree and panels side by side (splitters, equal shares, #b10).
  [Tree], [+ Panel], [New Window], [Pin], [<] [>], [Close] are gone.
* A tab: yellow drag circle, eye (shows or hides its view), name, X
  (none on the tree tab); the focused tab highlighted.  Inner tabs
  (a panel's [Fields] etc.) are flat words, the chosen bold and
  underlined (#b15).
* #b08: an item has at most one tab, in one window.  A tree click
  opens its tab right of the focused one, or focuses the tab it has
  (another window raised; "Shown in window N." on the top line).  A
  closed eye's name clicked shows it (#b09).  A window always shows a
  view: when its last open tab goes, the tree's eye opens; the tree's
  eye is greyed when it is the only one open (#b08i).
* Drags (#b08d-#b08j, #a98): along the bar to reorder; onto another
  window's bar (shown, focused); onto the desktop for a new window
  (a tree tab: a new window with its tree; another tab: it alone,
  tree hidden); a drop off the bar springs back; Escape cancels.
  Tree items dragged onto a bar or the desktop open there (onto a
  shop's item they copy, #G3).
* Items come and go (#b12): a tab whose item went closes and is
  remembered; [Undo] bringing the item back reopens it in place.
  Links: a document's link to a non-page opens its own tab; a book's
  chapters share the book's one tab (#b08c); web links open the
  browser.  Keys: Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+W (#b06).
* Running machines (#b07, #b08h): tab marked red "▶", X greyed; eye
  greyed open unless its controller's `keep_shown_while_running` is
  false (default true, #b07a).  A window holding a running machine's
  tab refuses to close.
* Layout (version 3, #b28): each window's tabs, eyes, widths, focus;
  older files skipped; restored read only, machines never started.
* Tutorials (#b13, parked): outline editor now, controllers later.

## Where Things Are

* `scraftcam/tabs.py`: `Tabs`, `TabWindow`, `Tab`, `Closed` (keeps
  its `TabWindow` itself, #b31), `TREE`; the rules, no Qt.
* `gui/tab_bar.py`: `TabBar` (`show_tabs()`, drops, `place_at()`,
  `drag_tab()`), `TabFrame`, `EyeButton`, `DragCircle`, `run_drag()`
  (tests replace it), `watching()` (the drag watcher only during a
  drag), `BARS`, `TAB_MIME`, `RUNNING_MARK`, `KEPT_SHOWN`.
* `gui/window.py` `Window`: `tab_holder`, `tab_panels`,
  `show_tabs()` (panels follow tabs), `tab_panel()`, `drop_panel()`,
  `draw_bar()`, `click_node()`, `move_tab()`, `tab_to_desktop()`,
  `node_to_tabs()`, `node_to_desktop()`, `hand_over()`,
  `book_of()`, `open_chapter()`, `step_tab()`, `close_focused()`,
  `tab_running()`, `kept_shown()`, `snapshot()`/`restore()`,
  `splitter_widths()`, `widen_for()`.  `App.tabs`, `closed_tabs`,
  `follow_tabs()` (after each tree reread).
* `gui/views.py` `Panel`: `outline` is a property; a tool's editor
  waits (`outline_waiting`) until its tab opens (#b22);
  `set_current()` restyles only on a change; `HELP_ARROW`.
  `TreeView.drag_out`, `DragCircles` (row circle under the pointer),
  `NODE_MIME`.  `doc_viewer.DocBrowser.leave`.
* MCP (`gui/window_exposed.py`): `tabs`, `tab_name`, `tab_eye`,
  `tab_close`, `tab_drag`, `tab_to_desktop`, `node_to_tabs`,
  `node_to_desktop`, `tab_key`, `history_button`, `field_help`,
  plus the older `status`, `top_button`, `select`, `select_many`,
  `tree_drag`, `panel_button`, `panel_menu`, `panel_tab`, `form*`,
  `open_machine`, `open_shop`, `copy_shop`, `to_front`, `quit_all`.
* Tests: `tests/fast/test_tabs.py`, `test_tabs_random.py` (300
  seeded runs); `tests/qt/test_tab_bar.py`, `test_tab_looks.py`
  (offscreen pictures, light and dark), `test_gui_layout.py`,
  `test_tabs_random_gui.py`, `test_tab_recording.py`,
  `test_mcp_audit.py`, `test_window_exposed.py`,
  `test_gui_window.py`.  `qt_app.close_every_window()`; tests never
  change the application's theme (it once slowed later tests 2.5x).

## The Tour Setup (#a42a, #a47a, #a49a)

* Copy the package to the scratchpad (`rsync`, no `.git`/`.hg`),
  a scratch home; note `git status`, `hg status`, real
  `~/.scraftcam/` times before.  From the copy: `python3 -m
  scraftcam.run --mcp 8790 --wait` (background), then
  `python3 -m scraftcam.exposed.client --port 8790 call start
  home=SCRATCH/home`.  The first start downloads PySide6 into the
  scratch home.  The user presses everything; Claude never stops the
  GUI.  After: compare git, hg and `~/.scraftcam/` times.

## Tour Findings (2026-12-01 afternoon)

* Fixed: #b42 the message shortened in the middle, twice the Undo
  line's room; #b43 a drop on our own bar split off a window on
  Wayland (now `views.DROP_TAKEN`, `tab_bar.left_outside()`); a
  closed window's machine timer stopped.
* Agreed (14:45): #b44 Up/Down move between fields (same cursor
  place).  #b45 both: a line under the title ("A drill (a tool),
  made from the Drill outline" / "... the template every drill is
  made from") and a "Tool"/"Template" badge in words.  #b46 every
  field with an outline letter shows it, as "diameter (D)"; use the
  outline's letters (`OAL` for over all length, the common name),
  not the old sketches' made-up ones.  #b47 naming: "Outline" should
  become "2D editor" (more descriptive); to be nibbled at, not done
  at once.  #b48: Claude draws every tool template (outline file),
  so drawings and outlines agree; the user will then move dimension
  labels.  `T.tfo~6.5`'s work, not this task's.
* Built 15:20-15:27: #b44 (`Panel.step_field()`, one-line fields),
  #b45 (`Panel.role_line`, `ROLE_BADGE`, `role_kind()`; a template's
  tab "... (template)"), #b46 (lettered fields back in Fields, read
  only, `field_label()`, `field_meaning()`, `Panel.outlined`; kinds
  with no outline keep the old letter, e.g. "O", until #b48).
* #b49 found: `test_exposed_client` writes logs into the real
  `~/.scraftcam/drive/` (random ports); tests should use a scratch
  home.  Not fixed yet.
* #b50 (tour, 15:30): a new tab widened the window past the screen
  (`widen_for()`/`fit_width()`); the user: the program never sizes or
  moves its windows.  Proposed: share the width down to a least width,
  then a horizontal scroll bar, the new panel scrolled into view; keep
  restoring the saved size at start.  Paused by the user to fold in
  more tour findings.
* Tour T6 (15:35-15:50): #b51 the tree's circle before the name (a
  reserved space).  #b52 the "Can not drop here" top-line message
  outlives the drag: clear it when a drag ends.  #b53 tree drags lag
  (`drop_problem()` with file hashes on every move: cache per item
  and target); no "+" outside windows (try `QDrag.setDragCursor` for
  IgnoreAction); a tab over a panel shows "move" yet springs back.
  #b54 Undo of a drag did nothing (#a18 kept layout out of Undo).
  Agreed with the user: [Undo] covers everything but browsing (drags,
  Xs, closing windows, eyes, plus field and outline edits as now;
  not tree clicks that only open or focus a tab, #b54a2); runs on one
  tab merge until another change, edits inside a tab are their own
  entries, one History in order (#b54b); window size, position and
  splitter widths never in Undo, never changed by the program but the
  size restored at start (#b54a); reopened windows placed by the
  desktop, panels shown afresh, no machine started or stopped, tab
  entries not kept across restarts (#b54c).  To build after the tour
  with #b50-#b53.
* Fixed 15:55 (from the tour's log): a window holding only its tree
  tab crashed on every redraw (`new_neighbor()` read
  `panels[current]`), so each "Can not drop here" message crashed the
  tree's `dragMoveEvent` (32 times): #b53's stuck feedback.
  `Window.here()` for forms; test `test_tree_only_window_redraws`.
* Tour results: T1-T7, T9, T10, T13, T14 done; T8 and T12 not
  possible for the user; T11 broken (#b54); T7 no drop feedback over
  the desktop (#b53).  The user runs Kubuntu (KDE Plasma): light and
  dark by `plasma-apply-colorscheme BreezeLight` / `BreezeDark`.
* #G17 (agreed 16:43, fixes from the tour): 1 the crash fix's tests
  and commit; 2 #b54 Undo for tabs and windows; 3 #b50 no window
  resizing, shared width then a scroll bar; 4 #b51-#b53 drag polish;
  5 #b49 tests off the real `~/.scraftcam/`; 6 a short tour of what
  changed.
* #G17 item 2 done (16:45-16:52): #b54 [Undo] for tabs and windows.
  `history.Entry.layout_before/after` (opaque), `History.put_layout`
  (`no_layout`), merged runs keep the first before, the latest after;
  tab entries not saved (#b54c).  `Tabs.snapshot()` (`Snapshot`).
  `Window.record_tabs()`, `tab_title()`; recorded: eye (key "eye
  NODE"), X, move (key "move NODE"), desktop, tree drops on a bar or
  the desktop, a window closed.  `window.put_tabs()` (makes windows,
  hands panels over first, then closes extras, never a busy one;
  `PUTTING` stops recording meanwhile), `set_tabs()`.  Tests:
  `UndoTabsTest` (6).  Also: `doc_check.editors_own()` skips `.#x`,
  `x~`, `#x#` (the user's Emacs lock on `basics.md` broke two tests).
* #G17 item 3 done (16:52-16:56): #b50.  `fit_width()` only sets the
  splitter's sizes; `resize_to_wanted()`/`forget_wanted()` gone; the
  saved layout's size is still restored at start.  `widen_for()`
  shares the width (`fit_tree()`) and scrolls the new panel into
  view; `Window.panes` (`make_panes()`, a `QScrollArea` around the
  splitter, sideways only).  The window's least width (~411 px) is
  Qt's, from the top line and tab bar.  Test
  `test_new_tab_never_resizes`.
* #G17 item 4 part (16:56-16:58): #b52 the "Can not drop here" line
  cleared when a tree drag ends (`drag_nodes()`); #b53 the drop check
  cached per items and place (`TreeView.drop_checked`, reset on
  enter; not tested directly).  Left in item 4: #b51 the tree circle
  before the name, the "+" cursor outside the windows
  (`QDrag.setDragCursor`), "no" rather than "move" over a panel.
  Then item 5 (#b49), item 6 (a short tour).
* #G17 item 4 rest, item 5 (17:04-17:08): #b51 the tree's circle in a
  kept space before the name (`DragCircles` shifts the row by
  `ROW_ROOM`, `sizeHint()`); the "+" cursor (`new_window_cursor()`,
  set for IgnoreAction in `run_drag()`; Wayland to be seen); "no"
  over a panel left out: refusing the drag over the window would make
  an off-bar drop depend on the watcher alone (#b43's weakness).
  #b49: `test_start_call_stop` patches `client.DRIVE` into its scratch
  directory (kept for the whole test); 351 old files in the user's
  `~/.scraftcam/drive/` from earlier runs, left for the user.
* Tour of #G17 (17:10): S1 Undo with tabs works; S2 a closed window
  undone works; S5 circles better; S6 KDE light/dark followed live.
  Found: #b55 some panels (the outline editor) will not shrink, so
  the row scrolls; #b56 no green "+" and drop feedback does not
  update on KDE Wayland; #b57 clicking in a panel does not highlight
  its tab; #b58 the user: a shown tab should span the top of its own
  panel (tab edges line up with the panel's).
