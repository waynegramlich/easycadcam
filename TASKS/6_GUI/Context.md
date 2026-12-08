# LLM Agent Context Log

Squeezed 2026-12-08 11:55 (eleventh time): decisions in force and
where things are.  The file before this squeeze, with #j90-#j95 in
detail, is `hg cat -r 72f227486a29 TASKS/6_GUI/Context.md`; before
that `800c17e444c5` (the split's #S5-#S8), `d4c1b3d5ce11` (#S1-#S4
and the tab work), and `git show 9b863cc:TASKS/6_GUI/Context.md`
(#c02-#c36), `a36a795`, `72b4ab2`, `c6ed5a6` (#g55).  Issue numbers
are sticky (code comments cite them; after #j99 comes #k01); the
next is in `TASKS/Issue_Counter.md`.  Steps are #Sn (this round's:
Schemas and Views).

## Where It Stands (2026-12-08 11:55; resume here after `/clear`)

* The split is done (#S1-#S9, `0bb6e78`); #j90 (the GUI says the
  application's word, "tree" or "shop"), #j91 (`@override`), #j94
  (`example --check` guarded) committed `de26b2e`.
* The tour of 2026-12-08 (GUI on the user's real home, shop `test`,
  recordings `/tmp/scraftcam_2026-12-08_06:12.rec`, `_06:30.rec`):
  #j97 the tree's top level fine.  Hide Instances was on from the
  saved layout (ticks are per window, kept with it; the package
  ships it off); unticked over MCP.  Hide Instances works as
  designed; the user's `test` shop (copied 2026-12-02) lacks the
  pages and four families' outlines, so with Pages and Instances
  hidden those directories vanish (#k13, to be "all filtered out").
* The user (#0, 2026-12-08): every bug found gets one or more tests
  that reproduce it first (run alone, seen failing), then the fix.
* The tour led to the design "Schemas and Views" (#k14-#k40), in
  `Details.md`, read by the user: `SCHEMA.toml` facts (types,
  labels, roles, `_order.toml` folded in), views (today's filters
  renamed: rules of selector and effect, highlight, channels, rank,
  reveal, reasons in tooltips, a safe expression language).  Settled
  by Claude: flat path globs (`glob = "*/instances/*"`, #k38),
  `on_at_first` (#k39), `layers/views/NAME/NAME.view.toml` with its
  `README.md`, the user's in `~/scraftcam/views/` (#k40).
* This round's steps (the user, 2026-12-08: #S1-#S3 now, 1.5 hours):
  * #S1 the tour's bugs: #k05 a click with Preview ticked shows the
    node wrongly (`test_click_previews` checks only
    `preview.node`; test what is visible for a page, a `.toml`, an
    `.svg`); #k04 the client's `PORT` 8766 back to 8765
    (`.mcp.json`).
  * #S2 `overlay_tree_gui/schema.py`, pure: read, check, override,
    `facts(path)` (type, label, role); reads `_order.toml` too.
  * #S3 ship `SCHEMA.toml`s (example shop, the Guide, the example
    tree); `node_type()` reads them, guessing only without one.
  * #S4 labels from the schema (role words replace "(other)", #k08,
    #k09); stop point.  #S5 `views.py` engine replacing `filters.py`
    (settings key converted).  #S6 the views in the GUI, ranked by
    drag, `view_switch`, `view_rank`; stop point.  #S7 New/Changed
    and issue marks as views, reveal.  #S8 the expression language,
    the checker's rules.  #S9 tidy, suites (asked), tour.
  * After: #k18 an instance's node is its directory, its `.toml`
    hidden; #k19 generated `README.md`s for families and instances;
    #j70 drawings in pages.
* Done 2026-12-08 11:54-12:14 (#S1-#S3):
  * #S1: #k05 a shop's outline or drawing showed its kind's page
    (`doc_pages.shop_page_state()` is `None` for a non-item file;
    `TreePreview.drawing` draws an `.svg`).  #k42 import circle
    `page_states`/`application` fixed; `test_import_alone` imports
    each top-level module alone.  #k04: 8766 deliberate, comment only.
  * #S2: `overlay_tree_gui/schema.py` (`read_schema()`, `schema_of()`,
    `facts(path, top)`, `Role`; a key given as "" clears it).
  * #S3: `SCHEMA.toml` in the example shop's `tools/`, `tooling/`
    (today's filter types plus "families", "family", "materials";
    labels for #S4) and both Guides (`order`, was `_order.toml`).
    `Application.node_type()`/`root_of()` read it; scraftcam's falls
    back to `guessed_type()`.  `item_dirs.is_own_file()` (`_` files,
    `SCHEMA.toml`) in the shop reader, `object_of()`, the tree.
    Tests `test_schema`, `test_shop_schemas`, `test_dir_order`,
    `test_gui_tree.test_schema_file`.
  * #S4 (12:20-12:25): `Node.word` from the schema (its label, else a
    file's role), filled by `tree.give_words()` in `shop_children()`;
    "tools (tool families)", "end_mill (tool family)", "instances
    (tools)", "end_mill.outline.svg (drawing)", "README (page)".  The
    example tree's `SCHEMA.toml` ("fruit (food group)", "apple
    (food)", #k44).  Shops without schemas (the user's `test`) look as
    before.  Tests `test_gui_tree.test_schema_words`,
    `test_example_tree`.
  * #S5 (12:23-12:31): `overlay_tree_gui/views.py` replaces
    `filters.py` (deleted): `NAME.view.toml` (`on_at_first`,
    `[[rule]]` of selectors `type`, `role`, `glob`, `section`, ANDed,
    and an `effect`: hide, lift, reveal, highlight with `colour`/
    `mark`, expand, collapse); `Channel`s; views in rank order, the
    highest speaking wins per channel, reveal beats hide/lift, a
    view's first matching rule per channel speaks; marks add up;
    colour then underline; `Viewed.looks[path]` (`Look`: colour,
    underline, marks, expanded, reasons).  Shipped in
    `scraftcam/layers/views/` (was `filters/`; `Identity.views`).  The
    layout saves `views`, reads `filters` too.  The GUI's words and
    MCP names ("Filters", `filter_switch`, `filters_on`) wait for #S6;
    so do the views' pages (still about filters).  Tests
    `tests/fast/test_views.py` (was `test_filters`; `ConflictTest`
    mutation-checked), `test_filter_switches`.  Pre-existing:
    `window.py:546` `run()` too-many-branches (at `HEAD` too).
  * #S6 (12:31-12:45): the GUI says views: "Views (N of M on)",
    "TREE (views on)", a layer "(..., all hidden by views)"; names
    renamed throughout (`views_on`, `switch_view`, `views_node`,
    `VIEWS_PATH` = "/(views)", `Node.view_name`/`view_on`,
    `VIEW_ROLE`, MCP `view_switch`, `view_switches`, `view_boxes`,
    `Call.VIEW_SWITCH`; `tests/qt/test_view_switches.py`).  Rank: a
    lone view dragged onto another goes before it
    (`TreeView.dragged_view()`, `view_drop()`, `on_rank`;
    `Window.rank_view()`, recorded, MCP `view_rank(name, before)`);
    the layout keeps `view_order` (`Window.order_views()`).  Looks:
    `TreeView.looks` (set by the window before each fill),
    `show_look()`: marks in `labelled()`, the colour as background,
    `UNDERLINE_ROLE` drawn by `DragCircles.paint()`, reasons in the
    tooltip, expand/collapse.  The views' pages rewritten (Claude's
    drafts).  Test `RankAndLookTest`, mutation-checked.
  * #S7 (12:44-13:00): `views.State` (new, changed, important,
    issues) and a `state` selector; `apply(root, views, states,
    revealed)` surveys first (`_Seen`, `_survey()`): a revealed node
    shows its ancestors ("shown: it holds a node: R reveals it"); the
    focused tab's node is revealed (`Window.focused_node()`,
    `view_key()`; `show_tabs()` refills on a zero timer,
    `refill_for_focus()`: refilling inside it deleted items
    `select_item()` held).  Shipped views "New and Changed" (● for
    new or changed, on at first; `Node.label()` no longer adds it;
    the branch counts stay) and "Show Important Issues" (reveal, on
    at first).  "TREE (views on)" only while a view hides or lifts
    (`hiding()`).  A layout's views it never knew are on as at first
    (`switch_views()`, `FIRST_VIEWS` for layouts before
    `view_order`).  Not done, asked: the issue summary
    `(Important:3, Other:1)!` stays special (#k48); search hits are
    still counted apart (#j13), not revealed (#k49).  Tests
    `test_views.RevealTest`, `test_view_switches` (`test_new_marked`,
    `test_focused_tab_revealed`), mutation-checked.
  * #S8 (13:00-13:06): `overlay_tree_gui/expressions.py`, a rule's
    `where`: Python's parser, only comparisons (chained too), `in`,
    `and`/`or`/`not`, names (the item's keys and `file`), literals
    and lists; a missing name makes every comparison false; two
    texts compared as quantities when `Application.quantity()`
    reads both (scraftcam: `Length.parse()` in mm).  Hooks
    `item_data()` (scraftcam: the item's `.toml`) and `quantity()`.
    `Rule.where`, refused at read (`views.parsed()`, cached).
    Shipped sample "Small End Mills" (off).  `Viewed.used`,
    `views.idle_rules()`: rules picking nothing; in the example shop
    three Hide Bookkeeping rules are idle by nature, so it is a hint
    (not yet reported in the GUI or the checker: #k50).  Tests
    `tests/fast/test_expressions.py`, `test_views.WhereTest`,
    mutation-checked.
  * #k43 asked: Hide Instances was on again after a restart, the GUI
    had exited unseen (#j67?).  #k44: the example tree's schema in
    #S4.
* Open questions: #k10 Hide Templates gives the old flat list (the
  user to confirm); #k11 a directory with no page previews its
  children; #k12 where Hide Instances failed for the user, if
  anywhere; #k02 the example tree's words not yet tried; #j96 the
  mypy line in the Python Coding Rules.
* Open for the user: #j89 (the `App`/`Panel` redesign); #j85/#j76
  (`scraftcam` subcommands so `OVERLAY_TREE_GUI_APP` goes).
* Driving the GUI: `OVERLAY_TREE_GUI_APP=scraftcam python3 -m
  overlay_tree_gui.exposed.client [--port 8766] start --gui
  --shown`; `call tab_picture node="(tree)"` saves a PNG to
  `~/.scraftcam/screenshots/`; `call tree` dumps the labels.
* Full suites are run with logging stand-ins for `konsole`,
  `emacsclient`, `vim`, `xdg-open` and the like first on `PATH`
  (scratchpad `fakebin/`): a test that starts a program is logged,
  never shown.
* Known Qt failures: `test_page_find.test_no_trail_of_tabs` (until
  #j72); `test_note_bar.test_new_note_shown` (long runs only, order
  dependent).  Tell the user whenever the suites are started.
* Older, still open: #h19 a stray `ValueError` (`relative_to`) from
  `copying.item_state()` in Qt tests; #h20/#j72 search steps leave
  tabs; #h22 the GUI records itself (`/tmp/scraftcam_*.rec`); #715
  machine panel timer tracebacks in Qt runs; #j87 one Qt run's
  segmentation fault, not reproduced; #b80, #b48, #b47; tour items
  never tried (#b56, #b59, #c19-#c28, #b94, #972).
* Pre-existing checker findings, left: `overlay_tree_gui/exposed/
  steps.py:487` too-many-locals, `gui/page_edit.py` too-many-
  statements, two duplicate-code pairs (#b80).

## The Tree and the Preview (#i78, 2026-12-06; replaces #g88)

* Hovering does nothing (the hover [Preview] region of #g88 was
  annoying and went, `913b35d`).  "Preview ☐" on the tree's line:
  ticked, a preview tab is glued right of the tree tab, and a tree
  click shows the node there, opening no tab of its own; unticked,
  a click opens the node's own tab right of the tree tab, or focuses
  the one it has (#g88q, #h18).  The click is recorded as `select`.
* It shows the node's `README.md`, else its own file's text (#j59),
  else "No documentation present"; issues above (#i09).
* The tree tab is glued far left (#g88n, #g88t).
* A tab has two states, closed and open; focused is an open tab's
  colour (#S5).
* Code: `overlay_tree_gui/gui/tree_preview.py` (`TreePreview`,
  `show_node()`, `file_text()`); `gui/window.py` (`tree_clicked()`,
  `preview_click()`, `preview_toggle()`); `tabs.PREVIEW`.  Tests:
  `tests/qt/test_tree_preview.py`.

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
* #Sn steps and fixing failing tests always come first (the user,
  2026-12-07); discussion waits for a pause while suites run, and
  the user is told whenever the suites are started.
* No test puts a window on the user's screen (#j92, 2026-12-07):
  `overlay_tree_gui/launches.py` blocks the page editor, Emacs,
  `emacsclient` and the browser in tests (`tests/__init__.py`) and
  `--headless` runs; a test of a launch mocks `subprocess.Popen` or
  `run` itself.  A mutation check that breaks code guarding a side
  effect runs only with the side effect mocked, its restore in a
  shell `trap` (an interrupted check left the guard broken, and a
  test started `konsole -e vim`).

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

## The Split (decided 2026-12-07, #j26-#j39; done #S1-#S9)

* scraftcam is two projects: CAD/CAM and a generic overlay tree GUI,
  `overlay_tree_gui` (PyPI `overlay-tree-gui`), developed in
  parallel; a GUI feature CAD/CAM needs goes on the GUI's list at
  high priority (#j27).  When an interface changes, CAD/CAM work
  pauses (#j32).  The outline editor stays CAD/CAM (#j29); tasks
  stay unified until the repositories split (#j30); the GUI has its
  own example tree and tests (#j31).
* `overlay_tree_gui/` beside `scraftcam/` (`pyproject.toml` ships
  both).  `identity.py`: `Identity` (name, guide, project,
  pins_file, version, main_module, shipped layers, documents,
  application "MODULE:CLASS", filters, library), `use()`,
  `current()`; `scraftcam/__init__.py` calls `use()` before any GUI
  module loads; `tests/__init__.py` imports `scraftcam` first.
* `application.py`: `Application`, the hooks with generic defaults
  (files and nodes: `root_file`, `read_only`, `node_types`,
  `node_type(path, siblings)`, `item_of`, `file_node`,
  `about_directory`, `directory_text`, `page_state`, `page_text`,
  `regenerated`; checks and copies: `checks`, `copy_brings`,
  `copy_problem`, `can_copy`, `copy_ignores`; the GUI: `make_panel`,
  `panel_made`, `closing`, `open_dialog`, `make_page`,
  `play_tutorial`, `exposed_modules`, `machine_name`, `keep_shown`,
  `units`, `use_library`, `default_settings`).  scraftcam's is
  `scraftcam/program/application.py` `ScraftcamApplication`, with
  `gui/tree_looks.py`, `shop_panel.py` (`ShopPanel`), `shop_app.py`
  (`ShopApp(App)`), `shop_dialogs.py`, `shop_exposed.py`,
  `catalog_windows.py`, `tutorial.py` (`OutlineTutorial`),
  `recorder.py` (`OutlineRecorder`).
* Split modules: `page_states` from `doc_pages`, `copies` from
  `copying`, `gui.controls` from `gui.machines`, `gui.node_pages` and
  `gui.drags` from `views`; tutorial bases `gui.tutorial.Tutorial`
  and `gui.recorder.Recorder` (#j80, by the code's real seams).
* The GUI's own example: `overlay_tree_gui/example/`
  (`ExampleApplication`, `tree.toml`, `tree/`, `guide/`; `python3 -m
  overlay_tree_gui.example [--headless | --check]`), tested by
  `tests/qt/test_example_tree.py`.  The GUI's own pages:
  `overlay_tree_gui/guide/` (`GUIDE`), shipped as the `gui_guide`
  pages layer.
* `tests/fast/test_split_boundary.py`: no import of `scraftcam` in
  `overlay_tree_gui`; `GUI_MODULES` and `ALLOWED` are empty and stay
  so.  `importlib` imports are not seen.
* A moved module run alone: `OVERLAY_TREE_GUI_APP=scraftcam python3
  -m overlay_tree_gui....` (#j76, temporary, #j85).  The `pre-commit`
  hook runs `overlay_tree_gui.docs_html` that way.
* Moving modules: an `ast` rewrite of every import (relative,
  absolute, split when mixed), then dotted and path names as text;
  ruff `--add-noqa` for `E402`; scratchpad helpers were
  `move_modules.py`, `order_imports.py`, `repoint.py` (gone with the
  scratchpad; the old notes describe them).

## Tabs Simplified (the user, 2026-12-04 night, #g34-#g43)

Replaces the closed tabs' strips below (#c06a-#c16) and the tree's
green band.  Built 2026-12-04/05 (the build log in the older file).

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

* `overlay_tree_gui/tabs.py` (the rules, no Qt); `gui/tab_bar.py`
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

