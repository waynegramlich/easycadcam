# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed 2026-12-11 (second time).  The
file before this squeeze, with the third round (#S6-#S12) and the
user's four rounds of answers logged, is `hg cat -r 6cfd82b4fabe
layeredtree/TASKS/4_Geometry_Editor/Context.md`; before that
`e24ff45c5c62`.  Issue numbers: this side's counter,
`layeredtree/TASKS/Issue_Counter.md` (next #o03).  Steps are #Sn, new
each round.

## The Fifth Round (2026-12-12 15:10, a 1 hour limit for #S0-#S4)

* Goal: a new person's first start.  Decided (#o06-#o27): the one
  front page is `easycadcam/README.md` (#o08b), the guide layer's
  front page named by its `SCHEMA.toml` (#o23a); the developer's
  map moves unchanged to `easycadcam/program/README.md` (#o22a); the
  top-level `README.md` is a generated copy, links rewritten from
  the top (the guard counts it `easycadcam`'s, #o21c); no repository
  URL in a hand-written document; links may go up, never above the
  repository's top (shops keep "only down", #o09a); the brief
  introduction is `layeredtree/guide/README.md` (#o10); Preview on
  at a first start.  Stale generated files are never committed: the
  hook remakes them and stops (#o19b).  One release system
  (#o25): `python3 -m easycadcam release VERSION --dry-run` in a
  scratch clone, a release commit never merged into `main`, the PyPI
  copy with complete `/blob/vVERSION/` links, the build checked byte
  for byte, `readme_renderer` from `pins.toml` (#o27a); its test runs
  with the full suites; tag, push, upload not built (the design is
  not stable: the split, the PyPI name, versions, tokens).
* Steps: #S0 the release dry run; #S1 the front page drafted, the map
  moved; #S2 the GitHub copy; #S3 the layer's front page, links
  across layers; #S4 the first start (and #o07 "picks nothing here");
  #S5 a fresh clone, the user tries; #S6 the full suites (only
  there), notes.  Each step committed and pushed.

* Done: #S0 (`layeredtree/release.py`, `python3 -m easycadcam
  release VERSION --dry-run [--worktree] [--into DIR]`: a scratch
  clone (or the working tree's files `git add -A` would commit),
  `docs_html` remade there (stale: a problem), the release commit
  (version, `PYPI.md` by `pypi_copy()`, `readme` pointed at it), every
  link named in the commit, the wheel and sdist built by setuptools'
  hooks (each its own process) and compared byte for byte,
  `readme_renderer` from `pins.toml`; `layeredtree/doc_links.py`
  (`rewrite()`, `from_top()`, refusing above the top) for #S2 too.
  Found: building from the checkout failed since the launchers
  (2026-12-09): setuptools took `easycadcam.py` for the version's
  module, so the version is in `easycadcam/version.py`.  Tests
  `layeredtree/tests/fast/test_doc_links.py`,
  `easycadcam/tests/release/test_release.py` (a new group, with the
  full suites), mutation-checked.)

* Done: #S1 (`easycadcam/README.md` the front page, drafted for the
  user; the developer's map moved with `git mv` to
  `easycadcam/program/README.md`, only its one link fixed for the new
  place; both in the identity's `documents`).

* Done: #S2 (`Identity.front_page`; `docs_html.front_copy()` writes
  the top-level `README.md` from it, links by `doc_links.from_top()`,
  a first-line comment "edit that, not this"; `main()` with no tree
  adds it; the side guard counts the top-level `README.md` as
  `easycadcam`'s; `pyproject.toml`'s Documentation URL to the front
  page; tests `test_docs_html.FrontCopyTest`, `test_side_guard`,
  mutation-checked.  The PyPI copy is made from the top-level copy.)

* Done: #S3 (`SCHEMA.toml` key `front`, `Schema.front`;
  `schema.front_page()`: the named page, a file inside the repository
  (`identity.project`); `node_pages.node_state()` and
  `tree.guide_node()` take it before `README.md`; `easycadcam`'s guide
  names `../../README.md` and is marked `documentation`; the Guide
  is the root node `/(easycadcam)`, so `Window` gives `layer_keeper()`
  `identity.guide` for it.  Links: a tab's page follows a relative
  link to any file already (Qt resolves it); the Preview has links
  off (#g88s): asked the user (#o28).  Tests `test_front_page`,
  `test_gui_app.test_library_root`, `test_views_gui.test_first_start`
  updated.  A segfault (#j87) in a run of ten Qt modules together;
  each alone passes.)

* Done: #S4 (`Window.open_start_page()`: in Documentation, Preview
  ticked (`tabs.set_preview()`, before the kept layout is restored,
  which then wins) and the Guide's root `/(easycadcam)` (its page
  the front page) shown by `preview_click()`, quiet; else
  `layeredtree`'s guide.  `show_root()` counts the Preview's node,
  or it opened `/(views)` beside it.  #o07: a Keep that keeps a
  non-shop layer whole counts as used, so "Keep Documentation" is
  no longer "(picks nothing here)".  Checked headless on a fresh
  home: tabs `(tree)`, `(preview)`.  Test
  `test_views_gui.DocumentationTest.test_first_start`,
  mutation-checked.  Mind: stop a drive GUI before removing its
  scratch home (its PID file goes with it).)

* Done: #o28 (the user agreed, 15:45; links in the Preview, replacing
  #g88s's "no links": `PreviewPage` takes `LinksAccessibleByMouse`,
  `TreePreview.link_clicked()` resolves against the page and calls
  `follow_link` (`Window.preview_link()`): a page that is a node's
  (`page_node()`, the first in the tree's order, a directory before
  its `README.md`) is shown by `preview_click()` and selected in the
  tree; a page no node shows is shown anyway, the top line saying
  so; a web link opens the browser (`launches`).  MCP
  `preview_link`.  Tests `test_views_gui.test_first_start` (a real
  mouse click on the front page's link; selecting the link's text
  first stops the click), `test_tree_preview.test_read_only`;
  mutation-checked.)

* Done: #S4c (#o29-#o39, 16:07-16:13: ◀ Back and Forward ▶ beside
  "Preview", view only, never data (#o33; [Undo] left as it is,
  #o35, Claude's pick); `layeredtree/view_history.py` (`ViewStep`:
  node, open branches, scroll spot; `ViewHistory`: `went()`, `go()`,
  `drop()` for a gone node, `LIMIT` 100, the window's own, not
  saved); `Window.preview_click()` adds a step unless `stepping`,
  `preview_back()`, `preview_forward()` (recorded), `preview_step()`
  (branches by `open_items()`, the node selected, the scroll spot),
  `draw_history()` (greyed, saying why; drawn where the Preview box
  follows its tab, since `tab_holder` comes later); Alt+← and Alt+→
  (no mouse side buttons, #o39); MCP `preview_back`,
  `preview_forward`.  Tests `test_view_history`,
  `test_views_gui.BackForwardTest`, mutation-checked.  #o34 (tabs'
  own Back and Forward) waits for the user's use of these.)

* The sixth round (2026-12-12 16:40, 1.5 hours for #S1-#S5,
  #o40-#o48): #S1 one page bar; #S2 the tree's line cleaned up;
  #S3 the labels renamed (#o45: [Prev Hit] [Next Hit], [Prev Page]
  [Up] [Next Page]); #S4 a fresh clone for the user's tour; #S5 the
  full suites and notes, `easycadcam` un-paused.
* Done: #S1 (`tree_preview.PreviewPane`: the page bar above the
  Preview, the tab's widget now (`Window.preview_pane`; `tab_widget()`
  and the splitter use it): ◀ Back, Forward ▶, `PreviewBook`
  ([Prev] [Up] [Next] routed through `follow_link`, #o46), [▶ Play],
  [Edit] (`Window.edit_preview_page()`, greyed with `page_lock()`,
  or `NO_PAGE_TO_EDIT` off a page, #o48), [Open in Browser] (greyed
  off a page), the path; `TreePreview.shown` called after each
  change, `file`, `shown_file()`; `doc_viewer.button_row()`,
  `home_shown()` shared with `DocView`; `Window.wire_preview_bar()`.
  Tests `test_views_gui.PreviewBarTest`, others moved to the pane;
  mutation-checked.)

* Done: #S2 (`draw_history()`: greyed only at the ends, "Nothing
  to go back to"; no "Tick Preview" word, the buttons leave with the
  Preview's tab; MCP `preview_back` refuses while hidden; the
  Preview box's tooltip no longer says "the pointer rests on" (#i78
  made it a click).  `BackForwardTest` updated, mutation-checked.)

* Done: #S3 (#o45: the search's [Prev Hit] [Next Hit]
  (`window.PREV_HIT`, `NEXT_HIT`), the page bar's [Prev Page] [Up]
  [Next Page] (`BookButtons`); `test_window_exposed`'s button list,
  `PreviewBarTest`.  Not renamed: the generated `.html` pages' own
  [Prev] [Next] bar (`docs_html`), read outside the GUI.)

* #S4 not done: the user had no time for the tour (19:55); the
  fresh clone's GUI was stopped.  Tour still to do: the Preview's
  bar, the links, ◀ Back and Forward ▶, [Edit], #o47 the clutter.
* Done: #S5 (19:56-21:10; the user: run the full suites and fix
  until clean, 2.5 hours of runs at most).  Run 1 found two bugs,
  both fixed; run 2 clean on both sides (1554 tests): #S1's
  `told.connect(self.model.say)` crashed `layeredtree.example`
  (the base `App` is slotted, no weak reference; `easycadcam`'s
  subclass hid it), now `Window.say_told()`; the long-known
  `test_note_bar.test_new_note_shown` was a real bug:
  `PageEdit.make_knots()` moved the bar but not the page shown, so
  a Markdown scroll before the first knots (late on a busy event
  loop) was never followed.  Test `test_page_edit.test_knots_line_up`
  (failed before the fix); `test_new_note_shown` waits for the
  knots (3 s at most) rather than 500 ms.  The `easycadcam` clone
  told it may go on (`SHARED_NOTES.md`).

## Coverage Experiment (2026-12-12 21:15-22:30, #o49-#o56)

* The user asked for test coverage, `trace` (#o49) and `coverage.py`
  (#o51) both tried on the full suites; all tests pass under both.
* Speed: `trace` ~12x slower (`easycadcam` fast 80 s -> 930 s; Qt
  not run, ~1.5-2 hours), `coverage.py` ~4% (Qt 517 s -> 539 s).
  The user: `coverage.py` is the one ("significantly faster").
* #o49: `easycadcam/tests/coverage_from_trace.py` fixed (modules
  from the repository's top, `tests` left out, least covered
  first).  `trace` stops writing results on PySide6's made-up file
  `signature_bootstrap.py`; a wrapper keeping only real files in
  the repository worked (scratchpad, lost on reboot).  `trace` only
  reports imported modules and counts docstrings as unrun.
* #o51: `coverage` pinned in `easycadcam/data/pins.toml` (7.18.0 via
  `packages.require`).  Run: `PYTHONPATH=$HOME/.easycadcam/packages/
  cpython-314/coverage python3 -m coverage run --data-file=F
  --source=layeredtree,easycadcam -m unittest discover -s GROUP -t
  .`, then `coverage combine --keep`, `report --omit='*/tests/*'`,
  `html -d scratch/coverage`.  Name report files apart from the
  data file (`F.*` is read as more data).
* Results: all four suites, `layeredtree` 91%, `easycadcam` 69%,
  both 79% (42067 lines).  `layeredtree`'s own tests alone cover
  only 42% of `layeredtree`: the rest comes from `easycadcam`'s Qt
  suite.  The user is mostly interested in `layeredtree`.
* Moved 2026-12-13 to `T.t~5` (Testing), which carries them on;
  kept here as they were:
* Open, the user's to decide (too tired, 22:30):
  * Closing the 42% / 91% gap (2026-12-13, the user: the long term
    plan, not now): generic GUI tests rewritten on
    `layeredtree.example`, a module at a time, least covered first;
    `easycadcam` keeps tests of its hooks and subclasses.
  * #o57 (agreed 2026-12-13): `trace` dropped; `coverage.py` only.
    `easycadcam/tests/coverage_from_trace.py` to be removed or
    replaced by a script running `coverage.py` over the suites.
  * #o53: the table editor's tests (`easycadcam/table_editor/
    tests/`) are in no suite group, so never run by the full suites.
  * #o54: code run in a second process is unseen (`drive_editor.py`,
    `early.py`, `example/__main__.py` 0%, `release.py` 25%);
    `coverage.py` can follow subprocesses (~10 min).
  * #o55: never run: `tooling/tool_models.py` (839 lines),
    `setters.py`, `jaw_plate.py` (old models, `T.tfo`),
    `scraftpybind_generate.py`, `demo_linuxcnc.py`; the SolidCraft
    and LinuxCNC suites can not run here, so dead or untested is
    unknown.
  * #o56: coverage always measured with the full suites (Claude
    recommends it).
* #S4, the user's tour, still to do.

## The Tour and the Seventh Round (2026-12-13 08:07-)

* The GUI up on the user's screen (port 8766, their own state);
  tour items #o58-#o63 (page bar, links, Back/Forward, [Edit], the
  renamed buttons, clutter).
* Found: `using/trees.md` shows `diagrams/layers.svg` three times.
  Qt's Markdown reader inserts an image once per piece of its alt
  text (a soft break, `code`, emphasis): one line 1, two lines 3,
  "a `code` b" 3 (a headless `QTextDocument.setMarkdown()` check).
* Decided: #o64 fix it (flatten every image's alt text to one plain
  line before Qt reads the page, `doc_viewer` `loadResource()`).
  #o65a a hollow yellow circle on each image in the Preview and page
  tabs, a click fills it (chosen), then [Edit Drawing] on the page
  bar opens the drawing's source (`diagrams/NAME.svg` ->
  `NAME.diagram.toml`; an application hook for `.mechdraw.svg`).
  #o66a a package's shipped files are editable when it runs from a
  git checkout (not installed); the Layers section marks editable
  trees in the label's `(...)`; [Edit] greyed where not editable,
  its tooltip saying why.  #o67 the circles always shown, no hover
  (the user: "I hate GUI's that make play hide and seek").
* Asked (blocking): #o68 which shipped trees are editable in a
  checkout (Claude: only the clone's own side, as the `pre-commit`
  guard allows); #o69 the `easycadcam` clone paused (clean, at
  `673790a`).
* The user (08:40): #o68a, #o69 already paused (the pause note left
  in `SHARED_NOTES.md`).  Steps: #S1 #o64; #S2 #o66a editable in a
  checkout (`read_only()` both sides, the diagram tab's rule); #S3
  "editable" in the layer label; #S4 the image circles; #S5 [Edit
  Drawing] and the hook; #S6 `easycadcam`'s `.mechdraw.svg` hook;
  #S7 suites, notes, un-pause, the tour.
* Done: #S1 (`doc_links.one_line_images()`: each image's text one
  plain line, fenced code kept; `DocBrowser.loadResource()` reads
  every Markdown page itself and returns it flattened, notes or
  not.  Tests `layeredtree/tests/qt/test_doc_images.py` (failed 3
  and 4 images before), `test_doc_links.OneLineImagesTest`;
  mutation-checked.)
* Done: #S2 (`clone.editable_in_checkout(path, project)`: a git
  checkout (`.git` at `Identity.project`), the path inside it, and
  on the clone's side (`.clone.toml`; none: all; a bad one: none);
  `clone.allow_checkout_edits(False)` in both `tests/__init__.py`, so
  the suites never depend on the clone.  Asked first by
  `Application.read_only()` (after the followed sources) and
  `EasycadcamApplication.read_only()` (before `shops.is_read_only()`);
  the diagram tab: `node.layer` still read only (a shop followed
  from a directory) unless editable in the checkout.  Shipped views'
  own [Copy to Mine] rule (`page_locks`) left as it was.  Tests
  `layeredtree/tests/fast/test_checkout_edits.py`,
  `easycadcam/tests/fast/test_checkout_edits.py`, mutation-checked.)
* Done: #S3 (`tree.layer_label(..., editable=)`, `layer_node(...,
  editable=)`: `NAME (layer TYPE, editable[, STATE])`, the Layers
  rows copying it; `app.layer_editable()`: the node's directory (the
  Guide's `ROOT_PATH` by `identity.guide`) exists and `page_lock()`
  is "" (so the issues, Internal, followed notes are not).  Found:
  `EasycadcamApplication.read_only()` never asked the base, so
  `layeredtree`'s guide (`gui_guide`) was editable in `easycadcam`;
  outside its package it now asks `super()`.  The suites' switch is
  also `LAYEREDTREE_CHECKOUT_EDITS=0` in the environment, for the
  programs a test starts (`test_example_tree`).  Tests expecting
  one's own shops' labels now say `editable`; `PreviewBarTest`: the
  shipped guide's [Edit] greyed "Read only", enabled in a checkout.
  Test `layeredtree/tests/fast/test_layer_editable.py`,
  mutation-checked.)
* Done: #S4 (`DocBrowser`: `image_circles()` (place, URL, circle
  box: the image's line box from `cursorRect()`, `IMAGE_INSET` in),
  `circle_at()` (`IMAGE_REACH` slack), `chosen_at`, `chosen_image()`,
  `choose_image()`, `image_chosen` signal, `paintEvent()` (always
  drawn, #o67), `mousePressEvent()`, `viewportEvent()` tooltips
  `CHOOSE_IMAGE`/`CHOSEN_IMAGE`; a new page lets it go;
  `tab_bar.paint_circle()` shared with the tabs' `DragCircle`.  MCP
  `preview_images`, `preview_image_click`.  Works in page tabs too
  (both are `DocBrowser`s).  Tests `test_doc_images.ImageCirclesTest`,
  `test_views_gui.PreviewImagesTest`; mutation-checked.)
* Done: #S5 (`Application.drawing_source(drawing)`: `NAME.svg` ->
  `NAME.diagram.toml` beside it, else `None` (`Split_Hooks.md`);
  `doc_viewer.DrawingButton` [Edit Drawing] in both bars: greyed
  `NO_DRAWING_CHOSEN`, "No source to edit", or `page_lock()`'s why;
  `asked` -> a page tab's `browser.leave`, the Preview's
  `PreviewPane.drawing` -> `Window.open_after_focus()` (a tab beside
  the Preview).  `Window.tab_panel()` finds a node the view hides in
  the whole tree (`model_node()`), else makes a file's own node (the
  guide's tree holds only pages, so its diagrams are in no tree).
  Found: `ShopApp.copy_comparison()` raised `ValueError` on a file
  in no shop (`copying.item_state()`), stopping the panel before its
  [Diagram] tab: guarded (likely #h19).  MCP
  `preview_edit_drawing`.  Tests `test_doc_images.EditDrawingTest`,
  `test_drawing_source`, `test_views_gui.PreviewImagesTest`;
  mutation-checked.)
* Done: #S6 (`EasycadcamApplication.drawing_source()`: an
  outline's drawing (`item_dirs.DRAWINGS`, `.mechdraw.svg` or
  `.outline.svg`) from its outline (`shops.OUTLINE_SUFFIXES`, new
  name first), else the base's.  Test
  `easycadcam/tests/fast/test_drawing_source.py`, mutation-checked.)
* #S7 suites (09:15-09:24): all pass but
  `test_issue_marks.PanelLinesTest.test_lines_and_press`, broken by
  #S3: the root's label, now ", editable", pushed its issue mark
  past the narrow test tree's right edge (x 228 in 212 px, no
  horizontal scroll), so the press missed; the test's window
  widened.  #o74 (new): a long label hides its issue mark in a
  narrow tree, unseen and unpressable (Claude: elide the label, keep
  the mark).
* The user (09:25): #o71 a tree whose `git push` goes to a remote
  set `no_push` is read only; #o72a the remote `git push` would use
  for the current branch (a fork's `upstream` never pushed is
  fine); #o73a exactly `no_push`.  #S8 now, #S9 the suites, notes,
  un-pause, the tour.
* Done: #S8 (`layeredtree/push_lock.py`: `repository_top()`,
  `push_remote()` (`branch.B.pushRemote`, `remote.pushDefault`,
  `branch.B.remote`, `origin`; the last value of a key wins),
  `push_lock(top)` (`git config --list`, `git symbolic-ref`; both
  cached), `path_lock(path)`, `forget()` (called by
  `App.reload_tree()`); asked by both `read_only()`s before the
  checkout rule: "Read only: `git push` goes to `R`, set never to
  push (`no_push`)".  Test `layeredtree/tests/fast/test_push_lock.py`
  (scratch repositories, `GIT_CONFIG_GLOBAL` and the system's left
  out), `easycadcam` `test_checkout_edits.test_no_push`;
  mutation-checked (a survivor: `git_lines()`'s return code check,
  equivalent since a failing command prints nothing).)
* Done: #S9 (09:29-09:38): both parts' full suites pass (1574
  tests); the `easycadcam` clone told it may go on
  (`SHARED_NOTES.md`); the GUI restarted for the user's tour.
* Tour still to do: the circles, [Edit Drawing], "editable" labels,
  and #o58-#o63 (the page bar, links, Back/Forward, [Edit], the
  renamed buttons, clutter).
* #o70 (found in #S2, there before it): `test_diagram_panel`,
  `test_gui_app`, `test_outline_exposed` run together: `editors`
  lists a `GeometryEditor 1` left open by `test_diagram_panel`
  (fails at `2f710ee` too; the full suites pass, other modules
  between close it).

## Resume Here (2026-12-11 10:30, the fourth round done)

* #S1-#S12 done, each committed and pushed; the full suites pass
  but the known `test_note_bar.test_new_note_shown`.  The
  `easycadcam` clone is told it may go on (`SHARED_NOTES.md`).
* For the user: #m98 (the Keep rule for whole layers); the guide's
  drafted pages (`layeredtree/guide/`) to rewrite; a tour of the
  first start (Documentation), [Edit]'s new choice, the diagram
  editor's clicks and letters table.

## The Fourth Round (2026-12-11, 09:10-10:30)

* The user's plan (09:10): a 4.5 hour limit (to ~13:45); targeted
  tests after each step, the full suites only three times (after
  #S4, #S8, #S12); every step committed and pushed
  (`BOTH=1 git commit`, `git pull --rebase`, push, the transcript
  run).
* Done: #S1 (`overlay/checks.py` `diagram_checks()`, generic: an
  `.svg` in `diagrams/` that no `.md` beside `diagrams/` names is
  Other "Unshown diagram"; the names copied, since `diagram_file`
  needs the identity at import; `tests/fast/test_checks.py`; the
  guide's `using/` (`tree.md`, `layers.md`, `documents/`,
  `diagrams/layers.*`) and `building/`).
* Done: #S2 (`doc_viewer.SharedWatcher`: a 1 s `poll` of each watched
  page's `st_mtime_ns`, `stamps`, `look()`, beside inotify, which an
  editor's save by renaming can lose; `Window.choose_editor()`: the
  editors found first, the first recommended, the raw text tab
  ("Raw text here, for now") last and never kept, a kept `built-in`
  asked again; tests `test_doc_viewer.test_poll`,
  `test_page_edit.ChooseEditorTest`).
* Done: #S3 (`layeredtree/shipped/{views,filters}/`: Everything,
  Tidy; Show all, Hide Bookkeeping (no `*.kind.toml`), Hide Pages,
  Keep New and Changed, moved with `git mv` from
  `easycadcam/layers/`; `easycadcam` keeps its own Hide Bookkeeping,
  which wins.  `filters.places()` is now [base, application, user],
  `BASE`, `shipped_places()`, `shipped_page()` (the Views and Marks
  nodes' page, the application's when it ships one); tests
  `layeredtree/tests/fast/test_shipped_views.py`,
  `test_filters.test_application_wins`).  Tell the `easycadcam`
  clone at #S12.  Mind: a mutation that writes (`mine_place()`) left
  a copy in the package once; check `git status` after mutating.
* Done: #S4 (the Documentation view, `filters.DOCUMENTATION`, now
  `FIRST_VIEW`: Show all, Keep Documentation (attribute
  `documentation`, given by `layeredtree/guide/SCHEMA.toml`), Hide
  Bookkeeping, Hide Pages; `Application.schema_top()`: a path's root,
  else the shipped layer holding it, so guides' schemas count;
  `filters.layer_keeper()`: a Keep (by what a node is) hides a
  non-shop layer whole, "all hidden by the view" (#m98, asked);
  `Window.open_start_page()` opens the guide's front page in
  Documentation; the Qt tests keep Tidy (`easycadcam/tests/qt/
  __init__.py`); `layeredtree.example --check` reports `view`,
  `first`, then Everything's labels).  Full suites after #S4: all
  pass but the known `test_note_bar.test_new_note_shown`.
* Drafted in the scratchpad (lost on reboot; redo from these notes):
  `s5_apply.py`, `test_filter_globs.py` (#S5: `glob_matches()`, a
  glob with `/` matching the last names; Hide Diagram Drawings,
  `diagrams/*.svg`, in Tidy and Documentation); `s6/diagrams.py`
  and `s6/pages/` (#S6).
* Done: #S5 (`filters.glob_matches()`: a glob with `/` matches the
  path's last names; Hide Diagram Drawings (`diagrams/*.svg`) in
  Tidy and Documentation; tests `test_filter_globs`,
  `test_views_gui.test_diagram_drawings`).
* Done: #S6 (the guide's pages drafted for the user to rewrite:
  `layeredtree/guide/README.md` (the three ideas, two levels),
  `using/` `trees.md` (Layers folded in; "Windows and Tabs" is the
  user's old `tree.md` text, kept as written), `views.md`,
  `pages.md` (Books folded in), `building/` `trees.md`,
  `schemas.md`, `filters.md`; a diagram each in `diagrams/`, made
  by a scratch script as boxes, labels and arrows; the top-level
  README links down to the guide).
* Done: #S7 (diagram format 1.2, outline 7.1; every shipped
  `.outline.toml` and the guide's diagrams written in the new
  formats, so they round trip byte for byte).
* Done: #S8 (`GeometryView.press_empty()`: every click adds to what
  is chosen; a press on one chosen keeps all to drag, and released
  undragged lets it go (`letting_go`, `after_release()`); empty space
  chooses nothing, a Shift slip there keeps it; the outline editor
  has its own handling, unchanged).  Full suites after #S8: all pass
  but the known `test_note_bar.test_new_note_shown`.
* #S9 drafted: the scratchpad's `letters_table.py` (`LettersTable`,
  hooks `light()`, `value_problem()`, `row_problems()`,
  `carry_rename()`; `first_row`, `first_unit`, `columns`).
* Done: #S9 (`layeredtree/gui/letters_table.py` `LettersTable`:
  Letter, Name, Value (or `= formula`), Help, plain numbers; hooks
  `light()`, `value_problem()`, `row_problems()`, `carry_rename()`,
  class attributes `columns`, `first_row`, `first_unit`;
  `easycadcam`'s `ValuesTable` is its subclass (units, Fillet and
  Scope columns, "No fillet" row, tool values, the other tabs); the
  diagram editor shows one under its drawing, [New Letter] in a
  Letters tab; letter edits are not yet in [Undo], as before in the
  outline editor; tests `layeredtree/tests/qt/test_letters_table.py`).
* Done: #S10 (`layeredtree/gui/editor_exposed.py`: `editors`,
  `state`, `click`, `drag`, `button`, `label` for every drawing
  editor, `HANDLES`, `EDITORS` (with `geometry_editor.OPEN`); the
  editor answers through `GeometryEditor.exposed_state()`,
  `exposed_point()`, `exposed_drop()` (base: `(x, y)`), which
  `CADEditor` overrides with `outline_exposed.describe()`, `hit()`,
  `place()`; `outline_exposed` keeps `wheel`, `rename`, `tab`,
  `solid`, `resize`, `screenshot` and re-exports the rest;
  `diagram_exposed.py` gone; tests use `click_at()`, `drag_at()`).
* Done: #S11 (`.outline.toml` to `.mechdraw.toml`, its drawing
  `.mechdraw.svg`: the 24 shipped files moved with `git mv`, every
  page, declaration, assembly, schema and test naming them rewritten;
  `shops.OUTLINE_SUFFIX` is the new, `OLD_OUTLINE_SUFFIX`,
  `OUTLINE_SUFFIXES`, `is_outline()`, `outline_stem()`,
  `outline_files()`, `outline_in()` read both; `item_dirs.OLD_OUTLINE`,
  `DRAWINGS`; both `SCHEMA.toml` have rules for both names;
  `template_id`: an old name counts as the new, and `format =` is no
  part of a template's identity (else #S7's bump made every copied
  template differ from the shipped one); test `test_outline_names`,
  `test_copying.test_into_a_renamed_template`).  The user's own
  shops keep their `.outline.toml` files, read as before; a new
  outline gets the new name.
* Pre-existing checker findings seen: `layeredtree/gui/app.py`
  too-many-locals (1414), `window.py` too-many-branches, the
  duplicate-code pairs.
* #m98 (asked 2026-12-11): is the Keep rule for whole layers right?
* The `easycadcam` clone stays paused for the whole session (#m96);
  `~/public_html/SHARED_NOTES.md` says so.  Tell it there at #S12.
* `layeredtree/guide/layers.md` has one trailing blank line of the
  user's (from undoing #m74); #S1 rewrites the file anyway.
* Way of working that paid off: scripts drafted in the scratchpad
  while both sides' suites run (`scratchpad/suites.sh`, ~8 min, fakes
  first on `PATH`), applied after; every new test mutation-checked
  (a `mut()` shell function: replace, run, restore).  Known failure:
  `test_note_bar.test_new_note_shown` (order dependent).  A `.md`
  under a guide needs `python3 -m easycadcam docs_html`.  The two
  sides' tests can not share one `unittest` process.

## The Next Steps (agreed 2026-12-11)

* #S1 (~10 min) #m75, #m93 layout: `layeredtree/guide/using/`,
  `building/`, each `diagrams/`; the `layers` diagram moved; the
  #m84 check (a page shows its `diagrams/NAME.svg`).
* #S2 (~20) #m89 the live Markdown view: reloads on the `.md`'s
  modification time (~1 s); the raw text tab only until the user has
  chosen an editor (then their editor alone).
* #S3 (~15) #m97 A: the generic views and filters (Show all, Hide
  Bookkeeping, Hide Pages, Keep New and Changed; Everything, Tidy)
  into `layeredtree`; `easycadcam` keeps Tools, Tool Kinds, Shopping
  and theirs.
* #S4 (~20) #m92 a minimal Documentation view: only `layeredtree`'s
  guide, active at a first start (a later choice kept), the guide's
  RM open.  Features per view later (#m82).
* #S5 (~8) #m91 a filter hiding a diagram's `.svg`, in Tidy and
  Documentation; Everything shows it.
* #S6 (~30) #m93, #m94 B: the pages drafted by Claude, the user
  rewrites: `layeredtree/guide/RM` (front page); `using/`
  (`trees.md`, `views.md`, `pages.md`); `building/` (`trees.md`,
  `schemas.md`, `filters.md`); a diagram each; `layers.md` and
  `tree.md` folded in.  The top-level RM (PyPI, GitHub) links down
  to the guide's RM (#m83).
* #S7 (~8) #m78 formats bumped: diagram 1.2, outline 7.1.
* #S8 (~10) #m80 A: each click adds to what is chosen, empty space
  clears (as the outline editor); Shift and keys only accelerators.
* #S9 (~30) #m81: the letters table split: `gui/letters_table.py` in
  `layeredtree` (letter, name, value or formula, help; plain
  numbers); `CADEditor`'s adds units, tool values, Levels,
  Attachments.
* #S10 (~25) #m72: the MCP calls merged under the outline editor's
  names (`click`, `drag`, `button`, `state`), moved into
  `layeredtree`; the `diagram_*` calls go.
* #S11 (~40) #m71 A: `.outline.toml` to `.mechdraw.toml` everywhere,
  the readers taking both (the suffix is in ~10 modules, every
  `.kind.toml` and `.assembly.toml`, both `SCHEMA.toml`,
  `shop.schema.json`, ~20 pages).
* #S12 (~10) suites, notes, the `easycadcam` clone told it may go on.

## The User's Direction (2026-12-11)

* Every decision may be undone as the tool is used in practice.
* The goal: write this project's documentation with our own tools,
  first the guide reached from the top-level RM.  It says: 1) data is
  kept in separate hierarchical trees; 2) the trees stay separate, and
  a view presents one tree-like view of selected parts of each (#m87,
  no word games); 3) views change how it is shown.  Two levels: using
  the structure that exists; making and managing new trees and
  layers.
* At its first start an application shows `layeredtree`'s
  documentation (#m82, #m92).
* An `.svg` is seen only through a `.md` referencing it (#m84).
* `DIR/RM` means `DIR/README.md` (#m85).
* No text editor of ours: the user's own (Emacs, Vim) (#m86).
* The editor works with the mouse (one button, the wheel) and the
  keyboard only for text; keys are accelerators few learn (#m79).

## Decided (earlier rounds, still in force)

* The split (#m32, #m57 A, #m63): one base editor in `layeredtree`
  with every generic feature; the `easycadcam` subclass (`CADEditor`)
  keeps only CAD/CAM (revolve and its mirror half, holes, levels,
  attachments, cuts, hide strips, SolidCraft, tool values, units,
  material hatches, monochrome).
* Dimensions (#m58 A): [Show Dimensions] per drawing, kept and still
  constraining when off, left out of the `.svg`.  Units (#m65, #m70):
  the base reads plain numbers as grid steps.
* Diagrams (#m60, #m61 A): a node's in `NODE/diagrams/`
  (`NAME.diagram.toml`, `NAME.svg`), pages linking
  `![text](diagrams/NAME.svg)`; the tree shows "Diagrams (N)".
* #m62 A: SolidCraft is the `easycadcam` side's.

## Where Things Are (after #S6-#S12 of the third round)

* `layeredtree/drawing/`: `geometry_file.py` (`Geometry`: also
  `show_dimensions`, `styles`, `labels`, `arrows`, `mirrored()`,
  `style_of()`; `GeometryReader` reads the looks, `rounding`, `shape`;
  `look_lines()`), `looks.py` (`Style` with `rounding`, `Label` with
  `inside`, `Arrow` with `start_on`, `end_on`), `dimension_diagram.py`
  (dimensions, marks, fillets as strokes), `diagram_file.py`
  (`Diagram`, `DIAGRAMS`), `diagram_svg.py` (`marks()`, `rounded()`),
  `geometry.py` (`polygon_middle()`).
* `layeredtree/gui/geometry_editor.py`: `GeometryView` (the diagram
  view: `drawing`, `geometry_history`, `LooksItem`/`look_marks()`,
  `LookHandle`, `MiddleCircle`, `chosen` and `also`, `carry()`,
  `settle()`, `shape_at()`, `duplicate()`, `keyPressEvent()` unless
  `keys_taken` is off; the dimensions' state, `step_font()`,
  `toggle_dimensions()`), `GeometryEditor` (the diagram editor unless
  a subclass `draws_itself`; `save()`, `drawing_text()`,
  `drawing_svg()`).  `dimension_items.py` (`DimensionItem`,
  `DimensionHandle`, `make_dimensions()`).  `diagram_editor.py` keeps
  `open_diagram()`, `main()`; `diagram_exposed.py` the `diagram_*`
  MCP calls; `views.py` `diagrams_place()`, `new_diagram()`, [New
  Diagram]; `tree.py` `diagrams_node()`.
* `easycadcam/program/gui/outline_editor.py`: `OutlineView`
  (`draws_itself`, monochrome `look_marks()`, no keys), `CADEditor`.
* Tests: `layeredtree/tests/qt/test_diagram_editor.py` (most of the
  round's), `layeredtree/tests/fast/test_diagram_file.py`,
  `test_polygon_middle.py`; `easycadcam/tests/qt/test_outline_editor`,
  `test_outline_file`, `fast/test_shops` (`DiagramsTest`),
  `test_layer_checks`.

## Open, Not Yet Planned

* #m76: the CAD editor has no buttons for labels and arrows, and its
  `.svg` (`outline_sheet()`) leaves them out.
* #m77, #m82: views turning features on and off; [Create diagram]
  for a page's missing diagram (#m44); talk more.
* #m43, #m45-#m47, #m67 (earlier, unanswered or later).

## After the Reboot (2026-12-13 10:30)

* The user's tour: a diagram chosen by its circle in
  `layeredtree/guide/using/README.md`, then [Edit], edited the
  `README.md`, not the diagram (as built in #S5: [Edit] is always the
  page, [Edit Drawing] the chosen image's source).  Asked, one to
  choose: #o75 leave it as is; #o76 [Edit] follows a chosen image and
  [Edit Drawing] goes; #o77 both kept, [Edit]'s tooltip points to
  [Edit Drawing] while an image is chosen.  (Given out before the
  reboot, their text lost; the counter, #o78, was right.)
* The user (10:45): one [Edit], never two; its label says what a
  press opens, `[Edit: WHAT]`, Markdown by default (#o78 agreed);
  an image with no source has a grey circle, never chosen, its
  tooltip saying why (#o79); a click anywhere off the chosen circle
  lets it go (#o80).  The `easycadcam` clone paused (10:40).
* Done: #S1 (`doc_viewer.EditButton` replaces `DrawingButton` on
  both bars: `target()` -> `EditTarget(what, file, why, drawing)`,
  `page` and `drawing` signals, as wide as its widest word
  (`MARKDOWN`, `Application.edit_words()`); `page_file()` on
  `DocView` and `PreviewPane` (none off a page, #o48).
  `DocBrowser.has_source()` (cached per page, `sources`),
  `choose_image()` (no toggle, never a sourceless one), `let_go()`,
  `mousePressEvent()` lets go on any click off the chosen circle,
  grey circles (`colors().quiet`), tooltip `NO_SOURCE`.  Hooks
  `Application.drawing_kind()`, `edit_words()` ("Diagram",
  "Drawing"; `easycadcam` adds `MECHDRAW`), in `Split_Hooks.md`.
  MCP `preview_edit_drawing` -> `preview_edit` (`what`, `opened`);
  `preview_images` gives `source`.  Tests
  `test_doc_images.EditButtonTest`, `ImageCirclesTest`,
  `test_drawing_source` (both), `test_views_gui`, the labels in
  `test_doc_icons`, `test_recorded_actions`; mutation-checked (3
  survivors, each given a test).  Targeted tests pass; the full
  suites not run.)
* The user's tour (10:58), in the diagram editor: every corner
  looked chosen, and a click outside did not let them go.  Found:
  the choice did clear ("chosen: nothing"); the corners are always
  drawn filled yellow (`GeometryView` handles, `HANDLE_FILL`), the
  choice shown only by `LooksItem`'s dashed outline; `MiddleCircle`
  (white, a cross) and `EdgeHandle` (hollow, `HANDLE_LINE`) read as
  grey though movable.  Asked: #o81 one rule: yellow, hollow, filled
  when chosen; grey only when not choosable or movable, a hover
  saying why; #o82 the dashed outline kept for edges, boxes, arrows;
  #o83 the CAD editor too (`BOTH=1`); #o84 edge circles stay
  smaller.
* The user (11:05): #o81-#o84 agreed in principle; the bigger issue
  is one place for global rules, read by both sides, surviving the
  split into separate repositories.  Asked: #o85 the home a page of
  `layeredtree`'s guide (`guide/building/design_rules.md`), loaded on
  each side as an `aic` rule whose source is that page (`aic r source
  NUMBER FILE`; `Details.md` a copy refreshed each run); #o86 Claude
  drafts it from `T.g~1`'s Design Rules and the scattered conventions
  (#237, #a68, #c19, #o67, #o78, #o81); #o87 after the split,
  `easycadcam`'s copy sourced from a sibling `layeredtree` checkout;
  #o88 #o81-#o84 wait and land as the page's first new rule.
  `easycadcam`'s own rules: a page and rule of its own, adding only.
* The user (11:10): #o85-#o88 OK; add the rule, turned on for both
  sides.  The `easycadcam` clone paused again (11:15).  Done:
  `layeredtree/guide/building/design_rules.md` (Claude's draft: Seeing
  and Doing, The Tree, Circles (#o81-#o84 as the rule), Buttons
  (#o78)), in `building/SCHEMA.toml`'s order, `docs_html` run; the
  rule `R.ldr` (Layeredtree Design Rules, `RULES/8_Layeredtree_
  Design_Rules/`), its source that page, Active.  Both clones load
  it through the one `RULES/Active_Rules.md`.  Not done: `T.g~1`'s
  `Details.md` (the user's) still holds the old Design Rules;
  pointing it at the page is the user's call.  The circles (#S2,
  #o81-#o84) next.
* The user (11:25): #o89 the table editor's rename prompt moves into
  the tab holding the table; #o90 update `T.g~1`'s Details.md to
  point at the page; #o91 the circles step, agreed.  Found: the CAD
  editor already draws hollow/filled (`OutlineView` restyle,
  `outline_editor.py:2792-2855`); only `GeometryView` (diagrams) and
  grey-when-read-only remain.  Asked: #o89 follow-up (the table
  editor is `easycadcam`'s: a note to its clone, Claude's pick);
  #o92 keep the dashed outline too, fix the page's wording; #o93
  read only: grey, not choosable.  Estimate ~25 min (+9 suites).
* The user (11:18): do everything, a 40 minute limit (to 11:58), the
  recommended answers taken: #o89 a note to the `easycadcam` clone
  (its table editor), #o92 dashed outline kept, #o93 read only grey,
  not choosable.  `easycadcam` paused 11:18.
* Done: #S2 the circles (`GeometryView.circle_look()` (colour,
  filled; `None` in a view styling its own: `OutlineView`),
  `circle_chosen()` (corners `chosen_points`, edges `chosen_edges`,
  label/arrow ends, a polygon's middle), `show_read_only()` (grey's
  tooltip `read_only_message`, from `make_handles()` and
  `lock_changes()`), `paint_handle()` drawing with
  `tab_bar.paint_circle()` in every handle class's `paint()`; the
  middle's cross in ink; a read only press on a base-styled circle
  refused before it is chosen; `selection_changed()` and `choose()`
  redraw.  The fixed `HANDLE_FILL` brushes gone.  Tests
  `layeredtree/tests/qt/test_diagram_editor.CircleLookTest` (7),
  mutation-checked (1 survivor given `test_redrawn`).  #o90:
  `T.g~1`'s Details.md points at the page; #o92's wording fixed in
  the page.
* Full suites (11:24-11:29): all pass but the `easycadcam` Qt group,
  which printed no result (a crash?); run again.
* The user (11:40, while the suites ran): plan a refactor of the
  suites so `layeredtree`'s cover `layeredtree` alone and
  `easycadcam`'s only its own code.  Planned (in chat): #S1 a
  `coverage.py` command per side (worklist: `layeredtree` lines only
  `easycadcam`'s suites reach; #o53, #o54, #o57); #S2
  `layeredtree/tests/qt_app.example_window()` on `layeredtree.example`,
  its layers extended; #S3+ one module per step from the worklist
  (`window.py`, `views.py`, `window_exposed.py`, `app.py`, ...),
  `easycadcam` originals deleted once the new test covers the same
  lines, `BOTH=1`; last #o55.  Done when `layeredtree` >= 90% by its
  own suites, no combined loss, a guard test (#o56).  ~6-10 hours.
  Asked: #o94 plan into `T.t~5` reopened; #o95 targets; #o96
  `easycadcam` paused per round; #o97 guard test with the full
  suites only.  Mind: suites must run with `QT_QPA_PLATFORM=offscreen`
  (without it the `easycadcam` Qt group segfaulted twice, 11:29,
  11:34).

## Diagram Editor Issues (the user's tour, 2026-12-13 ~11:50)

The user (12:00): "a very good first release of that editor", to be
improved over time; "basic functionality is present"; more issues
will be added as found.
The test suite refactor (`T.t~5`) comes first (the user, #o99
asked); these wait, each fixed test first.

* #o98a: an arrow's ends ("line vertices") do not move with a box
  dragged around.  Seen in the guide's `layers.diagram.toml`: every
  arrow has `end_on = "tree"` but no `start_on`, its start being on
  (or just outside) a layer box's right edge, where `shape_at()`
  finds no shape; carrying is by `GeometryView.carry()`
  (`start_on`/`end_on`).  Claude's guess: snap an end lying within
  a few pixels of a box's edge onto it, and check the ⊕ drag carries
  too.
* #o98b: resting on a button shows a one-line description of what it
  does, in room kept for it (a line always there under the buttons,
  not a tooltip).  Claude: generic, for every button bar in
  `layeredtree`, and a line in `R.ldr`'s Buttons.
* #o98c: the ⊕ middle circle is a drag point like the others: a click
  adds its box to what is chosen (several at once), a drag moves all
  that is chosen (today a press chooses its box alone and drags it).
* Open: #o99 start `T.t~5` #S1-#S2 first (the worklist shows the
  diagram editor's own coverage); #q01 commit and push each passing
  step while the user is away.

## The Top-Down Editor (2026-12-14, #q50-#q74)

* The user's tour list: #q50 an arrow's ends rubber-band with a moved
  box (#o98a); #q51 a middle drag circle on arrows; #q52 several
  circles chosen, dragged together (#o98c); #q53 the drawing as its
  `.svg`; #q54 less room above the drawing; #q55 tabs with their own
  controls.
* Decided (the user, 08:00-08:40): the editor is reached by the page
  bar's [Edit: Diagram] (built, #o78); read top down: a tab bar as
  the window's (same colours and circles, drag to reorder, one tab
  always open, no eye), the focused tab's controls, one message line
  (red errors; place to settle, #q61/#q71), the drawing.  #q57 the
  order is the user's to find, then shipped; #q58 one tab open;
  #q59 a tab IS a mode (buttons, maybe a text field); #q62 a
  `TabPolicy` module, one policy per way tabs behave, tweaked over
  time; #q63 order and last tab kept per user, one Undo; #q64 what a
  mode changes: only a press on empty space and the controls shown;
  circles, pan, zoom, messages the same in every tab; #q65 MCP
  `editor_tab`, `state` says the mode; #q60 both editors one code
  (`BOTH=1`; `easycadcam` paused, `SHARED_NOTES.md`).
* Audit (08:45): the diagram editor's `button_tabs` is a
  `QTabWidget` (`ShownPageTabs`) of `BUTTON_TABS` (Most Common, Draw,
  Ink, Fill, View, Letters; words repeated across tabs), `status`
  under it (never red), the letters table under the drawing.  The
  CAD editor has the same button tabs (Most Common, Draw, View) AND
  a second row, `ViewTab` ([Drawing] look only, [SVG], [Edit]) with
  the file field and links; its `status` is red on a problem.  A
  press on empty space today lets go and pans (`press_empty()`).
  The window's `TabBar` is tied to `tabs.TabWindow` (eyes, glued
  tree tab, drags between windows).  27 test lines use
  `button_tabs`/`ViewTab`; MCP `outline_exposed.tab()` and the
  recordings name CAD's tabs.
* Asked (#q67-#q74): #q67 panning when an empty press draws (A the
  wheel held, B a [Choose] tab, C Space; Claude: A with B); #q68
  Undo, Redo, Delete, Fit at the tab bar line's right end; #q69 the
  CAD editor's two rows one; #q70 the letters table stays under the
  drawing, [New Letter] in a [Letters] tab; #q71 the message line
  under the focused tab's controls; #q72 the panels' inner tabs
  later; #q73 an order kept per editor kind; #q74 the window's rules
  stay in `tabs.py` this round.  Not yet answered: #S1-#S4 go on
  Claude's recommendations (#q68, #q71, #q73, #q74), the user's to
  overrule.
* The plan: #S1 `layeredtree/tab_policy.py` (no Qt); #S2 the
  editors' tab bar widget; #S3 the diagram editor on it; #S4 the
  message line, full suites; #S5 the CAD editor on it; #S6 [SVG] in
  the diagram editor; #S7 the modes, panning; #S8 several chosen,
  full suites; #S9 the arrow's middle circle; #S10 rubber bands;
  #S11 the room above the drawing, the tour; #S12 `design_rules.md`,
  full suites.
* The user (08:49): a pull, commit and push before each step and at
  each pause; first chunk #S1-#S4, 2 hours (08:49-10:49).
* Done: #S1 (`layeredtree/tab_policy.py`: `TabStrip` (names,
  `opened`, `focus`, `chosen`; `place()`, `focused()`, `reorder()`),
  `TabPolicy` (`start()`, `click_problem()`, `click()`, `choose()`,
  `dragged()`, `move()` as `Tabs.move_many()`, `kept()`,
  `restore()`, `click_quietly()`), `OneOpen` (`ALWAYS_ONE`).  Test
  `layeredtree/tests/fast/test_tab_policy.py`, mutation-checked.)
* Done: #S2 (`layeredtree/gui/mode_tabs.py`: `ModeTabs` (a row
  drawn from a `TabStrip` by its policy, `OneOpen` by default:
  `click()`, `click_name()`, `choose()`, `drop()`, `restore()`,
  `place_at()` by middles, `show_mark()`; callbacks `on_change`,
  `on_move`, `on_refused`; signal `focus_changed`), `ModeTab` (the
  window's colours by `tab_bar.paint_tab()`, a press and release on
  the circle chooses, on the name clicks, a move drags within the
  row), `ModeCircle` (`paint_circle()`).  No eye, no X.  Test
  `layeredtree/tests/qt/test_mode_tabs.py` (real mouse clicks and
  drags), mutation-checked.)
* Done: #S3 (both editors' button tabs are mode tabs: `GeometryEditor`
  `mode_tabs` (`ModeTabs` of `button_tabs_words`' titles),
  `mode_pages` (`flow_layout.ShownStack`, the open mode's controls),
  `tab_row` (a `FlowLayout`: the tabs, then `always_row`, wrapping
  under them when narrow; `test_flow_layout.EditorWidthTest` needs
  the CAD editor under 300 px), `always_words` (`ALWAYS_WORDS`: Undo,
  Redo, Delete, Fit, #q68, Claude's pick), never in a mode;
  `mode()`, `show_mode()`, `mode_changed()`, `keep_tabs()`,
  `tool_button()`; a refusal on `status`; `state` says `mode:`;
  `editor_kind` ("diagram"; `CADEditor` "mechdraw").
  `layeredtree/kept_tabs.py` (`FILE` in the clone's state,
  `editor_tabs.toml`; `None` in both suites' `tests/__init__.py`;
  `kept()`, `keep()`, `read_all()`).  MCP `editor_exposed.editor_tab`.
  `button_tabs` gone; `ShownPageTabs` now unused but for its test.
  Tests `test_diagram_editor.ModeTabsTest`, `test_kept_tabs`,
  `test_outline_editor.test_button_tabs` updated; mutation-checked.
  Mind: a stray `git stash` (no checkpoint first) was popped back at
  once, nothing lost.)
* Done: #S4 (`layeredtree/gui/message_line.py`: `MessageLine` (a
  `ShortLabel`: `say(text, problem=)` red for a problem, `show_hint()`,
  `redraw()`, `text()` the whole message, `displayed()` as drawn,
  `watch(widget, hint)`; one line tall when empty), `HintWatcher`
  (Enter shows a widget's `hint` property, Leave the message again).
  Both editors' `status` is one, under the open mode's controls
  (#q71, Claude's pick); `GeometryEditor.button_help` (`BUTTON_HELP`;
  `CADEditor`'s `CAD_HELP`), `help_of()` (`[LABEL]: what it does`),
  `say_problem()` (tab refusals); the base's view refusals and the
  CAD editor's problems red.  Tests `test_message_line` (new),
  `test_outline_editor.test_every_button_helped`, `test_problem_red`;
  mutation-checked.)
* Full suites after #S4 (09:05-09:15): all pass but the known:
  `layeredtree` Qt `test_tab_bar.PanelTest.test_long_message_shortened`
  (#q49: passes alone, fails in the whole group, also in the daily
  run before #S1: the top line's tooltip empty, a message said after
  it?), `easycadcam` `solidcraft` (#q46), `lcnc` not run.  Coverage
  `layeredtree` 90%, `easycadcam` 86%.  The chunk #S1-#S4 done at
  09:16; the GUI restarted for the user's look.
* Decided (the user, 09:20-09:40): #q75 room above the drawing in
  #S11; #q76 a panel's inner tabs ([Fields] [Diagram]) are `OneOpen`
  `ModeTabs` (#S5b); #q77 tabs: rounded tops, square bottoms;
  buttons all four rounded; #q78 C: a red message goes at the next
  action that works, and fades from 60 s to 25% of its contrast at
  120 s; #q79 the CAD editor's one row: [Drawing] [SVG] [Most Common]
  [Draw] [View] (the file field and kind link on [Drawing]'s
  controls; [Edit] goes); #q67 E: the mouse is the same in every
  mode (a press on empty space pans and lets go, the wheel zooms, a
  circle or shape is chosen and dragged; new things by buttons); a
  mode changes only the controls shown and whether the drawing may
  change; #q80 two tab behaviours (window, one open), at most four
  ever.  Open: #q70 (letters table, #S6), #q51 (arrow drag detaches?,
  #S9).
* Done: #S4b (`layeredtree/guide/building/design_rules.md`: Modeless
  names a drawing editor's tabs; new Messages and Tabs sections;
  Buttons: four rounded corners, the hover line; `docs_html`; the
  rule's copy refreshed by `aic`).  The user concurred (09:40).
* The second chunk (10:17-13:16, the user out): #S5, #S5b, #S6, #S7,
  #S8, suites, #S10; a pull, commit and push between steps.
* Done: #S5 (#q77-#q79).  `TabStrip.barred` (why a tab can not open;
  greyed, its tooltip and a refused click saying why),
  `TabPolicy.set_barred()` (an open tab barred hands over to the first
  not barred); `ModeTabs.set_barred()`; mode tab names
  `ShortenedName`s, tabs `Preferred` wide so a narrow row shortens
  them.  `tab_bar.TAB_CORNERS` (rounded tops, square bottoms) in
  `paint_tab()`; `show_mark_at()` shared by both rows.
  `MessageLine`: `clock`, `since`, `fader` (`FADE_TICK_MS`),
  `contrast_at()`, `faded()`, `clear_problem()`; the same problem said
  again keeps its age; the window's top line is a `MessageLine`; a
  mode change clears a problem.  The CAD editor: one row, `BUTTON_TABS`
  starting ("Drawing", ()), ("SVG", ()); `first_mode` "Most Common"
  (base `GeometryEditor.first_mode`); `drawing_tabs()` returns the
  stack only; [Solid], the links and the file field on [Drawing]'s
  controls (`fill_tab()`); `tab()`/`show_tab()` adapters over the
  modes (`EDIT` = the first of `CHANGING_MODES` not barred);
  `mode_changed()` -> `apply_mode()` (was `tab_changed()`);
  `set_read_only()` bars `CHANGING_MODES` (Most Common, Draw) with
  `LOCKED_MESSAGE` or `TOOL_MESSAGE` ([View] stays, look only);
  `move_file()` and the file field follow `locked`/`tool_values`, not
  the mode.  MCP `outline_exposed.tab` clicks a mode tab ("Edit" gone).
  Tests updated (`test_tabs`, `test_button_tabs`, `test_solid_button`,
  `test_outline_link`, `test_file_field`, `test_tab`) and new
  (`BarTest`, `test_barred`, `test_tab_corners`, `FadeTest`,
  `test_tab_click_clears`); mutation-checked.)
* Done: #S5b (#q76: `layeredtree/gui/panel_tabs.py` `PanelTabs`: a
  panel's inner tabs as one-open `ModeTabs` (`row`, rebuilt by
  `redraw()`; `None` while no page has a tab) over a `QStackedWidget`,
  keeping the `QTabWidget` calls the panels use (`addTab()`,
  `insertTab()`, `removeTab()`, `indexOf()`, `widget()`, `count()`,
  `tabText()`, `setTabVisible()` (the current one hidden hands over,
  as Qt), `isTabVisible()`, `currentIndex()`, `currentWidget()`,
  `setCurrentIndex()`, `setCurrentWidget()`, `currentChanged`);
  `click_label()`; a drag reorders the pages (`tabs_moved()`), hidden
  pages keeping their places.  `Panel.tabs` is one.  The recorder
  records a click on a panel tab's name (`RecordedActions.mode_tab()`,
  `panel_tab`), not on its circle nor a drag.  Tests
  `test_panel_tabs` (new), `test_recorded_presses`,
  `test_recorded_actions`, `test_tab_bar` (they click the row);
  both Qt groups pass; mutation-checked.)
* Done: #S6 (#q53: the diagram editor's [SVG] tab, first in
  `BUTTON_TABS` (`SVG_MODE`), look only (`look_only_modes`): the base
  `GeometryEditor` has `picture` (`QSvgWidget`, the CAD editor's now
  the base's), `stack` (view or picture), `held_read_only` (the file's
  or the caller's), `apply_mode()` (picture and changes greyed in a
  look only mode; called by `set_read_only()` and `mode_changed()`),
  `show_svg()` (`drawing_svg()`, kept to its shape; `CADEditor`
  overrides it with `outline_sheet()`, and `apply_mode()` with its
  own); `first_mode` "Most Common" for both.  Tests
  `test_diagram_editor.SvgModeTest`, the tab places in `ModeTabsTest`
  and `test_message_line` moved; mutation-checked.)
* Done: #S7 (#q67 E: modes never touch the view's mouse handling, so
  choosing, dragging, panning and zooming are the same in every mode
  by construction.  A press on the [SVG] picture says in red
  `LOOK_ONLY_MESSAGE` (`GeometryEditor.eventFilter()` on `picture`,
  both editors); the CAD [Drawing]'s refusal was red already.  Stale
  "[Edit]" wording fixed: `READ_ONLY_MESSAGE` ("This tab only shows the
  outline: [Most Common] or [Draw] changes it."), `TOOL_MESSAGE`, the
  kind link's tooltip, docstrings.  Tests `SvgModeTest.test_press_refused`,
  `test_outline_editor.test_tabs`; mutation-checked.)
* Done: #S8 (#q52, #o98c: `GeometryView.press_thing()`: a press on
  a thing or its circle adds it to what is chosen, a drag moves all
  that is chosen, a press on one already chosen released undragged
  lets it go; used by `press_empty()`, `MiddleCircle` (the ⊕, its
  release left to the view's `after_release()`), and a label's
  `LookHandle`.  An arrow's end (`grab_handle(handle, at)`) adds its
  arrow, a drag moves that end alone, pressed again undragged lets the
  arrow go (`drop()` lets go).  Corners unchanged (their own
  selection).  Tests `test_middles_chosen_together`,
  `test_arrow_end_adds`, `test_label_drags_chosen`; `test_carried`
  lets go before each drag (everything chosen now moves together);
  mutation-checked (two guards found dead and removed).)
* Full suites after #S8 (10:52-11:02): `layeredtree` all pass (#q49's
  test too), 90%; `easycadcam` all pass but `solidcraft` (#q46), `lcnc`
  not run, 86%.
* Done: #S10 (#q50, #o98a: `EDGE_REACH` (0.25 grid steps),
  `segment_distance()`, `GeometryView.edge_at()` (a circle's or
  polygon's edge, closing edge too), `edge_riders()`; `move_chosen()`
  attaches the ends on no shape lying on a moving shape's edge before
  it moves (`start_on`/`end_on` set, saved), so `carry()` drags them
  live as rubber bands; `settle()` puts a dropped end on a shape it
  is in, else whose edge it is on.  Checked on a scratch copy of the
  guide's `layers.diagram.toml`: every arrow end finds its box (starts
  P1-P4, ends `tree`).  Tests `test_diagram_editor.RubberBandTest`
  (8); mutation-checked (one guard found useless and removed).)
* The chunk ends (11:07, well inside 13:16): #S5, #S5b, #S6, #S7, #S8,
  #S10 done, the full suites after #S8 clean.  Left for the user:
  #S9 (#q51: does dragging a whole arrow detach it?), #S11 (#q75, the
  room above the drawing, with the user's eyes), the tour; `easycadcam`
  stays paused.
* The user (12:45-12:55): #q51 an arrow's middle circle (#q82); #q81
  ends attach and detach intuitively (already above the edge circles,
  z 2.0 over 1.5: the user could not see them since an arrow's end
  sits on a box edge's middle circle, same look); #q83 the ⊕ means
  everything in the polygon; #q84 the rule into `design_rules.md`.
  #q85 (the user's tour edits to the guide's `layers.diagram.toml`
  and `.svg`): the user (13:05) said delete them; restored to `HEAD`
  (kept in `hg`).
  A one hour chunk, 12:55-13:55.
* Done: #S9 (`LINE` handles: a `LookHandle` at each arrow's middle,
  `HANDLE_PIXELS` like an edge's; `grab_handle()` gives it to
  `press_thing()`; `settle()` re-attaches the ends where dropped.
  Test `RubberBandTest.test_arrow_middle`, mutation-checked.)
* Done: #S9b (`GeometryView.gather()` once at a drag's start
  (`drag_chosen()`'s `starting`; a key move gathers each step):
  `swept` = `shapes_inside()` (a polygon by its corners, a circle by
  its four extremes, inside or on an edge of a moving shape,
  `inside_shape()`, `held()`); `attach_riders()` puts labels and
  arrows' ends on no shape on a moving one (`holder()`); replaces
  `edge_riders()`, which swept up ends a box passed over.  Tests
  `ContentsTest` (6), mutation-checked (the circle's center check
  and `holder()`'s `edge_at()` found redundant, removed).  On a
  scratch copy of `layers.diagram.toml`, every boxed label attaches;
  the caption "Layers" (outside) stays.)
* Drafted: #S9c (`design_rules.md` Circles: the drag and middle
  circles bullet, the lesser handle naming an arrow's middle), not
  committed: the user's to agree.
* Full suites after #S9b (13:03-13:14): `layeredtree` all pass, 90%;
  `easycadcam` all pass but `solidcraft` (#q46), `lcnc` not run, 86%.
  The GUI restarted for the user's tour.

## One Foundation for Both Editors (2026-12-14 13:20-)

* The user's tour of #S9-#S9b (13:15): "working quite well".  Found:
  a box dropped over a label, the label stuck to it on the next drag
  (#q86: attach only by dropping the thing itself); label text is
  edited only in [Draw]'s unnamed field with Enter (#q88: a "Text:"
  field and [Set Text] on the tab line).  Then: circles must never
  land on one another (#q89); a label's circle left of its text
  (#q90); what is chosen highlighted, a halo (#q91); bindings made
  explicit.
* The user wants a foundation for the CAD outline editor too, where
  polygons share corners: #q92 a binding module, no Qt (anchors,
  riders, the closure of what moves), agreed; #q93 A a chosen
  polygon's shared corners move, the unchosen neighbour stretches,
  its riders stay (expect cases not foreseen: each a numbered issue,
  a failing test first); #q87 shapes bound too; #q96 `locate(point)`
  on `drawing/values.py`'s `_inside()`, `_on_edge()`, `crossings()`,
  `poking_out()`, `circle_in_loop()`: corner > edge (named by its
  corners, with a fraction; a shared edge has no owner) > innermost
  shape > none, the reach in screen pixels; #q97 CAD's parent tree
  (`Outline.parents()`, `place(on=)`) moves into the base `Geometry`
  as the one shape binding (interface change accepted, `BOTH=1`;
  levels and heights stay CAD's); #q98 one selection model for both
  editors (a corner, edge, shape, label, arrow, dimension, CAD's
  origin or axis); #q99 an audit first (both views' choosing,
  dragging, dropping, parents; what CAD keeps: solver, mirrored
  halves, revolve, hides, holes, cuts, levels), every blocker asked
  at once, steps finalized after.
* `easycadcam` is totally paused for the whole refactor (the user).
* Issue numbers: after #q99 comes #s01 (the base's series #m, #o,
  #q, #s; never three digits); Claude wrongly wrote #q100.
* #S9c (`design_rules.md` Circles) stays uncommitted; it will be
  redrafted with the binding rules.
* The audit (#q99, 14:41-15:00, read only).  Found:
  * Two ways of choosing in the base `GeometryView`: whole things
    (`chosen`, `also`: polygon, circle, label, arrow; `press_thing()`,
    `move_chosen()`, `settle()`), and corners, edges, dimensions
    (`chosen_points`, `chosen_edges`, `chosen_dimensions`;
    `select_point()` adds as the latest, never toggles).  A corner is
    dragged by Qt's own movable item (`CornerCircle.itemChange()` ->
    `corner_moved()`): that corner alone, whatever else is chosen.
    `EdgeHandle` pulls a new corner out; a click chooses the edge.
  * `OutlineView` uses only the second: `make_squares()` (no ⊕, no
    label or arrow handles), `select_point()` (codes: corners, mirror
    codes, `ORIGIN`), `select_edge()` (axes as `(axis, -1)`),
    `press_empty()` (origin, axis, else clear; never `press_thing()`),
    `after_release()` without the base's (so #S8-#S10 never reach
    CAD), `drag_corner()` (snaps to neighbours, `snapped()`), `wanted`
    ([Dimension] takes the last two chosen points: order matters),
    `armed` fillet clicks, `restyle()` draws its own circles, [Hide]'s
    band.  57 uses in `outline_editor.py`, 54 in its tests.
  * CAD's parents live in `levels` -> `RegionEntry.on`, tied to
    heights (`Outline.place()`, `parent_of()`, `parents()`); a
    revolved outline has `revolved` (`RevolvedEntry`: shape, role),
    no `on`.  `parent_problem()` checks "wholly inside" with
    `values.poking_out()`, `circle_in_loop()`.
  * CAD's other things: holes (`Hole.at`, a free point, like a
    label); cuts (`Cut.vertices`) and attachments (`Attachment.at`, a
    corner name) ride with corners already; dimensions by corner codes
    (`follow()`); labels and arrows drawn by `look_marks()` but no
    buttons (#m76).
  * Asked #s01-#s08 (blockers), steps #S12-#S19 proposed (~6 h).
* The user (14:50): #s04-#s08 agreed; #S12-#S14 now, 2.5 hours.
  #s01-#s03 not answered: Claude goes on with its recommendations
  (#s01 a corner drag moves all chosen; #s02 a second click lets a
  corner or edge go; #s03 B one parent table in the base, CAD's
  levels keep heights and roles, 7.1 and 1.2 files read), the user's
  to overrule before #S13.
* Done: #S12 (14:48-14:52, `00a130a`): `layeredtree/drawing/bindings.py`
  (no Qt): `Layout` (points, names, polygons as loops, circles as
  center and radius, parents; `corner()`, `corners_of()`, `edges()`
  each once, `area()`, `holds()`, `shapes()`), `layout_of()`,
  `locate()` (corner > edge with `fraction_along()` > smallest shape
  holding it > none), `standing_on()`, `Moves`, `moves()` (chosen
  shapes and those standing on them whole; shared corners stretch a
  neighbour, #q93 A), `rider_shift()`.  `values.py`'s
  `strictly_inside()`, `on_loop_edge()`, `edge_distance()` made
  public.  Test `layeredtree/tests/fast/test_bindings.py`.
* Done: #S13 (14:52-15:06, `fd0c2ca`, `BOTH=1`): a shape's parent is
  its own `on` (`Polygon.on`, `Circle.on`; `Geometry.shapes()`,
  `shape_named()`, `parent_of()`, `set_parent()`, `parents()`;
  `rename_shape()` follows it, `drop_shape(shape, parent)` stands the
  children on the gone shape's parent; reader `parent_named()`,
  `parents_check()`).  Diagram format 1.3, outline 7.2 (a 7.1
  region's `on` still read); `RegionEntry` is shape and role; the
  `Outline` overrides of `rename_shape()`/`drop_shape()` now call the
  base's (a renamed CAD shape lost its look before); a revolved
  outline keeps parents with no levels.  19 shipped drawings
  converted.  Tests `test_diagram_file.ParentsTest`,
  `test_outline_tree` (`test_rename_and_drop`, `test_revolved_parent`,
  `test_refused` in both forms).
* #S14 (15:06-): `layeredtree/drawing/anchors.py` (`Anchor`, `Place`,
  `BindingError`, `KEYWORDS`: "corner" and "edge" are never shape
  names; text: "" none, a bare shape name, `corner NAME`, `edge A B
  ALONG`); the reader takes any anchor in `inside`, `start_on`,
  `end_on`; `Geometry.change_anchors()` (from `rename_vertex()`,
  `forget_vertex()`, the view's `prune_corners()`).  The view:
  `bind_reach()` (`REACH_PIXELS` 6 on screen), `shape_layout()`,
  `chosen_corner_names()`, `move_chosen()` through `moves()` and
  `rider_shift()`, `container()`, `settle()` binds what is dropped
  (`locate()`; a shape to its smallest holder); gone: `gather()`,
  `swept`, `carry()`, `edge_at()`, `inside_shape()`, `shapes_inside()`,
  `held()`, `holder()`, `attach_riders()`, `shape_at()`,
  `EDGE_REACH`, `segment_distance()`.  #s01: `corner_moved()` moves
  all chosen when its corner is chosen (`set_corner()` alone
  otherwise); #s02: `CornerCircle.was_chosen`, `let_go_point()`,
  `let_go_edge()` (CAD's corners toggle too; its `test_selection`
  updated).  The guide's 7 diagrams given their bindings once
  (`locate()`, 0.25 reach).  Tests `test_diagram_editor.BindingTest`
  (replaces `RubberBandTest`, `ContentsTest`),
  `test_diagram_file.AnchorsTest`; mutation-checked.
