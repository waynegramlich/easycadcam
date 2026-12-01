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
