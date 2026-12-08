# Split Inventory (#S1)

<!-- Created by Claude 2026-12-07_16:52 -->

Every module under `scraftcam/program/` sorted for the split into
`overlay_tree_gui` (the generic GUI) and scraftcam (CAD/CAM), from
its relative imports (`T.g~6` The Split, #j33).  A module is
**clean** when it imports nothing of CAD/CAM, **mixed** when it does.
Numbers are lines.

## Status

Done (#S9, 2026-12-07): every GUI module is in `overlay_tree_gui/`,
mixed ones split by the `Application` hooks (#S5, #S6), and
`tests/fast/test_split_boundary.py`'s `GUI_MODULES` and `ALLOWED`
are empty.  The rest of this file is history.  #j73 was settled
(tutorial base classes, #S6d); #j74 (`gui.fields`) is still open.

#S3 (2026-12-07) moved 35 of the clean modules into
`overlay_tree_gui/` (`T.g~6` Context.md); the other clean ones import
mixed modules and move with them.  `exposed.server` and `packages`
proved clean.  The lists below are as the inventory was made.

## Totals

* GUI: 65 modules, about 39,000 lines: 45 clean, 20 mixed.
* CAD/CAM: 94 modules, about 90,000 lines.

## GUI, Clean (45): move as they are (#S3)

* The tree's rules: `tabs` 950, `seen` 294, `layers` 257,
  `overlay.checks` 251, `overlay.switches` 92, `history` 753,
  `names` 80, `formats` 181.
* Pages: `books` 244, `dir_order` 206, `doc_check` 670,
  `doc_contents` 325, `doc_editor` 304, `doc_tutorials` 109,
  `page_search` 243, `lock_step` 233 (its import makes
  `gui.page_edit` clean too).
* MCP and start-up: `exposed.*` (client, exposed, handles,
  qt_runner, samples, steps: 1,905), `early` 193, `speech` 228,
  `emacs_link` 495.
* Qt: `gui.tab_bar` 1319, `gui.tree_preview` 189, `gui.note_bar` 884,
  `gui.note_edit` 446, `gui.notes_manager` 300, `gui.page_find` 251,
  `gui.page_edit` 278, `gui.prompt` 697, `gui.gui_recorder` 408,
  `gui.recorded_actions` 377, `gui.undo_bar` 159, `gui.theme` 284,
  `gui.flow_layout` 248, `gui.emacs_keys` 110, `gui.layout` 130,
  `gui.measure` 212, `gui.fetching` 93.
* Named for scraftcam, to take the app's name (#j35, #S4): `home` 73
  (`~/.scraftcam/`), `places` 33 (the package's layers).
* To delete rather than move: `page_copies` 62 (#h51).

## GUI, Mixed (20): split (#S5, #S6)

What each takes from CAD/CAM, and the hook that would replace it.

| Module | Lines | Takes | Becomes |
|---|---|---|---|
| `page_locks` | 35 | `shops.is_read_only` | a "read only" hook |
| `issues` | 229 | `item_dirs.README` | a constant of its own |
| `notes` | 1649 | `shops.SHOP_FILE` | a "layer root" hook |
| `settings` | 288 | `EXAMPLE_SHOP`, `SHOP_FILE` | the app's settings, split |
| `sources` | 479 | `SHOP_FILE`, `SOURCES_DIRECTORY` | the layer root hook; app directory (#j35) |
| `doc_browser` | 133 | `SHOP_FILE` | the layer root hook |
| `docs_html` | 593 | `EXAMPLE_SHOP` | the app's shipped layers |
| `drive_editor` | 229 | `EXAMPLE_SHOP` | the app's shipped layers |
| `check_layers` | 66 | `shop_checks.CHECKS` | the checks hook (#i25 has it) |
| `filters` | 549 | `item_dirs.INSTANCES`, `NOT_ITEMS`, `is_item_file` | node types the app registers |
| `copying` | 973 | `item_dirs`, `shops`, `template_id` | generic copy, the template rules a hook |
| `doc_pages` | 979 | `item_dirs`, `shops` (`KINDS`, `TableKind`) | generic pages, the item pages a hook |
| `gui.doc_viewer` | 962 | `SHOP_FILE`, `is_read_only` | the two hooks |
| `gui.tree` | 1423 | `item_dirs`, `shops` (kinds, suffixes) | node kinds the app registers |
| `gui.app` | 2678 | `shops`, `item_dirs`, `shop_checks`, `shop_writer`, `catalog.pdf` | the model; shops plugged in |
| `gui.views` | 4302 | `fields`, `machines`, `outline_editor`, `templates`, `shops` | panels the app registers |
| `gui.window` | 5445 | `fields`, `machines`, `catalog.catxtract`, `shops` | the window; the busy hook (#j37) |
| `gui.window_exposed` | 2570 | `machines`, `outline_editor`, `narration`, ... | MCP split, forwarding (#j38) |
| `exposed.server` | 387 | a dynamic import | check what it loads |
| `packages` | 406 | a dynamic import | generic (fetches PySide6); check |

## CAD/CAM (94): stay

* Shops: `shops` 4763, `shop_schema`, `shop_writer`, `shop_checks`,
  `item_dirs`, `template_id`, `make_pat`.
* Making parts: `gcode` 1885, `geometry` 2562, `solid` 1367,
  `assembly`, `path2d`, `plot`, `diagram`, `hershey`, `screws`,
  `appearance`, `model`, `model_cache`, `solidcraft_link`.
* Running jobs: `carousel`, `controller`, `machine`, `keepout`,
  `setups`, `setup_comments`, `setup_view`, `sim_controller`,
  `show_demo`, `demo`.
* Packages: `catalog.*`, `hmi.*`, `lcnc.*`, `pybind.*` (19,809 of it
  generated), `tooling.*`.
* Its GUI: the outline editor (`gui.outline_*`, `gui.dimensions`,
  `gui.letters`, `gui.values`, `gui.hides`, #j29), assemblies
  (`gui.assembly_*`, `gui.solid_viewer`), `gui.tool_svgs`,
  `gui.machines`, `gui.templates`, `gui.fields`.
* `run` 441: the entry point, both sides; splits into the GUI's
  start and scraftcam's.

## For the User to Decide

#j73: The tutorial player (`gui.narration`, `gui.tutorial`,
`gui.tutorial_mouse`, `gui.recorder`) is in CAD/CAM above, since
today it plays the outline editor only; `T.tawg~6.12` makes
tutorials span the whole GUI, which puts it in the GUI.  Recommended:
the GUI, its outline-editor steps a hook.

#j74: `gui.fields` (an item's fields, from its kind's schema) is in
CAD/CAM above; a generic form from a schema could be the GUI's.
Recommended: CAD/CAM for now; generic later if a second app needs
forms.

## The Hooks Seen (for #S6)

1. Layer root: what marks a layer's root (`shop.toml` today).
2. Read only: which files the GUI may not change.
3. Shipped layers: the app's own (the example shop).
4. Node kinds and types: tree kinds, filter node types
   (template, instance), item files.
5. Checks: the app's checks (`CHECKS`).
6. Panels: what a node's tab shows (fields, machines, outlines).
7. Busy: a node that refuses to close (a running machine, #j37).
8. MCP: the app's calls, forwarded from the one port (#j38).
9. Copy rules: what a copy brings along (templates).
