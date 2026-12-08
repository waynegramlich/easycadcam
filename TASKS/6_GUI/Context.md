# LLM Agent Context Log

Squeezed 2026-12-07 17:35 (eighth time): decisions in force and
where things are.  The file before this squeeze, with the split's
#S1-#S4 and the tab work item by item, is `hg cat -r d4c1b3d5ce11
TASKS/6_GUI/Context.md`; earlier `git show 9b863cc:TASKS/6_GUI/
Context.md` (#c02-#c36), `a36a795`, `72b4ab2`, `c6ed5a6` (#g55).
Issue numbers are sticky (code comments cite them); the next is in
`TASKS/Issue_Counter.md`.  Steps are #Sn (this round's: the split).

## Where It Stands (2026-12-07 21:31; resume here after `/clear`)

* The split (below): #S1-#S8 done and pushed; #S8 with #j92 (the
  launch guard) committed 21:31.  Next: #S9 (the user preapproved
  30 min, and the full fast and Qt suites, 15 min): tidy stale
  `scraftcam.program...` names (docstrings, the Guide's "The Files"),
  squeeze these notes, mark `Split_Inventory.md` done, the suites,
  commit and push; then the user's tour (`python3 -m
  overlay_tree_gui.example`, and scraftcam as usual).
* Last suites (21:30): fast 703 OK; Qt only the known
  `test_no_trail_of_tabs` (#j72) and `test_new_note_shown` (long
  runs only).  Tell the user whenever the suites are started.
* After #S9, open for the user: #j89 (the `App`/`Panel` redesign:
  actions as data, a body-widget hook, generic copying; Claude:
  abstract methods do not fit optional features), #j91 (mypy's
  `explicit-override`, `@typing.override`), #j85/#j76 (`scraftcam`
  subcommands so `OVERLAY_TREE_GUI_APP` goes), #j90 (shop words in
  the GUI's own text), #j74 (`gui.fields`).
* #S8 (20:59-21:30): the GUI's own pages, `overlay_tree_gui/guide/`
  (`overlay_tree_gui.GUIDE`, from `scraftcam/layers/guide/guide/` and
  `tree.md`), shipped by scraftcam and the example as the
  `gui_guide` pages layer; `top_layers()` shows any other shipped
  pages layer, `layer_types()` calls it pages;
  `FOLLOWED[len(PACKAGE_NOTES):]`.  The Guide's `_order.toml` lost
  `guide`; `test_doc_icons`' window is 1200x800 (one more layer
  made its narrow tree scroll).
* Open for the user: #j74 `gui.fields` (Claude: CAD/CAM for now,
  generic later); #j76 `OVERLAY_TREE_GUI_APP=scraftcam` for a moved
  module run alone (or a `scraftcam` subcommand).
* Older, still open: #h19 a stray `ValueError` (`relative_to`) from
  `copying.item_state()` in Qt tests; #h20/#j72 search steps leave
  tabs (`test_page_find.test_no_trail_of_tabs` fails until #j72);
  #h21 the [Preview]'s width per window only; #h22 the GUI records
  itself (`/tmp/scraftcam_*.rec`); `test_note_bar.test_new_note_shown`
  fails only in long runs (order dependent); #715 machine panel
  timer tracebacks (`machine_panel.poll`) in Qt runs; #b80, #b48,
  #b47; tour items never tried (#b56, #b59, #c19-#c28, #b94, #972).
* Pre-existing checker findings, left: `overlay_tree_gui/exposed/
  steps.py:487` too-many-locals, `gui/page_edit.py` too-many-
  statements, two duplicate-code pairs (#b80).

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
* Code: `overlay_tree_gui/tabs.py` (`Tabs.click`, `move`, `open_at`,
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

## The Split (decided 2026-12-07, #j26-#j39)

* scraftcam becomes two projects: CAD/CAM and a generic overlay tree
  GUI, `overlay_tree_gui` (PyPI `overlay-tree-gui`), developed in
  parallel; a GUI feature CAD/CAM needs goes on the GUI's list at
  high priority (#j27).  When an interface changes, CAD/CAM work
  pauses (#j32).  The outline editor stays CAD/CAM (#j29); tasks
  stay unified until the repositories split (#j30); the GUI gets its
  own example tree and tests (#j31).
* Steps: #S1 inventory (`Split_Inventory.md`); #S2 boundary test;
  #S3 `overlay_tree_gui/`; #S4 the app's name; #S5 the mixed modules
  split (#j79a-c, e, h-j hooks), the 11 Qt modules held by them
  moved; #S6 `gui.app`, `tree`, `views`, `window`, `window_exposed`
  (#j79d, f, g, k) and the tutorial base classes (#j80); #S7 the
  example tree; #S8 the Guide (#j36); #S9 tidy, `ALLOWED` empty,
  suites, tour.

### #S5 (2026-12-07 17:37-18:05)

* `overlay_tree_gui/application.py`: `Application`, the hooks with
  generic defaults (`root_file`, `read_only`, `node_types`,
  `node_type(path, siblings)` (siblings added: a template's files are
  those beside its `instances/`), `checks`, `copy_brings`,
  `copy_problem`, `page_text`, `regenerated(page, top, markdown)`
  (new: `docs_html`'s kinds part), `default_settings` (`drive_file`));
  `current()` loads `Identity.application` ("MODULE:CLASS") on first
  use, `use()` for tests; helpers `is_root()`, `root_above()`,
  `shipped_roots()`, `shipped_notes()`, `SOURCES_DIRECTORY`.
* `scraftcam/program/application.py`: `ScraftcamApplication`, and
  `NodeType` (template, instance), moved from `filters`.
* `Identity.application`, `Identity.filters` (the shipped filters'
  directory, `Path()` for none) added.
* Split, not moved: `doc_pages` (generic part ->
  `overlay_tree_gui/page_states.py`: `PageState`, `is_written`,
  `icon_svg`, `plain_page_state`, `START`/`END`) and `copying`
  (generic part -> `overlay_tree_gui/copies.py`: `Origin`, `origins`,
  `copies_text`, `CopyState`, `side_by_side`, `COPIES`).  Both rests
  are CAD/CAM now, out of `GUI_MODULES`; `gui.app`, `gui.views`,
  `gui.window` import them, allowed until #S6.
* Moved (scratchpad `move_modules.py`, an `ast` rewrite as in #S3):
  `page_locks`, `issues`, `notes`, `settings`, `sources`,
  `doc_browser`, `docs_html`, `drive_editor`, `check_layers`,
  `filters`, `gui.doc_viewer`, `gui.note_bar`, `gui.note_edit`,
  `gui.notes_manager`, `gui.page_edit`, `gui.tree_preview`.  The
  `pre-commit` hook runs `OVERLAY_TREE_GUI_APP=scraftcam python3 -m
  overlay_tree_gui.docs_html` (#j76).
* Held for #S6 (they import `gui.app`, `views`, `window`, `tree`):
  `gui.fetching`, `measure`, `page_find`, `recorded_actions`,
  `tab_bar`, `undo_bar`.  `page_copies` (#h51) still to delete.
* Agreed (the user, 2026-12-07 evening): #j81 the six wait for #S6;
  #j82 `node_type(path, siblings)` and `regenerated()`; #j83
  `Identity.filters`; #j84 `page_copies` kept for now; #j85
  `OVERLAY_TREE_GUI_APP` for a moved command is temporary: it has to
  go away eventually (with #j76).

### #S6 (started 2026-12-07 18:45, a 1 hour chunk)

* #S6a: the tree's hooks (#j79d widened, #j86): `item_of(directory)`
  (an item directory's own `.toml`), `file_node(path)` (the
  application's `Node` for a file: outlines, assemblies, tools by
  their labels; `None` for the GUI's own), `about_directory(path)`.
  scraftcam's in `scraftcam/program/gui/tree_looks.py`
  (`shop_file_node()`, `about_item()`, `about_directory()`,
  `outline_node()`, `assembly_node()`, `EXPLANATIONS`).
  `guide_node(root_page, documents)` (no `PageRoots`).  `gui.tree`
  moved to `overlay_tree_gui/gui/tree.py`; `Kind` still holds
  `OUTLINE`, `ASSEMBLY`, `DESIGN`, `PYTHON`, `PACKAGE` (names only;
  the panel hook #j79f is to settle them).
* #S6b: hook `page_state(path)` (scraftcam: `doc_pages
  .shop_page_state`); `overlay_tree_gui/gui/node_pages.py`
  (`node_state`, `own_page`), `overlay_tree_gui/gui/drags.py`
  (`ITEM_MIME`, `NODE_MIME` named by the application, `DROP_TAKEN`,
  `narrow`), from `views`.  `gui.tab_bar`, `undo_bar`, `page_find`
  moved.  Scratchpad `order_imports.py` puts late `overlay_tree_gui`
  imports before the relative ones (pylint C0411).
* Left in #S6: `gui.app`, `views`, `window`, `window_exposed`
  (#j79f panel, #j79g busy, #j79k exposed modules), `fetching`
  (imports `app`), `measure` (`window`, for its type),
  `recorded_actions` (`views.Panel`); the tutorial bases (#j80).
* #S6c (19:11-19:12): `narration`, `tutorial_mouse` moved as they
  are.
* #S6d (19:12-19:17; the user gave 75 min): `overlay_tree_gui/gui/
  tutorial.py` `Tutorial` (an `abc.ABC`: `view`, `handles`, `depth`,
  `undo`, `place`, `fit(pixel_scale | None)`, `glide`; `start`,
  `show_panel`, `mismatches`; `scale`, `SIZE`), and
  `overlay_tree_gui/gui/recorder.py` `Recorder` (a `QObject`:
  `register`, `start_text`, `view`, `view_now`, `target_at`, `state`,
  `watch_buttons`, `snapped`; `HANDLE_ARGUMENT`, `HANDLE_WORDS`).
  scraftcam's `gui/tutorial.py` `OutlineTutorial` (its module
  functions kept as wrappers) and `gui/recorder.py` `OutlineRecorder`
  (was `Recorder`).  The hooks differ from #j80's `target(step)`,
  `apply(step)`: they follow the code's real seams.  New tests
  `test_steps.TestView.test_start_scales_view` and the placeholder
  check in `TestRecorder` (both mutations had survived).
* #S6e (19:24-, the user preapproved 1 hour): hook
  `exposed_modules()` (#j79k); scraftcam's
  `scraftcam/program/gui/shop_exposed.py` holds `open_shop` (it
  starts the machine waiting for a shop), `shop_layout`,
  `tutorial_state`; `window_exposed` imports the hook's modules at
  its end (they use its `_model`, `_panel`, `_window`).
  `overlay_tree_gui.home.SCREENSHOTS` (was `outline_exposed.SHOTS`'s
  value).  `window_exposed` has no CAD/CAM crossing left: it waits
  only for `window`, `app`, `views`, `measure` to move (#S6g).
* #j87: one run of the 54 Qt files using MCP calls (2026-12-07
  19:32) ended in a segmentation fault near its end; the same run
  again with `-X faulthandler -v` passed (only the known
  `test_no_trail_of_tabs`).  Not reproduced; watch for it.
* #S6f (19:39-19:47; the user preapproved 45 min):
  `overlay_tree_gui/gui/controls.py` (`MachineControl`, `Due`,
  `Report`, `no_report`, `is_active`, from `gui.machines`); hooks
  `machine_name(node)` (the machine a node is, "" for none) and
  `keep_shown(node)` (#j79g); `window` no longer imports
  `gui.machines`.  `measure` takes a `Protocol` `Window` (the five
  attributes it reads) and moved to `overlay_tree_gui/gui/`.
  Locals named `application` in `window` renamed `qt_application`.
  Scratchpad `repoint.py OLD NEW NAMES FILES` repoints imports of
  moved names.
* #S6g1 (19:53-20:05; the user preapproved 75 min; #j88): `Panel`
  split by subclassing, not by a widget hook: the shop's parts (24
  methods: field rows, `_show_node`, machines, outlines, templates'
  follow-ups, the action buttons, `show_role_line`,
  `hold_editor`, ...) are `ShopPanel` in
  `scraftcam/program/gui/shop_panel.py`; `Panel` keeps no-op stubs
  (`_show_node` shows the title), `show_plain()`, `hold_titled()`,
  `clear_rows()`.  Hooks `make_panel(number)` (window's
  `new_panel()`), `directory_text(path)`, `can_copy(path)`;
  `root_above()` now includes the path itself.  `is_copyable` moved
  to `copying`; `field_label`, `read_only`, `toggle_help`,
  `bad_style`, `CHOICE_LABELS`, `role_kind`, `outline_of` to
  `shop_panel`.  `views` imports no CAD/CAM (its `ALLOWED` entry
  gone).  Tests narrow with `qt_app.shop_panel_of(panel)`.
* #S6g2 (20:09-20:35; the user preapproved 75 min): `window` and
  `gui.app` free of CAD/CAM; `ALLOWED` is empty; `page_copies`
  deleted (#h51).  `catalog_windows.py` (`CatalogPanel`,
  `open_pages`, `close_catalogs`); `shop_dialogs.py` ([New Machine],
  [New Catalog], `open_dialog()`); `shop_app.py` `ShopApp(App)` (#j89:
  copying, page copies, new shops, tools, machines, catalogs; `App`
  keeps stubs; `run.py` and the tests make `ShopApp`).  Hooks
  `panel_made`, `closing`, `open_dialog`, `make_page`, `units`,
  `copy_ignores`, `use_library`; helper `root_of()` (`shop_of()` with
  its library fallback); `Identity.library`; `PageRoots`,
  `package_roots` in `books`, `copies_home` in `settings`;
  `window.cancel_row()`, `say_problem()`.  #j89: a cleaner split of
  `App` later (copying generic through `copy_brings`/`copy_problem`).
* #S6g3 (20:42-20:55; the user preapproved 50 min): `gui.app`,
  `views`, `window`, `window_exposed`, `fetching`, `recorded_actions`
  moved to `overlay_tree_gui/gui/`; `GUI_MODULES` and `ALLOWED` empty.
  Hook `play_tutorial(window, page)` (the outline editor's
  `OutlinePanel`, was loaded by name).  `test_pyproject` expects
  `overlay_tree_gui`'s packages too (failing since #S3).  Full suites
  (the user's 15 min): fast 700 OK; Qt only the known
  `test_no_trail_of_tabs` and `test_new_note_shown`.  #S6 done.
* Asked at the pause (2026-12-07 20:51): #j85/#j76 `scraftcam`
  subcommands in place of `OVERLAY_TREE_GUI_APP`; #j74 `gui.fields`;
  #j90 shop words in the GUI's own text; #j91 mypy's
  `explicit-override` and `@typing.override`.  #j89 (the user wants
  more on abstract methods; Claude: `abc.abstractmethod` for what an
  application must give, `@override` for what it replaces, the #j89
  redesign for the shop stubs, after #S9).
* #S7 (20:54-21:00; the user preapproved 60 min): the GUI's own
  example, `overlay_tree_gui/example/` (`__init__` names the
  application `tree_example`; `application.py`
  `ExampleApplication`, root file `tree.toml`; `tree/` and `guide/`;
  `python3 -m overlay_tree_gui.example [--headless | --check]`).
  `overlay_tree_gui/data/pins.toml`, the same tables as scraftcam's.
  Running it found: `notes.PACKAGE_NOTES` assumed a shipped notes
  layer (now a tuple, maybe empty), `top_layers()` likewise,
  `tree.ROOT_PATH` named scraftcam (now the application's name).
  Test `tests/qt/test_example_tree.py` runs `--check` in a
  subprocess with a scratch home linking scraftcam's packages.  Shop
  words still shown: "(layer shop)", "Example Shop" (#j90).
* Left in #S6 (#S6g, 1.5-2 h): the panel hook (#j79f) splitting
  `views`; then `gui.app`, `views`, `window`, `window_exposed`,
  `fetching`, `recorded_actions` move.  `window` still imports
  `catalog.catxtract`, `gui.fields`, `doc_pages`, `item_dirs`,
  `shops`; `app` `catalog.pdf`, `copying`, `doc_pages`, `item_dirs`,
  `shop_writer`, `shops`.

### Where It Is (after #S4)

* `overlay_tree_gui/` beside `scraftcam/` (`pyproject.toml` ships
  both), 35 modules, their layout kept: `exposed/`, `overlay/`; in
  `gui/` emacs_keys, flow_layout, gui_recorder, layout, prompt,
  theme; `tabs`, `seen`, `layers`, `history`, `names`, `formats`,
  `books`, `dir_order`, `doc_check`, `doc_contents`, `doc_editor`,
  `doc_tutorials`, `page_search`, `lock_step`, `early`, `speech`,
  `emacs_link`, `home`, `packages`, `identity`.
* `overlay_tree_gui/identity.py`: `Identity` (name, guide, project,
  pins_file, version, main_module, shipped `Shipped` layers,
  documents, old_name), `use()`, `current()`; `cache_directory()`
  `~/.NAME/`, `user_directory()` `~/NAME/`.  `scraftcam/__init__.py`
  calls `use()` before any GUI module loads (several read it at
  import); `tests/__init__.py` imports `scraftcam` first.  A moved
  module run alone: `OVERLAY_TREE_GUI_APP=scraftcam python3 -m
  overlay_tree_gui....` (#j76).  `settings`, `page_copies`,
  `doc_browser`, `drive_editor`, the guide title read the name.
* Still in `scraftcam/program/`, GUI side: 18 mixed modules
  (`page_locks`, `issues`, `notes`, `settings`, `sources`,
  `doc_browser`, `docs_html`, `drive_editor`, `check_layers`,
  `filters`, `copying`, `doc_pages`, `gui.doc_viewer`, `gui.tree`,
  `gui.app`, `gui.views`, `gui.window`, `gui.window_exposed`); 11 Qt
  modules held by them (`gui.tab_bar`, `note_bar`, `note_edit`,
  `notes_manager`, `page_edit`, `page_find`, `recorded_actions`,
  `tree_preview`, `undo_bar`, `measure`, `fetching`); `page_copies`
  (delete, #h51).  `places` is scraftcam's.  Tutorials (#j73, the
  user): `narration`, `tutorial_mouse` move as they are; `tutorial`,
  `recorder` become GUI base classes with outline (later assembly)
  subclasses.
* `tests/fast/test_split_boundary.py`: `GuiPackageTest` (no import
  of `scraftcam` in `overlay_tree_gui`, absolute or above it);
  `GUI_MODULES` (the GUI's modules still in scraftcam) may import
  CAD/CAM only as `ALLOWED` says, which only shrinks; imports above
  `program/` count (#j75).  `importlib` imports are not seen.
* How the move was done: an `ast` rewrite of every import of a moved
  module (relative, absolute, split when mixed), then the dotted
  and path names as text; ruff `--add-noqa` put back `# noqa: E402`;
  pylint C0412 quieted where `require()` sits between imports.
  Run the 41 Qt test files using the moved modules (~5 min), not
  the suite.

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

