# LLM Agent Context Log

Squeezed 2026-12-02 22:20 (sixth time): decisions in force and where
things are; the history in `hg` and `git` (`git show
9b863cc:TASKS/6_GUI/Context.md` has the tab work item by item, #c02-
#c36; earlier `a36a795`, `72b4ab2`).  Issue numbers are sticky (code
comments cite them); the next is in `TASKS/Issue_Counter.md`.  Steps
are #G1-#Gn (the user).

## Where It Stands (2026-12-04 22:40; resume here after `/clear`)

* Suspended 2026-12-05 (with `T.gc~6.10` and `T.d~8`) while the
  user writes how the tree GUI is to work
  (`scraftcam/docs/tree.md`, a draft); read it first on resuming.
* Tabs simplified, #S1-#S5 of 2026-12-04 night (details in "Tabs
  Simplified" below): closed tabs own nothing below the bar; widths
  kept, only neighbours change; no eye, a tab's colour is its state
  and a click moves it along.  #S1-#S3 and #g45 committed; #S5 (and
  #g46, which it replaces) committed with this squeeze; the user
  toured #S1-#S4 ("close to perfect"), #S5 not yet tried.
* Next, undecided (the user, tired): #g55, preview tabs.  A tree
  click opens an italic preview tab that the next tree click
  replaces; the user expects "open 5 drills in a row" to leave 5
  tabs, and finds double/second clicks undiscoverable.  Options put:
  a. drop previews: every tree click opens its own tab or brings it
  forward (recommended; ~10-15 min: `TabBar.preview`, the italic
  name, the replacing code, 2-3 tests); b. keep, made obvious
  (dashed outline, "(preview)", a pin button); c. Ctrl+click for a
  kept tab; d. previews for pages only, items always their own tab.
* Older, untouched: the tour items never tried (#b56 "Let go: new
  window" in a real KDE Wayland drag, light/dark #b59, selecting
  several tabs #c19-#c28, a live replay #b94, #972).  #b80
  (`pylint -j 1` duplicate-code in two test set-ups), #b48, #b47.
  Old files in the user's `~/.scraftcam/drive/`, left for the user.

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
  (#g48).  Drags as now (#g49).  A preview tab acts like any tab;
  pressing in its content keeps it (#g50b).  The tree tab follows the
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
  opens its tab right of the focused one or focuses its tab.  Drags
  along the bar reorder (yellow marker), onto another bar, onto the
  desktop for a new window; a drop over a window lands on its bar
  (#c29a); eyes are copied with the tab (#c33).  [Undo] covers tabs
  and windows (#b54).  Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+W.
* Layout (version 3) restored read only, machines never started.

## Where Things Are

* `scraftcam/tabs.py` (the rules, no Qt); `gui/tab_bar.py`
  (`TabBar`, `DragCircle`, `EyeButton`, drags); `gui/window.py`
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
