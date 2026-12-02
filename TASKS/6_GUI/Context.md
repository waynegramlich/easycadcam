# LLM Agent Context Log

Squeezed 2026-12-01 23:00 (fifth time, after `a36a795`): decisions in
force and where things stand; the history is in `hg` and `git`
(before: `git show a36a795:TASKS/6_GUI/Context.md`, and earlier
`72b4ab2`).  Issue numbers are sticky (code comments cite them); the
next is in `TASKS/Issue_Counter.md`.  Steps are #G1-#Gn (the user).

## Where It Stands (2026-12-02 11:05; resume here after `/clear`)

* 2026-12-02: #c02-#c36 (closed tabs encroach, several tabs
  selected and dragged, eyes copied, `tab_view`/`tab_picture`, no
  sliver) built, toured by the user and committed after this note;
  qt 562 and fast 494 green (11 skipped), four checkers clean.
  Then #c32a: a region that leaves the splitter gives its width
  (and handle) to the nearest open views beside it, half each
  (`Window.give_to_neighbours()`, `open_beside()`, `shown_widths()`;
  `test_leaving_tab_widens_its_neighbours`, mutation-checked).  #b80:
  `qt_app.garage()`, `example_drill()`; `pylint -j 1` clean.
* #G1-#G20 built, tested and committed (last `a36a795`; qt 555 and
  fast 490 green, 11 skipped).  #G18-#G20 (this evening): tab focus
  from any press, drop feedback of our own, tabs over regions, the
  tree's sliver, handles only where they move, browser-like drops.
  The user: "very natural and very browser tab like".
* Not yet toured: #b56's "Let go: new window" strips during a real
  KDE Wayland drag (does the `OUTSIDE_MS` timer fire inside
  `QDrag.exec()`?), and light/dark (R8, #b59).  #b82 (a handle
  "unstuck" after a resize) never reproduced.
* #b80 (pre-existing, from `fb23909`): `pylint -j 1` duplicate-code,
  the "Garage" shop set-up in `tests/qt/test_gui_window.py` and
  `tests/qt/test_tab_bar.py`; a helper in `tests/qt_app.py` fixes it.
* Later, outside this task: #b48 Claude draws every tool template
  (`T.tfo~6.5`); #b47 "Outline" to become "2D editor", gradually.
  351 old files in the user's `~/.scraftcam/drive/` from earlier
  test runs, left for the user.

## Recording and Measuring (2026-12-02, #b93-#b97)

* #b93: `gui/measure.py` (`measure()`, `problems()`): each tab
  against its region in pixels; MCP `tab_regions`;
  `test_tabs_random_gui` checks it after every step (it found the
  user's bug at once: seeds 9 and 10).
* #b97a (agreed): beside the closed tree, a closed neighbour's strip
  widens by its share of the tree tab's overhang; beside the open
  tree, the tree keeps a closed neighbour's share as least width
  (`Window.tree_overhang()`, `tree_kept()`); the tree's tab is
  centred but takes no more than each neighbour's slack
  (`TabBar.slack()`, `tree_start()`, `make_room()`).
* #b95: MCP `handle_drag handle= by=` (Qt mouse events on the
  handle) and `window_resize width= height=`; #b94 added
  `window_close`, `recording_file`, `replay file= [upto=]`.
* #b94: every shown run records into
  `/tmp/scraftcam_YYYY-MM-DD_HH:MM.rec` (the user's place and
  name; headless runs never), TOML: the starting layout, then
  `[[steps]]` (time, MCP call, arguments, problems after it).
  `gui/gui_recorder.py`; `window.recorded()` decorates the tab
  methods; handles (`GripHandle.pressed_at`), spontaneous resizes
  and closes, [Undo]/[Redo]; `put_tabs` and the layout restore are
  quiet.  To replay: `python3 -m scraftcam.gui.gui_recorder layout
  FILE HOME` into a scratch home, start the GUI there, MCP `replay`.
  A tree click is recorded as `select path=NODE`.  Not yet tried live.

