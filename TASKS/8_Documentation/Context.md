# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-04 11:15 (twelfth time;
the history in `hg` and `git`: `hg cat -r af9c02742479
TASKS/8_Documentation/Context.md` holds this morning's discussion
answer by answer, #e86-#f26, with the options dropped; `hg cat -r
c87d1cf0b3fb ...` the 2026-12-03 evening's tour).  Issue numbers are
shared by every task; the next is in `TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-05; resume here after `/clear`)

* Squeezed 2026-12-05 22:00 (thirteenth time): the evening's run log,
  answer by answer, is in `hg cat -r d0ef7792cef0
  TASKS/8_Documentation/Context.md`.  Details.md's "### Layers" is
  the design (#h27-#h63); git `ab35b46`..`38ea310` the steps.
* Built and pushed (#S1-#S10, all of Details.md's Steps):
  * #S1-#S2: `scraftcam/` = `__init__.py`, `__main__.py` (`#!`, +x),
    `README.md`, `program/` (all code, relative imports;
    `program/places.py` every path), `layers/` (`guide/`,
    `example_shop/`, `example_notes/`), `data/`.  `python3 -m
    scraftcam`.
  * #S3: `program/formats.py`; every shared TOML `format = "N.M"`
    (shop files `"1.0"`, outlines `"7.0"`, assemblies `"2.0"`,
    `_order.toml`, `_copies.toml`, `sources.toml`, `_seen.toml`,
    `_followed_notes.toml`); a newer M read, never written.
  * #S4: `program/layers.py` (union, `NAME.N`, Windows' names);
    `books.DOCS` is the Guide, its README the root page; no "Shops"
    node; [Add Shop] on the root's panel.
  * #S5: notes a tree, `~/scraftcam/notes/` (`guide/...`,
    `shop/...`), 700; the first note asks where (`notes =`); page
    copies gone.
  * #S6: the Browsing tab ([Browse], `gui/browsing.py`): the user's
    shop with the library and followed shops mixed in, others grey
    `NAME (layer)`, `NAME.N`, each layer's root at the end; New
    buttons and [Undo] work there.
  * #S7: `Your_Shop_Please_Rename` while the library is the only
    shop; the first drop asks where, makes it, `git init`s
    (`38ea310`: a drop in the tree reaches it).
  * #S8: followed notes in the page, "Note (NAME):", six colours, the
    "Notes:" boxes (`hidden_notes`), own first (#h44), underline on
    shared words (#h43).
  * #S9: `_seen.toml` at the notes root (hash and time per file).
  * #S10: [Add Source] on Browsing (Kind: archive, git, hg,
    directory); `_layer.toml` (`kind`, `name`); shops in the shop's
    `sources.toml`, notes in `_followed_notes.toml`; [Update Source],
    [Remove Source]; a dropped tool brings its template (#h76).
    `python3 -m scraftcam.program.make_pat DIR`: Pat's shop and
    notes, to test with (#h83, #h84).
* Tests: fast 639 OK; Qt 646 with the same 8 old failures
  (`test_gui_recorder`, `test_gui_layout` x3, `test_page_find`
  #h20, `test_play_tutorial`, `test_new_note_shown` in a full run).
* The tour (2026-12-05 evening; scratch home `scratchpad/tour/home`,
  shops and notes `scratchpad/tour/scraftcam/`, Pat in
  `scratchpad/tour/pat/`; start: `python3 -m scraftcam --mcp 8765
  --wait`, then `client --port 8765 call start home=...
  shop=.../Your_Shop_Please_Rename/shop.toml`; layouts emptied
  first).  #h89 (the first shop by a drop) passed after `38ea310`.
  #h90-#h95 not yet tried (Browsing; follow Pat's shop; a drill
  brings its template; Pat's notes; the Pat box; [Remove Source]).
* 2026-12-06: the user wanted consistency checks; that grew into how
  they show.  Discussion answer by answer: `hg cat -r d6089ca968be
  TASKS/8_Documentation/Context.md`.  Decided (#i01-#i27):
  * The checker reports only, never fixes (#i06); runs everywhere:
    a command, a test over the package, at the GUI's start and after
    each change, on a source followed (#i04).  Two issue layers,
    "Important" (unreadable or refused, no template, duplicate name
    or id, bad name, origin gone, notes in a shop, orphaned note) and
    "Other" (missing README, backups, detached note, spelling, long
    path, stale html) (#i13, #i14), in `~/scraftcam/issues/` (#i07);
    a broken issues file is said on the top line (#i21).
  * Issues are notes on a whole node (no words), as are Claude's
    findings, in a notes layer "Internal" at `~/scraftcam/internal/`
    (#i18, #i19, #i26); a node's notes: "listed by layer, then
    alphabetically", numbered (#i22).
  * Marks: the node, or its nearest open ancestor, ends
    `(Important:3, Other:1)!` (#i08, #i11); a press opens down to the
    issue nodes, on the node selects it (#i12); the lines at the top
    of its panel and in its [Preview] (#i09).  No issues tab.  The
    tree's page icons go (#i14).
  * Layers: one checkbox per layer, at the top only, in its colour;
    every layer shown and switchable, own shop and notes too
    (#i15.2, #i16); the page's "Notes:" boxes go.
  * One tree (#i17): the switches decide what it holds; Browsing
    goes.  Others' items merge into the shop last clicked, grey,
    `drill (Pat)` (a layer's first word when unique; replaces
    `NAME.N`, #i20.1); before the user has a shop, each other shop is
    its own top node beside `Your_Shop_Please_Rename` (#i27).
  * The top level: the user's shops, "Private Notes" (a child per
    noted page, orphans marked, #i02), the Guide when switched on (a
    layer, on by default, its front page opened at every start,
    #i23), a design when open; no "scraftcam" root, [Add Shop] on the
    top line (#i03).
  * Generic code (layers, switches, issues, node notes) in
    `program/overlay/`, shop checks through a hook (#i25): the user
    sees these as features most GUIs need.
  * The tutorial layer: its own task, `T.tl2~6.12.1` (#i24).
* Steps (this round; no blockers): #S1 the checker
  (`program/overlay/checks.py`, `program/shop_checks.py`, `python3
  -m scraftcam.program.check_layers DIR...`, tests); #S2 node notes,
  sorted, numbered, the "Internal" layer; #S3 the issues layers
  written, when the checker runs; #S4 the switch row ([Add Source]
  and a source's ▾ Update/Remove there; `hidden_layers`); #S5 one
  tree (Browsing deleted); #S6 the marks, the press, panel lines,
  page icons gone; #S7 the top level; #S8 tidy, Details.md's Layers,
  suites, tour.  Each tested, committed and pushed.
* Still open from the tour: #h87 (the [Preview] squirms on hover),
  #h88 (too few `README.md`s: now an "Other" issue); #h90-#h95 (the
  Browsing tests) are replaced by #S5's one tree.
* 2026-12-06 08:46: the user agreed #S1-#S8 (#i28a: the 8 old Qt
  failures stay, compared against); #S1-#S4 within an hour.
* #S1 done (08:55): `program/overlay/checks.py` (generic: `Issue`,
  `Severity`, `Report`, `walk()`, `name_checks()`: bad names, case
  clashes, long paths, backups; `check_layers(layers, hooks)`);
  `program/shop_checks.py` (`CHECKS`: refused/unreadable `.toml`
  by each kind's own format, no template = kind not built in and no
  `.kind.toml`, origin gone, notes in a shop, orphaned/detached
  notes, missing `README.md` (not `docs/`, `instances/`), stale
  `.html`); `python3 -m scraftcam.program.check_layers [DIR...]`
  (exit 1 on Important).  `tests.fast.test_layer_checks` (10,
  mutation-checked).  The package: no Important; Other = 49 item
  directories with no `README.md` (#h88) and `guide/tree.md~`.
  #i29: spelling waits for a dictionary.
* #S2 done (08:57): `notes.Note.node` (a note on the whole node,
  `"node": true` in its anchor; never detached); `node_notes()`
  orders them (one's own, then each layer in turn, each
  alphabetically, case ignored); `with_notes()` shows them numbered
  under the page's title between `***` lines ("Note (NAME):"),
  `under_title()`; the "Internal" layer (`INTERNAL_NAME`,
  `internal_tree()` = `~/scraftcam/internal/`) read first among the
  followed (`followed_notes()`); `note_bar` marks no words for them.
  `tests.fast.test_node_notes` (6, mutation-checked).
* #S3 done (09:01): `program/issues.py`: each issue a node note
  (`node_page()`: a directory's `README.md`, a page itself, another
  file its item's page, "`FILE`: " before the text; "In LAYER: "
  for a layer not the user's); `write_issues()` rewrites
  `~/scraftcam/issues/important/` and `other/` (unchanged files
  kept, gone ones and empty directories removed); `broken()` for
  the top line (#i21); `Checker` checks read only layers once
  (`forget()` after a fetch).  `notes.home_layers()`: Important,
  Other, Internal, read before the followed.  `App.check_layers()`
  at each `reload_tree()` (none without settings),
  `checked_layers()`; `check_layers(layers, hooks, checked)`.
  Tests: `tests.fast.test_issues` (7, mutation-checked),
  `tests.qt.test_issue_layers` (2).
  #i30: a reload's check of one's own shop costs ~0.2 s (the reader
  0.08, stale `.html` 0.06); a thread later if it shows.
* #S4 done (09:12): the switch row under each window's top line
  (`gui/layer_switches.py` `SwitchRow`: "Layers:", a box per layer
  in its colour, a ▾ Update/Remove on each followed source, [Add
  Source] at the end; hidden with no settings).  `App.switches()`
  (one's own shops, `mine`, Important, Other, Internal, followed
  shops and notes, the package's; `overlay/switches.py`: `Switch`,
  `HIDDEN_LAYERS`, `MINE`, `FIXED_COLORS`, `color_of()`),
  `App.switch_layer()`; `Window.switch_layer()` reloads every page,
  `add_source_here()` (floats over the panels), `source_chosen()`.
  "mine" off hides one's own notes (`doc_viewer`, `note_bar`).  The
  page's "Notes:" boxes are gone.  Settings `hidden_layers` (an old
  `hidden_notes` read as it).  MCP: `layer_switches`,
  `layer_switch` (replaces `notes_layer`), `layer_source`,
  `layer_add_source`; the audit routes them.  Tests:
  `tests.qt.test_layer_switches` (5, mutation-checked),
  `test_settings.test_hidden_layers`; `qt_app.pat_garage()`.
  Shop layers' switches are kept but change no tree until #S5.  The
  Browsing tab's [Add Source] and the panels' [Update Source]/[Remove
  Source] stay until #S5 deletes Browsing.  `test_gui_layout`'s 3
  failures are the old ones (checked against `a331db1`).
* 2026-12-06 09:14: the user asked for #S5-#S8 in another hour (no
  blockers; #S8's tour is the user's).
* #S5 done (09:25): one tree; Browsing deleted (`gui/browsing.py`,
  `tests/qt/test_browsing.py`, [Browse], MCP `browsing`,
  `browse_select`).  `gui/one_tree.py` (no Qt): `short_names()`
  (a layer's first word when unique, #i20.1), `marked()` (grey:
  `Node.layer`; `every=False` names only a lone layer's top),
  `merge()` (a differing file is `NAME (Pat)`, no `NAME.N`),
  `one_tree()`.  `App.shop_layers()` (switched on; the library is
  `LIBRARY_LAYER` "example_shop"), `tree_shops()`, `merge_target`,
  `clicked_shop()` (from `Window.select_item()` on one's own node);
  `switch_layer()` reloads the tree.  `TreeView` greys
  `node.layer` nodes (`views.OTHER_LAYER_COLOR`).  Tests:
  `tests.fast.test_one_tree` (4), `test_layer_switches` (+2), all
  mutation-checked; `test_gui_window`, `test_follow_pat`,
  `test_first_shop`, `test_window_exposed`, `test_gui_app` follow.
  The panels' [Update Source]/[Remove Source] remain on a lone
  source's root (before one has a shop).
* #S6 done (09:35): marks `NAME (Important:3, Other:1)!` on a
  node's own issues, plus those under it while closed
  (`TreeView.mark()`, `labelled()`, `remark()` on open/close,
  `show_issues()` after each fill; search counts keep them); a
  press on the mark opens down to the nodes with issues
  (`on_mark()`, `mark_left()`, `open_issues()`), on the name
  selects as before.  `App.issue_places`, `node_issues()` (an
  issue's file, else the nearest node above; `NAME/NAME.toml` and
  `shop.toml` stand for their directories).  `Window.issue_lines()`
  -> `Panel.issue_lines` (red, under the title) and the [Preview]'s
  empty text (`TreePreview.lines_of`); a page shows them as node
  notes already.  The tree's page icons are gone (no room, no
  drawing, no press; `DOC_ROLE` kept for `doc_page`, which now
  opens the page directly).  MCP `issue_mark`.  Tests:
  `tests.qt.test_issue_marks` (3); one mutation survives
  (`open_issues()`'s parent loop: something else opens the branch
  in the bare tree; not found in time).
* #S7 done (09:46): no "scraftcam" root: `whole_tree()` returns a
  holder (`TOP_PATH`, never shown; `Window.redraw()` fills its
  children): one's shops, Private Notes (`NOTES_PATH`,
  `tree.notes_node()`, `App.private_notes()`: a child per notes
  file, `KEY (orphaned)` when no candidate page is there; gone with
  `mine` off), the Guide (`ROOT_PATH` kept as its path, kind ROOT,
  its page the front page, its pages under it; gone with `guide`
  off; `open_start_page()` opens it), the design.  [Add Shop] on
  the top line (the panel's button hidden).  `show_undone_tree()`
  never jumps to a notes file.  `shown_notes()` says "no page is
  shown" with no panel (it raised `IndexError`).  Tests:
  `tests.qt.test_top_level` (4, mutation-checked);
  `qt_app.unwrapped()` skips Guide and Private Notes; others moved
  to the top line's [Add Shop].
  #i31: `test_tree_preview` fails after `test_tab_bar` in one run
  (so at `e7d9f76` too); alone it passes.
* #S8 done (09:55) but the tour: Browsing-era comments brought up
  to date; Details.md's Layers updated (One Tree and the Switches;
  Checks and Issues; the second round's steps; marked as Claude's
  for the user to revise).  Suites: fast 667 OK; Qt 662 with only
  the old failures (`test_gui_recorder`, `test_gui_layout` x3,
  `test_new_note_shown`, `test_page_find.test_no_trail_of_tabs`
  #h20, `test_play_tutorial`); `test_page_find.test_search` now
  takes the hits in tree order from the Guide (the last top node).
* Next: the user's tour of #S1-#S7 (the switch row, one tree, marks,
  Private Notes, the Guide switch, [Add Shop] on the top line).
  * #f35: [Delete Note] on the note editor's top line, beside
    [Done] ([Undo] brings it back); Backspace in an already empty
    note deletes it.
  * #f36: a notes summary as the manager's list: "18 notes", rows
    `1. "WORDS" ("first few words...") NN%`, [→], [Change Words],
    [Delete] kept; detached last, "detached" for the percentage.
    #f36a: NN% is how far down the page's Markdown the words are, by
    line (the user: the formatted text moves as it is resized).
* Asked, not answered: #f34 (the user can not delete "Note:" in the
  editor): b. keep "Note:" out of the left side, the label only on
  the page as shown (recommended), or a. it meant deleting the note
  (#f35).  #f36b: a line at the page's top, "18 private notes",
  opening the manager (recommended).
* Then #S4b, the "Markdown in 1 minute" page (#f16).
* #f29 (not fixed): an outer scroll bar on a short panel, the
  [Document] tab too: the panel's `scroller` sizes `inner` by
  height-for-width from its word-wrapped labels and the tabs'
  preferred heights; a smaller preferred height or size policy on
  the tabs did not remove it.  A panel-wide question for later.
* #f27: a stray `ValueError` traceback (`own.toml` not under
  `example_shop`) printed by `tests.qt.test_recorded_actions` and
  `test_mcp_audit`, at `dc20557` too; the tests pass.
* Then: #e62 (Emacs not raised on KDE Wayland, deferred); #e77
  (#e63's preview start tab: check); #f18 (the user sees the
  manager's [→] into the editor first); the shipped pages (#S14:
  ~45 min of drafting, then the user's review).  Not yet tried by
  the user: #e39d-#e39i.
* The user writes pages in Emacs; Claude never regenerates pages
  while the user edits (the `pre-commit` hook does, #d78); the hook
  stops a commit when the user's `.md` changed: `git add` the
  regenerated `.html` and commit again.
* The tour's set-up: the 2026-12-03 session's scratchpad `tour/`
  (`/tmp/claude-1000/...-scraftcam/eb9fc99e-.../scratchpad/tour`):
  `copy/` (refresh its code with `rsync --include='*/'
  --include='*.py' --exclude='*'`, keeping the user's edited
  `docs/basics.md`), `home/` (empty `layouts/` first),
  `scraftcam/notes.md` (the user's notes on "A green tab", "eye"
  icon, document" icon).  `python3 -m scraftcam.run --mcp 8765
  --wait` from `copy/`, then `client --port 8765 call start
  home=tour/home shop=copy/scraftcam/example_shop`.

## Private Notes: The Design (the user, 2026-12-04)

* Purpose: notes are Markdown, all of them (#e99), and their writers
  learn Markdown by seeing the page's own around their note and the
  page updating as they type (#f10, #f11).  Keep it simple; personal
  settings (an "Expert" setting, the user's own editor, #e75c) come
  later, as saved settings, never a mode (#f26).
* Three ways in, each one press from what is shown (#f04):
  * Make a note now: highlight words, press [Private Notes]
    (renamed from [Attach Private Note]).  The words must be unique
    on the page and overlap no other note's words, else it is
    refused, saying so (#e93, #e98); the live count while dragging
    stays.  The note editor opens on an empty note, cursor in it
    (#f19).
  * Edit this note now: a click on a note (its line or its blue
    words) in the page opens the note editor there.
  * Manage my notes: [Private Notes] with nothing highlighted opens a
    pop-up inside the page view, only it greyed (#e94, #e97):
    "Highlight text prior to making a new private note", then this
    page's notes only (#f07a; maybe hundreds) in page order, the
    detached last, greyed (#f02); a filter field by page search's
    glob rules (#f23); each row the words (bold italic blue), the
    note's first line cut short (#e95), [→] (dismiss, scroll there,
    open the editor on it: #e96, #f18), [Change Words] (highlight new
    words with the live count; this is how a detached note is
    reattached: #f01, #f09, #f23), delete, which can be undone until
    the pop-up is dismissed, then gone (#f01).  [Done] and Esc
    dismiss it (#f03, #f17).
* The note editor (#f13, #f15, #f20-#f22): its own tab "Notes:
  PAGE", side by side as the [Edit] tab: the page's Markdown on the
  left with every note in place between its `***` lines, the page's
  text and the other notes greyed; keys only between the note's
  `***` lines; a click into another note moves the editing there;
  the page on the right re-rendered after each typing pause, in lock
  step.  Emptying a note and leaving deletes it; one [Undo] per
  typing pause.  Esc and [Done] leave it (#f17).  A "Markdown in 1
  minute" link above the source (#f16).  Page editing ([Edit], the
  user's Emacs) never shows notes (#f21).
* Sealing (#f14): a note's code fences (```, ~~~) and HTML blocks
  (an open `<!--`) are closed at its end, so a note never swallows
  the page.
* The card is gone (#f25: in the checkpoints if wanted); #e80's
  links dropped.

## Notes As Built (#S1-#S3, #e56-#f27)

* In the page (#S1: #e86, #e87a; `notes.noted()`, `block_end()`,
  `note_block()`): the words in bold italics; the note after their
  paragraph, heading or table, `Note: TEXT` between `***` lines
  (never `---`: it makes the line above a heading), at a list
  item's text indent so a list under it stays in the item; notes on
  one paragraph stack in their words' order, one line between.  A
  note starting with Markdown structure gets "Note:" on its own
  line (#f06, #S4).  No margin notes, ever (#e88).
* Colour (#e89-#e91, `note_bar.NOTE_TEXT_COLOR` `#3a78e0`): the
  words and the note in one medium blue, no background, light and
  dark (about 4:1 on both); links stay underlined; search hits stay
  black on yellow.  `NoteBar.note_at()` finds a note's paragraph by
  "Note: FIRST LINE".
* [Private Notes] (#S3, `NoteBar.pressed()`): a highlight found
  once and on no note gets a note (`new_note()`), else the manager
  opens saying why (`refusal()`: an overlap first, then several
  places).  While words are highlighted, the line under the buttons
  counts the places matching, live; the line is always shown, so the
  page never moves under the mouse (#e93, #f28a, `show_buttons()`,
  `AttachGuide`; it also waits for [Change Words], [Cancel]/Esc).
* The note editor (#S2, `gui/note_edit.py`, `NoteEdit` a
  `PageEdit`): the [Notes] tab (`Panel.open_note_edit()`,
  `drop_note_edit()`); its source from `notes.editor_text()` (marks
  `OPEN_MARK`/`CLOSE_MARK` find each note's text, detached notes
  too, under "Detached notes"); a change outside the note is put
  back (`changed()`, `refuse()`); a click into another note edits
  it (`moved()`); `write()` after each pause, one [Undo] each; Esc
  and [Done]; emptied, the note goes.  `notes.sealed()` (#f14);
  "Note:" on its own line before structure (#f06, `STRUCTURE`).
  The [Edit] tab shows no notes (`DocBrowser.notes_shown`,
  `NoteBar.offered`, #f21).  A new note opens in view on both sides
  once shown and lined up (#f30, #f32: `reveal`, `make_knots()`);
  it starts as `notes.placeholder()`, selected (#f31, `hold()`,
  `holding`); keys on the right blink "Type your text into the left
  window only" in red, the cursor never moved, gone at the first
  key on the left (#f33, `warn()`, `blink()`, `quiet()`).  [Undo] reloads it
  (`Window.show_undone()` -> `NoteEdit.load(None)`).
* The manager (#S3, `gui/notes_manager.py`, `NotesManager`,
  `NoteRow`): over the page's viewer, greying it; rows in page
  order (`NoteBar.ordered()`), filter (`Glob`), [→]
  (`_go_to()`), [Change Words] (`changing`, moved in
  `new_note()`), [Delete]/[Undelete] (`_delete_note()`,
  `_undelete_note()`), [Done]/Esc.
* MCP: `notes_press`, `notes_manager`, `notes_row`, `notes_filter`,
  `notes_done`, `note_editor`, `note_type`, `note_close` ([Done]),
  `note_pick`, `note_release` ([Change Words]), `page_select`.
  `note_editor` gives `left_in_view`, `right_in_view`, `selected`,
  `cursor`.  Tests: `tests.qt.test_note_bar` (14), `test_page_edit`,
  `tests.fast.test_inline_notes`.
* Saving (#e81, #e83): a note is found again by its text as stored;
  a pending write keeps to the notes file it opened from.
* Recordings (#e82): `key_press` (target box by object name:
  `noteMarkdown`, `editMarkdown`, `pageSearch`), `page_mouse` (press, one
  step per drag, release), `observed` (note made, opened, added,
  replaced, empty note removed; details as JSON); all replayable
  over MCP.  Read a run with a short `tomllib` script.
* The [Edit] tab (`gui/page_edit.py`, #e59a, #e64, #e66, #e68a):
  Markdown typed on the left (`QTextEdit`, Emacs keys Ctrl+A E F B
  N P D, `gui/emacs_keys.py`), the page as shown on the right, one
  scroll bar between in lock step at each chunk's first line (after
  blank lines, `scraftcam/lock_step.py`), [Fixed Pitch] on at
  first; no notes in it (#f21).
* Editors (#e57-#e60b, #e63): the editor asked once in the tab
  (`ask_radio()`, the built-in first, "Recommended"); after
  `emacsclient`, Emacs is asked to raise its frame; a thread reaps
  the editor; the top line names it.  The start-up root tab is a
  preview (`Window.open_start_page()`).

## How Claude Works Here (the user, 2026-12-03)

* (the user, 2026-12-05) With no blockers, finish every step of
  the plan, GUI ones too, before stopping: the user tries the GUI all
  at once.  Stopping early to have each step tried makes the user the
  bottleneck.
* Coding steps are #Sn (never #Dn), new each round, each with a
  time limit taken with `date`; estimates have run 3-5x high.
* "git msg/commit/push": write the message, commit and push without
  asking for approval (this session's rule; the Version Control
  Rules otherwise).
* After each quick session of fixes, an MCP-driven test for each
  failure found; a bug's test is written to run alone, and only it
  is run (`python3 -m unittest tests.GROUP.test_FILE.CLASS.test_NAME`),
  not whole suites; `tests.qt.test_reflow` at each tour's start.
* GUI choices are put to the user ranked by clarity; the user often
  goes off on tangents during tours.

## Pages, Search and Notes As Built (#S1-#S10, #e40-#e55)

* Copies (#S1, #S2, `page_copies.py`): at a shown start the root page
  goes to `~/scraftcam/README.md` (its `example_shop/` links to
  `library/`), the Guide to `~/scraftcam/docs/`, the Home shop's pages
  to page-only `~/scraftcam/library/`; never written over; origins in
  `~/scraftcam/_copies.toml`, compared without generated parts;
  [Update] and side by side as items' copies.  From a source checkout
  the user is asked once (radio buttons, [Continue] greyed until a
  choice, #e40, #e44, `prompt.ask_radio()`), kept as `pages =` in
  `settings.toml` (`ShownPages`).  `doc_pages.use_library()` maps the
  library's nodes to the copy; `shipped_page()` maps back for
  [Copy to my shop].
* Search (#S3, #S4, #e46, `page_search.py`, `gui/page_find.py`): a
  glob (`*` within a line, `?`, `[abc]`, `[!abc]`, case ignored,
  literal otherwise; end stars dropped) over pages as shown
  (`markdown-it-py`); a field above the tree, [Prev] [Next] (Enter is
  [Next]), counts after labels (`(3 +5)` when closed), hits marked
  black on yellow; a page shared by nodes counted once; notes' text
  counts for their pages.
* Preview tabs (#e49): a tree click or a search step opens a
  preview tab (italic name, `TabBar.preview`), replaced by the next
  unless gone into (a press in its pane, a click on its name or
  eye); clicks on one item count as one; a running machine's tab is
  never closed.  MCP `select` is a tree click.
* Notes (#S5, #S6, #S8, #e52, #e53, #e55, `notes.py`,
  `gui/note_bar.py`): private, `~/scraftcam/notes.md` (mode 600), each
  `## [WORDS](PAGE)` with an anchor comment (heading, words, a few
  around); PAGE by its place in the tree (`page_key()`; `library/` in
  either root), so switching roots keeps them.  Shown in the page,
  never written into it (`with_notes()` in `DocBrowser.loadResource()`,
  laid out as in Notes As Built); gone words under "Detached notes".
  [Undo]/[Redo] put a note's text and words back
  (`Window.show_undone()`).  Found again by their words at start
  (`refind_notes()`); `rename_page()` waits for a GUI rename of
  pages (#e34).
* `SUMMARY.md` (#S7): mdBook's rules, the top page a prefix chapter
  (`books.AFFIX`), one per user shop with a `README.md`.
* Templates (#S9, #S10, `template_id.py`): known by a hash of their
  defining files' parsed TOML (the declaration's `kind` left out); a
  tool's `kind =` names its template's directory, rewritten on copy
  and [Update]; the reader resolves it through the template (ours by
  hash, else the declaration's kind, which a renamed copy keeps,
  #e38); our page alone goes onto the matching template under any
  name, or one asking the same letters and fields, else greyed
  ("dimension options differ").
* The viewer (#e48): its buttons wrap (`FlowLayout`), the path on its
  own line, so a page reflows at any width; nodes that are only pages
  show [Page] alone (#e41); [Edit] offers the running Emacs first
  (`emacsclient --reuse-frame --no-wait`, #e42).

## Open

* #e28: the root page's copy at `~/scraftcam/README.md` (as built)
  rather than in `docs/`; #e29-#e32 as asked; #e34 deferred.
* #e36 settled by #e55 ([Edit Notes] gone); #e37 install `mdbook`?;
  #e47 record searches and [Prev]/[Next]; #e50 `-` bullets in
  generated lists (tables of contents, `SUMMARY.md`)?; #e51 the order
  of what's next.  The user: too many buttons, to trim later.
* Later: #e06 (the link checker: no `..`), #e07 (going up), #e09
  (PDF), #e12 (search result details); tutorials; #d27 (a page's
  link back up).

## Pages: The Architecture (the user, 2026-12-03)

* A `README.md` per tree node; more `.md` and `.svg` beside it, or
  in a `docs/` subdirectory, which is not a node and needs no page
  (#e05.1).  Links only to the same directory or below, never `..`.
* Notes are private and local: never uploaded, never copied with a
  shop or page; shown in the page, never written into it (#e55).
* Search by glob from the GUI, never regular expressions.
* Pages and notes edited in the user's chosen editor.
* Copies are always ours to write: everything shown is copied.

## The Layout As Built

* Every item a directory, `NAME/NAME.toml` with its `.svg` and its
  page `README.md` (#L1, #d22).  Under `tools/`, `tooling/` each kind
  a template directory in the singular (outline or assembly and
  part outlines, `.kind.toml`), its tools in
  `instances/NAME/NAME.toml`, `instances/` made with the first tool
  (#L2).  `tools/materials/`, `stock/materials/`, `machines/`,
  `controllers/` are flat; catalogs unchanged.
* `scraftcam/item_dirs.py`: `is_item_file()` (never `shop.toml`),
  `item_file()`, `item_home()`, `item_place()` (the tree parent:
  `instances/` hidden, #d30a), `template_of()`, `new_item_file()`,
  `item_at()`, `tool_at()`, `loose_items()`, `convert()` (also moves
  `NAME.md` to `README.md` and follows `_copies.toml`);
  `python3 -m scraftcam.item_dirs SHOP_DIR` converts.  The reader
  refuses older layouts, naming that command.
* Pages beside their objects (#L3): the example shop's kind and
  place pages are its `README.md`s (`doc_pages.SHIPPED_SHOP`); an
  item's own page its directory's `README.md` (no link up, #d19).
  The package is the documents' root (#L4): `scraftcam/README.md`,
  `scraftcam/docs/` (the Guide), generated `scraftcam/SUMMARY.md`;
  code directories (`__init__.py`) are not pages
  (`dir_order.is_code()`, `pages()`).  `docs_html.refresh_shop()`
  leaves the package's shop alone.
* The user's shops: `~/scraftcam/shops/` (`settings.shops_directory()`,
  `make_shops_directory()` with the user's `README.md`, at a shown
  start only); [New Shop]/[Copy Shop] always there; no
  `shop_directories` (#L5, #d35a).
* The tree (#L6, #d36a): root "scraftcam" (its page the root page),
  "Documents" (`tree.pages_node()`), "Shops" (its page the user's
  `README.md`); every node an icon (`views.node_state()`).  A shop
  node's panel shows its page in [Page] (`Panel.show_page_view()`,
  #d33a); the icon press selects the node, [Page] in front.
* [Edit] (#L7): `DocView.edit_button` on a page that may change ->
  `Window.edit_page()`: the editor chosen (asked once); the built-in
  [Edit] tab only when chosen (`Panel.open_page_edit()`).
* pyproject: packages are `scraftcam/`'s directories with identifier
  names; others (items starting with a digit) ship by
  `scraftcam.example_shop`'s `**` globs.

## MCP for the Tour (#d39-#d42)

* While recording (`/tmp/scraftcam_*.rec`), `gui/recorded_actions.py`
  records the person's presses: `panel_button`, `panel_tab`,
  `form_press`, `form_fill`; `doc_page` from `Window.open_doc()`.
* `tree icons=true` ("[page PATH: written|?, ours|yours]");
  `panel_state` `editable`, `editing`; `shop_layout shop=`.
* The tour's setup (#c99b; a scratch home keeps its settings and
  notes between runs, its `layouts/` emptied so no old tabs come
  back; an empty `.hg` in the copy makes it a source checkout): a
  scratch copy and home under the scratchpad (`rsync`, no `.git`/`.hg`, and without `untracked/`,
  `SharsMD/`, `build/`: `/tmp` is a 4.9G tmpfs), `home/packages`
  linked to `~/.scraftcam/packages`; `python3 -m scraftcam.run --mcp
  8765 --wait` in the background (`.mcp.json`'s port), `client
  --port 8765 call start home= shop=`.  The user presses; Claude
  never stops the GUI, starts no second one (`client call status`
  first), and reads the run's `/tmp/scraftcam_*.rec` to see what the
  user did (#d68).

## Decided (still in force)

* Form: Markdown (CommonMark plus tables, HTML comments only) and
  our own `.svg`s; never `.png` (#930, #935, #937).  An `.html`
  beside each `.md`, generated (`python3 -m scraftcam.docs_html`)
  and committed; `git_hooks/pre-commit` and `ShippedTest` keep them
  current (#c56-#c59).  Names lower case with `_` (but
  `README`/`SUMMARY`).
* Viewer: `QTextBrowser` (#927); anchors by GitHub's rule (#942);
  drawings shrink to fit down to `MIN_SCALE`, never enlarged (#939).
* Order: `_order.toml` `first = [...]`, then directories, then
  files (#c69); an item named by its directory; tools keep #21's
  order (#c83a).  Tables of contents carry a fingerprint (#c80a).
* A page counts as written only with hand-written text (#c44); the
  icon: three lines or a red "?", a shut (ours) or open (yours) lock.
* Tutorials: `kinds = [...]` in a recording's closing comment; a
  box on the page; kind pages list them; [▶ Play] beside the page
  (#c88a, #D12).  Search: see this round's #S3-#S4.
* Releases (#d01): one tagged commit uploaded unchanged; the front
  `README.md` links to the release's tag; nothing uploaded yet.

## Reminders (documents to bring up to date)

* #616-#618: `README.md`'s "Trying It", `scraftcam/gui/README.md`
  (machine panel, HMI, MCP, `prompt.py`), stale `show_demo.py` and
  `lcnc_hmi.py` names, `tests.GROUP.test_*` names.
* Describe for shop owners: The Layout; outline letters as keys
  (`T.toasl~6.8` #S3); per-tool `.svg`s and `python3 -m
  scraftcam.gui.tool_svgs`; outlines (format 5, polygons, circles,
  cut lines, hatches and colours, `T.sa~6.11` #S1-#S5); assemblies
  (mates, motions, `.step` parts, keep-out zones, #S6).
* Notes: snap Firefox can not open hidden directories (#c78,
  `~/scraftcam/pages/`); Vim and Emacs save by renaming (watch the
  directory); `markdown-it-py` needs `.enable("table")`.
