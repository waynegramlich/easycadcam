# LLM Agent Context Log

Squeezed 2026-12-08 14:45 (twelfth time): decisions in force and
where things are.  The file before this squeeze, with the Schemas and
Views round #S1-#S9 step by step, is `hg cat -r 40a3fde13bd7
TASKS/6_GUI/Context.md`; before that `72f227486a29` (#j90-#j95),
`800c17e444c5` (the split's #S5-#S8), `d4c1b3d5ce11`, and `git show
9b863cc:TASKS/6_GUI/Context.md` (#c02-#c36), `a36a795`, `72b4ab2`,
`c6ed5a6` (#g55).  Issue numbers are sticky (code comments cite them;
after #j99 comes #k01); the next is in `TASKS/Issue_Counter.md`.
Steps are #Sn (next round's: Schemas, Filters and Views).

## Where It Stands (2026-12-08 14:45; resume here after `/clear`)

* The design is `Details.md` "Schemas, Filters and Views" (approved by
  the user 2026-12-08; #k51-#k64): schemas give type, role, label
  and additive `attributes` (an item's `.toml` may add its own,
  format 1.1); filters say Show, Hide or Keep of what they pick (by
  attribute, type, role, glob, state, where, section), with `lift`
  for framework directories; a view is a named ordered list of
  filters, the last to speak deciding, framework directories shown;
  one view active per window; marks (●, highlights) are switches
  apart; shipped and followed views, filters, schemas read only,
  [Copy to Mine]; no type or attribute name in code (`guessed_type()`
  goes).  The user's names: **Show tools** = the templates, **Show
  instances** = the tools.
* Next round's steps (approved, ~5 h; the user's stop points after
  #S4, #S5, #S8, or straight through when told):
  * #S1 (25) attributes in schemas (additive), `Facts.attributes`,
    item `.toml` attributes (format 1.1).
  * #S2 (30) shipped schemas' attributes; `NodeType`,
    `guessed_type()` go; the checker reports a shop with no schemas
    and offers the shipped ones; the user's `test` shop gets them
    (ask then).
  * #S3 (50) the filter engine replacing today's `views.py` rules,
    channels and rank: Show/Hide/Keep in order, selectors, `lift`,
    framework, reasons; pure, tables of tests.
  * #S4 (35) shipped filters (Show all, Show tools, Show instances,
    Show/Keep New and Changed, Hide Bookkeeping/Pages/Designs) and
    views (Everything, Tidy default, Tools and Instances, Tools,
    Instances, Shopping); marks as switches; layouts converted
    (today's ticks -> Tidy).
  * #S5 (60) the GUI: a Views section, one click to choose, kept with
    the layout, tab "TREE (NAME)"; a view opened lists its filters
    with boxes, dragged to reorder; reasons in tooltips; mark
    switches; MCP calls, recordings.
  * #S6 (40) read only and [Copy to Mine] (`~/scraftcam/views/`,
    `filters/`), override asks first.
  * #S7 (30) focused tab's node and Important issues always shown
    with framework; search names the hiding filter (#k49); the
    checker's hint for a filter picking nothing (#k50).
  * #S8 (30) pages, notes, full suites (with `fakebin/` stand-ins),
    tour.
  * After: #k18 an instance's node is its directory, its `.toml`
    hidden; #k19 generated `README.md`s; #j70 drawings in pages.
* What exists now (2026-12-08, `8cd1bd6`..`adde9da`):
  * `overlay_tree_gui/schema.py` (`read_schema()`, `schema_of()`
    cached by mtime and size, `facts(path, top)`, `Role`, flat path
    globs, a key given "" clears it); `SCHEMA.toml` in the example
    shop's `tools/`, `tooling/`, both Guides (`order`, was
    `_order.toml`), the example tree.  `Application.node_type()`,
    `root_of()`, `item_data()`, `quantity()` hooks;
    `item_dirs.is_own_file()`.  Tree words from the schema
    (`Node.word`, `tree.give_words()`).
  * `overlay_tree_gui/views.py` (to be reworked in #S3): views of
    `[[rule]]`s with effects (hide, lift, reveal, highlight, expand,
    collapse), channels, rank, `State`, reveal through ancestors,
    `Viewed.looks`/`used`/`focus_kept`, `idle_rules()`.
    `overlay_tree_gui/expressions.py` (`where`, kept).  Shipped in
    `scraftcam/layers/views/` (8 views, Small End Mills to become an
    example, #k51).  GUI: "Views (N of M on)", `rank_view()`,
    `view_rank`, `view_switch`, looks shown (`show_look()`,
    `UNDERLINE_ROLE`), `focused_node()`, refill only when the focus
    matters (`refill_for_focus()`); layout keys `views`,
    `view_order` (old `filters` read).
  * Bugs fixed today with tests first: #k05 a shop's outline or
    drawing previewed its kind's page; #k42 an import circle
    (`test_import_alone`); three #S7 regressions from refilling at
    every focus change.  #k04: port 8766 deliberate.
* Suites (2026-12-08 13:23): fast 724, Qt 696; only the known
  `test_no_trail_of_tabs` (#j72) and `test_new_note_shown` (order
  dependent) fail.  Run with stand-ins first on `PATH` (scratchpad
  `fakebin/`); tell the user whenever suites start.
* Open, asked: #k48 the issue summary mark stays special; #k43 Hide
  Instances back on after a restart; #k10-#k13; #k08 (role words
  answer part); #j96 the mypy line in the Python Coding Rules.
* Open for the user: #j89 (the `App`/`Panel` redesign); #j85/#j76
  (`scraftcam` subcommands so `OVERLAY_TREE_GUI_APP` goes).
* The user (#0, 2026-12-08): every bug found gets one or more tests
  that reproduce it first (run alone, seen failing), then the fix.
* Driving the GUI: `OVERLAY_TREE_GUI_APP=scraftcam python3 -m
  overlay_tree_gui.exposed.client [--port 8766] start --gui
  --shown`; `call tab_picture node="(tree)"` saves a PNG to
  `~/.scraftcam/screenshots/`; `call tree` dumps the rows' text.
* Older, still open: #h19 a stray `ValueError` (`relative_to`) from
  `copying.item_state()`; #h20/#j72 search steps leave tabs; #h22 the
  GUI records itself (`/tmp/scraftcam_*.rec`); #715 machine panel
  timer tracebacks; #j87 one Qt segmentation fault, not reproduced;
  #b80, #b48, #b47; tour items never tried (#b56, #b59, #c19-#c28,
  #b94, #972).
* Pre-existing checker findings, left: `overlay_tree_gui/exposed/
  steps.py:487` too-many-locals, `gui/page_edit.py` too-many-
  statements, `gui/window.py` `run()` too-many-branches, two
  duplicate-code pairs (#b80).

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