## Closed Tabs Encroach (2026-12-02, being worked through; build nothing yet, #c05)

* The user: screen width is scarce; every closed tab may encroach
  on its neighbours, not only the tree.  #c02a: a closed tab's
  stripe is grey, a handle wide (the tree's green), its name a
  tooltip.  #c04a: the open tree's 8 px sliver stays.  #c03 (the
  user): something always sits directly under a closed tab: a thin
  stripe at its left, centre or right, or else today's block (the
  tab's least width); people will alternate open and closed tabs
  to avoid blocks.
* Agreed 2026-12-02: #c06a a closed tab's tab gives its extra width
  only to an open view beside it: both open, a stripe (#c07a
  centred, half from each); one open, a stripe on the closed side;
  none (inside a run of three or more, or at a window's end beside
  another closed tab), a block.  #c08a the open tree's sliver may
  only overhang open views (likewise a closed tab overhanging the
  tree limits its squeeze on that side).  #c09a blocks always show
  the name.  #c10a neighbours may change between stripe and block
  when an eye opens or closes.
* Built 2026-12-02 08:26-08:32 (not yet tried on screen):
  `tabs.Shape`, `tabs.shapes(eyes)`; `Window.overhangs()` (replaces
  `tree_overhang()`, `tree_kept()`), `STRIPE` (a handle wide);
  `TabBar.set_spans(spans, shapes)`, `wanted_place()`, `squeezed()`
  (replace `slack()`, `tree_start()`, `make_room()`);
  `measure.placed()` checks each shape.  Tests: `ShapesTest`,
  `RegionsTest.test_runs_of_closed_tabs`,
  `test_tree_beside_a_closed_tab`, `test_closed_tree_beside_a_stripe`;
  two mutations caught.  #b97a's widened strips are gone.
* #c13a (dark edges on strips) replaced by #c15a/#c16 (agreed): a
  stripe with an open view somewhere on each side is the one slider
  (`ClosedStrip.set_movable()`, grip dots via `views.draw_grip()`,
  sideways cursor, `Window.move_stripe()`/`stripe_dragged()`); the
  handles beside a stripe are plain lines.  MCP `stripe_drag node=
  by=`, recorded as `stripe_drag`.  Not yet seen by the user.

## Selecting and Dragging Several Tabs (2026-12-02, agreed, not built)

* #c19a a click on a tab's yellow circle toggles it: hollow when
  not selected, filled when selected, several at once.  #c20a
  dragging a selected tab's circle takes every selected tab, in
  order: on the desktop, one new window (with its own tree tab); on
  a bar, together at the marker; one [Undo]; an unselected tab drags
  alone.  #c21a a selected tree tab stays in its window (it moves
  only along its own bar).  #c22a the selection clears after a drop.
* #c23a the "no" cursor over other programs is KDE's (Firefox does
  the same); #c25a the drag picture is the tab(s) alone over our
  windows, plus "Let go: new window" outside them (fallback: one
  picture saying so); #c26a several tabs drawn in a row.
* #c27a each window its own selection, a drag takes only its own
  window's; the user added: clicking a circle in another window
  clears the previous window's circles (one window selects at a
  time).  #c28 (the user's): a running machine's tab has a red
  circle; any click on it only says "Operating machines can not be
  selected." (top line; tooltip too); it can not be dragged.  A tab
  selected when its machine starts is unselected and turns red.
