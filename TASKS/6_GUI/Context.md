# LLM Agent Context Log

Squeezed 2026-12-05 15:30 (seventh time): decisions in force and
where things are; the history in `hg` and `git` (`git show
9b863cc:TASKS/6_GUI/Context.md` has the tab work item by item, #c02-
#c36; earlier `a36a795`, `72b4ab2`; the preview-tab options of #g55
in `c6ed5a6`).  Issue numbers are sticky (code comments cite them);
the next is in `TASKS/Issue_Counter.md`.  Steps are #Sn (this
round's numbers).

## Where It Stands (2026-12-05 15:30; resume here after `/clear`)

* The user's `scraftcam/docs/tree.md` (a draft, how the tree GUI is
  to work) was reviewed: issues #g87-#h17, one line each in the
  transcript `~/.claude_transcripts/2026-12-04_13:13_scraftcam.md`;
  the user takes them one at a time.  Claude's text in `tree.md`
  goes in `<!-- ... -->` at the end of the paragraph or list it
  belongs to (the user).  Done: #g88 (with #g87's states, #g90,
  #g92, #g96), #h18.  The five with most impact on the architecture
  were #g88, #g91 (one tab per node across windows; "current"
  window), #h05 (what a tree node is; #h01 the doc tab as the
  `README.md` node's tab), #h12 (panels' inner tabs as tree nodes),
  #h02 (where private notes live).
* #S6-#S8 and #h23 built, tested, committed with this squeeze; the
  user tried them ("solves the Preview problem"; fine tuning ahead).
* Open: #h19 a stray `ValueError` traceback from
  `copying.item_state()` (`views.show_comparison()`) in Qt tests,
  there before; #h20 search stepping (`show_hit_node()`) now leaves a
  real tab per node; #h21 the [Preview]'s width is remembered per
  window, not across runs.  #h22: the GUI records itself
  (`/tmp/scraftcam_*.rec`) with no flag; `--record` is the outline
  editor's (it opens a "(New outline)" tab): start with `--mcp 8765`
  alone.
