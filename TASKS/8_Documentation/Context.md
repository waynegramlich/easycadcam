# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-02 19:00 (the history in
`hg` and `git`; earlier versions: `git show
3154222:TASKS/8_Documentation/Context.md`, `33ba4c3`, `25245b6`).
Issue numbers are shared by every task; the next is in
`TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-02 22:08; resume here after `/clear`)

* #L6/#L7 committed (`36abcf6`); The Layout #L1-#L7 is done.
* MCP for the tour (22:00-22:08, not committed; #d39a-#d42a):
  `gui/recorded_actions.py` `ActionWatcher` (installed by
  `window.begin_recording()`, only while recording) records the
  person's presses as MCP calls: `panel_button`, `panel_tab`,
  `form_press` (the press made inside its step), `form_fill` (a
  form's field left); `Window.open_doc()` is `@recorded(DOC_PAGE)`;
  new `gui_recorder.Call` values.  `tree icons=true` gives each
  item's icon ("[page PATH: written|?, ours|yours]");
  `panel_state` adds `editable`, `editing`; new `shop_layout
  shop=` (`item_dirs.loose_items`).  `tests/qt/test_recorded_actions.py`;
  mutation-checked (four); fast and qt green; checkers clean.
* Next (agreed order): the tour on the new layout (with #972), then
  #D14 with #S10; #S14 and #S15-#S17 separately.

## Where It Stood (21:53)

* #L6 with #L7 (21:37-21:52, not committed; #d36a): the root
  "scraftcam" has its page (`Node.page` = `books.ROOT_PAGE`), its
  children "Documents" (`tree.pages_node()`: `scraftcam/docs/`, its
  pages and directories of pages, titled by their headings) and
  "Shops" (`Node.page` = `~/scraftcam/shops/README.md`, from
  `whole_tree(..., shops_page)`); the "Documentation" node and the
  Guide as a book in the tree are gone (books in shops stay).  Every
  node's icon: `views.node_state()` (a shop node's page, else
  `Node.page`, a directory's `README.md`, a document itself;
  `doc_pages.plain_page_state()`); `own_page()` uses it for [Page].
  #L7: `DocView.edit_button` [Edit] (shown when the page may change)
  and `edit` signal -> `Panel.edit_page` -> `Window.edit_page()`:
  the editor chosen, asked once; the built-in [Edit] tab only when
  chosen (`Panel.open_page_edit()`, on the page shown, else on its
  owner).  `Panel.show_root_page()` gone.  Tests: `shop_alone()`
  now hides `books.DOCS`; a book test moved into a shop.  fast and
  qt green; four checkers clean; mutation-checked (four).  Not seen
  on screen.  #972 (the viewer's buttons widen a panel) stands.
* Then: The Layout is done; #D14 (writing the shipped pages) is next
  (`Details.md`), and the GUI tours (`T.g~6`) on the new layout.

## Where It Stood (21:35)

* #L5 (21:23-21:35, not committed): the user's shops are in one
  real directory, `HOME/scraftcam/shops/` (`settings.shops_directory()`
  from the settings file's home, `make_shops_directory()` with the
  user's `README.md` from `SHOPS_PAGE`, never rewritten), made at a
  shown start (`run.py`; headless runs leave the home alone).
  `shop_directories` is gone (an older file's is read past, dropped
  on writing); `find_shops()` gone (unused).  `App.shops_place()`;
  `new_shop(name, units)`, `copy_shop(name)` (MCP too) always put
  shops there; the [Copy Shop]/[Add Shop] forms show "In:" as a
  fixed line (`shops_place_text()`, `holder`); `DIRECTORY_WIDTH`
  gone.  The user's `~/shops/test` moved to `~/scraftcam/shops/test`
  (backups of `~/shops` and the settings in the scratchpad), the
  settings updated.  Tests: settings files always via
  `settings_file(scratch)`.  fast and qt green; checkers clean
  (but #b80); mutation-checked.
* #d35a agreed; #d36 (the Guide in the tree, gates #L6) asked, not
  answered.  Next: #L6 with #L7 together (the user).

## Where It Stood (21:06)

* #L3 with #L4 (#d32b, one step), 20:54-21:18, not committed:
  `scraftcam/README.md` is the root page, the Guide's pages in
  `scraftcam/docs/` (with a new `README.md`, "Documents"), the
  generated `scraftcam/SUMMARY.md`; the top-level `docs/` is gone.
  `docs/shop/` pages moved beside their objects in
  `scraftcam/example_shop/` (`doc_pages.SHIPPED_SHOP`, was `MIRROR`).
  `dir_order.is_code()` (a directory with `__init__.py`), `pages()`:
  the generator, contents, tutorials and checker skip code.
  `books.DOCS` is the package; `docs_html.with_kinds()` keys on the
  tree's `example_shop/`.  An item's own page is its directory's
  `README.md` (`make_item_page(item)`, no link up, #d19); the
  converter renames `NAME/NAME.md`.  The tree hides `README.md`
  (a directory's page).  pyproject: no `package-dir`, 66 packages.
* #d33a (21:08-21:18): a shop node's panel shows its page in a
  [Page] inner tab (`views.own_page()`, `Panel.show_page_view()`,
  `page_view`, `page_shown`), with [Edit] when it may change; the
  icon press selects the node and shows [Page]
  (`Window.show_page_of(path, editing=)`); the built-in editor
  opens [Edit] on the page's owner; [Copy to my shop] reads
  [Page] (`shown_page()`).  `docs_html.refresh_shop()` leaves a
  shop inside the package (the example shop's pages are the
  package tree's, with bars).  fast and qt green, four checkers
  clean, mutation-checked; the wheel ships the pages.  Not yet
  seen on screen.

* (Earlier:) #L2 done (`1b5a607`).

## (Earlier) Where It Stood (20:40)

* #L2 built 20:25-20:40 (not yet committed to git): each kind a
  template directory named in the singular under `tools/` or
  `tooling/` (outline or assembly and part outlines, `.kind.toml`),
  its tools in `instances/NAME/NAME.toml`.  `item_dirs`: `INSTANCES`,
  `TEMPLATED`, `FLAT_PLACES`, `tool_at()`, `item_place()` (the tree
  parent: `instances/` is hidden, #d30a), `template_of()`;
  `convert()` also turns `tools/drills/` into `tools/drill/` and
  follows the moves in `_copies.toml` (quoted paths, no import of
  `copying`).  `loose_items()` names every file out of place.  The
  reader reads `*/instances/*/*.toml` (`kind_directory()` gone);
  `doc_pages.kind_of()` gone; the tree splices `instances/` into its
  template and describes a template by its kind.  `instances/` is
  made with its first tool (git keeps no empty directory, so the
  shank drill, vise and Z setter have none).  The `docs/shop/`
  mirror was renamed to singular (stub for `tools/shank_drill/`),
  until #L3 removes it.  `~/shops/test` converted again (backup in
  the scratchpad).  fast and qt green; four checkers clean;
  mutation-checked (splice, template kinds, reader's outline).

* #L1 done 19:53-20:18: every item is
  a directory, `NAME/NAME.toml` with its `.svg` (and later pages)
  inside.  `scraftcam/item_dirs.py`: `is_item_file()` (never
  `shop.toml`), `item_file()`, `item_home()`, `new_item_file()`,
  `item_at()`, `loose_items()`, `convert()`; `python3 -m
  scraftcam.item_dirs SHOP_DIR` converts an older shop (51 files of
  the example shop moved).  The reader reads only the new layout and
  names each loose item with that command.  The tree shows an item
  directory as its `.toml` node (a node's tree parent is
  `item_home(path).parent`); new tools and machines are made as
  directories; copying brings an item's whole directory; the
  outline, kind declaration and tool SVGs are found one level up.
  Catalogs (`catalogs/VENDOR/EDITION/catalog.toml`) are unchanged.
  `pyproject.toml`: a directory whose name is no identifier (an
  item starting with a digit) is no package; its files ship by
  `scraftcam.example_shop`'s `**` globs (70 packages; `uv build`
  clean, every file but `.allow_edits` shipped).
  `tests/fast/test_item_dirs.py` (flatten and convert round trip);
  mutation-checked (three).  fast and qt green; ruff, mypy, pylint
  clean (but #b80's duplicate-code, older).
* #d28 (the user): `~/shops/test` converted by Claude (51 files;
  a backup in the session's scratchpad).  `_order.toml` names an
  item by its directory (`gui/tree.py` `shop_children()`,
  `test_order_file`, mutation-checked).
* The user (2026-12-02): #d16a, #d17a, #d20a, #d21a as assumed;
  `T.g~6`'s tours wait until the layout is done (debug the new
  layout, not the old); `T.tfo~6.5` on hold.
* Next: #L3 (pages beside their objects, the mirror gone), then
  #L4-#L7, each tested, checkers clean, mutation-checked and
  committed.  #D14 (writing the shipped pages) after #L7.
* Deferred: #d27 how a page links back to its kind's page (links
  only go down, #d19; the upward link in `item_page_text()` goes in
  #L3).
* Why the layout (the user): the old one predates copying between
  shops (sources, drag and drop, [Copy to ▸]); now a template or a
  tool with its pages is the unit that moves, so each is one
  directory.  Links only to the same directory or below, so a copied
  directory keeps working.
* The tour's setup (#c99b): a scratch copy and home under the
  scratchpad (`tour/pkg`, `tour/home` with `packages` linked,
  `tour/garage` holding `move_a_corner.steps.md` and a drill),
  `--mcp 8790 --wait`, `client call start home= shop=`.  Its
  findings became The Layout.
* Committed today: `3154222` (#c92a, #D10-#D13, #c97, #c98,
  `pyproject.toml`, the front page, the clean build, #d03-#d07);
  then the layout's decisions, task notes only.

## Built 2026-12-02 (after #D9)

* #c92a: `gui/editor.py` gone; [Edit TOML File] (`Window.edit()`)
  uses the page editor's choice (`editor_command() or
  choose_editor()`); "Other..." asks for a command
  (`doc_editor.OTHER_NAME`, `prompt.ask_text()`, #D11).
* #D10: [Copy to my shop] (`views.COPY_PAGE`,
  `Panel.show_page_copy_button()`, `shown_page()`) ->
  `App.copy_page()` -> `doc_pages.copy_place()`, `copy_problem()`,
  `copy_page()` (origin `SHIPPED` in `_copies.toml`); `node_page()`:
  own page, the shop's copy, ours.  The Layout makes it moot (#L3).
* #D13: `scraftcam/doc_browser.py` (`VISIBLE` =
  `~/scraftcam/pages/`, #c95); `doc_viewer.BrowseButton` [Open in
  Browser], `DocView.problem`/`told`, `Panel.tell`.
  `pyproject.toml`: every directory of `scraftcam/` and `docs/` a
  listed package (no build warnings, #d02b), `docs/` shipped as
  `scraftcam.docs`, command `scraftcam` = `run.console()`; the
  front page `README.md` (#d01, "Releases on PyPI" in `Details.md`;
  links to tag `v0.1.0`, not yet pushed).  Nothing uploaded.
  `tests/fast/test_pyproject.py`, `test_doc_browser.py`.
* #D12: [▶ Play] (`doc_viewer.PlayButton`, `DocView.play`,
  `Panel.play_tutorial`, `Window.play_tutorial()`: `OutlinePanel` in
  a new tab beside the page, #c94a).  `narration.NarrationPanel`:
  [⏮ Start] [◀ Prev] [▶ Play]/[■ Stop] [Next ▶] [End ⏭], speed
  slider (`SPEEDS`), "Step N" for a step with no text (#c93b).
* #c97: `Recording.viewport` (`viewport = [w, h]` in the closing
  TOML; `Recorder` writes it; `move_a_corner` `[1278, 500]`);
  `tutorial.scale()` sets `OutlineView.pixel_scale`, which `zoom()`
  divides by, so a replay acts as recorded at any size.
* #c98: `gui/tutorial_mouse.py`: `MouseFigure` (L, middle = wheel,
  R, "^^"/"vv"; flashes with one restartable `timer`), `Pointer`
  (over the viewport, mouse passes through), `MouseWatcher` (heeds
  events only while `NarrationPanel.running`); drags glide
  (`OutlineView.glide_ms`, `outline_exposed.GLIDE_STEPS`).
* MCP (#d03-#d07): `panel_state`, `tutorial_state`,
  `tutorial_speed`, `wheel editor= target= notches=`;
  `test_mcp_audit` visits pages and a playing tutorial, and checks
  sliders.  `qt_app.garage_window()`.  qt 577 green (11 skipped).

## Built (#D1-#D12, 2026-12-02; history in `hg` and `git`)

* Order (#D2, #D7): `scraftcam/dir_order.py` (`ordered()`,
  `editors_own()`); `_order.toml` is `first = [...]`, then
  directories, then files, alphabetical.  The tree (`gui/tree.py`
  `entries()`, `shop_children()`) follows it, but tools keep #21's
  order (`Node.tool`, #c83a); the shop reader and the tree skip `_`
  files.
* Generator (#D3-#D6): `python3 -m scraftcam.docs_html` writes
  `docs/SUMMARY.md`, each `README.md`'s table of contents
  (`doc_contents.py`: `START`/`END`, a `<!-- Fingerprint: -->` line
  inside `END` refuses hand edits, #c80a), the kinds' generated
  part of `docs/shop/` pages, and an `.html` beside each `.md` with
  [Home] [Up] [Prev] [Next] and the path (`markdown_it`, pinned).
  A directory of pages needs a `README.md`.  `git_hooks/pre-commit`
  regenerates and stops a stale commit; `ShippedTest` and
  `.github/workflows/documents.yml` catch the rest.
* Checker (#D1): lower case with `_` (but `README`/`SUMMARY`), no
  case twins, only HTML comments, stale `_order.toml` names.
* Node pages (#D8, #D9): `scraftcam/doc_pages.py`: `node_page()`
  (an item's own `NAME.md`, else its directory's page in
  `docs/shop/`, loose tools' kinds at `tools/KINDs/`), `is_written()`
  (#c44), `page_state()`, `icon_svg()`; `python3 -m
  scraftcam.doc_pages` writes missing stubs.  The tree's icon sits
  before the name (#c84a, `views.DragCircles`, `DOC_ROLE`); a press
  opens the page (`Window.open_doc()`); MCP `doc_page path=`.
* Item pages (#D10): `doc_pages.item_page_text()`,
  `make_item_page()`, `kind_page()`; a red "?" on an item of a shop
  that may change opens its own page (made from its file: kind
  link, description, notes once, values by long keys) in the
  editor (`Window.open_doc()`, `edit_page()`).  The GUI's start
  writes stale `.html` of one's own shops (`App.refresh_pages()`,
  `docs_html.refresh_shop()`, #c65).  The icon: a grey folded
  corner, the lock bottom left (#c85a); every shop entry keeps one
  (#c86a).
* Editing (#D11): `scraftcam/doc_editor.py` (`choices()`,
  `arguments()`, `edit()`, `BUILT_IN`); `Settings.editor`;
  `Window.choose_editor()` asks once in the window (`ask_item()`);
  `views.PageEdit`, the [Edit] tab, each change written.
* Tutorials (#D12): `scraftcam/doc_tutorials.py`: `kinds = [...]`
  in the closing recording comment (#c88a); a box after the title;
  kind pages list their tutorials; contents mark "(tutorial)".
  `doc_contents.after_title()`, `replaced()` are shared.
* For #D14: `tooling/` shows the grid plate's fields; `vises/`,
  `z_setters/`, `grid_plates/`, `stock/` have no kind yet.

## Reminders

* #616 `README.md:200-211` and "Trying It" name `lcnc_hmi.py` (now
  `hmi/machine_panel.py`, #614),
  `show_demo.py`, `drive_editor.py`.
* #617 `scraftcam/gui/README.md` never mentions the machine panel,
  the HMI, MCP or `prompt.py`.
* #618 stale `show_demo.py` in `tests/test_setups.py:272` (move to
  `T.gc~6.10` if it is code, not prose) and
  `Tool_Models.md:1472,1627`.
* `T.toasl~6.8` #653-#656 change the shop layout: describe it once
  it lands.
* `README.md` names `tests.test_*`: now `tests.GROUP.test_*`
  (`fast`, `qt`, `solidcraft`, `lcnc`; `T.gc~6.10` #622).
* `T.toasl~6.8` (2026-11-24): the example shop is now
  `scraftcam/example_shop/` (read only; `.allow_edits` for
  developers, #717); `~/.scraftcam/settings.toml` (`settings.py`);
  tools in a directory per kind (`tools/drills/`, #711).  Paths
  are updated; `scraftcam/gui/README.md` has [Copy Shop] and the
  settings (#S1 done); `README.md`'s "Trying It" still to check.
* `T.toasl~6.8` #S3: tools are in kind directories (`tools/drills/`,
  `end_mills/`, `chamfer_mills/`), written by their outline's
  letters (`key = ...` in the outline); describe for shop owners.
* `T.toasl~6.8` #S6: each tool's `.svg` beside its `.toml` (true
  proportions, the outline's scale); `python3 -m
  scraftcam.gui.tool_svgs [SHOP]` rewrites a shop's; the outline
  editor's MCP `resize`; a tool's [Outline] tab table (Default /
  This tool).
* `T.toasl~6.8` #S8: an outline is changed in its [Edit] tab (no
  [Allow Changes]; [Overview] is gone); a tool's [Outline] links to
  its kind's outline.  `T.toasl~6.8` #S7: the shop's `stock/`,
  `tools/materials/`, `tooling/grid_plates/` layout.
* `T.sa~6.11` #S1: outline files are format 5, corners named
  `[[vertices]]`; older files are refused (#773).  The [Draw] tab's
  "Vertex:" field renames the chosen corner (#795).
* `T.sa~6.11` #S2: several polygons per outline ([New Polygon],
  overlaps refused, shared corners), letters' scopes (outline,
  internal, a polygon's); the letters' table is now the Values
  table, with a [Polygons] tab.
* `T.sa~6.11` #S3: materials' `color` (`R13% G32% B78% T40%`) and
  `hatch` (`A45 S2mm T0.25mm`, `+` for a crosshatch) fields; a
  polygon's material hatches it in drawings (monochrome, #812), a
  standard hatch given when none; a polygon's own colour (for
  solids) in the [Polygons] tab's picker.
* `T.sa~6.11` #S4: polygons have no material (a tool's `material`
  hatches its drawing, HSS by default); the drill is flutes and
  shank; [Solid] shows a round tool in SolidCraft (started if need
  be, `solid_viewer.py`), its `.step` cached headless.
* `T.sa~6.11` #S5: flat outlines are trees (a polygon's parent and
  `z`), circles for holes and pegs, cut lines and their sections
  ([New Circle], [Cut Line], the [Polygons] tab's Parent, Z and
  diameter); [Solid] for flat outlines; inches in formulas
  (`1/2 in`); the vise block outline in `tooling/vises/`.
* `T.sa~6.11` #S6 (part): assembly files (`KIND.assembly.toml`:
  exported letters, parts with letter formulas and mates `on`, `at`,
  `face`, `turn`, `flip`); the Z setter assembly in
  `tooling/z_setters/`; the tree's "... assembly" item with its
  [Assembly] tab and [Solid].
* `T.sa~6.11` #S6: assembly motions (`slide`), `.step` parts,
  `library:` outlines, keep-out zones; the vise assembly; an
  outline's "Used by" links and File field (move or rename); a
  child outside its parent named in red.
* From `T.toasl~6.8` (closed 2026-11-29): #458 generated files
  committed; #464 a generated `SHOP_DIR/README.md`; #461 per-tool
  SVGs with values on the dimensions.  #726: a tool kind is its
  outline plus `KIND.kind.toml` (summary, example, its own fields).

## Decided (2026-11-29; history in `hg`)

* **Form:** Markdown plus our own generated `.svg` drawings, read in
  the GUI and on GitHub (#930, relative paths); never `.png` (#935).
  No footnotes, HTML blocks or GitHub-only Markdown (alerts, math,
  mermaid) (#937, #943); block quotes and code unstyled is fine
  (#938; block quotes needed for TOML documentation).
* **Viewer:** `QTextBrowser` (#927, already in PySide6 Essentials);
  `QWebEngineView` rejected (#928: size, Chromium); no Qt Assistant
  (#929).  Qt's Markdown does tables, task lists, links between
  pages and back/forward; Firefox fidelity not required.
* **SVGs** (#939-#941): Qt draws all 18 shipped ones (plain `path`,
  `pattern`; letters are paths).  A `loadResource()` subclass draws
  each at its own size, shrunk only to fit the width down to
  readable letters (then scroll), never enlarged; Ctrl+wheel zooms.
  The generator sizes them for a normal width (#940); the old
  `docs/tool_models/*.svg` lack white paper for the dark theme
  (#945).
* **Anchors:** every heading is a link target, `FILE.md#anchor` or
  `#anchor`, GitHub's rule (lower case; keep letters, digits, `_`,
  `-`, spaces; each space `-`; repeats `-1`, `-2`; not in code
  fences, #942).  Matches all 64 headings of the pushed `Shops.md`
  and `Tool_Models.md`; Qt makes none, so the viewer adds them
  (`setAnchorNames()`).
* **Checker** (#944): links, anchors, images, GitHub-only syntax,
  books' chapters each listed once; runs as a test.
* **Search** (#929): pure Python index of sections (split at
  headings), AND of words, heading words ranked higher; ~28 ms, so
  built at each start; `QTextBrowser.find()` within a page.
* **Tree documentation:** every node has documentation, always
  static (changes only with the software, #949): a kind's
  hand-written page (`scraftcam/docs/kinds/KIND.md`) or a page a
  generator makes from the software (schema, docstrings, #933), and
  tutorial links.  It is not the node's view (live state, its own
  values, `.svg`, Used by: #950).  Shown in a panel (#931) by a
  dog-eared page icon (our own SVG, #932); no Help root.  `.md`
  files in the shop open in the viewer (#934; shop `README.md` is
  the one generated page written to disk, #947).  Node links are
  relative file paths (#948).  Concepts under a Guide node at the
  root (#946).
* **Books** (#954): a directory of chapters plus `CONTENTS.md`, a
  nested list of links giving order and nesting; Prev/Next/Up made
  from it; a book is a node, its chapters its children.  The
  user's first document: the root page and a book of tutorials.
* **Tutorials:** a `.steps.md` already reads as a page (comments
  hidden).  Player shape (#951): [Start] [Prev] [Stop/Start] [Next]
  [End] over `Player`, a speed slider, the step's text, a drawn
  mouse showing the button held or the wheel.  Whole-GUI tutorials
  from a copy of the example shop, recorded by hand or by Claude
  over MCP (#952).  Every tutorial runs as a test at full speed,
  with a speed option for watching (#953).  Today `--tutorial` runs
  only in an outline editor at 1280x800.  Trials in the session's
  scratchpad (gone after a reboot).

## Demos

* A GUI put on screen for the user (`python3 -m
  scraftcam.exposed.client start --gui --shown`) is ended by the
  user exiting it: Claude never stops it, and starts no second one
  while one runs (`client call status` first); a change needing a
  restart waits for the user to exit (2026-11-29).

## Earlier Steps (#S1-#S18, 2026-11-29)

* #S1-#S9 and #S11 (home shop, library, ghosts, [New Shop]) done:
  `doc_check.py`, `books.py`, `gui/doc_viewer.py` (`DocBrowser`,
  `DocView`, `PathLabel`), `Kind.DOCUMENT`, `Kind.BOOK`,
  `prompt.float_in()`.  The ghosts and the Copy Items form were
  replaced by copying between shop roots (#981-#986, `T.g~6`).
* #S12 moved to `T.g~6`; #S13 and #S18 fold into #D8-#D10; #S10
  (the root page, the user's), #S14 search, #S15-#S17 tutorials
  still stand.  #972 (the doc buttons set the panel's least width)
  was never answered.
* Shop management (#973-#a18: every shop a root, sources, New and
  Changed, History, Undo) moved to `T.g~6`, whose `Details.md` and
  `Context.md` hold what is in force.

## One Set of Documents (2026-11-30)

* `docs/` at the repository's top, `docs/README.md` the only README;
  `books.DOCS` looks for a package `docs/` first.  Pages fit one
  screen (`doc_check` notes pages over 30 lines); [A−] [A+].
* `SUMMARY.md` was hand-written (#a90); it is now to be generated
  (#c66).  #a70, #a71 done, #a72 closed, #a73 decided, #a74 waits
  for `T.tfo~6.5`.

## Notes Behind the Requirements (2026-12-02)

* The user's Firefox (snap 161) has Markdown Reader 2.17.1 in the
  profile in use, GitLab Markdown Viewer in another; plugins are a
  patchwork (Safari has none free), hence the `.html` (#c56a).  Snap
  Firefox can not open hidden directories (#c78).
* `markdown-it-py` 4.3.0 (needs `mdurl`), tried in the scratchpad:
  tables need `.enable("table")`; `![alt](x.svg)` becomes `<img>`;
  no heading ids (ours, #942); `.md` links rewritten by us.
* The `pre-commit` hook needs `core.hooksPath` per clone; Claude's
  `hg` checkpoints do not pass through it (harmless; the staleness
  test catches it).
* Vim saves and Emacs saves rename files: watch the directory, not
  the file.  Vim needs gvim or a terminal (Konsole, Windows
  Terminal, macOS Terminal).
* Items already have `description` (23 files) and `notes` (28).
* The user: "really, really easy for people to document things";
  readers must know the GUI plays tutorials; using the SolidCraft
  team's tools (mdBook?) is a plus; the user expects to change the
  navigation bar as we go.


## Implementation Steps

* #D1-#D13 built (#D13's PyPI half: the package builds; uploading
  waits).  #D14 (the shipped pages) waits for The Layout's #L1-#L7
  (`Details.md`).
