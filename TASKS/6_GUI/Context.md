# LLM Agent Context Log

Squeezed 2026-12-02 22:20 (sixth time): decisions in force and where
things are; the history in `hg` and `git` (`git show
9b863cc:TASKS/6_GUI/Context.md` has the tab work item by item, #c02-
#c36; earlier `a36a795`, `72b4ab2`).  Issue numbers are sticky (code
comments cite them); the next is in `TASKS/Issue_Counter.md`.  Steps
are #G1-#Gn (the user).

## Where It Stands (2026-12-02 22:20)

* #G1-#G20 and #c02-#c36 (closed tabs encroach, several tabs
  selected and dragged, eyes copied) built and committed; #c32a (a
  closing region gives its width to its open neighbours) built.
* The next tour (`T.d~8`'s notes have its set-up) is on the new
  shop layout; it also brings up what was never toured: #b56's "Let
  go: new window" during a real KDE Wayland drag, light/dark (#b59),
  the stripe slider (#c16), selecting several tabs (#c19-#c28), a
  live replay of a recording (#b94), and #972 (a page viewer's
  buttons widen a panel).  #b82 never reproduced.
* #b80 (older): `pylint -j 1` duplicate-code in the "Garage" set-ups
  of `test_gui_window.py`, `test_gui_app.py`; a `qt_app` helper
  fixes it.  Later, outside this task: #b48 (Claude draws every tool
  template, `T.tfo~6.5`), #b47 ("Outline" to become "2D editor").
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
