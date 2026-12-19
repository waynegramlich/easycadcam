# LLM Agent Context Log

Made 2026-12-18 from `T.d~3`'s discussion (#w10-#w64).  Started
11:35 with an 8 hour limit (the user), watched with `date`.

## Steps

| Step | What | Estimate |
|---|---|---|
| #S1 | This task and its notes | 15 min |
| #S2 | `layers.py`: `SOURCE.toml`, flavors, modes (#w65, #w68a) | 45 min |
| #S3 | A `SOURCE.toml` for every shipped source | 40 min |
| #S4 | `workspace.py`: preferences, workspace, conversion | 60 min |
| #S5 | GUI, notes and checker read the workspace | 90 min |
| #S6 | Missing sources shown; rename moves notes; the [Follow] prompt (#w69) | 90 min |
| #S7 | "Source" in labels, guide, MCP calls | 90 min |
| #S8 | Sub-tabs (dropped for now) | 0 min |
| #S9 | All tests, mutation checks, shared note | 60 min |

## Where the Code Is (before)

* `layeredtree/layers.py` (`Layer`, `LayerKind`, `package_layers()`),
  `settings.py` (`Settings`, `settings.toml`), `notes.py`
  (`FOLLOWED_NOTES`), `check_layers.py`, `nags.py`, `issues.py`,
  `identity.py` (`Shipped`), `overlay/switches.py`;
  `gui/app.py` (`listed_shops()`, `checked_layers()`, `switches()`),
  `gui/note_bar.py`, `gui/window.py`.
* `easycadcam`: `program/gui/shop_app.py`, `program/shop_checks.py`,
  `program/run.py`.

## Progress (2026-12-18, clock restarted 14:18, limit ~22:15)

