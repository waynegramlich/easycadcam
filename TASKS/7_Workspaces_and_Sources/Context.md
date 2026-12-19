# LLM Agent Context Log

Made 2026-12-18 from `T.d~3`'s discussion (#w10-#w64); squeezed
2026-12-18 19:25, before the user's `/clear`.  The file before:
`hg cat -r 2c52b8366a5f TASKS/7_Workspaces_and_Sources/Context.md`
(each step's details).

## Resume Here

* Both rounds done and committed: workspaces and sources (`feba09a`,
  `60b9d98`), the Workspace tab and its sub-tabs (`b72319e`).  Work
  goes on in `T.mi~2` (MCP for debugging, #w96-#w99 became its
  round); then #w95 (below).
* REMIND THE USER at the next GUI tour: #w79 (the make and follow
  buttons moved onto [Sources]: agreed?) and #w72 ("Add Tree" and
  "Add Source": [Add Tree] makes a tree of one's own, [Add Source]
  follows someone else's).
* Open: #w92 (did the tour start without [Tree]? the recording can not
  tell until `T.mi~2`); #w95 (a click on a tab row's empty space lets
  every chosen tab go, chosen tabs keep their choice after a drop and
  get the halo, as in the drawing editors; ~40 min after `T.mi~2`);
  #S16's "remembered across runs" is not true in the example, which
  keeps no layout (`T.mi~2` #S7).
* The user's, for later (#w70): `layeredtree/guide/using/README.md`
  (their text: "Layers: ..."), the `layers.svg` diagrams; the frozen
  guides' `.html` (`tests/guide/`, `easycadcam/tests/layeredtree_guide/`)
  still name Designs, their `.md` mended.

## Done (2026-12-18)

* Sources: `layers.py` (`Flavor`, `Mode`, `SourceFile`,
  `read_source_file()`), `SOURCE.toml` in every source; `workspace.py`
  replaces `settings.py` (`~/.NAME/workspaces/default.toml`,
  `preferences.toml`, `convert()` at start); missing sources shown;
  [Follow] [Don't follow] asked under [Sources] at every start;
  [Rename Source]; labels `NAME (source TYPE)`; MCP `source_*`,
  `check_sources`.  Notes are keyed by a source's directory name, so a
  rename orphans none.
* Workspace tab (#w75-#w91): Designs is no section (a `.py` anywhere is
  a design or python node; EZ's `example_shop/designs/`); `App(shop)`;
  `tree.WorkspaceTab`, `tab_section()`, `TreeView.show_section()`;
  `Window.sub_tabs` (`ModeTabs`, the same class as panel tabs and
  editor modes), `tree_controls`, `sources_controls`,
  `source_page()` (matched by switch: two sources may share a label),
  `make_preferences()`, `set_preference()`, `restore_sub_tab()`,
  `first_sub_tab()`; `tabs.TREE` is `"(workspace)"` (`OLD_TREE` read);
  MCP `workspace_tab*`, `preference_set`; tests
  `tests/qt/test_workspace_tabs.py`.  The design rules' "The
  Workspace Tab" and the documentation rules' "Workspaces and
  Sources" written by Claude (#w86, #w89).

## Decided (still in force)

* Terms (Details.md): workspace, source, flavor, mode, compatible;
  "directory".  Python names keep "layer" until the package rename
  (#w64b).
* Sub-tabs [Sources] [Views] [Tree] [Preferences], one open (#w76);
  each a section of the one tree widget (#w82); state per window in
  the layout, never the workspace file (#w84); first run [Tree], or
  [Sources] when a source is missing or undecided (#w80); no hook for
  an application's sub-tabs until one is needed (#w81).
