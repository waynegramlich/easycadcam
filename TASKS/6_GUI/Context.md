# LLM Agent Context Log

Squeezed 2026-12-01 (fourth time, before a commit): decisions in
force and where things stand; the history is in `hg` and `git`
(before: `git show 72b4ab2:TASKS/6_GUI/Context.md`).  Issue numbers
are sticky (code comments cite them); the next is in
`TASKS/Issue_Counter.md`.  Steps are #G1-#Gn (the user).

## Where It Stands (2026-12-01 14:20)

* #G1-#G15 built, tested, committed (last: `72b4ab2`, then the lazy
  outline editor and #b30-#b40 to commit).  Both suites green: fast
  489, qt 520 (11 skipped).  Next: #G16, the user's on-screen tour
  from a scratch copy (the user will try more than the checklist).
* Left for the tour (no headless test reaches them): Escape in a
  real drag (#b20), Wayland raising another window (#b18), the
  window widening (#b21), whether the look reads clearly; an [Undo]
  with no recorded focus opens the changed file's folder tab (#a16).
* `docs/basics.md`: the user's text, then Claude's proposal after
  `<!-- Proposed Replacement -->` (#a97); the user will rewrite it.
* Old open items: #a68 (circles now say "draggable"), #207 (done:
  `test_gui_layout`), #208 (done), #163 tables in a shop item, #164
  a Tool Table tab, #165 the Job tab (waits on `T.npfetc~5.4`), the
  user's test shops in `/tmp/garage_shop`, `/tmp/copy_shop`,
  `/tmp/fred` (delete when the user says).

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
