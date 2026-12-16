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
* Nothing is merged on disk, and nothing is mixed on screen: each
  layer is its own top node (#j45), switched on or off by its box
  in the tree's Layers section (`T.g~1`, #m06).  The Guide's pages
  are always the installed package's, never copied.
* Only two layers are ever written: the user's shop and their notes.
  Everything else is read only, greyed where it is shown; changing
  it means copying it into the user's shop first ([Copy to my
  shop]), never a silent copy.
* Notes are ranked: the user's, then the issues, Internal, then
  those followed.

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

### Tutorials and Machines

* The GUI may do more than the other readers (play tutorials, show
  live machines, search), but every page reads sensibly without it.
* Readers must know that the GUI plays tutorials step by step: a box
  at the top of every tutorial page says so; kind pages and tables of
  contents link to their tutorials, generated from the kinds each
  tutorial declares; the GUI has [▶ Play] (#c52, #c75, #c76).

## History

Sections done or replaced (One Tree and the Switches, The Package,
Steps, The Layout, Every Node Documented, The User's Own Pages, and
the Layers bullets #j45 replaced) are
in `History.md` beside this file (moved 2026-12-15, #s52).
