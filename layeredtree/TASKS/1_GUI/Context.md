# LLM Agent Context Log

Squeezed 2026-12-08 16:55 (thirteenth time): decisions in force and
where things are.  The file before this squeeze, with the round
Schemas, Filters and Views #S1-#S8 built step by step (what each
step made, its tests), is `hg cat -r 0b23cc556308
TASKS/6_GUI/Context.md`; before that `40a3fde13bd7` (the views round
#S1-#S9), `72f227486a29` (#j90-#j95), `800c17e444c5` (the split's
#S5-#S8), `d4c1b3d5ce11`, and `git show
9b863cc:TASKS/6_GUI/Context.md` (#c02-#c36), `a36a795`, `72b4ab2`,
`c6ed5a6` (#g55).  Issue numbers are sticky (code comments cite them;
after #j99 comes #k01); the next is in `TASKS/Issue_Counter.md`.
Steps are #Sn, new each round.

## Where It Stands (2026-12-08 16:55; resume here after `/clear`)

* 2026-12-09 13:53-14:04, the words (#m13-#m17): a tool is the
  physical tool, a tool kind its outline.  Views Tools (Show tools,
  Hide Bookkeeping), Tool Kinds (Show tool kinds), Tool Kinds and
  Tools; Instances and Tools and Instances gone.  Filters Show tools
  (attributes `tool`/`tooling`, lifts `instances/`), Show tool kinds
  (`tool_kind`/`tooling_kind`).  Schema labels "tool kind(s)",
  "tooling kind(s)", "tool kind outline/assembly"; internal types
  (`families`, `family`, `template`, `instance`) and `instances/` on
  disk unchanged (#m16).  A saved layout on a gone view opens Tidy.
  Suites: 115, 628, Qt 702 with only `test_new_note_shown`.

* 2026-12-09 13:17-13:35, #S1-#S3 (#m06-#m11; undoes #j54's
  Layers holding the layers' content): the top sections are
  Views, a line, `Layers (N of M enabled)` (closed at first; a row
  per layer with its box, path `/(layers)/NAME`, nothing under it;
  `tree.switches_node()`), a line, `Tree (root) (M modified; V
  visible; T total)` (`tree_node()`, `tree_label()`,
  `tree_total()`; the enabled layers only, each its own child, no
  boxes; V recounted by `TreeView.count_tree()` on fill, open and
  close, 0 when closed), a line, Designs.  #m10: [Add Source] stays
  on the top line (the user).  #m12/#S4 deferred: Designs as a
  view, once designs live in the tree.  Tests: `test_top_sections`,
  `test_top_level.test_switches_and_counts` (mutation-checked),
  `unwrapped()` reads Tree.  Suites: 115, 628, Qt 702 with only
  `test_new_note_shown`.

* 2026-12-09 11:25-11:40, the download from GitHub (`easycadcam`'s
  #n01-#n06): the repository is `waynegramlich/easycadcam` (renamed
  by Claude with the user's permission; the old URL redirects; remote
  `github` repointed; 79 files' URLs).  `README.md` and
  `guide/downloading.md` rewritten (Claude's drafts, marked: Python
  3.13+, git, `git clone`, `python3 -m easycadcam`, ~250 MB on the
  first start, `git pull`).  `requires-python = ">=3.13"`.  Suites
  on 3.13: all pass but `test_new_note_shown`; `test_pyproject`
  skips without setuptools.  Next: a fresh clone from GitHub run
  as the page says, on an empty home.

* 2026-12-09 10:44-11:03, round #S1-#S5 (targeted tests per step,
  full suites once at the end; the user's rule for test runs):
  #S1 #k78 `0ef8b2f` (`APP` from the identity in every written or
  shown name; `test_app_name`); #S2 #k79 `f512678`
  (`LAYEREDTREE_APP` gone: `python3 -m easycadcam check_layers |
  docs_html | doc_check | drive ...`, `layeredtree/commands.py`);
  #S3 #k76 `0b13357` (stub `the_tree.md` gone, `test_page_titles`);
  #S4 #j72/#j68 `47f415a` (search steps in the Preview, no tabs;
  `test_no_trail_of_tabs` passes).  Suites: `layeredtree` fast
  115 OK, `easycadcam` fast 627 OK, Qt 701, only
  `test_new_note_shown` (order dependent) failing.
* Open: #k75 "(2 new)" on every example item, not reproduced on a
  scratch home (Claude: likely the hidden `README.md` and
  `README.html` carried by #j14; asked whether View Everything
  clears it).  #k48 (the user): Important always shown, no switch;
  Claude proposed the Other count as a mark "Other issues" (on at
  first), `!` only with Important.  Agreed (the user, 2026-12-09):
  #k48 as proposed; #m04 the "Always show Important issues" switch
  goes, always true; #m05 no `!` for a node with only Other issues.
  A coding step for later (~30 min): the Important count always in
  the label, Other as the "Other issues" mark, the switch removed
  (its MCP call `important_switch` too), tests first.

* 2026-12-09 10:27-10:40: #l15 done (`.mcp.json` server and
  `step-worker` named `easycadcam`, `463a797`).  #l14 / #m01-#m02:
  the tests live in the packages: `easycadcam/tests/` (all but the
  19 fast files that need nothing of `easycadcam`) and
  `layeredtree/tests/fast/` (run under `layeredtree.example`'s
  identity; `test_doc_browser` needs `easycadcam`'s shops, so it
  stayed there).  `python3 -m unittest PART.tests.GROUP.test_NAME`.
  Tests that find the checkout use `parents[3]`.  #m03: #k81
  deferred.  Suites: `layeredtree` fast 111 OK, `easycadcam` fast
  625 OK, Qt 701 with the two known failures.  #j96 done
  (`explicit-override` in `R.pcr`, `aicontexts` `2043634`,
  `7c924e4`).  #k72a: Hide Bookkeeping stays at the end of Tools and
  Instances, and Instances.  Asked: #k48 (Claude: (a) the issue
  summary stays special).

* 2026-12-09 10:10 (#A1-#A3): the tasks split by the Split Project
  Rules (`R.spr`, from `aicontexts`'s `rule_sources/`, `831de82`
  there): `layeredtree/TASKS/` (this task `T.g`, `T.gc`, `T.tawg`,
  `T.tl2`, `T.mi`, `T.d`; empty `ISSUES/`) and `easycadcam/TASKS/`
  (the rest, `T.oe`, `T.tfo`, `T.sa` moved out of `T.g`; the three
  closed issues).  Tags kept; numbers changed (`T.g~1`).  Run `aic`
  from inside the part's directory.  Counters: this side #m01,
  `easycadcam` #n01; #l38 was the last shared number.  Next: #l15
  (`.mcp.json`, `step-worker` named `easycadcam`), then #l14
  (#k80, #k81).

* Resume here (2026-12-08 night): the split's plan, in "Left Before
  the Split" below: #k86 (tutorials, #k86a recommended) before the
  split; #k87/#k88/#k92 the move and rename to `ezcadcam` (Claude:
  before #k86); #k89-#k98 installing with uv, for the user to think
  over.  The GUI may still be running on port 8766.
* Tour of 2026-12-08 19:00 (the user: "really good", rough edges to
  smooth): #k77 done (19:08-19:35): the views under Views are radio
  buttons (`views.show_box()`, `draw_radio()`, `RADIO_ROLE`; the
  ring drawn in the text colour, Qt's own was invisible in the dark
  theme); the active view takes no click, its tip says so
  (`ACTIVE_VIEW_TIP`); filters, marks and the Important switch stay
  check boxes.  Test `test_views_gui.test_views_are_radio`
  (mutation-checked).  Found, not yet looked into: #k74 the user's
  `test` shop reads "(directory)"/"(file)" with no `SCHEMA.toml`
  (#k70); #k75 every example shop file "(2 new)", counted twice?;
  #k76 `gui_guide` lists "The Tree" twice.
* Next: the user's GUI tour of the round Schemas, Filters and Views
  (#k73), then the user's answers to #k69-#k72.  Start it with
  `LAYEREDTREE_APP=easycadcam python3 -m
  layeredtree.exposed.client start --gui --shown`; try the Views
  section, Shopping, a filter dragged and unticked, [Copy to Mine],
  the Small End Mills mark, a search hitting a hidden node.
* Asked, not answered: #k69 overriding a shipped view in place after
  asking (not built; [Edit] stays greyed); #k49 hits in hidden nodes
  shown instead of counted; #k70 the user's `~/easycadcam/shops/test/`
  needs `tools/` and `tooling/` `SCHEMA.toml` copied from the example
  shop (the permission checker refused Claude's `cp`); #k71 the
  proposed Views text, a comment at the end of
  `layeredtree/guide/tree.md`; #k72 Tools and Instances and
  Instances end with Hide Bookkeeping (Claude's addition).
* The round, built 2026-12-08 15:50-16:50 (design: `Details.md`
  "Schemas, Filters and Views"; the session id was in
  `CLAUDE_SESSION.id`, ignored by both repositories, #k68):
  * Schemas: `schema.Facts.attributes` (additive from every matching
    rule, deeper schemas, the directory's own; each once);
    `own_attributes()` reads an item's `attributes` (format "1.1",
    `formats.CURRENT` now 1.1); `Application.attributes(path)`; the
    shop reader's `attributes` field (form `names`, not in `PLAIN`).
    The example shop's `tools/`, `tooling/` schemas give `tool`
    (outlines, assemblies) and `instance` (+ `cutter`).  `NodeType`,
    `guessed_type()`, `node_types()` gone (#k62);
    `shop_checks.no_schema()` reports a shop's `tools/`/`tooling/`
    with no `SCHEMA.toml`.
  * `layeredtree/filters.py` (no Qt): `Filter` (verb Show, Hide,
    Keep; `attribute`, `type`, `role`, `glob`, `state`, `section`, a
    name or list each; `where`; `lift`), `View`, `Mark`, `Catalog`,
    `read_catalog()` (package `layers/{views,filters,marks}/`, then
    `~/easycadcam/KIND/`, same name wins), `apply()` -> `Filtered`
    (`fates`, `reasons`, `hidden_by`, `marks_to`, `used`,
    `revealed_only`), `looks()`, `hidden_sections()`,
    `idle_filters()`, `copy_problem()`, `copy_to_mine()`,
    `page_locks` for shipped pages.  A filter picks a node with all
    under it; the last to speak decides; no Show: all starts shown;
    framework shown, lifted by `lift`; an emptied directory hidden
    unless a Show picked it.
  * GUI: "Views (NAME)" (`tree.Box`, `views_node()`,
    `filter_node()`): views (one click chooses), the active one's
    filters (boxes; drag onto another runs it before; "(picks
    nothing here)"), Marks, "Always show Important issues".  `Window`:
    `catalog`, `view`, `view_orders`, `filters_off`, `marks_on`,
    `show_important`, `reasons` (tooltips), `use_catalog()`,
    `choose_view()`, `switch_filter()`, `rank_filter()`,
    `switch_mark()`, `switch_important()`, `copy_to_mine()`,
    `restore_views()` (an old layout: Tidy).  Panel [Copy to Mine]
    with its name.  MCP `views`, `view_choose`, `filter_switch`,
    `filter_rank`, `mark_switch`, `important_switch`,
    `copy_to_mine`.  GUI recordings format 2 (#k65).
  * Tests: `tests/fast/test_filters.py`, `tests/qt/test_views_gui.py`
    and additions in `test_schema`, `test_shop_schemas`,
    `test_shops`, `test_layer_checks`, `test_page_locks`; all new
    tests mutation-checked.
* Suites (2026-12-08 16:41-16:50): fast 734, Qt 700; only the known
  `test_no_trail_of_tabs` (#j72) and `test_new_note_shown` (order
  dependent) fail.  Run with no-op stand-ins (`emacs`, `emacsclient`,
  `konsole`, `xdg-open`, `firefox`, `vim`, ...) first on `PATH` (a
  scratchpad `fakebin/`, made again when gone); tell the user
  whenever suites start; don't edit while they run.
* Open, asked: #k48 the issue summary mark stays special;
  #k10-#k13; #k08 (role words
  answer part); #j96 the mypy line in the Python Coding Rules.
* Open for the user: #j89 (the `App`/`Panel` redesign); #j85/#j76
  (`easycadcam` subcommands so `LAYEREDTREE_APP` goes).
* The user (#0, 2026-12-08): every bug found gets one or more tests
  that reproduce it first (run alone, seen failing), then the fix.
* Driving the GUI: `LAYEREDTREE_APP=easycadcam python3 -m
  layeredtree.exposed.client [--port 8766] start --gui
  --shown`; `call tab_picture node="(tree)"` saves a PNG to
  `~/.easycadcam/screenshots/`; `call tree` dumps the rows' text.
* Older, still open: #h19 a stray `ValueError` (`relative_to`) from
  `copying.item_state()`; #h20/#j72 search steps leave tabs; #h22 the
  GUI records itself (`/tmp/easycadcam_*.rec`); #715 machine panel
  timer tracebacks; #j87 one Qt segmentation fault, not reproduced;
  #b80, #b48, #b47; tour items never tried (#b56, #b59, #c19-#c28,
  #b94, #972).
* Pre-existing checker findings, left: `layeredtree/exposed/
  steps.py:487` too-many-locals, `gui/page_edit.py` too-many-
  statements, `gui/window.py` `run()` too-many-branches, two
  duplicate-code pairs (#b80).

## The Tree and the Preview (#i78, 2026-12-06; replaces #g88)

* Hovering does nothing (the hover [Preview] region of #g88 was
  annoying and went, `913b35d`).  "Preview ☐" on the tree's line:
  ticked, a preview tab is glued right of the tree tab, and a tree
  click shows the node there, opening no tab of its own; unticked,
  a click opens the node's own tab right of the tree tab, or focuses
  the one it has (#g88q, #h18).  The click is recorded as `select`.
* It shows the node's `README.md`, else its own file's text (#j59),
  else "No documentation present"; issues above (#i09).
* The tree tab is glued far left (#g88n, #g88t).
* A tab has two states, closed and open; focused is an open tab's
  colour (#S5).
* Code: `layeredtree/gui/tree_preview.py` (`TreePreview`,
  `show_node()`, `file_text()`); `gui/window.py` (`tree_clicked()`,
  `preview_click()`, `preview_toggle()`); `tabs.PREVIEW`.  Tests:
  `tests/qt/test_tree_preview.py`.

## How Claude Works Here (the user, 2026-12-01)

* Estimates (the user, 2026-12-09: "horribly off"): Claude's were 5
  to 50 times too high all day.  Measured that day: a rename or
  data-only change ~5 min; a small feature with tests 10-20 min; the
  full suites ~9 min on top (fast ~1 min, Qt ~7.5 min).  Estimate
  from these, not from older notes' guesses.
* Test runs (the user, 2026-12-09): targeted tests per step, the
  full suites once at the end of a round; print RUNNING TEST SUITES
  while they run, so other issues can be taken up meanwhile.

* No memory files of Claude's own: a lasting rule is proposed for
  `aicontexts` or an existing `Context.md`.
* No yes/no questions and no question dialogs: ask in the text,
  with the real range of answers, numbered.
* #0: EVERY GUI action gets an MCP call, built with it;
  `tests/qt/test_mcp_audit.py` fails on a shown button with no
  route.
* Timed chunks (`date`), `hg` checkpoints often, test suites, and
  new tests mutation-checked (break a scratch copy, see it fail).
* #Sn steps and fixing failing tests always come first (the user,
  2026-12-07); discussion waits for a pause while suites run, and
  the user is told whenever the suites are started.
* No test puts a window on the user's screen (#j92, 2026-12-07):
  `layeredtree/launches.py` blocks the page editor, Emacs,
  `emacsclient` and the browser in tests (`tests/__init__.py`) and
  `--headless` runs; a test of a launch mocks `subprocess.Popen` or
  `run` itself.  A mutation check that breaks code guarding a side
  effect runs only with the side effect mocked, its restore in a
  shell `trap` (an interrupted check left the guard broken, and a
  test started `konsole -e vim`).

## Decisions in Force

* Qt (PySide6 from `packages.require`), Linux (Wayland) and Windows,
  no macOS.  `python3 -m easycadcam.run`; `--mcp PORT [--wait]` opens
  the port before Qt (`early.py`, `start(home, shop)`).
* Never crash a machine: nothing closes while a machine runs; a
  window holding a running machine refuses to close; modes only for
  real-world states, always visible.
* Design rules (`Details.md`): modeless; no [Save] (every change
  written at once); one Undo for the whole GUI ([Undo] [Redo] on the
  top line, MCP changes marked "(MCP)"); the tree shows real things;
  a refused action is greyed where it is, saying why.
* Shop data: the user's directories under version control, one item
  a directory with its `.toml` (`T.d~8` The Layout); `shops.KINDS`
  the schema; `~/.easycadcam/` a cache.  Every shop a root under
  "Shops" (own, followed sources, the library read only); copying by
  drag or [Copy to ▸], all or nothing, origins in `_copies.toml`.
* Older decisions (run flags, the command port, controllers as
  templates, sketch letters, the machine panel, LinuxCNC 2.9's
  modes, History) are in `git show a36a795:TASKS/6_GUI/Context.md`.

## The Split (decided 2026-12-07, #j26-#j39; done #S1-#S9)

* easycadcam is two projects: CAD/CAM and a generic layered tree GUI,
  `layeredtree` (PyPI `layeredtree`), developed in
  parallel; a GUI feature CAD/CAM needs goes on the GUI's list at
  high priority (#j27).  When an interface changes, CAD/CAM work
  pauses (#j32).  The outline editor stays CAD/CAM (#j29); tasks
  stay unified until the repositories split (#j30); the GUI has its
  own example tree and tests (#j31).
* `layeredtree/` beside `easycadcam/` (`pyproject.toml` ships
  both).  `identity.py`: `Identity` (name, guide, project,
  pins_file, version, main_module, shipped layers, documents,
  application "MODULE:CLASS", filters, library), `use()`,
  `current()`; `easycadcam/__init__.py` calls `use()` before any GUI
  module loads; `tests/__init__.py` imports `easycadcam` first.
* `application.py`: `Application`, the hooks with generic defaults
  (files and nodes: `root_file`, `read_only`, `node_types`,
  `node_type(path, siblings)`, `item_of`, `file_node`,
  `about_directory`, `directory_text`, `page_state`, `page_text`,
  `regenerated`; checks and copies: `checks`, `copy_brings`,
  `copy_problem`, `can_copy`, `copy_ignores`; the GUI: `make_panel`,
  `panel_made`, `closing`, `open_dialog`, `make_page`,
  `play_tutorial`, `exposed_modules`, `machine_name`, `keep_shown`,
  `units`, `use_library`, `default_settings`).  easycadcam's is
  `easycadcam/program/application.py` `EasycadcamApplication`, with
  `gui/tree_looks.py`, `shop_panel.py` (`ShopPanel`), `shop_app.py`
  (`ShopApp(App)`), `shop_dialogs.py`, `shop_exposed.py`,
  `catalog_windows.py`, `tutorial.py` (`OutlineTutorial`),
  `recorder.py` (`OutlineRecorder`).
* Split modules: `page_states` from `doc_pages`, `copies` from
  `copying`, `gui.controls` from `gui.machines`, `gui.node_pages` and
  `gui.drags` from `views`; tutorial bases `gui.tutorial.Tutorial`
  and `gui.recorder.Recorder` (#j80, by the code's real seams).
* The GUI's own example: `layeredtree/example/`
  (`ExampleApplication`, `tree.toml`, `tree/`, `guide/`; `python3 -m
  layeredtree.example [--headless | --check]`), tested by
  `tests/qt/test_example_tree.py`.  The GUI's own pages:
  `layeredtree/guide/` (`GUIDE`), shipped as the `gui_guide`
  pages layer.
* `tests/fast/test_split_boundary.py`: no import of `easycadcam` in
  `layeredtree`; `GUI_MODULES` and `ALLOWED` are empty and stay
  so.  `importlib` imports are not seen.
* A moved module run alone: `LAYEREDTREE_APP=easycadcam python3
  -m layeredtree....` (#j76, temporary, #j85).  The `pre-commit`
  hook runs `layeredtree.docs_html` that way.
* Moving modules: an `ast` rewrite of every import (relative,
  absolute, split when mixed), then dotted and path names as text;
  ruff `--add-noqa` for `E402`; scratchpad helpers were
  `move_modules.py`, `order_imports.py`, `repoint.py` (gone with the
  scratchpad; the old notes describe them).

### Left Before the Split (assessed 2026-12-08, #k78-#k83)

The code boundary holds (`test_split_boundary`); what is left, in the
recommended order (estimates ~1.5-3 days in all):

* #k82 (optional, first): #j89, the `App`/`Panel` redesign, and any
  hook to reshape, before the interface spans two repositories.
* #k78 ~20 user-visible "easycadcam" strings in `layeredtree`
  (window title `gui/app.py`, recording names `gui_recorder.py`, tab
  MIME `tab_bar.py`, KWin plugin `emacs_link.py`, MCP descriptions
  `exposed/server.py`, `client.py`, "written by" headers in
  `settings.py`, `seen.py`, `history.py`, `formats.py`, guide pages)
  taken from the identity; 1-2 hours.
* #k79 `LAYEREDTREE_APP` goes (#j85, #j76): easycadcam's own
  subcommands; half a day.
* #k80 the tests sorted: `tests/__init__.py` imports `easycadcam`,
  54 of 73 Qt test files use its shop fixtures (`qt_app`); GUI-only
  ones move and run on the example tree; about a day.
* #k81 a second `pyproject.toml` (`layeredtree`: version, pins,
  `docs_html` hook); easycadcam depends on it; 2-3 hours.
* Tutorials (#k84-#k86, asked 2026-12-08): the generic halves are
  in `layeredtree` (`gui/tutorial.py` `Tutorial`,
  `gui/recorder.py` `Recorder`, `narration.py`, `tutorial_mouse.py`,
  `exposed/steps.py`), easycadcam's outline editor subclasses them
  (`OutlineTutorial`, `OutlineRecorder`).  #k84 each base has one
  subclass, and every test of them (`test_play_tutorial`,
  `test_steps`) goes through easycadcam's outline editor: untested as
  a framework.  #k85 the base is one `QGraphicsView`'s tutorial, not
  `T.tawg~6.12`'s whole-GUI one; the whole GUI's own recordings
  (`gui_recorder.py`, `recorded_actions.py`, MCP `replay`) are a
  second system.  #k86 which one the GUI package ships.
* Decided (the user, 2026-12-08): #k86 before the split.  #k83 by a
  GitHub clone, so both share history up to the split (replaces
  `git filter-repo`).  #k87 a `cadcam/` directory gathering what
  goes to the CAD/CAM repository; its form and its order against
  #k86 asked (#k88).
* The user's install strategy (2026-12-08, for #k88): `ezcadcam`
  (easier to type than easycadcam) comes from PyPI, starts, and
  downloads what it needs as needed (`layeredtree`, LinuxCNC,
  packages) with pip; uv is not ubiquitous enough.  Claude's
  comments #k89-#k92 (the bootstrap without pip, declared vs.
  fetched, development checkouts, the rename); `ezcadcam`,
  `layeredtree` and `easycadcam` all free on PyPI that day.
* #k89 (the user): install by uv's one-line installer, not our own
  bootstrap.  #k90 mixed feelings about `pyproject.toml`.  Claude
  read uv's install pages (2026-12-08) and proposed #k93-#k98; the
  user is to think it over (2026-12-08 night), nothing decided:
  * uv's facts: `curl -LsSf https://astral.sh/uv/install.sh | sh`
    (or `wget -qO- ...`); Windows `powershell -ExecutionPolicy ByPass
    -c "irm https://astral.sh/uv/install.ps1 | iex"`, or `winget
    install --id=astral-sh.uv -e`.  No root; `~/.local/bin`, PATH
    added to the shell profile (`UV_NO_MODIFY_PATH=1` stops it).  uv
    downloads its own Python when none fits; tools in
    `~/.local/share/uv/tools/`, one environment each; `uvx PKG` runs
    without installing; `uv tool upgrade PKG`.  Not in apt or snap.
  * #k93 install is two lines: uv's installer, then `uv tool install
    ezcadcam` (`uvx ezcadcam` to try).
  * #k94 `pyproject.toml` only facts (name, version,
    `requires-python`, dependencies such as `layeredtree`,
    `PySide6-Essentials`); perhaps hard dependencies there only,
    `pins.toml` only the optional fetched parts.  Asked: what the
    user's mixed feelings are about.
  * #k95 `packages.require()` uses `uv pip install --target` when uv
    is there, the pip-wheel route as the fallback; optional parts
    (pdfplumber, faster-whisper) still fetched on first use.
  * #k96 (answers #k91) development: `uv tool install --editable
    ./ezcadcam --with-editable ../layeredtree` runs both
    checkouts, nothing from PyPI by accident.
  * #k97 no apt or snap package for uv; its installer replaces that.
  * #k98 LinuxCNC is no Python package (a Debian Trixie
    `distrobox`); its "download as needed" is a separate design.
* 2026-12-09 (the user, #k86 relaxed): one GitHub repository, two
  local clones; top directories `layered_trees/` (the GUI) and
  `cad_cam/` (names may change); the code moves into one or the
  other.  CAD/CAM is developed in one clone; an interface change
  pauses it (pushed), and the GUI clone edits both and commits
  atomically.  Claude's comments #k99, #l01-#l05 (import paths,
  `hg` per clone, a guard hook, tests and tasks, PyPI) asked.
* 2026-12-09 (the user): the GUI directory is `tree_layers/`
  (not `layered_trees/`).  #k99: `tree_layers` and `cad_cam` are
  each a package (directory = package, so `python3 -m cad_cam`
  from the top needs no path setting); `cad_cam` imports
  `tree_layers`; both possibly on PyPI (`tree-layers`,
  `cad-cam`, `ezcadcam` free 2026-12-09).  uv is deferred, not
  a dependency; the split works with any installer.
* 2026-12-09: #l06 done, `overlay_tree_gui` -> `layeredtree`
  (`LAYEREDTREE_APP`); suites: fast 734 OK, Qt 701 with only the
  two known failures.  #l08: `easycadcam` -> `easycadcam` next
  (#S2), home directories moved once on first start (#l09);
  GitHub URLs and `scraftcnc`/`scraftpybind` stay; the GitHub
  rename will probably come with a `git clone` (#S3, #l10).  The
  checkout becomes `projects/layeredtree/` (the user): sessions
  and memory are filed by path (#l11); no tracked code holds the
  path (#l12); `.claude/` permissions may need redoing (#l13).
* 2026-12-09 08:57-09:10: #S2-#S5 done.  `scraftcam` ->
  `easycadcam` (`EasycadcamApplication`, `EASYCADCAM_LINUXCNC`,
  `EASYCADCAM_SOLIDCRAFT`, `LAYEREDTREE_APP=easycadcam`); kept:
  the GitHub URLs' repository name, `Details.md`/`Summary.md`,
  `.mcp.json`, `.claude/`.  #S4: `identity.old_name` is
  `scraftcam`; `home.move_old_directories()` (run on import)
  moves `~/.OLD/` and `~/OLD/` once and `rewrite_paths()` fixes
  the cache's settings and layouts; tests in `test_home`
  (mutation-checked).  The user's real directories moved
  09:00.  A text rename inside a generated table of contents
  breaks its fingerprint (`doc_contents.fingerprint()`):
  recompute it.  Suites: fast 736, Qt 701, only the two known
  Qt failures.  The checkout is `projects/layeredtree/`.
* #k83 the repository split: `git filter-repo`, `TASKS/` divided
  (#j30), CI for both; half a day.

## Tabs Simplified (the user, 2026-12-04 night, #g34-#g43)

Replaces the closed tabs' strips below (#c06a-#c16) and the tree's
green band.  Built 2026-12-04/05 (the build log in the older file).

* A closed tab owns nothing below the bar: no stripe, block, slider
  or band.  An open tab spans its content; closed tabs sit between
  at their least width, hanging over the border of their open
  neighbours (#g42, as the stripes' tabs did); the tabs fill the bar.
* The leftmost open content reaches the window's left side, the
  rightmost its right; a window's first layout splits the gaps
  between open tabs in half.
* Borders are the user's: dragged, kept (#g34b).  Opening or closing
  a tab changes only its neighbours (#g39): a closing tab's width to
  its open neighbours, half each (#c32a); an opening tab takes a
  third of its two neighbours' combined width, or half of one at an
  end (#g41).  A window resize scales every content in proportion,
  never below its tab's least width (#g40a).  May later become
  "keep the proportions"; the user will see how it works.
* Always one tab open (#g36, #g43): closing the last open tab other
  than the tree opens the tree's eye; the tree's eye is greyed while
  it is the only one open.  The tree tab follows every rule (#g37).
* A tab dropped on a lone tab goes before or after it, by the nearer
  end (#g38).
* #S5 decided (#g47-#g54): the eye goes.  A tab's colour is its
  state: closed light red, open light yellow, open and focused
  moderate green.  A click on a tab: closed -> open and focused;
  open -> focused; focused -> closed.  A refused click (a running
  machine, the last open tab) shows a "not allowed" pointer and why
  (#g48).  Drags as now (#g49).  (Preview tabs are gone, #g88.)  The
  tree tab follows the
  colours, special by a dark blue outline and a bold "TREE", the
  tree light blue while open (#g52, #g54a).  `tab_eye` (MCP) goes,
  `tab_name` clicks (#g51).
## Tabs Like a Browser

* Each window: top line [Stop All], [Undo] [Redo], the message,
  [Exit]; the tab bar; the regions side by side in the splitter.
  Tab i sits over region i (#b70); the order is the user's (#b66).
* A tab: yellow drag circle (click toggles selection, several at
  once in one window; a running machine's is red and refuses,
  #c19-#c28), eye, name, X (none on the tree tab).  A press in a
  pane focuses its tab (#b57).  Inner tabs are flat words (#b15).
* Widths: a tab's least width is circle, eye, three letters, "...",
  X (#b64); an open view is never narrower than its tab (#c36); the
  window refuses to shrink below the sum, widens only as an action
  needs, and is never shrunk or moved by the program (#b74-#b79).
* Closed tabs (#c06a-#c16): a closed tab between open views is a
  stripe (one slider between them, #c15a); otherwise a block showing
  its name; the tree's closed tab a green band.  Handles only where
  they move (#b86).
* #b08: an item has at most one tab, in one window; a tree click
  opens its tab right of the tree tab (#g88q) or focuses its tab.  Drags
  along the bar reorder (yellow marker), onto another bar, onto the
  desktop for a new window; a drop over a window lands on its bar
  (#c29a); eyes are copied with the tab (#c33).  [Undo] covers tabs
  and windows (#b54).  Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+W.
* Layout (version 3) restored read only, machines never started.

## Where Things Are

* `layeredtree/tabs.py` (the rules, no Qt); `gui/tab_bar.py`
  (`TabBar`, `DragCircle`, drags); `gui/window.py`
  (`Window`: regions, strips, handles, drags, `recorded()`);
  `gui/views.py` (`Panel` with [Page]/[Edit], `TreeView`,
  `GripHandle`); `gui/measure.py` (tabs against regions);
  `gui/gui_recorder.py` and `gui/recorded_actions.py` (recordings).
* MCP (`gui/window_exposed.py`): `tabs`, `tab_*`, `node_to_*`,
  `handle_drag`, `stripe_drag`, `window_resize`, `window_close`,
  `tab_view`, `tab_picture`, `tab_regions`, `recording_file`,
  `replay`, `select`, `tree`, `panel_*`, `form*`, `doc_page`,
  `shop_layout`, and more.
* Tests: `tests/qt/test_tab_bar.py`, `test_tabs_random_gui.py`,
  `test_tab_looks.py`, `test_gui_window.py`, `test_window_exposed.py`,
  `test_mcp_audit.py`, `test_recorded_actions.py`;
  `tests/fast/test_tabs.py`, `test_tabs_random.py`.  Tests never
  change the application's theme.