* #S2-#S3 done: `layers.py` (`Flavor`, `Mode`, `SourceFile`,
  `read_source_file()`, `incompatible()`, `flavor_of()`), `SOURCE.toml`
  in every shipped source and the tests' copies, `Application.flavors()`,
  `application.tree_flavor()`, `all_checks()` (the source check gets
  the flavors passed: `overlay/checks.py` may not import
  `application`); `sources.layer_in()` reads `SOURCE.toml`; the dead
  layer union (`union()`, `Entry`, `files()`, `key()`) removed (#w61).
* #S4-#S5 done together: `layeredtree/workspace.py` replaces
  `settings.py`; the anchor is the workspace file
  (`HOME/.NAME/workspaces/default.toml`), `App.workspace`; the editor
  in `preferences.toml`; `[[notes]]` in the workspace replaces
  `_followed_notes.toml` (`App.write_list()`); `convert()` at start
  (`run.py`, the example's `__main__.py`).
* Found: notes are keyed by the source's *directory* name
  (`notes.page_key()`), never its shown name, so a rename (#w55)
  orphans no notes; only its switch (`switched_off`, by shown name)
  follows it.
* An accident, undone: a stray start of the example GUI converted
  `~/.tree_example/settings.toml` (correctly); put back as it was.
* #S6 done (2026-12-18 14:52): missing sources are top nodes saying
  "(source missing)", hover text why (`tree.missing_node()`,
  `App.read_followed()`); `Workspace.follow`, `do_not_follow`;
  `App.followed()` keeps only those chosen (all, without a
  workspace); `undecided()`, `decide_source()`, `keep_decision()`;
  [Add Source] decides; `Window.ask_undecided()` asks in the tree at
  start (`prompt.ask_choice`, [Follow] [Don't follow]); [Rename
  Source] (`App.rename_source()`, its switch follows; notes are kept
  by directory name, so stay).  Tests: `tests/qt/test_source_choices.py`.
* #S7 done (15:00): labels `NAME (source TYPE)`, the section
  `Sources (N of M enabled)` (path `/(sources)`); MCP calls
  `source_switches`, `source_switch`, `source_action` (Update, Remove,
  Rename), `source_follow`, `source_add`; `source_switch` returns
  `sources`; the command `check_sources` (module still
  `check_layers.py`, #w64b); Claude's guide pages updated
  (`using/trees.md`, `building/trees.md`, ...).  No recording named
  the old calls.
  * Left for the user: `layeredtree/guide/using/README.md` is the
    user's own text ("Layered Tree Concepts", "Layers: ..."); the
    diagrams `layers.svg` still say "Layers" (redraw in the diagram
    editor, or keep); the frozen test copies (`tests/guide/`,
    `easycadcam/tests/layeredtree_guide/`) unchanged on purpose.
  * Draft for the documentation rules (`R.ldr2`, the user's to
    rewrite; not applied), its "## Layers" becoming:

    ```
    ## Workspaces and Sources

    * What the Tree tab shows is a workspace: one file,
      `~/.NAME/workspaces/NAME.toml` (`default` for most users),
      naming its sources and their switches; the person's
      preferences are in `~/.NAME/preferences.toml`.
    * A source is one directory tree with `SOURCE.toml` at its top
      (`format`, `flavor`, `flavor_format`, `mode`, an optional
      suggested `name`): the package's (guides, examples), the
      user's own trees and notes, and sources followed.  Each is its
      own top node, nothing merged or mixed; each switched on or off
      in the tree's Sources section.  One missing or incompatible is
      shown as such, never a failure at start.
    * A source says the most it allows (`read-only` or
      `read/write`); a workspace may ask for less, never more.  Only
      the user's own trees and notes are written; the rest is read
      only, the refused action greyed saying why; changing it means
      copying it into one's own tree first, never silently.
    * A source one's tree lists but one has not chosen to follow is
      asked about in the tree, at every start until answered; nothing
      is fetched before [Follow].
    ```

    and "Notes and Issues": "per layer" -> "per source", "each
    followed layer" -> "each followed source", "in the Important and
    Other layers" -> "sources"; "Readers": unchanged; `check_layers`
    -> `check_sources`.
* #S9 (15:10): every group of both parts run with coverage:
  `layeredtree` fast and qt OK, 90% (mark 90); `easycadcam` fast,
  qt (one stale message, fixed) and table_editor OK, lcnc not run,
  solidcraft failing (#q46, known).  29 mutations of the new code, 8
  survived at first, each given a case; one showed a real bug
  (`App.undecided()` listed a URL twice from one `sources.toml`),
  fixed.  Shared note written.
* Done When, as it stands: met, except the user-visible words in the
  user's own `guide/using/README.md` and the `layers.svg` diagrams
  (the user's), and the rules' draft above (the user's to apply).

## Sub-tabs (2026-12-18 evening, #w75-#w89)

* Agreed: the tree tab becomes **Workspace** (#w13), its sub-tabs
  [Sources] [Views] [Tree] [Preferences], one open (#w76); a source
  chosen shows its top page (#w77); each window remembers its open
  sub-tab, each page's scroll position and open nodes, across runs,
  in the changing state beside the workspace, never the workspace
  file (#w78, #w80, #w84); the first run opens [Tree], or [Sources]
  when a [Follow] question waits or a source is missing (#w80).
  Each page is today's tree widget showing its own section (#w82);
  Search, [Prev New] [Next New] [Clear New] and Preview go with
  [Tree] (#w83).  "Workspace" everywhere the user sees it, MCP and
  recordings included; Python names stay (#w85).  Claude updates
  the design rules itself (#w86, the user reads them once the design
  settles).  `easycadcam` changed alongside (#w87).
* Designs are an application's sub-directory, like Tools (#w75); no
  hook for application sub-tabs until a customer needs one (#w81).
* REMIND THE USER at the next GUI tour: #w79 (the make and follow
  buttons moved into [Sources]: agreed?) and #w72 (their names).

## Sub-tabs Done (2026-12-18, 17:39-18:10, #S10-#S19)

* #S10-#S11: the Designs section, `DesignReader`, `design_tree()`,
  `App.design*`, filters' `section` key and `hide_designs` are gone;
  a `.py` anywhere is a design or python node (`tree.shop_children()`);
  `App(shop)`.  EZ: `example_shop/designs/plate_with_holes.py`.
* #S12-#S13: `tree.WorkspaceTab`, `tab_section()`;
  `TreeView.section`, `show_section()`; `Window.sub_tabs` (a
  `ModeTabs`), `sub_tab()`, `sub_tab_shown()`; the tree's controls
  in `tree_controls`, shown only on [Tree].  MCP `workspace_tab`,
  `workspace_tab_choose`, `workspace_tab_move`.
* #S14: `Window.source_page()`: a source's row under [Sources] opens
  its top node (matched by switch: two sources may share a label);
  [Add Tree] [Add Source] in `sources_controls`.
* #S15: [Preferences]: `make_preferences()`, `editor_field`,
  `set_preference()` (recorded, MCP `preference_set`, [Undo]).
* #S16: `snapshot()` keeps `sub_tab` and `scrolls`;
  `restore_sub_tab()`, `open_sub_tab()`; `first_sub_tab()` opens
  [Sources] when a source is missing or undecided.  Open nodes were
  already kept (`opened`).
* #S17: `tabs.TREE` is `"(workspace)"` (`OLD_TREE` read from old
  layouts); the tab says "WORKSPACE"; messages say "workspace tab".
  No recording named `(tree)`.
* #S18: `design_rules.md` gains "The Workspace Tab"; the
  documentation rules' "Workspaces and Sources" applied (#w89);
  `using/trees.md` (the term renamed in the user's text too, #w85),
  EZ's `basics.md`.
* #S19: `tests/qt/test_workspace_tabs.py` (10 tests); 20 mutations,
  4 survived at first, each given a check.  Affected tests only (the
  user: the daily runs the long suites).
* Left: the frozen guides' `.html` (`tests/guide/`,
  `easycadcam/tests/layeredtree_guide/`) still name Designs, their
  `.md` mended; #w79, #w72 at the next tour.
