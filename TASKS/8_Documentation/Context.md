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
* #S7-#S9 done 2026-11-29 (history in `hg`, `git`):
  * `scraftcam/doc_check.py` (`python3 -m scraftcam.doc_check`):
    links, anchors (`anchors()`, GitHub's rule), local `.svg`
    images, GitHub-only syntax, books; `broken()` is shared with
    the viewer.  `DOCUMENTS` includes `scraftcam/docs`.
  * `scraftcam/books.py`: `DOCS`, `ROOT_PAGE`, `GUIDE`; a book's
    `chapters()`, `reading_order()`, `place()` (Prev, Next, Up).
  * `gui/doc_viewer.py`: `DocBrowser` (sharp `.svg` on white,
    shrunk to fit to 0.6, Ctrl+wheel zoom; headings named; its own
    absolute `page` URL; reread on save, #956; broken links red
    with " (broken link)", #957) and `DocView` ([Back] [Forward]
    [Home], `BookButtons` [Prev] [Up] [Next], the full path).
  * Tree: `Kind.DOCUMENT` (`.md`), `Kind.BOOK` (a directory with
    `CONTENTS.md`, chapters under it); the Guide is the root's
    first child; the root's panel shows `ROOT_PAGE` in front, and
    the GUI opens on it (#955).  Tests comparing whole trees use
    `qt_app.without_guide()`.
  * `~/bin/scraftcam` links to `scraftcam/run.py` (#958).
  * Left: an inner book's contents has no [Up] to the outer book.
* Next, in this order (2026-11-29; #959-#967):
  * #S11 Starting a shop, three sub-steps checkpointed in turn, one
    git commit at the end:
    * #S11a Home shop (named in `~/.scraftcam/settings.toml`)
      editable; the library shop read-only; every edit, [New] and
      copy writes only into the home shop.  Built 2026-11-29: the
      home shop is the one opened (`last_shop`); `app.LIBRARY` (the
      example shop) is a second root, `App.library_root`, unless it
      is the shop opened, then alone and labelled the library.
      `tree.ShopRole` (`HOME` "my shop", `LIBRARY` "library", ", read
      only" added unless `.allow_edits`); `shop_tree(shop, role, *,
      guide)`: the Guide under the first root only.  Read only is
      still `shops.is_read_only()` (by place).  Tests comparing
      trees use `qt_app.shop_alone()` (no Guide, no library).
    * #S11b Ghosts: library items the home shop lacks, greyed in
      place with check boxes; checking copies the item and what it
      needs (its kind's template and declaration, its material,
      #963); unchecking an unchanged item makes it a ghost again,
      an edited one is refused with the reason in the panel
      (#967); [Show Ghosts] on the top line.  Built 2026-11-29:
      `scraftcam/ghosts.py` (`GHOSTED` tools, tooling; an item is
      a `.toml` and its companions, same name up to the first dot;
      `missing()`, `needs()` kind template, assembly parts,
      material; `adopt()` never overwrites; `drop_problem()`
      changed or needed; `drop()`).  `Node.library_file`,
      `is_ghost()`; `tree.add_ghosts()` puts ghosts in place (kind
      declarations hidden).  `App.show_ghosts`, `adopt()`,
      `drop()` (refusal said in red on the top line, not the
      panel).  `TreeView.mark_ghost()` greys and boxes;
      `Window.check_item()` defers to `apply_check()`: adopting
      inside `itemChanged` refilled the tree and crashed Qt.  A
      ghost's click shows the library's copy.
    * #S11c [New Shop]: an empty shop (standard directories; name
      and units in the panel), which becomes the home shop (#964),
      its ghosts ready to check.  Built 2026-11-29: `App.new_shop()`
      (`SHOP_DIRECTORIES`, a five-line `shop.toml`, `UNITS` in/mm,
      the place checked by `copy_problem()`, its directory added
      to the settings, opened); `NewShopDialog(CopyShopDialog)`
      in the panel (`prompt.show_in()`); [New Shop] beside [Copy
      Shop] (`add_button(index=)`).
    * #969 (2026-11-29): an item that may not become a ghost again
      (needed, or changed) has its box locked and greyed, the
      reason in its tooltip (`Node.keep_reason`, `LOCKED_ROLE`,
      `LockedBoxDelegate` veils the box: Qt's style drew disabled
      boxes as enabled); the top line's refusal is only a fallback.
      The GUI design rules went into `T.g~6`'s `Details.md`.
    * Tour 1 (2026-11-29) found #970: the viewer's path set the
      panel's width; now `PathLabel` (shortened in the middle,
      tooltip, [Copy Path], no minimum).  #971: forms float inside
      the window (`prompt.float_in()`, `FloatingBox`: title drags,
      corner grip, kept inside, blocks nothing, `PLACES` remembers
      each kind's last place); [New Shop], [Copy Shop], [New
      Machine], [New Catalog] use it; `run_in()` questions still
      shade.  The doc buttons (80 px each) still set ~274 px.
    * #S11 ready for the tour (again); the tour paused at step 2.

## Open: Copying Between Shops (2026-11-29, paused for the user)

The user may change the ghost design again (#973: their right).
Built and checkpointed in `hg`, not yet in `git`: #S11a-c, #969,
#970, #971.  Waiting on the user, in order:

* #972 the doc buttons (80 px each) set the panel's least width:
  a. wrap to a second row (recommended); b. symbols with
  tooltips; c. leave.
* #973 (agreed): a floating "Copy Items" form replaces the ghosts
  in the tree; the tree shows only real items; `ghosts.py`'s
  `missing()`, `needs()`, `adopt()` are reused.
* #974 (agreed it matters, no design yet): make copying updates
  easy.  Claude's proposal (#977): the To shop records each copy's
  origin (From shop, path, SHA-256 of what was copied, date) in
  `.copies.toml`, not in the item; that base gives four states:
  same; update available (From changed, safe one-click); edited
  by you (kept); both changed (never overwritten silently).  The
  hash is the truth; dates only for show (git and copies reset
  them).  The user asked for an edit date and SHA-256 per item.
* #975: every shop is its own root (no "home shop"); [Add Shop]
  (open or new; [New Shop] folds in), [Rename Shop], [Remove Shop]
  (from the tree only), the list in the settings; the library
  always there, read only.  No copying until two shops are there
  (#978: does the library count?  recommended yes).
* #976 (agreed): a copy is a real copy; removing is a [Delete] in
  the item's panel later, not an uncheck.
* #979: items matched across shops by path; a rename shows as
  missing (acceptable for now?).
* #980 choosing From and To: a two-column form, From left, To
  right, a shop picker above each tree, an arrow and [⇄] swap;
  checks on the left, states against the right; later
  right-click "Copy to ▸ shop".  The user had not settled this.
* Proposed sub-steps once agreed: the origin record; shops in the
  tree; the two-column form.
  * #S12 [New] on a template: a tool from its defaults, opened for
    editing; greyed with why in a locked shop (#961).
  * #S13 kind pages (outline, shop, drill): Claude drafts them from
    the code in a Kinds book, the user corrects.
  * #S14 search.
  * #S10 the root page: the user's, later; `docs/README.md` a stub.
  * #S15 the first outline tutorial, made for real (#571).
  * #S16 tutorials from a page (#951, #953).
  * #S17 whole-GUI tutorials (#952).
  * #S18 node documentation: icon, kind lookup, generators; hooks
    the #S13 pages to their nodes.
* Decided: shops stand alone (`T.mdtas~5.6` #62), each holding its
  own templates (#959); the shipped example shop is the library,
  the first source of ghosts (#965); ghosts for tools, tooling and
  materials first, machines too later, since it harms nothing
  (#966).  Browsing other shops locked behind [Unlock] (#960)
  comes later.

## Modeless GUI and Shop Management (2026-11-30)

* Agreed (#981-#986): modeless; one Undo for the whole GUI; copying
  by drag between shop roots or [Copy to ▸ shop] (no ghosts, no
  Copy Items form); a copy's update state shown in its panel.  The
  rules are in `T.g~6`'s `Details.md`.  #987: what of #S11
  survives is open.
* #988 agreed: every shop a root; [Add Shop]; rename in the root's
  panel; [Remove from Tree].  #989 open (maybe hiding instead).
* #994: the library is one source among many (posted shops,
  vendors' templates), all followed read only.  #996 New and
  Changed both flagged; #997 [Next New] and [Prev New] in the tree
  view; #999 the first sight of a shop is a baseline, nothing New.
* #995 (the user): `~/.scraftcam/` should be deletable without
  much harm; important state belongs under the person's own `git`
  or `hg`.  Where "seen" lives is open (#a02-#a04).
* #990-#992 (History, its life, renames) revisited after this.
* Numbering: after #999 comes #a01.
* #988 in the user's answers meant #998 (agreed).  #a02 agreed:
  `~/.scraftcam/` is a cache; what people make is under `git` or
  `hg`.  #a03: no concept of a user; whoever can reach a repository
  is one.  #a04: the library updates arrive as new PyPI versions;
  other sources by URL (GitHub, vendors).  Proposals #a05-#a09.
* #a05, #a06, #a08, #a09 agreed: no extra mark on what people made;
  the shops and sources list and the hidden nodes in the shop's
  repository (`sources.toml`), "seen" in `~/.scraftcam/`; followed
  sources cached in `~/.scraftcam/sources/` from their URLs; nothing
  from a followed source runs a command (`post_processor` unset).
  #a07: a release manifest (item, SHA-256, version), a private TOML
  format; the user suggests an underscore prefix for private files.
  Everything we store is TOML.  Open: #a10-#a13.
* #990: [Undo] and [Redo] always in the tree view, elsewhere where
  it makes sense.  #991 agreed: History in `~/.scraftcam/` per
  shop, trimmed.  #a14 agreed: the outline editor keeps its fine
  Undo; History takes one entry per file change.  #a13: #S11 was
  already in `git` (`07cef40`).
* #a15 agreed: the documentation steps pause; the GUI work runs as
  `T.g~6`'s steps, named #G1-#Gn (#a19); #S12 [New] on a template
  moves there.  #a17 agreed: one History for the whole GUI, shared
  by every window.  #a18 agreed: Undo covers what the GUI writes to
  shops and adding or removing a shop; not layout, never a machine;
  an entry whose file changed outside the GUI is greyed with why.

## One Set of Documents (2026-11-30 evening, #a70-#a90)

* One set for GitHub, PyPI and the GUI: `docs/` at the repository's
  top; `docs/README.md` is the only README (GitHub shows it when there
  is no top-level one; the old top-level README is appended to it for
  the user to sort).  `books.DOCS` looks for a package `docs/` first
  (a future build copies it in), else the repository's.  No symlinks
  (#a79-#a82: Windows, relative links).
* Pages fit one screen (the user's strategy); `doc_check` notes pages
  in `docs/` over 30 lines (#a87), never a failure.  [A−] [A+] in the
  viewer beside Ctrl+wheel (#a86b).
* Books use mdBook/GitBook's `SUMMARY.md` (#a90): one at `docs/`,
  links into subdirectories; `CONTENTS` is now `"SUMMARY.md"`, the
  Guide's own `CONTENTS.md` gone.  Not yet read: part headings, `---`,
  `[Draft]()`.  Inner books still work but are not needed (#a89 moot).
* Open: #a70 the `~` backups, #a71 the two downloading pages, #a73 file
  naming; three tests fail only on `docs/README.md:13-14`'s links to
  unwritten `shops.md`, `outline_editor.md`.
