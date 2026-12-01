# LLM Agent Context Log

## Where It Stands (suspended 2026-11-30, "good enough")

* Built and committed: #G1-#G10 (Undo/History, every shop a root,
  copying by drag or [Copy to], ghosts gone, a copy's state and
  side-by-side compare, New/Changed, hiding, sources from URLs
  without git, [New KIND]), the one root (scraftcam > Shops,
  Documentation), MCP first (`--mcp --wait`, `start(home, shop)`),
  MCP driving of panels and forms (`panel_button`, `panel_menu`,
  `form`, `form_fill`, `form_press`, `select_many`, `tree_drag`),
  and the fixes from the first on-screen tour (details below).
* Open: #a68 a standing drag hint in a draggable item's panel; tour
  steps the user has not done by eye: T11-T15 (Changed after
  [Update Source], [Next New], the comparison, hiding, [Remove from
  Tree]); the user's test shops in `/tmp/garage_shop`,
  `/tmp/copy_shop`, `/tmp/fred` (delete when the user says).
* The tour setup (scratch copy of the package, `--mcp 8790 --wait`,
  `start(home=SCRATCH/home)`, before/after snapshots) is described
  under "Agreed 2026-11-30 before the tour" and "One Root".

Squeezed 2026-11-22 (third time): only decisions in force and where
things stand; the history is in `hg` and `git`.  Issue numbers are
sticky (code comments cite them); new ones continue after #210.
Suspended while its children work; its own items resume after
`T.tfo~6.5`'s first tools.

## Decisions in Force