* Older, untouched: tour items never tried (#b56 "Let go: new
  window" in a real KDE Wayland drag, light/dark #b59, selecting
  several tabs #c19-#c28, a live replay #b94, #972).  #b80
  (`pylint -j 1` duplicate-code in two test set-ups), #b48, #b47.

## The Tree and the [Preview] (#g88, decided 2026-12-05)

* A tab has two states, closed and open (focused is an open tab's
  colour, #S5).  No preview tabs: a tree click opens the node's own
  tab right of the tree tab (#g88q), or opens and focuses the tab it
  has, where it is (#h18).
* The [Preview] is a region, not a tab and not a pop-up (#g88l
  refused: pop-ups cover things).  It shows right of the tree while
  the pointer is over the tree's pane (tree or [Preview], #g88k), and
  goes ~0.3 s after it leaves both.  It shows the node's
  `README.md`, a `.md` node itself, else "No documentation present"
  (#g88r, #g88v); only the wheel works in it, links inert (#g88s,
  #g88w); ~0.3 s rest before the first, ~0.15 s after (#g88m); no
  arrow keys (#g88h); never on the node just clicked until the
  pointer is on another (#h23); hidden at once by a click or a drag
  from the tree.
* Width: the open tabs right of it are squeezed in proportion and get
  their exact widths back (#g88o); its own width as last left, first
  the tree's; the window never widens (#g88p).
* The tree tab is glued far left: no drag circle, can not move, nothing
  lands left of it; a restored layout puts it first (#g88n, #g88t).
* Not an action: no Undo; recordings keep only settled previews and
  their going, as `tree_hover` (MCP, #g88i, #g88u).
* Code: `scraftcam/tabs.py` (`Tabs.click`, `move`, `open_at`,
  `restore_window`); `gui/tree_preview.py` (`TreePreview`,
  `PreviewPage`, `LeaveWatcher`); `gui/window.py`
  (`with_preview()`, `tree_hovered()`, `preview_settled()`,
  `show_preview()`, `hide_preview()`, `give_preview_room_back()`,
  `preview_page()`); the tree's pane is its column plus the
  [Preview], so the tree tab spans both.  Tests:
  `tests/qt/test_tree_preview.py`, `test_recorded_actions.py`
  (`test_settled_previews_recorded`); tab tests that assumed "right
  of the focused tab" use `open_last()` (`test_tab_bar.py`).

## How Claude Works Here (the user, 2026-12-01)

* No memory files of Claude's own: a lasting rule is proposed for
  `aicontexts` or an existing `Context.md`.
* No yes/no questions and no question dialogs: ask in the text,
  with the real range of answers, numbered.
* #0: EVERY GUI action gets an MCP call, built with it;
  `tests/qt/test_mcp_audit.py` fails on a shown button with no
  route.
* Timed chunks (`date`), `hg` checkpoints often, test suites, and
  new tests mutation-checked (break a scratch copy, see it fail).

## Decisions in Force

* Qt (PySide6 from `packages.require`), Linux (Wayland) and Windows,
  no macOS.  `python3 -m scraftcam.run`; `--mcp PORT [--wait]` opens
  the port before Qt (`early.py`, `start(home, shop)`).
* Never crash a machine: nothing closes while a machine runs; a
  window holding a running machine refuses to close; modes only for
  real-world states, always visible.
* Design rules (`Details.md`): modeless; no [Save] (every change
  written at once); one Undo for the whole GUI ([Undo] [Redo] on the
  top line, MCP changes marked "(MCP)"); the tree shows real things;
  a refused action is greyed where it is, saying why.
* Shop data: the user's directories under version control, one item
  a directory with its `.toml` (`T.d~8` The Layout); `shops.KINDS`
  the schema; `~/.scraftcam/` a cache.  Every shop a root under
  "Shops" (own, followed sources, the library read only); copying by
  drag or [Copy to ▸], all or nothing, origins in `_copies.toml`.
* Older decisions (run flags, the command port, controllers as
  templates, sketch letters, the machine panel, LinuxCNC 2.9's
  modes, History) are in `git show a36a795:TASKS/6_GUI/Context.md`.

## Tabs Simplified (the user, 2026-12-04 night, #g34-#g43)

Replaces the closed tabs' strips below (#c06a-#c16) and the tree's
green band.  Steps #S1-#S4 (this round's numbers).

* A closed tab owns nothing below the bar: no stripe, block, slider
  or band.  An open tab spans its content; closed tabs sit between
  at their least width, hanging over the border of their open
  neighbours (#g42, as the stripes' tabs did); the tabs fill the bar.
* The leftmost open content reaches the window's left side, the
  rightmost its right; a window's first layout splits the gaps
  between open tabs in half.
* Borders are the user's: dragged, kept (#g34b).  Opening or closing
  a tab changes only its neighbours (#g39): a closing tab's width to
  its open neighbours, half each (#c32a); an opening tab takes a
  third of its two neighbours' combined width, or half of one at an
  end (#g41).  A window resize scales every content in proportion,
  never below its tab's least width (#g40a).  May later become
  "keep the proportions"; the user will see how it works.
* Always one tab open (#g36, #g43): closing the last open tab other
  than the tree opens the tree's eye; the tree's eye is greyed while
  it is the only one open.  The tree tab follows every rule (#g37).
* A tab dropped on a lone tab goes before or after it, by the nearer
  end (#g38).
* Steps: #S1 strips out; #S2 the layout; #S3 always one open and the
  drop; #S4 tests and MCP, then a tour.
* #S1 done (2026-12-04 21:31): `ClosedStrip`, stripes, blocks, the
  slider, the green band, `stripe_drag`, `Shape`/`shapes()` gone; a
  closed tab's pane is hidden in the splitter.  `tabs.closed_runs()`,
  `overhangs()`, `bar_places()` (pure) place the tabs;
  `TabBar.line_up()` calls `bar_places()`; `measure.problems()`
  checks the new rules.  "Always one open" already existed (#b08i),
  so #S3 is the drop rule only.
* #S2 done (21:40): `give_to_neighbours()` treats a hidden view as
  gone (half to each open neighbour); `make_room()` gives a newly
  shown view a third of its two neighbours, or half of one;
  `widen_for()` and the refits on opening are gone; a branch opened
  in the tree refits nothing (#g44a).  Resizing keeps proportions
  (Qt's splitter).  `fit_tree()` only at a window's first fill.
* #S3 done (21:47): no code change; `test_drop_on_a_lone_tab` pins
  it down (`TabBar.place_at()` by the tab's middle is the nearer end;
  the dropped tab takes half the width by #S2's rule).
* #g45 done (21:56): KDE warned of inotify instances at 94%: every
  page viewer (`DocBrowser`) had its own `QFileSystemWatcher`, one
  instance each.  Now one `doc_viewer.SharedWatcher` (`shared()`)
  for all, passing each change to the viewers of that file and
  forgetting a viewer when it is destroyed.
* #S4 tour (22:00): "close to perfect"; open tabs coloured (#g46).
* #S5 decided (#g47-#g54): the eye goes.  A tab's colour is its
  state: closed light red, open light yellow, open and focused
  moderate green.  A click on a tab: closed -> open and focused;
  open -> focused; focused -> closed.  A refused click (a running
  machine, the last open tab) shows a "not allowed" pointer and why
  (#g48).  Drags as now (#g49).  (Preview tabs are gone, #g88.)  The
  tree tab follows the
  colours, special by a dark blue outline and a bold "TREE", the
  tree light blue while open (#g52, #g54a).  `tab_eye` (MCP) goes,
  `tab_name` clicks (#g51).
* #S5 built (22:32): `EyeButton` gone; `tab_bar.paint_tab()` (fill
  kept as the frame's `fill` property, a style sheet; tree: 2px
  `tree_edge` outline, bold "TREE"); `theme` `closed_tab`, `open_tab`,
  `focus_tab`, `tree_edge`, `tree_pane` (the tree's style sheet);
  `Window.named_tab()` the click rule, recorded as `tab_name`;
  `Window.tab_problems` (why a close is refused, from `draw_bar()`);
  `tab_view` gives `tab_colour`, `tab_tooltip`.  167 tests in 13
  files pass.

## Tabs Like a Browser

* Each window: top line [Stop All], [Undo] [Redo], the message,
  [Exit]; the tab bar; the regions side by side in the splitter.
  Tab i sits over region i (#b70); the order is the user's (#b66).
* A tab: yellow drag circle (click toggles selection, several at
  once in one window; a running machine's is red and refuses,
  #c19-#c28), eye, name, X (none on the tree tab).  A press in a
  pane focuses its tab (#b57).  Inner tabs are flat words (#b15).
* Widths: a tab's least width is circle, eye, three letters, "...",
  X (#b64); an open view is never narrower than its tab (#c36); the
  window refuses to shrink below the sum, widens only as an action
  needs, and is never shrunk or moved by the program (#b74-#b79).
* Closed tabs (#c06a-#c16): a closed tab between open views is a
  stripe (one slider between them, #c15a); otherwise a block showing
  its name; the tree's closed tab a green band.  Handles only where
  they move (#b86).
* #b08: an item has at most one tab, in one window; a tree click
  opens its tab right of the tree tab (#g88q) or focuses its tab.  Drags
  along the bar reorder (yellow marker), onto another bar, onto the
  desktop for a new window; a drop over a window lands on its bar
  (#c29a); eyes are copied with the tab (#c33).  [Undo] covers tabs
  and windows (#b54).  Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+W.
* Layout (version 3) restored read only, machines never started.

## Where Things Are

* `scraftcam/tabs.py` (the rules, no Qt); `gui/tab_bar.py`
  (`TabBar`, `DragCircle`, drags); `gui/window.py`
  (`Window`: regions, strips, handles, drags, `recorded()`);
  `gui/views.py` (`Panel` with [Page]/[Edit], `TreeView`,
  `GripHandle`); `gui/measure.py` (tabs against regions);
  `gui/gui_recorder.py` and `gui/recorded_actions.py` (recordings).
* MCP (`gui/window_exposed.py`): `tabs`, `tab_*`, `node_to_*`,
  `handle_drag`, `stripe_drag`, `window_resize`, `window_close`,
  `tab_view`, `tab_picture`, `tab_regions`, `recording_file`,
  `replay`, `select`, `tree`, `panel_*`, `form*`, `doc_page`,
  `shop_layout`, and more.
* Tests: `tests/qt/test_tab_bar.py`, `test_tabs_random_gui.py`,
  `test_tab_looks.py`, `test_gui_window.py`, `test_window_exposed.py`,
  `test_mcp_audit.py`, `test_recorded_actions.py`;
  `tests/fast/test_tabs.py`, `test_tabs_random.py`.  Tests never
  change the application's theme.

## The Split (decided 2026-12-07, #j26-#j30)

* scraftcam becomes two projects: the CAD/CAM one and a generic
  overlay tree GUI, `overlay_tree_gui` (PyPI `overlay-tree-gui`;
  PyPI treats `_` and `-` as the same, and the name is free).
* Developed independently, in parallel; a GUI feature the CAD/CAM
  side needs goes on the GUI's list at high priority (#j27).
* First a subpackage inside this repository that never imports the
  CAD/CAM code (a test enforces it), with hooks for node kinds,
  panels, checks, filter node types and MCP calls; its own
  repository once the hooks settle (#j26).
* The outline editor stays with CAD/CAM (#j29).  Tasks stay unified
  until the repositories split (#j30).  Planning the split is next.
* #j31: the GUI gets its own example tree (not a shop) and tests.
  #j32: when an interface changes, the CAD/CAM work pauses; in
  between it goes on alone (machines, assemblies).  `pip install
  overlay_tree_gui` works as is (PyPI folds `_` into `-`).
* Split steps proposed 2026-12-07 (#S1-#S9 of the split round, not
  yet agreed): #S1 inventory (#j33); #S2 boundary test with an
  allowed list (#j34); #S3 the subpackage, independent modules moved;
  #S4 app name and directories (#j35); #S5 mixed modules split
  (`notes`, `settings`, `copying`, `item_dirs`, filters' node
  types); #S6 the hooks, `window.py`/`tree.py` (#j37, busy nodes);
  #S7 the example tree and its tests (#j31); #S8 the Guide split
  (#j36); #S9 tidy, suites, tour, the allowed list empty.
* Agreed (#j38-#j39): MCP in both, one port: the GUI's server
  forwards the calls it does not own down to the CAD/CAM layer
  (part of #S6's hooks).  #S0 first: finish the filters tour
  (`T.d~8` #j16-#j25) and #j19, and close the filters work; then
  #S1-#S9 as proposed above.
* #S0 (2026-12-07 12:20-12:29): #j41 done: tests for the untested
  calls (`tests/qt/test_window_calls.py`, `test_hmi_exposed.py`),
  and `test_mcp_audit.test_every_call_is_tested` fails when an
  `@exposed` call is named in no test (called, quoted, `do: NAME`).
  #j40 done: `search_untick` (recorded as the `filter_switch` it
  does); the audit also fails on a shown label with links and no
  route.  Next: the filters tour (paused for the user), then #j19.
* #S1 done (2026-12-07 16:50-16:53): `TASKS/6_GUI/Split_Inventory.md`
  (65 GUI modules, 45 clean, 20 mixed; 94 CAD/CAM; nine hooks seen);
  #j73 (the tutorial player's side) and #j74 (`gui.fields`) asked
  there.  #j19 fixed first (`8baffd6`), but `test_no_trail_of_tabs`
  (#j72).  Next: the user reviews the inventory, then #S2 the
  boundary test.
* #S2 done (2026-12-07 16:55-16:57): `tests/fast/test_split_boundary.py`
  names the 65 GUI modules (the inventory's, #j73 and #j74 not yet
  answered: the tutorial player and `gui.fields` count as CAD/CAM)
  and `ALLOWED`, the 18 mixed modules' crossings today (`ast`, so
  `exposed.server`'s and `packages`' dynamic imports are not seen).
  It fails on a new crossing, on an `ALLOWED` entry no longer used
  (the list only shrinks), and on a named module gone.
  Mutation-checked: relative, `..`, absolute, `import`, and inside a
  function.  #S3 replaces the named list with the subpackage.
* #S3 done (2026-12-07 16:58-17:08), with #S4's core first:
  * `overlay_tree_gui/` beside `scraftcam/` (its own repository
    later; `pyproject.toml` ships both): 35 modules moved, keeping
    their layout (`exposed/`, `overlay/` whole; `gui/` emacs_keys,
    flow_layout, gui_recorder, layout, prompt, theme; `tabs`,
    `seen`, `layers`, `history`, `names`, `formats`, `books`,
    `dir_order`, `doc_*` but `doc_pages`/`doc_browser`, `page_search`,
    `lock_step`, `early`, `speech`, `emacs_link`, `home`,
    `packages`, `identity`).  Every import and dotted name rewritten
    (281 statements, 44 files of text).
  * `overlay_tree_gui/identity.py` (#j35): `Identity` (name, guide,
    project, pins_file, version, main_module, shipped layers,
    documents, old_name); `scraftcam/__init__.py` calls
    `identity.use()` before any GUI module loads (`tests/__init__.py`
    imports `scraftcam` first).  `home` gives `~/.NAME/`,
    `Identity.user_directory()` `~/NAME/` (not yet used by `notes`,
    `settings`: #S5).
  * #j75: imports from above `program/` (`from ... import
    __version__`) were unseen by the boundary test; now counted, and
    the version comes from the identity.  #j76: a moved module run
    as a command needs `OVERLAY_TREE_GUI_APP=scraftcam` (e.g. the MCP
    client, `T.mi~7` Driving).
  * Still in `scraftcam/program/`: the 18 mixed GUI modules and 11
    Qt modules held only by them (`gui.tab_bar`, `note_bar`,
    `note_edit`, `notes_manager`, `page_edit`, `page_find`,
    `recorded_actions`, `tree_preview`, `undo_bar`, `measure`,
    `fetching`), plus `page_copies`; they move in #S5-#S6.
    `places` is scraftcam's.  `test_split_boundary` checks
    `overlay_tree_gui` imports no `scraftcam`, and `ALLOWED` for the
    rest.
  * Checkers clean but four older findings: `exposed/steps.py:487`
    too-many-locals, `gui/page_edit.py` too-many-statements, two
    duplicate-code pairs (#b80).
* #S3 committed `0cd85ad` (the user).  #S4 done (17:19-17:25):
  the rest of #j35, the name written out no more: `settings`
  (`SETTINGS`, `shops_directory()`), `page_copies.copies_home()`,
  `doc_browser.VISIBLE`, `drive_editor` (`DRIVE`, its `-m`, its MCP
  server's name), the guide's title in `gui.views` all read
  `identity.current()`.  `notes.PACKAGE_NOTES` keeps "scraftcam" (the
  shipped notes' author, scraftcam's own data).  Test
  `test_identity.test_other_name`.  Next: #S5, the mixed modules.
