# LLM Agent Context Log

Made 2026-11-24 (#651), Open so that reminders can be added.  Issue
numbers are shared by every task; the next is in
`TASKS/Issue_Counter.md`.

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

## Steps (in order; changes expected)

* #S1-#S6 done: the exploration above.
* #S7 done (2026-11-29): `scraftcam/doc_check.py` (`python3 -m
  scraftcam.doc_check [PATH ...]`, default `DOCUMENTS`: README,
  Shops, Tool_Models, gui README; add `scraftcam/docs/` once it
  exists).  `anchors()` is the shared GitHub rule (setext too) for
  #S8's `setAnchorNames()`.  Images must be local `.svg`; HTML
  comments allowed (recordings).  `tests/fast/test_doc_check`
  (5 tests) includes "shipped documents clean".
* #S8 built (2026-11-29), not yet tried on screen by the user:
  `gui/doc_viewer.py` `DocBrowser` (`QTextBrowser`: `.svg` by
  `QSvgRenderer` on white, own size, shrunk to fit to `MIN_SCALE`
  0.6, Ctrl+wheel `zoom`, redrawn after a resize settles; headings
  named by `doc_check.anchors()`; keeps its own absolute `page`
  URL, since Qt's `source()` is the link as written and broke
  links between pages) and `DocView` ([Back] [Forward] [Home]).
  `tree.Kind.DOCUMENT`: a shop's `.md` files; the panel shows
  `DocView` in a [Document] tab, the text behind
  (`Panel.show_document()`).  `tests/qt/test_doc_viewer` (4).
  The example shop has no `.md` yet (its README is #464).
  The user's demo worked (contents links, tiny window).  Added:
  `scraftcam/docs/README.md`, the root page stub (`ROOT_PAGE`,
  checked by `doc_check`), in a [Document] tab in front of the
  shop root's fields (`Panel.show_root_page()`); #955 the first
  window selects the root at start (`Window.show_root()`, not with
  an editor as first panel); #956 the page is read again on each
  save, keeping its place (`DocBrowser.watcher`, `read_again()`);
  #0 the page's full path (`~` for home) beside [Home]
  (`DocView.where`); #957 a broken local link is shown in the
  problem colour with " (broken link)" and why as its tooltip,
  by `doc_check.broken()` (`DocBrowser.mark_broken()`, repeatable
  after every load).  #S8 done and committed; the user edits the
  root page next.
* #S9 books and the Guide node at the root.
* #S10 the root page: what scraftcam is, contents, where to start,
  the user's first book's skeleton.
* #S11 the first kind pages (outline, shop, drill) as plain pages.
* #S12 search.
* #S13 the first outline tutorial, made for real (#571).
* #S14 tutorials from a page (#951, #953).
* #S15 whole-GUI tutorials (#952).
* #S16 node documentation: icon, kind lookup, generators; hooks the
  #S11 pages to their nodes.
