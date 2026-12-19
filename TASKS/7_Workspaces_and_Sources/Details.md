# 7 Workspaces and Sources

(Drafted by Claude, 2026-12-18, from the user's answers #w10-#w64;
the user's to revise.)

The words the documentation uses for what the tree shows, and the
code that makes them true.

## Terms

* **Workspace**: everything the Tree tab shows; one `.toml` file
  naming its sources and its own preferences (#w24, #w28).
* **Source**: one independent directory tree in a workspace, shown
  as its own top node, never mixed with another (#j45 stands).  It
  has a name (given by the workspace), a path to its root, and a
  mode (#w29, #w43).
* **Compatible**: a source whose flavor the application knows, at a
  `flavor_format` it can read; used in the documentation (#w27,
  #w44).
* **Flavor**: what kind of source it is (#w45): `layeredtree`'s own
  `guide` and `notes`; an application adds its own (`easycadcam`).
* **Mode**: `read-only` or `read/write`.  A source says the most it
  allows; a workspace may ask for less, never more (#w30, #w36).
* "Directory", not "folder"; the documentation says once, at its
  top, that Windows calls them folders (#w18).
* Rejected: "merged" (#w16), "shared" (#w21), "co-op" (#w26).

## Decisions

* A source's top holds `SOURCE.toml`: `format`, `flavor`,
  `flavor_format`, `mode`, and an optional `name`, only the one
  suggested when the source is followed; the workspace's name wins
  (#w42, #w43, #w65).  It replaces `_layer.toml` (`kind`, `name`,
  `T.d~8` #h61, #h79), which is still read.  The code is in
  `layers.py`, beside `Layer`; `sources.py` keeps fetching the
  sources followed (#w68a).
* The workspace lists one's own shops and notes, and the notes
  followed (`_followed_notes.toml` moves into it); each shop brings
  the shops it follows, from its own `sources.toml` (#a06, #w66).
  A listed source has a `path` (one's own) or a `url` (followed,
  fetched into the cache, read-only) (#w67).
* A shop's `sources.toml` naming a source not yet decided on: a
  prompt in the tab showing the sources, never screen-wide, greying
  only that section, at every start until answered ([Follow] [Don't
  follow]); not fetched until followed; the answer kept in the
  workspace (#w66a, #w69).
* Notes are sources of flavor `notes`; the Notes facility hardly
  changes (#w38).  The issue sources (Important, Other, Internal)
  are built in, never listed, switched like any other (#w40, #w46).
* Package sources (the guides, the examples) are never listed with
  a path; the program adds them, the workspace keeps only whether
  each is on (#w54).
* Renaming a source moves its notes (#w55).
* A missing or incompatible source is shown in the tree as such,
  its hover text saying why; never a failure at start (#w33).
* Files: `~/.PROGRAM/preferences.toml` (the person's: the editor
  command, ...) and `~/.PROGRAM/workspaces/NAME.toml` (one
  workspace's: its sources, switches, the shop shown last), `default`
  for most users; the changing state (layouts, history) apart
  (#w31, #w32, #w34, #w56).  Today's `settings.toml` and
  `_followed_notes.toml` are converted once at first start (#w57).
* The user sees "source" and "workspace", MCP calls and commands
  included (`source_switch`, `check_sources`, ...); Python names keep
  "layer" until the much later package rename (#w12, #w63, #w64b).
* `easycadcam` is changed alongside (`BOTH=1`; paused, #w58).
* Links between sources: absolute URLs to the published copy, which
  the GUI maps to the local one (#w50); the rest of it (#w51-#w53)
  skipped for now.

## Later

* Noticing that a source changed (#w67): in the background, weekly
  (a preference): git `ls-remote`, hg `identify -r default URL`, a
  URL's `ETag` or `Last-Modified` by a HEAD request, else download
  and SHA-256; a copied directory compared with its original (low
  priority).  Only the label says "update available"; [Update]
  stays the user's.

* The Tree tab's sub-tabs (#w10, #w62, `#S8` dropped for now) and
  its name (#w13).

## Done When

* Every source in both parts has its `SOURCE.toml`; the GUI and the
  checker read the workspace and preferences files, `Settings` gone.
* The user sees "source" and "workspace" everywhere, MCP calls and
  commands included; the recordings converted.
* Every group of both parts passes, the new code mutation-checked.
