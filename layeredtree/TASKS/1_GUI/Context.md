# LLM Agent Context Log

Squeezed 2026-12-09 14:30 (fourteenth time): decisions in force and
where things are.  The file before this squeeze, with the day's
renames, the split of the tasks and tests, and every round logged, is
`hg cat -r 980c92a06ce4 layeredtree/TASKS/1_GUI/Context.md`; before
that `0b23cc556308` (`TASKS/6_GUI/Context.md`: Schemas, Filters and
Views built), `40a3fde13bd7`, `72f227486a29`, `800c17e444c5`,
`d4c1b3d5ce11`, and `git show 9b863cc:TASKS/6_GUI/Context.md`,
`a36a795`, `72b4ab2`, `c6ed5a6`.  Issue numbers: this side's counter
is `layeredtree/TASKS/Issue_Counter.md` (#m, #o, ...);
`easycadcam`'s has its own (#n, #p, ...); #l37 and below were
shared.  Steps are #Sn, new each round.

## Resume Here (2026-12-09 15:35, after the user's `/clear`)

* Everything is committed and pushed; no GUI runs.  The user's last
  look (14:20): "That was perfect."
* Open, for the user to choose next:
  * #k75: "(2 new)" on every example item, not reproduced on a
    scratch home; likely the hidden `README.md` and `README.html`
    carried to their item (#j14).  Asked: does View Everything
    clear it?
  * #k48 (agreed, a coding step for later, ~15 min): the Important
    issue count always in a node's label, no switch; the Other count
    a mark "Other issues" (on at first); the "Always show Important
    issues" switch and MCP `important_switch` removed, always true
    (#m04); no `!` for a node with only Other issues (#m05).
  * #S4/#m12: Designs as a view, once designs live in the tree
    (where: undecided).
  * #k69 overriding a shipped view in place after asking; #k49 hits
    in hidden nodes shown, not counted; #k70 the user's `test` shop
    lacks `tools/`, `tooling/` `SCHEMA.toml`; #k71 the Views text
    proposed in `layeredtree/guide/tree.md`.
  * #k73 the user's tour of Schemas, Filters and Views (partly done
    2026-12-09: "basically works").
  * #k82/#j89 the `App`/`Panel` redesign (the user's to decide);
    #k81 a second `pyproject.toml` (deferred: no PyPI for now).
  * The second clone (one per side, the Split Project Rules), when
    the user wants it.
* Older, still open: #h19 a stray `ValueError` from
  `copying.item_state()`; #h22 the GUI records itself
  (`/tmp/easycadcam_*.rec`); #715 machine panel timer tracebacks;
  #j87 one Qt segmentation fault; #j67 the GUI exiting unseen;
  `test_note_bar.test_new_note_shown` fails only in the whole Qt
  suite (order dependent).

## Two Clones (2026-12-09 15:00, #m23-#m30)

* `.clone.toml` at a clone's top (not in git): `side`, `port`,
  `state` (`layeredtree/clone.py`).  With it the GUI keeps settings,
  layouts, Undo, `drive/`, recordings, screenshots in the clone's
  `.state/` (`home.STATE_DIRECTORY`); packages, models and the
  user's `~/easycadcam/` stay shared (#m26); `drive` defaults to the
  clone's port.  This clone: `layeredtree`, 8766 (its state copied
  from `~/.easycadcam/`); `~/public_html/projects/easycadcam/`:
  `easycadcam`, 8767.
* `git_hooks/side_guard.sh` (run by `pre-commit`): the `easycadcam`
  clone changes only `easycadcam/`; the `layeredtree` clone anything
  but `easycadcam/`, unless `BOTH=1 git commit` (an interface
  change).  `git_hooks/setup_clone.sh SIDE PORT` sets a clone up.
* `easycadcam.py` and `layeredtree.py` at the top (shebang, execute
  bit) both start `easycadcam`.  Tests `test_clone`,
  `test_side_guard`, `test_commands.test_launchers`.
* Found the same day: `settings.copies_home()` and
  `shops_directory()` took a clone's `.state/settings.toml` for
  `HOME/.NAME/settings.toml` and gave the clone's own `easycadcam/`
  package as the user's trees; the checker wrote issue trees there
  and `a5b76f1` committed 67 files.  Fixed in `ced773d`
  (`CopiesHomeTest`); removed from the `easycadcam` clone,
  `f6c5c58`.  Check after any change to homes: both GUIs at once,
  then `git status` clean in both clones.
* The `easycadcam` clone: `~/public_html/projects/easycadcam/`
  (remote `github`, as the user's `remote.pushDefault` wants;
  `setup_clone.sh` renames `origin`); its first `hg` checkpoint is
  the whole repository (17 MB, intended).  Start Claude at its top.
  The user (15:30): "Everything works."

## The Day of 2026-12-09 (what changed; details in `980c92a06ce4`)

* Renames: `overlay_tree_gui` -> `layeredtree` (`fa506fa`);
  `scraftcam` -> `easycadcam` (`94cd8b0`; `~/.scraftcam/`,
  `~/scraftcam/` moved once by `home.move_old_directories()`, the
  old name in `identity.old_name`); the checkout is
  `projects/layeredtree/`; the GitHub repository is
  `waynegramlich/easycadcam` (renamed by Claude with the user's
  permission; the old URL redirects).
* The Split Project Rules (`R.spr`, from `aicontexts`'s
  `rule_sources/`): each part keeps its `TASKS/` and `ISSUES/`
  inside its directory; `aic` runs from there; `CLAUDE.md` includes
  both `Startup.md`.  `aic park`/`unpark` (suspend Open tasks around
  each commit) was proposed and approved as #S1, then dropped by
  Claude without asking when #l25 (separate collections) was chosen;
  the user confirmed (14:25) that the separate `TASKS/` make it
  unnecessary and `aicontexts` is not modified (#m20-#m22 closed).
* Tests live in the packages: `layeredtree/tests/fast/` (run under
  `layeredtree.example`'s identity) and `easycadcam/tests/`;
  `python3 -m unittest PART.tests.GROUP.test_NAME`.  The two sides
  can not share a process (each names its own application).
* `LAYEREDTREE_APP` is gone: `python3 -m easycadcam check_layers |
  docs_html | doc_check | drive ...` (`layeredtree/commands.py`).
* Every name the GUI writes or shows comes from the identity (`APP`
  per module; `test_app_name` fails on a string naming
  `easycadcam` in `layeredtree`'s code).
* Search: [Next]/[Prev] tick Preview and step in it, no tabs (#j72).
* Top sections (#m06-#m11, undoing #j54): Views; `Layers (N of M
  enabled)` (closed at first, a row per layer with its box,
  `/(layers)/NAME`, no content; [Add Source] stays on the top line);
  `Tree (root) (M modified; V visible; T total)` (the enabled
  layers, each its own child, no boxes; V recounted on open and
  close by `TreeView.count_tree()`); Designs.  Lines between.
* The words (#m13-#m17): a tool is the physical tool, a tool kind
  its outline.  Views Tools, Tool Kinds, Tool Kinds and Tools,
  Shopping, Tidy, Everything; filters Show tools (attributes `tool`,
  `tooling`; lifts `instances/`), Show tool kinds (`tool_kind`,
  `tooling_kind`).  Internal types (`families`, `family`,
  `template`, `instance`) and `instances/` on disk unchanged.
* Downloading from GitHub works (a fresh clone tested on an empty
  home: ~250 MB of PySide6 fetched on the first start); Python 3.13
  or later (`requires-python`); `README.md` says "work in progress"
  (the draft kept as `README.md.old`).  The top level holds only
  `easycadcam/`, `layeredtree/`, `RULES/`, `git_hooks/`, configs.
  `git_hooks/post-commit` removes `build/`, `*.egg-info/` and
  day-old `scratch/` files.

## How Claude Works Here (the user)

* Estimates (2026-12-09: "horribly off", 5-50 times too high):
  measured, a rename or data-only change ~5 min, a small feature
  with tests 10-20 min, the full suites ~9 min on top (fast ~1 min,
  Qt ~7.5 min).
* Test runs: targeted tests per step (the files using what changed,
  found by `grep`), the full suites once at the end of a round; print
  RUNNING TEST SUITES while they run, so other issues can be taken
  up; tell the user whenever suites start; don't edit while they
  run.  Suites with no-op stand-ins (`emacs`, `konsole`, `xdg-open`,
  `firefox`, `vim`, ...) first on `PATH` (a scratchpad `fakebin/`).
* Every bug found gets a test that reproduces it first (run alone,
  seen failing), then the fix; new tests mutation-checked (a scratch
  copy or a `trap` restore); a mutation of code guarding a side
  effect only with it mocked.
* No test puts a window on the user's screen (`launches.block()`);
  GUI tours on the user's screen with `python3 -m easycadcam drive
  start --gui --shown --port 8766`; `call tree` dumps the rows.
* No memory files of Claude's own: a lasting rule goes to
  `aicontexts` or a `Context.md`.  No yes/no questions or dialogs:
  numbered questions with the real range of answers.  Every GUI
  action gets an MCP call (`test_mcp_audit`).  #Sn steps and failing
  tests come first.  GUI choices are put to the user ranked by
  clarity.

## Decisions in Force

* Qt (PySide6 from `packages.require`), Linux (Wayland) and Windows,
  no macOS.  `python3 -m easycadcam`; `--mcp PORT [--wait]` opens the
  port before Qt (`early.py`).
* Never crash a machine: nothing closes while a machine runs; modes
  only for real-world states, always visible.  Modeless; no [Save];
  one Undo for the whole GUI; the tree shows real things and has no
  surprises (each state says itself); a refused action is greyed
  where it is, saying why (`Details.md` Design Rules).
* Schemas, Filters and Views as in `Details.md` (filters Show, Hide,
  Keep; a view an ordered list of filters; marks apart; shipped ones
  read only, [Copy to Mine]); built 2026-12-08, views as radio
  buttons (#k77).
* Shop data: the user's directories under version control, one item
  a directory with its `.toml`; `~/.easycadcam/` a cache,
  `~/easycadcam/` the user's trees (shops, notes, issues, views).
* The Split: `layeredtree` never imports `easycadcam`
  (`test_split_boundary`); `identity.py` (`Identity`, `use()`,
  `current()`), `application.py` (`Application`, the hooks);
  `easycadcam`'s is `easycadcam/program/application.py`
  (`EasycadcamApplication`).  The GUI's own example:
  `layeredtree/example/` (`python3 -m layeredtree.example`).  An
  interface change pauses the `easycadcam` clone (`R.spr`).

## The Tree, Tabs and Preview

* The tree tab is glued far left; "Preview ☐" on its line: ticked, a
  click shows the node in a preview tab glued right of it, no tab of
  its own; unticked, the node's own tab right of the tree tab (#i78).
  The Preview shows the node's `README.md`, else its file's text, else
  "No documentation present", issues above (`gui/tree_preview.py`).
* Tabs: a tab's colour is its state (closed light red, open light
  yellow, focused green; the tree tab outlined dark blue, bold
  "TREE"); a click opens, focuses, then closes; always one open; a
  refused click says why (#g47-#g54).  Borders are the user's; opening
  or closing changes only the neighbours; a window resize scales all
  (#g34-#g43).  An item has at most one tab, in one window; drags
  reorder, move between windows or make a window (#b08).  The full
  rules: `git show a36a795:TASKS/6_GUI/Context.md` and `980c92a06ce4`.

## Where Things Are

* `layeredtree/tabs.py` (rules, no Qt); `gui/tab_bar.py`;
  `gui/window.py` (`Window`: `viewed_roots()` makes the top sections,
  `step_hit()`, `hit_node()`, `shown_browser()`); `gui/views.py`
  (`Panel`, `TreeView`: `fill()`, `add()`, `count_tree()`,
  `shown_lines()`); `gui/tree.py` (`Node`, `switches_node()`,
  `tree_node()`, `tree_label()`, `tree_total()`, `views_node()`,
  `designs_node()`, `rule_node()`, `layer_node()`, `LayerState`);
  `filters.py`, `schema.py` (no Qt); `gui/window_exposed.py` (MCP).
* Shipped views, filters, marks: `easycadcam/layers/{views,filters,
  marks}/`; schemas `easycadcam/layers/example_shop/{tools,tooling}/
  SCHEMA.toml`.
* Tests: `easycadcam/tests/qt/test_top_level.py`
  (`test_switches_and_counts`), `test_views_gui.py`,
  `test_page_find.py`, `test_layer_switches.py`;
  `easycadcam/tests/fast/test_top_sections.py`, `test_filters.py`,
  `test_shop_schemas.py`, `test_commands.py`;
  `layeredtree/tests/fast/test_app_name.py`, `test_page_titles.py`,
  `test_import_alone.py`; the helper `easycadcam/tests/qt_app.py`
  (`unwrapped()` reads the Tree section).
* Pre-existing checker findings, left: `gui/window.py` `run()`
  too-many-branches, `exposed/steps.py` too-many-locals,
  `gui/page_edit.py` too-many-statements, two duplicate-code pairs.