* Qt (PySide6 from `packages.require`, no venv); Linux (Wayland) and
  Windows; no macOS (#21, #52, #55).
* `python3 -m scraftcam.run` (#93, #103): `--shop`, `--design`,
  `--port`, `--headless`; for a machine `--program`, `--hmi-port`,
  `--solidcraft`, `--lcnc-port`, `--dry-run`.  No `--shop`:
  `shop.toml` here or in the parents (#83).  Today `show_demo.py`
  starts `serve_linuxcnc` and the GUI connects (#55).
* Never crash a machine: nothing closes until every machine is
  stopped with its spindle off (#56, #67).
* Top line on every window (#82): [Stop All] (greyed while idle; red,
  bold, boxed while any machine runs, #100), [Tree], latest message
  (red for problems), [+ Panel], [New Window], [Exit].  No right
  click, no icons.  Buttons fitted to their text (`views.narrow()`).
* No shop: "No shop yet: [New Shop]" (#97-#118); never `git init`,
  suggest `git` or `hg`.
* Tree (#119-#128): two roots (shop, design); directories first;
  tools labeled by function and size ("End mill (1/2in 2-flute
  HSS)"); every item a tooltip; bad files red "(error)"; watched.
* Panels: a row per field, `key (L)` with its sketch letter, the
  kind's sketches at the right (#19, #42); [Enable Editing] (checked
  only for a just-created item, #140) and [Edit TOML File] under the
  title (#153); a ▶ per field with how to fill it in (#149); a
  directory's panel explains it (#150).  Values checked as typed, no
  [Save] (#15).  Light and dark from the desktop (`gui/theme.py`).
* Command port (#96, #110): JSON lines on 127.0.0.1 (`status`,
  `press`, `new_shop`, `tree`, `select`, `quit`); `WINDOWS[0]` unless
  a `window` index (#191).  The HMI keeps its port 5007 (#54).
* Shop data: the user's directory under version control, one item
  per `.toml`, `shops.KINDS` the one schema; our writer's order:
  header (`name`, `kind`, `language`, `version`, `notes`), other keys,
  then tables, alphabetically (#146).  Directories `controllers/`,
  `tool_materials/`, `tools/`, `tooling/`, `stock_materials/`,
  `machines/`, `catalogs/`.
* Sketch letters (`shops.dimension_letters()`, #18-#26): a name's
  first letter, else initials of its other words, then other letters.
* Controllers (#139-#145): `controllers/` holds templates (LinuxCNC
  shipped, copied by [New Shop]); a new machine copies one
  (`template = "NAME"`); a template change is followed up at once in
  its panel ([Update], `gui/templates.py`).  Controller fields
  `vendor`, `product`, `vendor_version`, `vendor_triple`,
  `support_ended`.  A key left out is "Not initialized yet", not an
  error; running stops naming them.
* `post_processor`: left out or "linuxcnc", else a command with
  `{input}`/`{output}` (`gcode.post_process()`, not yet called).
* Deferred: installer and PyPI, a panel menu.  `scraftcam/gui/
  README.md` comes at the very end.

## Windows and Panels ("it just works", 2026-11-15)

* Any number of windows sharing one `App` (`WINDOWS`), each its own
  tree and panels side by side; each panel's title line: title, [<]
  [>], [ ] Pin, [Close] (hidden on the last panel).
* A tree click goes to the current panel unless pinned, else the
  first unpinned, else a new one (#201, `free_panel()`).  A running
  machine's panel is pinned; a machine shows in one panel only
  (#203).  [+ Panel]/[Close] widen and narrow the window (#177-#180).
* Closing a window asks to stop its machines; [Exit] asks to stop
  everything (#184).
* Layout per shop in `~/.scraftcam/layouts/HASH16.json`
  (`gui/layout.py`, version 2), restored read only, machines never
  started; never saved by tests or `--headless` (#186, #187).
* Dropped (do not bring back): detached windows and [Attach] (#157,
  #173, #185), [Bring Panel] (#192-#195), machine sections in their
  own panels (#159-#162), the minimal form (#90-#95, #168).

## The Machine Panel

* `machines/` is a list: three lines per CNC machine (name with kind,
  controller, state; details; the next-task bar), one per other
  machine, then the tools to fetch (`gui/machines.py`, #134-#138).
* A machine's panel: header (name over a bar filling as the next
  operator task nears, text the time left, "▲" within a minute, "■
  NOW" blinking: not color alone, #102, #106); strip (one run button
  Start/Pause/Resume/Restart, [Skip Tool], [Stop]); the next tool
  large; progress, position, message; tabs Setup, Tools, G-code,
  Job, Execute.  At most 5 widgets a row; the slider behind [Expert]
  (#79); no speeds-and-feeds table (#72).
* Per machine kind fields (mill only now, #137); a small controller
  interface, LinuxCNC only now (#138).
* LinuxCNC 2.9 changes mode only when stopped: MDI, Set Origin and
  jogs are refused while a program is paused; G54 is not kept
  between starts (from `T.mlcp~3.4`).

## Where Things Are

* `scraftcam/gui/`: `app.py`, `fields.py`, `views.py`, `window.py`,
  `layout.py`, `theme.py`, `tree.py`, `editor.py`, `port.py`,
  `machines.py`, `templates.py`; `scraftcam/run.py`
  (`machine_maker()`); `scraftcam/hmi/lcnc_hmi.py`, `hmi_machine.py`
  (`tool_plan()`, `next_intervention()`).
* `scraftcam/shops.py` (`KINDS`, `tool_label()`, `tool_order()`);
  `tooling/tool_models.py` writes `Tool_Models.md`.
* Tests: `test_gui_window`, `test_gui_machines`, `test_window_exposed`,
  `test_gui_templates`, `test_gui_catalogs`, `test_gui_tree`,
  `test_lcnc_hmi`.  The headless show (~1 min 50 s) passes.

## Open (numbers sticky)

* #207 tests from Claude's offscreen scripts: `test_gui_layout`, and
  in `test_gui_window` the pin rule, [New Window], [<]/[>], widths,
  a save/restore round trip, #166's backlog.
* #208 clean-up from the detach era (`show_rows_buttons()`,
  `all_panels()`, `leaving`).  #209 maybe [Reset Layout].
* #163 tables inside a shop item (axes, spindle) not shown.
* #164 a Tool Table tab: tool lengths by setter, cube or paper, `G10
  L10 P<n> Z<height>` (#80, #81, #83).
* #165 the Job tab: a directory of `.nc` files, one tool each, in
  name order (#74, #77, #78); waits on `T.npfetc~5.4`.
* #426 done 2026-11-23 in `T.og~6.9` #S1: all 10 pass.
* `lcnc_hmi.py` goes once all of it is in the GUI (#57); later the
  GUI starts LinuxCNC itself (#64), one command port (#65).

## From `T.toasl~6.8` (closed 2026-11-29)

* #703/#708 (decided, not built): a second shop's tree shown read
  only with checkboxes, [Copy Marked] into the open one.
* #877: what nodes the tree has and what they show, decided later
  (the user); `*.kind.toml` declarations are not shown yet.

## Modeless (2026-11-30, from `T.d~8` #981-#a14)

* The Design Rules in `Details.md` now say modeless, no [Save],
  one Undo for the whole GUI ([Undo] [Redo] in the tree view), the
  tree shows only real things.  The shop management design (shops
  as roots, copying by drag, New flags, sources) is in `T.d~8`'s
  `Context.md`.
* Steps here are #G1-#Gn (the user, 2026-11-30; #a19 plans them);
  `T.d~8`'s documentation steps are paused meanwhile.
* #a19 agreed, the G plan: #G1 Undo and History; #G2 every shop a
  root ([Add Shop], rename, [Remove from Tree], `sources.toml`);
  #G3 copying by drag or [Copy to ▸ shop], origin record, drop
  refusals (#a11); #G4 ghosts removed; #G5 a copy's update state
  in its panel (#983); #G6 New/Changed, [Next New], [Prev New],
  [Clear New], `_manifest.toml`; #G7 hiding (#a01); #G8 sources
  from URLs; #G9 [New] on a template (was `T.d~8` #S12).
* #G1 decisions: [Undo] [Redo] always in the tree view, the change
  as text beside [Undo] (#a16, room: #a23); one entry per action, a
  field one per visit (#a20); machines exempt (#a21, scope #a24);
  no Ctrl+Z needed, the buttons are enough (#a22).
* Agreed: the Undo text on its own line under [Undo] [Redo], the
  tree view's width, shortened in the middle, full in its tooltip
  (#a23a); a machine's shop file is undoable like any item, only
  what a machine does is exempt (#a24a); no History list in #G1
  (#a25a); a new change discards Redo (#a26a); #G1 removes
  [Enable Editing] (#a27a).
* Agreed: MCP changes go into the same History, marked "(MCP)"
  (#a28a); an outline editing run (opened in a panel until it shows
  something else or closes) is one History entry (#a29).  #G1 ready.

## #G1 Undo and History (started 2026-11-30 09:16)

* Built, checkers clean, tests pass: `scraftcam/history.py`
  (`History`, `Action` (`touch()` before a change, a directory
  covers files added), `Entry`, `Source`; merge by key until
  `seal()`; `made_by()`; a failed block is recorded too);
  `App.history` (one per App; `App` listens, windows redraw);
  `gui/undo_bar.py` (`UndoBar`, `ShortLabel`) above the tree in
  `Window.tree_pane` ([Tree] hides the pane).  Recorded: a panel's
  field writes, a tool's [Outline] values (with its `.svg`), ghost
  copies and removals, [New Machine], [New Catalog], outline saves
  (key `outline PATH`, sealed when the panel shows another item;
  the editor's attribute is `shop_history`, its own fine undo is
  its view's `history`).  MCP: `exposed.AROUND` context managers,
  `window_exposed._from_mcp()` marks "(MCP)".
* [Allow Changes] is gone (#a27): a panel's fields may be changed
  unless its shop is read only (`Panel.editing`, set in
  `_show_edit_row()`); `show_node()` lost `created`.
* Left: template [Update] follow-ups (`templates.py`); assembly files
  (`assembly_file.py` rename/write); the tree selecting what an
  undo changed; History kept across restarts in `~/.scraftcam/`
  (#991, never by tests or `--headless`).  [Copy Shop] and [New
  Shop] wait for #G2.  A catalog's linked PDF comes back as a
  copy on redo (a known limit).

## #G2 Every Shop a Root (started 2026-11-30 09:48)

* Built, checkers clean, tests pass: `Settings.shops` (the shops
  shown, in order; `dataclasses.replace` keeps it when the other
  settings change); `App.other_roots`, `listed_shops()`,
  `add_shop()`, `remove_shop()` (both recorded, settings file
  touched); `open_shop()` lists the shop; `reload_tree()` falls back
  to the next listed shop, else the library, when the shop shown is
  gone (an undone [New Shop]); `new_shop()` recorded.  Windows and
  the watcher show and watch every root.  [Add Shop] on the top
  line (after [Tree]): `AddShopDialog`, [Add] for a place holding a
  shop (units greyed), else [Make]; [New Shop] is gone.  [Remove
  from Tree] in a shop root's panel (never the library).  Rename is
  the root panel's `name` field (already there).
* [Copy Shop], [New Machine], [New Catalog] act on the shop of the
  current panel's item (`Window.selected_shop()`; the dialogs' and
  `App` methods' `shop=` keyword, `None` the first shop).
* Not done: `sources.toml` (no user until #G8: deferred there).

## #G3 Copying Between Shops (2026-11-30 09:58-10:03)

* Built, checkers clean, tests pass: `scraftcam/copying.py`
  (`copy_item()` with `ghosts.needs()`, never over a file there;
  `drop_problem()`: same shop, read only, "Already here, the same."
  or "... edited: [Update] in its panel ..." (#a11); `origins()`,
  `_copies.toml` at the To shop's top: `[[copies]]` path,
  from_shop, from_place, from_path, sha256, date).  `App`:
  `shop_places()`, `copy_targets()`, `drop_problem()`,
  `copy_item()` (recorded, `_copies.toml` touched).  Panel: [Copy
  to ▸] on a `tools/` or `tooling/` `.toml` (`is_copyable()`), its
  menu the other shops, greyed with why.  Tree: drag an item onto
  any item of another shop (`ITEM_MIME`), the tooltip saying why a
  drop is refused; the tree never moves items.
* The tree skips `_` files (#a10, `shop_children()`); the shop
  reader only reads under kind directories, so `_copies.toml` is
  never an item.  Not yet: ghost adoption keeps no origin (#G4).

## #G4 Ghosts Removed (2026-11-30 10:14-10:17)

* `scraftcam/ghosts.py` and `tests/fast/test_ghosts.py` are gone;
  `base()`, `is_template()`, `companions()`, `needs()`,
  `MATERIALS` and `COPYABLE` (was `GHOSTED`) moved to
  `copying.py`.  Gone from the GUI: `Node.library_file`,
  `keep_reason`, `is_ghost()`; `shop_tree(library=)`,
  `add_ghosts()`, `ghost_directory()`, `item_node()`,
  `sort_children()`, `directory_order()`; `App.show_ghosts`,
  `adopt()`, `drop()`; `LOCKED_ROLE`, `LockedBoxDelegate`,
  `TreeView.mark_ghost()`; [Show Ghosts], `Window.check_item()`,
  `apply_check()`.  Tests for them removed; related suites pass.

## #G5 A Copy's State in Its Panel (2026-11-30 10:20-10:23)

* `copying.CopyState` (not copied, same, update available, edited
  here, both changed, origin not found), `file_state()`,
  `item_state()` (the item's companions; the state that matters
  most, `STATE_ORDER`), `update_files()`, `update_item()` (only
  files changed there and not here; the origin's hash and date
  renewed).  `App.copy_status()` (the line, by `match`) and
  `update_copy()` (recorded).  Panel: `origin_row` under the edit
  row, `origin_line` and [Update] (greyed unless newer there and
  unchanged here, or in a read only shop).  Tests pass.
* Not done: [Compare] for "both changed"; the library is not
  watched, so a panel's line refreshes on the next redraw.

## #G6 New and Changed (2026-11-30 10:26-10:30)

* `scraftcam/seen.py`: `Fresh` (seen, New, Changed), `Seen` (each
  file's hash as last seen, by path; `look()`, `fresh()`), kept in
  `~/.scraftcam/seen/HASH16.toml` (`seen_path()`); first sight is
  the baseline (#999).  No release manifest: hashes need no old
  copy (#a07's purpose met; tell the user).
* `Node.fresh`, `fresh_count()`, `walk()`; labels "● NAME" and a
  branch's "(N new)" (#997).  `App.seen_directory` (set by
  `run.py` unless `--headless`), `seen_of()`, `flag_fresh()` (the
  library only, its own files, not the Guide's), `look_at()`,
  `clear_new()` (recorded).  Window: [Prev New] [Next New] [Clear
  New] under the Undo line; `anchor` (the item last clicked) is
  the scope (#998), kept while walking; buttons greyed with why;
  `TreeView.relabel()`.

## #G7 Hiding (2026-11-30 10:45-10:48; #a30-#a32 agreed)

* Hidden items of the library are kept with "seen"
  (`Seen.hidden`, `is_hidden()`, `set_hidden()`; per computer
  until `sources.toml`, #G8).  `Kind.HIDDEN`; `tree.gather_hidden()`
  moves each directory's hidden items into a closed "N hidden"
  item at its end (path `DIR/(hidden)`; not counted as New).
  `App.can_hide()` (library files only), `is_hidden()`,
  `set_hidden()` (recorded).  Panel: [Hide] / [Unhide] in the edit
  row (`hide_button`, `Window.hide_state()`).  `item_text()` has
  one return.  Tests pass, checkers clean.

## #G8 Sources From URLs (2026-11-30 10:53-10:57)

* `scraftcam/sources.py`: `Source`, `read_sources()`,
  `sources_text()` (a shop's `sources.toml`, `[[sources]]` name,
  url), `cache_of()`, `fetch()` (`git clone --depth 1`, then `pull
  --ff-only`; or a `.zip`/`.tar.gz` by URL or path, unpacked afresh,
  a member leaving it refused), `shop_in()` (top or one down).
  `shops.SOURCES_DIRECTORY` (`~/.scraftcam/sources/`) is read only
  in `is_read_only()`.
* `ShopRole.SOURCE`; `App.source_roots`, `source_urls`,
  `sources_directory`, `own_places()`, `followed()` (every own
  shop's sources, once), `add_source()` (fetched, then written to
  `sources.toml`, recorded), `update_source()`; sources flagged New
  and Changed, hideable, copyable from.  Panel: [Add Source] on an
  own shop's root (`AddSourceDialog`: URL, Name, [Follow]),
  [Update Source] on a followed one's.  Tests patch
  `SOURCES_DIRECTORY` in `shops` and `gui.views`.
* Not done: hidden marks still per computer (#a31 said they move
  into `sources.toml`); a source is fetched only by [Add Source] or
  [Update Source], not at start.

## #G9 [New] on a Template (2026-11-30 11:02-11:04)

* `App.new_tool_problem()` (read only shop, or no `KIND.kind.toml`),
  `new_tool()` ("New KIND", then "New KIND 2"...; the outline's
  keyed letters' defaults, `outline_defaults()`; header and
  `next_unique_id()`; recorded).  Panel: [New KIND] on a kind's
  outline (`new_button`, hidden for an outline declaring no kind,
  greyed with why when read only); the window shows the new tool.
* The G plan (#G1-#G9) is built; leftovers are listed under each.

## #G10 Leftovers (2026-11-30 11:09-11:16)

* After [Undo]/[Redo] the tree shows what changed
  (`Window.show_undone()`: the files first, then where they were;
  `UndoBar.after` takes the paths).
* The History lasts through restarts: `history.save_history()` /
  `load_history()` (`~/.scraftcam/history/history.toml`, contents
  once in `blobs/` by SHA-256, format 1); `App.keep_history()` from
  `run.py` unless `--headless`.
* Recorded now: a template's follow-up [Update]
  (`FollowUpView.history`) and an outline's move with the
  assemblies following (`OutlineEditor.move_file()`).
* `App.fetch_missing()` at start (not `--headless`).
* A followed shop's hidden items are in the following shop's
  `sources.toml` (`Source.hidden`, `App.following()`, `hide_in()`);
  the library's stay per computer.  Fixed: `is_hidden()` had kept
  looking in the library's record for followed shops.
* Branch counts: "(2 new, 1 changed)".
* Still open: [Compare] for "Changed here and in ..." (#G5).

## Agreed 2026-11-30 before the tour (#a33-#a41)

* #a33a: a copy changed both here and there shows both side by side
  in its panel (changed lines "▶"), [Take Theirs] / [Keep Mine]
  (theirs recorded as seen: "Edited here"); the same comparison
  above [Update].  #a38a: the user tours the GUI on screen, started
  stopped by Claude.  #a39a: History keeps no contents over 5 MB;
  that entry's [Undo] greyed, saying why.  #a40a: [Copy Shop] on a
  shop's root, [New Machine] on `machines/`, [New Catalog] on
  `catalogs/`, in their panels; the action rows go.  #a41a: the
  whole `fast` and `qt` groups run (in the background, time said
  first) before the commit.
* #a42a (the user: the tour never changes real files; when it ends,
  no code or data has changed): a scratch tour setup.  #a43a: a
  ~15 step checklist in chat.  #a44a: own shops "(shop)".  #a45a:
  a refused drop also said on the top line.  #a46a: fetch at start
  in the background, "Fetching ..." on the top line.
* #a47a: the tour runs from a scratch copy of the package, no
  `.allow_edits`.  #a48a (the user insists: testing): with `--mcp`,
  the MCP port opens first, before Qt and before the GUI is even
  imported (today `import scraftcam.run` takes ~0.36 s, mostly Qt
  and the GUI); `status` and `start(home=..., shop=...)` answer
  until Qt is up, the rest "not started yet".  No environment
  variables.  #a49a: before/after the tour, `git status`, `hg
  status` and real `~/.scraftcam/` timestamps compared (read
  only).  #a51a: agreed items, full `fast`+`qt`, then the tour.
  #a52b: no `git` dependency: sources are archives fetched with
  Python alone; a GitHub repository URL is turned into its archive
  URL.

## MCP First (#a48, 2026-11-30 12:19-12:25)

* `scraftcam/early.py` (stdlib and `exposed` only, ~60 ms):
  `open_early()` is the first thing `run.py` does when run as a
  program (before Qt and the GUI, ~0.36 s): `EarlyServer` answers
  `startup()` (the phase) and, with `--wait`, `start(home, shop)`;
  `home` moves `home.HOME_DIRECTORY` before anything else is
  imported.  Other calls wait for the GUI (refused only while
  waiting for `start`).  `window.open_mcp()` switches it to
  `QtRunner` (`EarlyServer.ready()`).  The port answered in 98 ms
  from the process's start.  `client.start()` waits for "ready".
* `settings_file()`, `RECORDINGS`, `SHOTS`, `MODELS` now come from
  `home.HOME_DIRECTORY`.  Tests: `tests/qt/test_early_mcp.py`.
* #a52b (12:25): `sources.py` runs no `git`: a source is an
  archive (URL or path), a GitHub repository fetched as
  `.../archive/HEAD.tar.gz` (`archive_url()`, `GITHUB`), or a local
  directory, copied; always fetched afresh into a scratch directory
  and swapped in (`fetch()`, `unpack(zipped=)`).  The tour's
  followed shop can be a scratch directory.
* #a33a (12:26-12:28): `copying.side_by_side()`, `differing()`,
  `take_theirs()`, `keep_mine()`; `App.copy_comparison()`,
  `settle_copy()` (recorded).  Panel: `compare_box` (monospace,
  "here │ there", "▶" on changed rows, `comparison_text()`) shown
  when the original changed; [Take Theirs] [Keep Mine] when it
  changed here too.
* #a44a: own shops "(shop)" (`ShopRole.HOME`).  #a39a:
  `history.MOST_KEPT` (5 MB): a bigger change is recorded with no
  contents (`Entry.too_big`), its [Undo] greyed saying why; kept
  through restarts.
* #a40a (12:31-12:34): the action rows are gone; `views.ShopAction`
  ([Copy Shop] on a shop's root, [New Machine] on `machines/`,
  greyed with why, [New Catalog] on `catalogs/` and an own shop's
  root) in the panel's button row (`shop_buttons`,
  `show_action_buttons()`); `Window.shop_action()` dispatches by
  `match`.  `test_close_refused` failed once in a batch, then
  passed twice: watch it in the full run.
* #a45a: a refused drag over a shop is said once on the top line
  too (`TreeView.say_drop`, `drop_said`).  #a46a: `App.fetch_at_start`
  (set by `run.py` unless `--headless`); `gui/fetching.py`
  `Fetcher` fetches `sources.missing()` on a thread after the
  windows open ("Fetching NAME..."), a queued signal shows each on
  Qt's thread.  `App.fetch_missing()` is gone.

## One Root (#a53-#a56, 2026-11-30 13:06-13:10; the tour paused)

* `tree.whole_tree()`: "scraftcam" (`Kind.ROOT`, `ROOT_PATH`) over
  "Shops" (`Kind.SHOPS`: own shops, followed, the library) and
  "Documentation" (a `DOCUMENT` node on `books.ROOT_PAGE`, the Guide
  under it), then the design; `App.root`.  At first, the root and
  Shops are open.  The Guide left the shop's root (`shop_tree()`
  lost `guide`); the shop root no longer shows the root page.
  [Add Shop] left the top line for the Shops panel
  (`ShopAction.ADD_SHOP`).  Root and Shops panels explain
  themselves (`item_text()`).  Tests: `qt_app.unwrapped()` strips
  the root levels.
* The first tour session (T1 only) changed nothing real (checked).
* Tour bug (the user, 13:15): [Add Shop] not shown on Shops.  The
  shop buttons sit in the edit row, shown only for an item with a
  file; Shops, `machines/` and `catalogs/` have none.  Now the row
  shows when any of its buttons does (`findChildren`), [Edit TOML
  File] alone keeps the old rule.  Tests check `isVisibleTo(panel)`,
  not `isHidden()`, which had hidden the bug.
* #a57a-#a59a (13:32-13:36): `Panel.path_line` (`PathLabel`, `~`,
  [Copy Path]) under every panel title showing a real file or
  directory; "(empty directory)" when nothing under it is shown;
  `history.Focus` (selected, opened) kept with each entry
  (`before`, `after`; kept through restarts), `History.focus` given
  by the window last clicked (`Window.focus()`), put back by
  `Window.show_undone()` (`TreeView.nodes_item()`).  Full `fast`
  and `qt` pass.
* Tour 2 (13:40-13:50): the user typed `/tmp/garage_shop`, made
  Garage, copied it (AName, CopyShop).  #a60a: a shop form's "In:"
  starts empty, "Makes PATH" / "Adds PATH" shown as typed.  #a61:
  not a bug (a copy is listed; the user removed them).  #a62: [Add
  Source] failed for the user, works from code: asked what was
  typed and said; a local path is now resolved once (a trailing
  `/` no longer follows it twice).  #a63a: [Remove from Tree] asks
  in the shop's panel (`RemoveShopDialog`, [Cancel] default).
* Start-up bug (13:58): `run.py` set `model.settings` after the App read its tree, so listed shops were missing until a reload; now `reload_tree()` follows.
* Agreed (14:05): #a64a shop names unique in the tree (case
  ignored): forms refuse in red, a shop's `name` field too.  #a65a
  drag a directory or a shop's root: all its tools and tooling, with
  needs, same places, one Undo.  #a66a all or nothing: any item
  there and different refuses the drop, red, the first named;
  identical ones skipped.  #a67a a drop goes to the same place in
  the shop whatever item it lands on.  Proposed: #a68 a standing
  drag hint in a draggable item's panel; #a69 Ctrl/Shift selection
  dragged as one drop.
* Built (14:36-14:40): #a64 `App.name_problem()` (forms, [Add],
  `new_shop`/`copy_shop`, a shop's `name` field via
  `Panel.name_problem`); #a65-#a67 `copying.items_of()` (a
  directory's items, `.` a whole shop's tools and tooling),
  `same_here()`, `place_problem()` + `items_problem()` (all or
  nothing), `copy_item()` many; `app.dropped()` maps a dragged
  directory or `shop.toml` root; `is_copyable()` takes them;
  [Copy to ▸] on directories and shop roots.  Full suites pass.
* Tour 3 (14:50-14:57): MCP drives forms now
  (`window_exposed.panel_button()`, `panel_menu()`, `form()`,
  `form_fill()`, `form_press()`); Claude ran T7-T10 over MCP on a
  headless copy before handing them over.  A form's error also in
  the form (`window.show_problem()`, shown at once); a change that
  works clears a red top line (`App.clear_problem()`); a missing
  local source path says "there is nothing there"; a big copy is
  counted ("Copied 11 files into garage", `COPIES_NAMED`).
* #a69 (15:00-15:06, built and tested over MCP alone): the tree
  selects with Ctrl/Shift (`ExtendedSelection`); a drag carries every
  copyable selected path (`mimeData`, one a line); `App.drops_problem()`
  (all or nothing, the first refusal named), `copy_items()` (one
  Undo); `TreeView.restore_selection()` keeps the selection through
  a refill.  MCP: `select_many(paths)`, `tree_drag(onto)` (the same
  drag-move and drop events as a mouse; `drag` was taken by the
  outline editor).  #a68 (the drag hint) still unanswered.

## Panel Tabs by Drag and Drop (2026-11-30 night, `docs/basics.md`; resume here)

The user's proposal in `docs/basics.md` (to be rewritten to match what
is built): a panel's handle is its "panel tab" (#a91; "tab" alone
stays the tabs inside a panel).  Drag a panel tab left or right to
reorder, onto another window to move it, outside every window for a
new window (#a93 agreed: on Wayland the desktop places it, not at
the pointer), onto the tree to close it (#a94 agreed: refused, with
why, for a running machine's panel; must look unlike an item copy
drag, #G3).  #a95: the user leans against buttons (drag and drop
throughout the GUI).  #a96: each drag needs an MCP equivalent.
#a97: text nits in `basics.md` (lines 10, 12, 14, 17).

Undecided, for the morning:
* #a92 how a second view appears.  Claude's proposal: VS Code's
  preview panel (a click opens an italic preview, replaced by the
  next click; it turns permanent once used: a field changed, a tab
  opened, a machine started, its panel tab dragged, or the node
  double-clicked); one preview per window; [ ] Pin goes.
* #a98 drag a node out of the tree to open a permanent panel where
  it drops (between panel tabs, another window, outside: new window).
* #a99 a node already shown flashes its panel tab, never a second copy.
* #b01 with these, [ ] Pin, [+ Panel], [Close], [<] [>], [New Window]
  go; [Stop All] and [Exit] stay.  #b02 caution: drag only leaves no
  way without a mouse drag (keyboard shortcuts maybe later).
* If agreed: the next #G step here, then `basics.md` rewritten.

## Tabs Like a Browser (2026-12-01; no rewriting until the architecture is clear)

* The user: tabs (panels) as in Firefox/Chrome: reordered by drag, moved
  to another window's tab bar, dragged onto the desktop for a new window;
  an X after the name closes one; the focused tab highlighted.  Unlike a
  browser, several panels show side by side: an eye before the name opens
  or closes its view (#b03, #b05 answered).  Every window has a tree tab
  (no X), its eye is [Tree]; a window goes only by its own X.
* #b08 agreed: a node has at most one tab, in exactly one window.
  #b08a a click on a node with a tab focuses it, opens its eye, raises
  its window (Wayland may refuse: also said on the top line).  #b08b a
  node without one: a new tab right of the focused one, eye open,
  focused, in the clicked tree's window.  #b08c links in panels act as
  tree clicks; a tab never changes node ([<] [>] go); a book is one node
  and its tab stays on the book; a real URL goes to the user's browser.
  #b08c agreed in full: a link to another page of the same book moves
  within the book's tab (its own Back/Forward); out of the book, a tree
  click; a real URL, the user's browser.  #b08d the tree tab moves only
  within its window; any tab dropped on the desktop makes a new window:
  a tree tab there is alone, eye open (the old window keeps its own); an
  ordinary tab moves there, its eye open, the tree's closed.  #b08e
  window places on Wayland: nothing to be done.  #b08a: another tab's
  focus leaves the window's tree exactly as it is.  #b08f a tab moved
  to another window's tab bar: eye open, focused.  #b08g a drop of the
  tree tab on another window, or of a tab on its own window off the
  tab bar, springs back; Escape cancels a drag (Qt's own).  #b08h a
  running machine's tab moves freely; only its X is greyed.  #b08i a
  window always has an open eye: when its last open tab is closed by
  its X, its eye closed, or dragged away, the tree's eye opens; the
  tree's eye, when the only one open, is greyed ("A window always
  shows at least one tab").  #b08 settled in full.  #b11 moot (one
  tab per node).
* Agreed: #b09 a closed tab's name clicked opens its eye and focuses
  it; the eye alone toggles, focus unmoved.  #b10 splitters, equal
  shares at first, a least width per panel; the window widens if the
  desktop lets it, else the panels scroll sideways.  #b13 (3) [Stop]
  or the user's own touch hands a tutorial back.  #b14 two rows:
  [Stop All], message, [Exit] on top; the tab bar under it, joined to
  its content (a third row if it earns it).  #0 (the user): EVERY
  action gets an MCP call, for manual and suite testing.  Claude's
  defaults: the layout keeps windows, tab order, eyes and focus,
  never starting a machine.
* Agreed: #b12 a node removed closes its tab; renamed or moved, the
  tab follows; [Undo]/[Redo] reopen and close the tabs a change closed
  (window, place, eye, focus; the clicked window if its own is gone);
  a tab closed by its X is layout, not undone.  #b14 swapped: top row
  [Stop All], message, [Exit]; the tab bar under it, on its content.
* #b13 off the list (the user: under control): parts #b13a-#b13h
  laid out (tree place, where it plays, what it works on, taking over,
  its own tab, the end, pace, making them); tutorials only for the
  outline editor now, later for controllers (the CNC one first).
* Agreed: #b15 two rows of tabs are inevitable (each solves its own
  problem); a panel's inner tabs look unlike window tabs.  #b16
  [Undo] [Redo] and the Undo text on the top row beside [Stop All];
  [Prev New] [Next New] [Clear New] stay with the tree.
* #b07 (the user wrote #b06): forced visibility per controller: a
  running machine's tab may not be hidden when its controller says
  so (CNC yes; 3D printers and lasers no).  #b07a agreed: a controller
  that does not say keeps it shown.
* Agreed: #b06 the common browser shortcuts go in (the user does not
  use them and will not document them: tooltips name them, Claude
  documents them).  #a98 a node dropped on a tab bar opens (or moves)
  its tab there; on the desktop, a new window; the tree means copy.
  #a68 (the user's idea): the outline editor's yellow/orange circle
  marks what can be dragged, on tabs too; early documentation says so.
* #b07b agreed (read as): "▶" in red before a running machine's name.
  #a68a/b taken as Claude's defaults: the whole tab drags, its circle
  left of the eye, always shown; on tree rows only under the pointer.
  #a97: `docs/basics.md` keeps the user's text; Claude's proposal
  follows `<!-- Proposed Replacement -->` (the user will likely rewrite).
* The architecture is settled (2026-12-01).  Steps stay #G (the user).
* The steps (agreed 2026-12-01).  Every step first adds the MCP calls
  for what it builds, then builds it, and updates the test suites:
  * #G11 the tab model, no widgets: windows, ordered tabs (node, eye,
    focus), the tree tab; #b08, #b08d, #b08i enforced; unit tests.
  * #G12 the window's look: top row (#b14, #b16), tab bar (circle,
    eye, name, X), splitters (#b10), inner tabs restyled (#b15);
    [Pin], [+ Panel], [Close], [<] [>], [New Window], [Tree] gone;
    tree and tab clicks (#b08a, #b08b, #b09).
  * #G13 drags: reorder, another window, the desktop, spring backs
    (#b08d-#b08g); tree nodes onto tab bars or the desktop (#a98);
    tree circles under the pointer (#a68).
  * #G14 nodes coming and going (#b12) with Undo/Redo; links as tree
    clicks; a book's one tab (#b08c); real URLs to the browser.
  * #G15 `keep_shown_while_running` (#b07a), "▶" (#b07b), greyed X
    (#b08h); Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+W (#b06); layout v3.
  * #G16 Claude's MCP run on a headless scratch copy, the user's
    tour on screen, `basics.md`'s proposal brought into line.  #b08j a drop on another program's window
  also makes a new window: accepted.
  #b08e a window with only its tree tab is fine; its X closes all its
  tabs (asks for a running machine); the last window's X is [Exit].
* Next: #b09-#b12 (hidden tab clicked, widths, same node twice: moot,
  a tab's life); tutorial tabs not thought about yet (the user).

## How Claude Works Here (the user, 2026-12-01)

* No memory files of Claude's own (`memory/*.md`): a lasting rule is
  proposed to the user, for `aicontexts` or an existing `Context.md`.
* No binary (yes/no) questions and no Claude Code question dialogs
  (`AskUserQuestion`): ask in the text, with the real range of
  answers, numbered.

## #G11 The Tab Model (2026-12-01 11:22-11:25)

* `scraftcam/tabs.py` (no Qt): `TREE` "(tree)", `Tab` (node, eye),
  `TabWindow` (tabs, focus; `tree_place()`, `keep_shown()`), `Closed`
  (for Undo), `Tabs` (`new_window()`, `close_window()`, `number()` by
  identity, `find()`, `click()`, `click_tab()`, `eye_problem()`,
  `toggle_eye()`, `close()`, `move(to=, at=)`, `to_desktop()`,
  `node_gone()`, `node_back(fallback=)` (another window: right of
  its focus), `node_renamed()`, `state()`).  `App.tabs`.  MCP
  `tabs()`.  `tests/fast/test_tabs.py` (13).

## #G12 The Window's Look (started 2026-12-01 11:25)

* Done: `gui/tab_bar.py` (`DragCircle` in `colors().handle`,
  `EyeButton` painted open/closed, `TabBar.show_tabs()`: circle, eye,
  name, X; focused tab highlighted).  `Window.tab_holder` (its
  `TabWindow`, found by identity: tests reuse models and clear
  `WINDOWS`), `tab_number()`, `click_node()` (from `select_item()`;
  another window's tab raises it, "Shown in window N."),
  `show_tabs()` (the tree pane follows its tab's eye), `tab_name()`,
  `tab_eye()`, `tab_close()`; `closeEvent()` drops its tabs.  MCP
  `tab_name`, `tab_eye`, `tab_close` click the bar's own widgets.
  [Undo] [Redo] on the top line after [Stop All] (#b16); [Tree] gone;
  `show_active()` opens the tree's eye (greying it waits for #G15).
  qt group: all pass but `test_root_page` (the old README links).
* Done 11:42-11:53: one panel per tab.  `Window.tab_panels` (node ->
  `Panel`), `show_tabs()` makes, drops (`drop_panel()`), orders (the
  tree pane too) and shows them by the tabs; `tab_panel()` fills a new
  one from its node; `make_current()` focuses its tab; `free_panel()`
  is the focused tab's panel; a re-clicked node is shown afresh.  The
  first window opens on the root's tab with the guide (text updated);
  later windows hold only the tree tab.  Machines: a tab named by the
  machine's file (`machine_path()`), else "(machine NAME)";
  `open_machine()` clicks it.  A running machine's X is refused, said
  on the top line (#b08h).  [+ Panel], [New Window] buttons gone
  (`new_window()` kept for #G13).  `fit_tree()` and `widen_for()`
  share the width (#b10).  The Undo line sits beside [Undo] [Redo]
  (`UndoBar(one_line=True)`, `UNDO_WIDTH`).  Tests updated
  (`test_gui_window`, `test_gui_machines`, `test_window_exposed`):
  the qt group passes but `test_root_page`.
* Left in #G12: dead code of the old panel row (`add_panel()`,
  `move_panel()`, `close_panel()`, `show_panel_buttons()`,
  `show_rows_buttons()`, `all_panels()`; `Panel`'s [Pin], [<], [>],
  [Close], `is_pinned()`), with the layout's `snapshot()`/`restore()`
  still using them (rewritten in #G15's layout v3); a panel wider than
  its share squeezes the others to their least widths (offscreen
  only?); #b14 looks joined already (check on screen).

## #G13 Drags (2026-12-01 11:55-12:05)

* Model: `Tabs.open_at(window, node, at=)` (a node dropped on a bar:
  opens, or moves its tab, showing, focused), `node_to_desktop()`.
* Window: `Window(model, holder=)` (a window around tabs already in
  the model), `hand_over()` (a tab's panel moves with it, as it is;
  a fresh one made there is dropped), `window_of()`, `move_tab()`,
  `tab_to_desktop()`, `node_to_tabs()`, `node_to_desktop()`,
  `nodes_left()` (several nodes: one new window), `tab_dropped()`,
  `tab_left()`, `make_tab_bar()`, `drag_nodes()` (runs the tree's
  drag: `TreeView.drag_out`); the window takes `TAB_MIME` and
  `NODE_MIME` drags and refuses their drops off the bar (spring back).
* `tab_bar.py`: `TAB_MIME`, `BARS`, `DRAG_INSIDE` kept by
  `DragWatcher` (an application event filter: enter/move inside,
  leave outside), `TabFrame` (press and move drags, press and
  release clicks the name; the name is a `QLabel`), `TabBar.drag_tab()`
  (ignored and outside: `on_desktop`), `place_at()`, drops of tabs
  and nodes.  `views.NODE_MIME`: every dragged node, copyable or not.
  `views.DragCircles`: the yellow circle on the tree row under the
  pointer.
* MCP: `tab_drag`, `tab_to_desktop`, `node_to_tabs`,
  `node_to_desktop`; `tab_name` is a real click (`QTest`).  Tests:
  `test_tabs` (15), `test_window_exposed.test_tab_drags`,
  `tests/qt/test_tab_bar.py` (drops by events, `place_at`, nodes off
  every window).  qt group passes but `test_root_page`.
* Not tested headless: a real `QDrag.exec()` (blocking), Escape, the
  hover circle; for the on-screen tour (#G16).  Wayland: a drop on
  another program's window also makes a window (#b08j).
* Tests added 12:17-12:19 (`tests/qt/test_tab_bar.py`, 13 now):
  `tab_bar.run_drag()` holds the blocking `QDrag.exec()` (tests
  replace it with `FakeDrag`): a tab pressed and moved drags; let go
  outside, a new window with the same panel; inside, it springs back;
  press and release clicks; `DragWatcher` by sent enter/leave events;
  a tree row dragged outside opens a window; a drop off the bar is
  refused; widths shared, hidden 0; a running machine's X refused;
  the Undo line in [Undo]'s row.  Left untested (#b17-#b20): the
  hover circle, "Shown in window N.", the look, Escape in a real drag.
* 12:29-12:50: #b18 (`test_shown_in_other_window`), #b21
  (`test_widen_for_new_tab`, found a bug: a new panel took the
  average of widths already squeezed; now `splitter_widths()` before
  new panels, `widen_for(made, widths)`), #b17/#b19
  (`tests/qt/test_tab_looks.py`: tree hover circle by the delegate,
  tab circle, eye open/closed, focused highlight, `theme.apply()` on
  a mock; both mutation-checked).  `DragWatcher` now only during a
  drag (`tab_bar.watching()`).  Lesson: a test that applies the
  theme to the application slowed every later qt test (47 s -> 124
  s); none does now.  `qt_app.close_every_window()`.  The real GUI:
  the style sheet costs ~4% (36 tabs opened and closed: 22.7 s plain,
  23.3 s themed), but ~0.6 s per tab open+close is slow (#b22).
* 12:58-13:04 (#b23-#b29): layout version 3 (`Window.snapshot()`:
  tabs node/eye/width, focus; `restore()` skips gone items, adds a
  tree tab; `Tabs.restore_window()`; version 2 files skipped) and
  `tests/qt/test_gui_layout.py` (#b28).  #b29: solidcraft and lcnc
  tests make no GUI windows; all import.  `--outline` opens in its
  own tab "(Outline: NAME)" (was the root page's panel).  #b27 bug:
  `redraw()` now redraws the tab bar when the tree is reread.  New
  tests: a window's close drops its tabs (#b26), the tree tab to the
  desktop (#b25), no needless `show_node()` calls (#b24), inner tab
  pixels against plain ones (#b23).
* 13:07-13:20 (after the git commit asked for): #b22 `Panel.set_current()`
  restyles only on a change (12 tool tabs opened and closed: ~7.5 s
  -> 3.9 s); the rest is each tool tab building its outline editor at
  once (`show_outline()`, could wait for its [Outline] tab: not done).
  #G14: `App.follow_tabs()` after each tree reread: a tab whose item
  went (file gone too) closes, kept in `App.closed_tabs`; when the
  item comes back ([Undo]) it reopens where it was; "(...)" tabs
  never close.  `redraw()` calls `show_tabs()`.  #b08c: a document's
  link to a non-page file opens its own tab (`DocBrowser.leave`);
  web links already went to the browser.  #b06: Ctrl+Tab,
  Ctrl+Shift+Tab, Ctrl+W (`QShortcut`s, in tooltips); MCP `tab_key`
  (activates the window first).  #b07: a running machine's tab "▶"
  in red, its X and open eye greyed (`TabBar` `running`,
  `Window.tab_running()`, `running_tabs`, redrawn only on change).
  Tests for each; qt group 505 pass but `test_root_page`.
* Left: #b07a's controller field `keep_shown_while_running` (today
  always shown); tree clicks on a book's chapters going to the
  book's one tab (#b08c); dead panel-row code; #G16 tour.
* 13:22-13:31: #b07a `keep_shown_while_running` (controller field,
  boolean, default true; `MachineItem.keep_shown`;
  `Window.kept_shown()` greys a running machine's open eye only when
  its controller keeps it; schemas and `Shops.md` regenerated).  The
  old panel row is gone (`show_rows_buttons()`, `show_panel_buttons()`,
  `move_panel()`, `close_panel()` and the `closing` queue; `Panel`'s
  [Pin], [<], [>], [Close], `is_pinned()`, `show_pin()`).  #b08c: a
  book's chapter clicked in the tree shows in the book's one tab
  (`book_of()`, `open_chapter()`).  Tests for each; qt 507 pass but
  `test_root_page`; fast fails only the two README link tests.
* Left: the lazy outline editor (#b22's remaining gain); #G16 tour.
