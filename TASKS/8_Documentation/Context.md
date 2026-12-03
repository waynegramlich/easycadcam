# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-02 15:35 (the history in
`hg` and `git`; earlier versions: `git show
33ba4c3:TASKS/8_Documentation/Context.md`, and `25245b6`).  Issue
numbers are shared by every task; the next is in
`TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-02 16:29; resume here after `/clear`)

* The Requirements are in `Details.md`; the build is #D1-#D14
  (below).  #D1-#D12 committed (`dc45351`), except [▶ Play].
* Built 2026-12-02 16:19-16:29, not yet committed or seen by the
  user (checkers clean, new tests mutation-checked):
  * #c92a: `gui/editor.py` and its test are gone; [Edit TOML File]
    (`Window.edit()`) uses the page editor's choice
    (`editor_command() or choose_editor()`); the built-in tab, or
    none, falls back to the desktop's editor.
  * #D11: "Other..." (`doc_editor.OTHER_NAME`) asks for a command
    (`prompt.ask_text()`).
  * #D10: [Copy to my shop] (`views.COPY_PAGE`,
    `Panel.show_page_copy_button()`, `shown_page()`: a book's
    chapter too) calls `App.copy_page()` (one [Undo]):
    `doc_pages.copy_place()`, `copy_problem()`, `copy_page()` record
    the origin (`SHIPPED`) in `_copies.toml`; `node_page()` looks up
    own page, the shop's copy, then ours; the copy's panel shows its
    copy state.  `tests/qt/test_page_copy.py`.
  * #D13 (browser half): `scraftcam/doc_browser.py` (`VISIBLE` =
    `~/scraftcam/pages/`, #c95, `browser_file()` copies a hidden tree's
    `.html`/`.svg`); `doc_viewer.BrowseButton` [Open in Browser]
    (refreshes a shop's `.html` first), `DocView.problem`.
    `tests/fast/test_doc_browser.py`.
* #D12 built 17:00-17:04 (not yet committed or seen): a tutorial
  page's [▶ Play] (`doc_viewer.PlayButton`, `DocView.play`,
  `Panel.play_tutorial`) runs `Window.play_tutorial()`:
  `OutlinePanel(None, page, ...)` in a new tab beside the page.
  `narration.NarrationPanel` now has [⏮ Start] [◀ Prev]
  [▶ Play]/[■ Stop] [Next ▶] [End ⏭] and a speed slider (`SPEEDS`;
  MCP `tutorial_speed`); a step with no own text shows "Step N";
  `tutorial.show_panel()` shows the panel (it stayed hidden in an
  editor already on screen).  `tests/qt/test_play_tutorial.py`.
  `docs/` holds no tutorial yet (#S15).
* #c97 (the user: rationalize) built 17:20-17:23: a recording's
  closing TOML may hold `viewport = [w, h]` (`Recording.viewport`,
  written by `Recorder`; `move_a_corner` is `[1278, 500]`, an editor
  in a 1280x800 window); `tutorial.scale()` sets
  `OutlineView.pixel_scale` (visible over recorded viewport), and
  `zoom()` divides by it, so pixel tolerances, the grid and recorded
  zooms act as recorded at any size.  Also fixed: `DocBrowser`'s
  `scroll_to` timer outliving the browser.
* #c98 (the user's mouse) built 17:24-17:28: `gui/tutorial_mouse.py`
  `MouseFigure` (L, middle = wheel, R; "^^"/"vv" squares; a click
  flashes `FLASH_MS`, held stays lit, wheel forward lights up and
  middle), `Pointer` (a triangle over the viewport, mouse passes
  through, lit while held), `MouseWatcher` (heeds events only while
  `NarrationPanel.running`: Qt 6's `QTest` events are spontaneous);
  drags glide in `outline_exposed.GLIDE_STEPS` moves over
  `OutlineView.glide_ms` (`narration.GLIDE_MS` over the speed); the
  panel never starts a step inside another.  Not yet seen on screen.
* #D13's PyPI half, part (17:36-17:40): `pyproject.toml`
  (setuptools, MIT-0, no dependencies: `pins.toml` fetches them;
  explicit `packages`, `docs/` shipped as `scraftcam.docs`;
  `.allow_edits` left out; command `scraftcam` =
  `run.console()`); `tests/fast/test_pyproject.py`.  Built in the
  scratchpad: `twine check` passes; a venv install finds its docs
  and a read-only example shop.  Left: #d01 (agreed, in `Details.md`'s
  "Releases on PyPI"): a short top-level `README.md` with absolute
  links to the tag becomes `readme` (today `docs/README.md`); setuptools warns
  that `docs/` subdirectories are "absent from packages" (still
  shipped).  Nothing uploaded.
* 18:05-18:14, MCP and the build (not yet committed): #d02b every
  directory of `scraftcam/` and `docs/` a listed package, no build
  warnings; the #d01 front page `README.md` (a draft, links to tag
  `v0.1.0`) is `readme`.  #d03 MCP `panel_state` (tabs, buttons
  with enabled and tooltip, copy state, page shown); #d04
  `tutorial_state` (steps, done, playing, speed, mouse lit and held,
  pointer, scale, glide); #d05 `wheel editor= target= notches=`;
  #d06 [Open in Browser] says what it opened (`DocView.told`,
  `Panel.tell`); #d07 `test_mcp_audit` also visits a shipped page,
  a tutorial's page and a playing tutorial, and checks sliders.
  `qt_app.garage_window()`.  Fixed: a flash cut short by an earlier
  one's timer (`MouseFigure.timer`).  qt 577 green (11 skipped).
* Answered: #c93b build the player now, steps titled "Step 1" ...
  "Step N" until the text is written; #c94a a new tab beside the
  page; #c95 only `~/scraftcam/` and `~/.scraftcam/` may be used;
  #c96b the shop index (#464) goes into the shop's copied
  `README.md` between generated markers.  PyPI's
  front page (#D13) waits for a `pyproject.toml`.  Then #D14.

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


## Implementation Steps (#D1-#D14, drafted 2026-12-02)

From the Requirements in `Details.md`.  Steps are #D1-#Dn (the old
#S13 kind pages and #S18 node documentation fold into #D8-#D10;
#S14 search and #S15-#S17 tutorials stand).  Every GUI action gets
its MCP call as it is built (`T.g~6` #0); each step ends with the
four checkers clean and its tests mutation-checked.

* #D1 Names: `docs/Introduction.md` -> `introduction.md` (and its
  link); the checker refuses capitals (but `README.md`,
  `SUMMARY.md`) and case-only collisions, skips `*~`, `#*#`, `.#*`,
  allows HTML comments only (#a73, #a70, #c71).
* #D2 The order rule, no Qt: `_order.toml` names first, then
  directories, then files, alphabetical; stale names reported
  (#c69, #c72).  Shared by the documents and the tree.
* #D3 The generator (`python3 -m scraftcam.docs_html`):
  `markdown-it-py` through `packages.require`
  (`MarkdownIt("commonmark").enable("table")`), `.md` links to
  `.html`, heading anchors by `doc_check.anchors()`, `SUMMARY.md`
  from the directories with titles from first headings (#c58,
  #c66).
* #D4 Mini tables of contents in each directory's `README.md`,
  between the two comments, just after the title; two levels,
  "Tools (3 sections, 12 pages)"; refuse rather than overwrite a
  hand-edited one (#c67, #c68, #c73).
* #D5 The navigation bar in each `.html`, top and bottom: [Home]
  [Up] [Prev] [Next] and the linked path (#c47).
* #D6 Keeping it in sync: the staleness test (fast group, CI), a
  tracked `githooks/pre-commit` (`git config core.hooksPath
  githooks`), reruns on page or `_order.toml` changes (#c59).
* #D7 The GUI's tree uses #D2's order (#c70).
* #D8 The mirror and lookup: `docs/shop/...` at the example shop's
  relative places; a node finds its item page, else its kind page;
  stubs; generated kind pages (fields, letters, drawing) between
  markers, a stub until hand text is added (#c48, #c49, #c44).
* #D9 The tree's document icon (our own SVG): three lines or a red
  "?", closed or open lock badge; click opens the page (#c61).
* #D10 The user's pages: read-only shipped pages; a kind's page
  copied with its template (`_copies.toml` states); item pages; the
  "?" click's template (`description`, `notes` once, the kind's
  fields); stale `.html` regenerated at startup and on save (#c42,
  #c43, #c60, #c62, #c65, #c74).
* #D11 Editing: the editor setting and its first-time in-window
  pop-up (`$VISUAL`/`$EDITOR`, what is installed); Emacs, Vim (gvim
  or a terminal), VS Code, Other `{file}`; the plain built-in [Edit]
  tab; saves noticed by watching the directory (#c63, #c64).
* #D12 Tutorials made known: the box on each tutorial page, links
  on kind pages and in tables of contents from the kinds a tutorial
  declares, [▶ Play] in the GUI (#c52, #c75, #c76).
* #D13 Outside readers: PyPI's front page with absolute links to
  the release's tag at build time; [Open in Browser] copying the
  `.html` to a visible directory (#c77, #c78).
* #D14 The shipped pages written: every shipped node documented
  (Claude drafts from the code, the user corrects); the user's own
  pages (`downloading.md`, `basics.md`) are the user's (#c48).
