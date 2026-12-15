# 3 Documentation

(Draft by Claude, 2026-11-24, from the user's #651; the user's to
revise.)

The documents are put off until the code is much further along
(#635); this task holds them, and reminders are added to its
`Context.md` as they come up.

* `README.md` and `scraftcam/gui/README.md` describe the one GUI
  (#616, #617); stale program names (#618).
* `SHOP_DIR/README.md`, generated, indexes the shop (#464).
* `Tool_Models.md` comes from the outline files (`T.tfo~6.5`).
* Tutorials made from recordings (`T.mi~7` #544, #564).
* An operator document for a machine run (`T.parj~5`).

## Requirements

(Drafted by Claude, 2026-12-02, from the user's answers #c42-#c78,
#a70-#a74; the user's to revise.  The design choices behind them
are in `Context.md`.)

### Readers

* The same documents are read in four places: the GUI's viewer;
  GitHub (the `.md` files); any browser on Linux, Windows or macOS
  (the generated `.html`, no plugin needed, from `file://` too); and
  PyPI (the front page only).
* PyPI's front page reads on its own: its links and images are
  absolute, to that release's tag on GitHub (#c77).
* A browser that can not open hidden directories (snap Firefox)
  still works: the GUI's [Open in Browser] copies the `.html` to a
  visible directory first (#c78).

### Releases on PyPI

(Agreed 2026-12-02, #d01.)

* A release is one tagged git commit, built and uploaded unchanged:
  nothing is added, rewritten or generated at upload time.
* The package is a carefully filtered subset of that commit, chosen
  by `pyproject.toml` (itself in the commit): the code, the example
  shop, the schemas and `docs/`, whose `.md` and committed `.html`
  go in byte for byte.  Task notes, tests and catalog files stay on
  GitHub only.
* The only files added are the build's own bookkeeping, as in every
  Python package (`METADATA`, `WHEEL`, `RECORD`,
  `entry_points.txt`, `top_level.txt`).
* The front page is a short top-level `README.md`, committed like
  any other file and uploaded as it is: GitHub and PyPI show the
  same text.  Its links (and any images) are absolute, to that
  release's tag (#c77), set by the release's own commit.
  `docs/README.md` stays the Guide's root, with relative links.

### Sources

* The `.md` files are the only ones written by hand.  Each `.html`
  is generated beside its `.md` (`markdown-it-py`) and committed;
  both ship in the package (#c56-#c58).
* A `pre-commit` hook kept in the repository regenerates the `.html`,
  and a test (run by CI too) fails when one is out of date (#c59).
* CommonMark plus tables only; images are our own `.svg`; HTML
  comments are the only HTML written by hand (#c71); headings
  anchored by GitHub's rule.  No symbolic links (#c45).
* The one exception (#s37): a diagram with a dark image (its box
  "Dark image" ticked) is shown by a `<picture>` block, the light
  `NAME.svg` and the dark `NAME.dark.svg`, which the GUI writes in
  place of `![LABEL](NAME.svg)` after each save, and turns back when
  the box is unticked.  Only the label (`alt=`) is edited by hand.
* File names are lower case with `_`; only `README.md` and
  `SUMMARY.md` have capitals (#a73).  This is our style, for what
  we ship; users' names follow Windows' rules (#h46, Layers).

### Layers

(Agreed 2026-12-05, #h27-#h63; it replaces copying everything into
the user's root, #f68, and the package layout of The Layout below.)

* Every tree is a layer with the same layout: the package's layers
  (the Guide, the example shop, the example notes), the user's own
  shop, the user's private notes, and later sources the user adds
  (`#S10`).  Each layer is one tree, a shop or notes (#g05d).
* Nothing is merged on disk: the program shows one tree, the union
  of the layers by relative path, and remembers each node's layers.
* The switches decide what the one tree holds (#i15-#i17, replacing
  browsing, #h32): one checkbox per layer in a row at the top of
  each window, in its colour, every layer switchable, one's own too.
  The Guide's pages are always the installed package's, never
  copied.
* Before the user has a shop, the package shows read only, beside
  an empty `Your_Shop_Please_Rename` node; the first drop on it asks
  where the shop goes (offering `~/scraftcam/shops/`) and `git
  init`s it there (#h35, #h41).
* Only two layers are ever written: the user's shop and their notes.
  Everything else is read only, greyed where it is shown; changing
  it means copying it into the user's shop first ([Copy to my
  shop]), never a silent copy.
* The user's shop always comes first: where a path differs, the
  other layer's file shows beside the user's as `NAME (Pat)`, the
  layer's first word when unique (#i20.1, replacing `NAME.N`,
  #h63).  Notes are ranked apart: the user's, then the issues,
  Internal, then those followed.

#### One Tree and the Switches

(Updated by Claude, 2026-12-06, from #i01-#i27, built in this
round's #S1-#S7; the user's to revise.  Browsing, #h49a, went.)

* The other shop layers switched on (the library, the shops
  followed) mix into the user's shop last clicked, grey, read only;
  before the user has a shop, each is its own top node beside
  `Your_Shop_Please_Rename` (#i17, #i27).
* The switch row: "Layers:", a box per layer (one's shops, `mine`,
  Important, Other, Internal, the followed shops and notes, the
  package's), each followed source with a ▾ (Update, Remove), and
  [Add Source] at its end (#i15, #i16).  The names switched off are
  kept as `hidden_layers` in the settings.
* The top level: one's shops, Private Notes (a child per noted page,
  orphans marked), the Guide when switched on (its front page opened
  at every start), and the design when open; no "scraftcam" root;
  [Add Shop] on the top line (#i02, #i03, #i23).
* A node, or a sub-tree, dragged from another layer and dropped
  anywhere on the
  user's shop lands at its own relative path, bringing what it needs
  (its template, `.kind.toml`).  All or nothing, one [Undo]; a
  different file already at a path refuses the drop before release,
  naming it (#h39, #h40).
* A file found in several layers: identical copies show as one; one
  that differs from the higher one shows beside it as `NAME (Pat)`.
  The [Preview] shows each, so they can be compared (#h27, #i20.1).
* What is new: `_seen.toml` at the root of the user's notes records,
  per layer and path, the date and time (ISO 8601, with its time
  zone) and the file's SHA-256 when it was seen; a tab opened or a
  [Preview] settled counts as seen.  The tree marks the nodes with
  no record (new) or a different hash (changed) (#g06a, #g06b,
  #h50).

#### Checks and Issues

(Added by Claude, 2026-12-06, from #i01-#i14, #i18-#i22; the user's
to revise.)

* A checker reports, never fixes (#i06): a command
  (`OVERLAY_TREE_GUI_APP=scraftcam python3 -m
  overlay_tree_gui.check_layers [DIR...]`, `T.g~6` #j85), a test
  over the package, at the GUI's start and after each change, and on
  a source followed (#i04).  The generic checks are in
  `overlay_tree_gui/overlay/`, the shops' through a hook (#i25,
  `checks()`, `T.g~6` #j79e).
* Important: unreadable or refused, no template, a name differing
  only in case, a bad name, an origin gone, notes in a shop, an
  orphaned note.  Other: a missing `README.md`, an editor's backup,
  a detached note, a long path, a stale `.html`; spelling later
  (#i13, #i14, #i29).
* Issues are notes on a whole node (no words) in two notes layers,
  Important and Other, in `~/scraftcam/issues/`; Claude's findings
  likewise in "Internal", `~/scraftcam/internal/` (#i07, #i18,
  #i19, #i26).  A node's notes are listed by layer, then
  alphabetically, numbered, under the page's title (#i22).
* The node, or its nearest open ancestor, ends `(Important:3,
  Other:1)!`; a press on it opens down to the nodes with issues, on
  the node selects it (#i08, #i11, #i12).  The issues are listed at
  the top of its panel and its [Preview] (#i09).  No issues tab; the
  tree's page icons are gone (#i14).  A broken issues file is said
  on the top line (#i21).

#### Names and Formats

* Names keep the capitals they are given and follow Windows' rules:
  none of `< > : " / \ | ? *` or control characters, no reserved
  name (`CON`, `PRN`, `AUX`, `NUL`, `COM1`-`COM9`, `LPT1`-`LPT9`), no
  trailing space or dot, paths well under 260 characters.  A name
  breaking them is refused as it is typed.  Names differing only in
  case are the same name, in one tree and across layers (#h41,
  #h47).  What we ship also follows #a73 (#h46).
* Every TOML file says its format, `format = "N.M"` (a string: TOML
  reads `1.10` as `1.1`).  N changes when an older program can not
  read the file; M when something is only added.  An older program
  reads a file of its N and a higher M, ignoring what it does not
  know, but never writes it, and reads nothing of a higher N; either
  way it says which release is needed (#f73, #f73a, #f77).  Today's
  files are given `format = "1.0"` once, by a script (#h56).

#### Notes

* Notes mirror the tree: a node's notes are at the same path in the
  notes tree, relative to the shop's root (the Guide's to the
  package), so they follow copies and survive renaming a shop
  (#h29, #h45).  The first note asks where the notes tree goes,
  offering `~/scraftcam/notes/` (#h52).  Notes are never copied
  between trees (#h33, #h34).
* Other people's notes layers are followed, read only, each turned
  on or off by its switch at the top of the window, one's own too
  (#h33c, #i16; the page's "Notes:" chips went).
* Each layer's notes, and the words they hang on, are in its colour,
  with the author's name ("Note (Pat):"); six colours, then they
  repeat; search hits stay black on yellow.  Words two layers claim
  take the higher layer's colour, the other's as an underline.
  Notes under one paragraph: one's own first, then the followed
  layers by rank, `***` between (#h37, #h38, #h42-#h44).

#### The Package

* `scraftcam/` holds `__init__.py`, `__main__.py`, `README.md` (the
  Guide's front page), and three directories (#g05):
  * `program/`: all the code, every module and code subpackage,
    importing each other relatively (#g05h, #h54).
  * `layers/`: `guide/`, `example_shop/`, `example_notes/` (#g05c,
    #g05d, #g05i).
  * `data/`: the program's own files, `schemas/`, `pins.toml`,
    `plot_template.html` (#g05j).
* `python3 -m scraftcam` starts the program, the one way (#h55).
  `__main__.py` starts `#!/usr/bin/env python3`, its execute bit set;
  run as a file, it puts the checkout's directory (the one holding
  `scraftcam/`) on the import path first.  Installs get a
  `scraftcam` command from `[project.scripts]` (#h58).  Nothing else
  sets the import path (#g05g).
* The name on PyPI may differ from the import name, so a name taken
  there renames nothing (#g05f).
* The old page copies into `~/scraftcam/` (`page_copies.py`, the
  `pages =` setting) go; `~/scraftcam/notes.md` moves into a notes
  tree once (#h51).

#### Steps

Each tested and committed before the next; a move is a commit of
its own (#f63), after a fairly complete run of the test suites.

* #S1 the package's absolute imports made relative.
* #S2 the move into `program/`, `layers/`, `data/`; `__main__.py`;
  `python3 -m scraftcam` everywhere; `_copies.toml` origins
  rewritten, tested (#h57).
* #S3 `format = "N.M"` in every TOML, and the reader's rules.
* #S4 the union reader: layers, ranks, names matched ignoring case,
  Windows' rules, read only but for the user's shop and notes.
* #S5 the notes tree, from `notes.md`; the page copies gone.
* #S6 the Browsing tab, and drops landing at their own paths.
* #S7 `Your_Shop_Please_Rename` and the first drop.
* #S8 followed notes: chips, colours, underlines, order.
* #S9 `_seen.toml` and the new and changed marks.
* #S10 (later) [Add Source]: other people's shops and notes from a
  directory or a git URL (#h53, #h59-#h62).

The second round (2026-12-06, #i01-#i27): #S1 the checker; #S2 node
notes and Internal; #S3 the issues layers written; #S4 the switch
row; #S5 one tree, Browsing gone; #S6 the marks, panel lines, page
icons gone; #S7 the top level; #S8 tidy, these notes, suites, tour.

### The Layout

(Agreed 2026-12-02, #d08-#d26, after the tour; it replaces the
`docs/shop/` mirror of #c48 and #c49.  The old layout predates
copying between shops: now a template, or a tool, with its pages is
the unit that moves, so each is one directory.)

* Documents hang off the real tree, one to one: there is no
  documents sub-tree, and no "Documentation" node (#d09a).
* Every object in the tree is a directory, and its page is that
  directory's `README.md` (#d19, #d22a).  More pages may sit beside
  it or in a `docs/` subdirectory, as the author likes.  Links point
  only to the same directory or below, so that a directory copied
  to another shop keeps working; going up is the tree's job, and the
  generated HTML's [Up] (#d19).
* The root `scraftcam` is the package: `scraftcam/README.md` is the
  root's page, and the Guide's pages (introduction, downloading,
  basics, the outline editor, the Guide) are in `scraftcam/docs/`
  (#d23a).  The top-level `docs/` goes; the top-level `README.md`
  stays the GitHub and PyPI front page (#d01).  (Replaced by Layers:
  The Package.)
* "Shops" is a real directory, `~/scraftcam/shops/`, holding the
  user's own shops (garage, work, a friend's), each in its own
  directory; its `README.md` is the user's page about them, made from
  a short template of ours on the first start (#d24).  [New Shop]
  and [Copy Shop] put shops there; followed sources (cached in
  `~/.scraftcam/`) and the library (in the package) still show under
  "Shops", read only (#d25a).  (Replaced by
  Layers: other shops show while browsing.)
* A shop's directories:
  * The shop: `README.md` (its generated index inside, #c96b),
    `shop.toml`.
  * Kinds with no template stay flat, each item a directory:
    `controllers/`, `machines/`, `stock/materials/`,
    `tools/materials/`.
  * A template is a directory, named in the singular for the
    template, under `tools/` or `tooling/`: its `README.md`, its
    outline (or assembly and part outlines), its `.kind.toml`, and
    `instances/` (#d14a), which holds one directory per tool:
    `tools/drill/instances/15_64_in_hss_jobber_drill/` with its
    `.toml`, `.svg` and `README.md`.
  * Every tool kind gets its template directory now, those with no
    outline yet too (corner rounding mill, double angle cutter,
    single and double countersinks: `README.md` and `instances/`,
    #d18a).
  * Agreed (2026-12-02, as assumed): the shank drill has its own
    template directory (#d16a); ball and roughing end mills stay in
    `end_mill/instances/` until the ball end mill is drawn (#d20a,
    #449, #453); a tooling template starts with an empty
    `instances/` (#d21a); the layout comes before the shipped pages
    are written (#d17a).
* The tree gives every node a page icon, the root and "Shops" too
  (#d08).  [Edit] is a button on a page that may change, opening the
  user's chosen editor (Emacs, Vim, VS Code, "Other..."), asked for
  once; the built-in [Edit] tab only when chosen (#d10).
* The steps (#d26a), each tested and committed before the next:
  #L1 every object a directory (#d22); #L2 template directories
  and `instances/` (#d14, #d18); #L3 pages beside their objects,
  the mirror gone (#d12); #L4 the root's page and
  `scraftcam/docs/` (#d23); #L5 `~/scraftcam/shops/` (#d24, #d25);
  #L6 page icons on every node, the "Documentation" node gone
  (#d08, #d09); #L7 [Edit] opens the chosen editor (#d10).

### Structure and Navigation

* The kinds' pages were mirrored in `docs/shop/` (#c48, #c49):
  replaced by The Layout above.
* Order is alphabetical, directories before files, unless a
  directory's `_order.toml` names some first (#c69, #c72); the GUI's
  tree uses the same rule (#c70).
* `SUMMARY.md` is generated from the directories, never edited; page
  titles come from each page's first heading (#c66).
* Each directory's `README.md` has a generated table of contents
  near its front, between `<!-- Auto generated table of contents
  starts here. -->` and the matching "ends here" comment: two levels,
  each directory as "Tools (3 sections, 12 pages)" (#c67, #c68,
  #c73).
* Each `.html` has [Home] [Up] [Prev] [Next] and its path, top and
  bottom (#c47).
* The generator reruns when a page or an `_order.toml` is added,
  changed, removed or renamed; editor files (`*~`, `#*#`) are
  skipped (#a70).

### Every Node Documented

* Every tree node we ship has its page from the first start; after
  that, the user's own nodes are up to them (#c48).
* The tree shows one document icon per node: three lines when the
  page is written, a red "?" when it is not; a badge shows a closed
  lock (ours, read only) or an open lock (the user's) (#c61).
* A page generated from the software (fields, letters, drawing)
  counts as not yet written until hand-written text is added above
  it (#c44).

### The User's Own Pages

* Shipped pages are read only.  A user copies a page into their own
  shop with its kind's template, a complete copy whose update state
  is shown like any copy's (#c60, #c62); in The Layout the page is
  in the template's directory, so it comes with it.
* An item may have its own page (in The Layout, its directory's
  `README.md`).  Its kind's page was linked at its top; in The
  Layout links only go down (#d19), so the link is dropped in #L3
  and the tree leads up to it instead; how a page links back to its
  kind's page is for later (#d27).  Clicking a red "?" makes the page from a template (the item's `description`, its `notes` copied once, the
  kind's fields) and opens it for editing (#c42, #c43, #c74).
* Documenting must be really, really easy.  Pages are edited in the
  user's own editor (Emacs, Vim and VS Code supported), else in a
  plain built-in [Edit] tab; the editor is asked for once, from
  `$VISUAL`/`$EDITOR` and what is installed, and kept in
  `~/.scraftcam/` (#c63, #c64).
* The GUI regenerates a shop's out-of-date `.html` at startup (#c65).

### Tutorials and Machines

* The GUI may do more than the other readers (play tutorials, show
  live machines, search), but every page reads sensibly without it.
* Readers must know that the GUI plays tutorials step by step: a box
  at the top of every tutorial page says so; kind pages and tables of
  contents link to their tutorials, generated from the kinds each
  tutorial declares; the GUI has [▶ Play] (#c52, #c75, #c76).
