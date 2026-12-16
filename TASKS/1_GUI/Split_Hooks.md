# Split Hooks (#j77)

<!-- Created by Claude 2026-12-07_17:30; the user's to revise. -->

Agreed by the user (2026-12-07): #j78, #j79 ("reasonable"), #j80.

How `layeredtree` asks the application (easycadcam) for what is
special to it, so that the GUI never imports it (`T.g~6` The Split,
#S5, #S6).  Numbers are sticky (`TASKS/Issue_Counter.md`).

## #j78: The Shape

* One class, `layeredtree.application.Application`, whose
  methods are the hooks, each with a generic default, so the GUI runs
  alone on a plain directory tree (#S7's example).
* easycadcam subclasses it (`easycadcam/program/application.py`,
  `EasycadcamApplication`) and names it in its `Identity` by module
  and class, loaded on first use (it imports the shop code, which
  the GUI's early start must not wait for).
* `identity` stays data (name, directories, layers); `Application`
  is behaviour.  Both are reached from `identity.current()`.
* MCP needs no forwarding: one port, one registry.  The application
  lists its `@exposed` modules and the GUI imports them at start
  (#j38 becomes that).

## #j79: The Hooks

Each: what the GUI passes, what it gets, the default, who uses it
today.

* #j79a `root_file` (`str`): the file marking a layer's root
  (`shop.toml`); default "" (any directory).  `notes`, `sources`,
  `settings`, `doc_browser`, `gui.doc_viewer`.
* #j79b `read_only(path) -> str`: why a file may not be changed, ""
  if it may; default: in a shipped layer.  `page_locks`,
  `gui.doc_viewer` (`shops.is_read_only`).
* #j79c `node_type(path) -> str`: a node's type by name ("template",
  "instance", "" for none), which filters name in `node_type =`;
  plus `node_types()`, the names the application knows.
  `filters`, `gui.tree` (`item_dirs`).
* #j79d `node_label(path) -> str`: the tree's text for a node ("Drill
  (1/8in cobalt)"); default the file name.  `gui.tree` (kinds,
  suffixes).
* #j79e `checks() -> list[Check]`: the application's checks, beside
  the generic ones (`overlay.checks`).  `check_layers`
  (`shop_checks.CHECKS`).
* #j79f `panel(node) -> QWidget | None`: what a node's tab shows
  (fields, machines, the outline editor, templates); None: its page.
  `gui.views`, `gui.window`.
* #j79g `busy(node) -> str`: why a node can not close now ("a
  machine is running"), "" if it can; `stop_all()` for [Stop All].
  `gui.window` (#j37).
* #j79h `copy_brings(source) -> list[Path]`: what a copy brings
  along (its template, `.kind.toml`); `copy_problem(source,
  target) -> str`.  `copying`.
* #j79i `page_text(node) -> str`: a generated page for a node
  without one (an item's fields and letters); default "".
  `doc_pages`.
* #j79j `default_settings() -> dict`: the application's keys in the
  settings file (the example shop); the GUI's own keys
  (`hidden_layers`, layouts, the editor) stay the GUI's.
  `settings`, `docs_html`, `drive_editor`.
* #j79k `exposed_modules() -> tuple[str, ...]`: the modules whose
  `@exposed` calls the port serves.  `gui.window_exposed` (split:
  the GUI's calls stay, the machines' and outlines' go with
  easycadcam).
* `drawing_source(drawing) -> Path | None` (`T.ge~4` #o65a): the
  file a page's drawing was made from, for [Edit: WHAT]; default
  `NAME.svg` -> `NAME.diagram.toml`; `easycadcam` adds
  `NAME.mechdraw.svg` -> `NAME.mechdraw.toml`.  `gui.doc_viewer`.
* `drawing_kind(source) -> str`, `edit_words() -> tuple[str, ...]`
  (`T.ge~4` #o78): the word [Edit: WHAT] says for a source
  ("Diagram", "Drawing"; `easycadcam` adds "Mechdraw"), and every
  such word, so the button is as wide for each.

## #j80: Tutorials (#j73, the user's answer)

* `narration` and `tutorial_mouse` move as they are: they import
  nothing of the outline editor.
* `tutorial` and `recorder` split: `Tutorial` and `Recorder` base
  classes in the GUI (steps, captions, [Backward]/[Forward]/[Pause],
  the drawn pointer, speech), with `target(step) -> QPoint` and
  `apply(step)` as the methods a subclass gives; `OutlineTutorial`
  and `OutlineRecorder` in easycadcam, and later the assembly
  editor's.