* Built 2026-12-02 09:38-09:43 (not yet tried by the user):
  `Tabs.move_many()`, `to_desktop_many()`; `DragCircle` (owner,
  place, selected, running; click toggles, press and move drags);
  `TabBar.on_circle`, `selected`, `running`, `row_picture()`,
  `DRAGGING`/`DRAG_PICTURES` switched by `show_strips()`;
  `Window.selected`, `circle_clicked()`, `dragged_nodes()`; MCP
  `tab_select`.  Whether KDE redraws the picture mid-drag is
  untried (#c25 fallback b).
* #c29a a drop anywhere over a window lands on its bar at the place
  nearest the pointer (the marker shows as soon as the drag is over
  it), own window too; #c30a a tree item over the tree is left to
  the tree (`Window.beside_bar(point, data)`).
* #c33/#c34a (the user): a tab's eye is copied from the drag site
  to the drop site (`Tabs.move()` keeps it; the target keeps a view,
  #b08i).  #c35a: MCP `tab_view node=` (model eye vs the eye drawn,
  shape, region, what the view shows: tree rows or sliver, panel
  title and inner tab, strip) and `tab_picture node=` (PNG in
  `~/.scraftcam/screenshots/`, read with Read).
* #c36 (the user): an open tab is never narrower than its tab, the
  tree's too; one that is would be a bug.  The open tree's sliver
  (#b88, #c04a) is gone (`show_sliver()`, `SLIVER`); `measure`
  reports any open view narrower than its tab.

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

## Tabs Like a Browser (agreed 2026-12-01; regions 20:00-22:30)

* Each window: top line [Stop All], [Undo] [Redo] with what Undo
  would undo, the message, [Exit]; under it the tab bar, then the
  regions side by side in the splitter.
* A tab: yellow drag circle, eye, name, X (none on the tree tab);
  the focused tab highlighted; a press anywhere in a pane, or Tab /
  Shift+Tab into it, focuses its tab (#b57; not a window made active
  again).  Inner tabs (a panel's [Fields] etc.) are flat words, the
  chosen bold and underlined (#b15).
* The order is the user's and never changes (#b66).  Tab i sits
  exactly over region i, edges lined up (#b70): an open tab's region
  is its panel, a closed tab's a grey strip exactly its least width
  showing its name (#b68).
* A tab's least width: circle, eye, three letters and "..." (and "▶"
  when running), X (#b64, #b65); names shortened only when short of
  room.  An open panel's least width is its tab's (its content
  scrolls inside, #b55, #b69); a window's least width the sum, so it
  refuses to shrink below it and widens only as far as an action
  needs (a new tab, an eye opened, a tab dropped in, a layout
  restored), even past the screen (#b74-#b79).  The program never
  shrinks or moves a window (#b50 as amended).
* The tree tab (green: soft, darker with a bold edge when focused,
  #b72; any place in the order): open, squeezable from either side to
  an 8 px green sliver (#b88), its tab centred over it and its
  neighbours' tabs moved aside (#b89); closed, a green band a handle
  wide, its tab centred over it (#b92).
* Handles: only where they can move, an open region somewhere on each
  side (#b86); elsewhere a 2 px divider line, no grip, no mouse
  (#b91).  A new or reopened tab gets an equal share (#b73c).
* #b08: an item has at most one tab, in one window.  A tree click
  opens its tab right of the focused one, or focuses the tab it has
  (another window raised; "Shown in window N.").  A window always
  shows a view: the last open eye is greyed, saying why (#b08i, #b83).
* Drags (#b08d-#b08j, #a98): along the bar to reorder, a yellow
  marker centred in the gap where it lands (#b56); level with the bar
  beside it, at that end; onto another window's bar; onto the
  desktop for a new window (green edges and "Let go: new window"
  while outside, #b56); elsewhere a drop springs back; Escape cancels.
  Tree items dragged onto a bar or the desktop open there (onto a
  shop's item they copy, #G3).
* Items come and go (#b12): a tab whose item went closes and is
  remembered; [Undo] bringing it back reopens it in place.  A book's
  chapters share the book's one tab (#b08c).  Keys: Ctrl+Tab,
  Ctrl+Shift+Tab, Ctrl+W (#b06).
* [Undo] covers tabs and windows too (#b54): eyes, Xs, moves, drops,
  a window closed; not clicks that only open or focus a tab; runs on
  one tab merge; tab entries not kept across restarts.
* Running machines (#b07, #b08h): tab marked red "▶", X greyed; eye
  greyed open unless the controller's `keep_shown_while_running` is
  false (#b07a).  A window holding a running machine refuses to close.
* Layout (version 3, #b28): each window's tabs, eyes, widths, focus;
  restored read only, machines never started.
* Panels: Up/Down move between fields (#b44); a tool or template says
  so under its title (#b45); lettered fields show "diameter (D)"
  (#b46).  The outline editor's button rows wrap (#b62).

## Where Things Are

* `scraftcam/tabs.py`: `Tabs`, `TabWindow`, `Tab`, `Closed`, `TREE`;
  the rules, no Qt.
* `gui/tab_bar.py`: `TabBar` (`show_tabs()`, `least_width()`,
  `set_spans()`, `line_up()`, `tree_place`, `place_at()`,
  `take_drop()`, `show_mark()`/`mark`, `number`), `ShortenedName`,
  `TabFrame`, `EyeButton`, `DragCircle`, `DragWatcher`,
  `show_strips()`/`STRIPS`, `run_drag()` (tests replace it),
  `watching()`, `BARS`, `TAB_MIME`, `RUNNING_MARK`, `KEPT_SHOWN`.
* `gui/window.py` `Window`: `show_tabs()` (regions in order),
  `draw_bar()`, `set_least_widths()`, `show_movable_handles()`,
  `line_up_tabs()`, `tree_overhang()`, `show_sliver()`,
  `strip_for()`/`strips`, `focus_pane()`, `beside_bar()`, `fit_tree()`,
  the drags and moves (`move_tab()`, `tab_to_desktop()`,
  `node_to_tabs()`, ...), `record_tabs()`.  Module: `ClosedStrip`,
  `PaneWatcher`, `PaneFocus`, `user_chose()`, `SLIVER`,
  `redraw_windows()` (only `WINDOWS`).
* `gui/views.py`: `Panel` (`inner` in `scroller`, #b55),
  `GripHandle.set_movable()`, `HANDLE_WIDTH`, `DIVIDER`, `TreeView`,
  `DragCircles`, `NODE_MIME`, `DROP_TAKEN`.  `gui/flow_layout.py`:
  `FlowLayout`, `ShownPageTabs`.  `gui/theme.py`: `tree_tab`,
  `tree_focus`.
* MCP (`gui/window_exposed.py`): `tabs`, `tab_name`, `tab_eye`,
  `tab_close`, `tab_drag`, `tab_to_desktop`, `node_to_tabs`,
  `node_to_desktop`, `tab_key`, `select`, `status`, `start`, and more.
* Tests: `tests/qt/test_tab_bar.py` (`RegionsTest`, `LeastWidthTest`,
  ...), `test_tabs_random_gui.py` (its invariant: each tab's region at
  its place), `test_tab_looks.py`, `test_flow_layout.py`,
  `test_gui_window.py`, `test_window_exposed.py`, `test_mcp_audit.py`;
  `tests/fast/test_tabs.py`, `test_tabs_random.py`.  Tests never
  change the application's theme.

## The Tour Setup (#a42a, #a47a, #a49a)

* Copy the package to the scratchpad (`rsync`, no `.git`/`.hg`),
  a scratch home; note `git status`, `hg status`, real
  `~/.scraftcam/` times before.  From the copy: `python3 -m
  scraftcam.run --mcp 8790 --wait` (background), then
  `python3 -m scraftcam.exposed.client --port 8790 call start
  home=SCRATCH/home`.  The first start downloads PySide6 into the
  scratch home.  The user presses everything; Claude never stops the
  GUI.  After: compare git, hg and `~/.scraftcam/` times.
* Faster: link the scratch home's `packages` to `~/.scraftcam/packages`
  (no download).  Set an example up over MCP (`select path=...`,
  `tab_eye node=...`, `tab_close node=...`): the user asked that
  examples be shown in the live GUI this way, not as drawings.
