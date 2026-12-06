# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-04 11:15 (twelfth time;
the history in `hg` and `git`: `hg cat -r af9c02742479
TASKS/8_Documentation/Context.md` holds this morning's discussion
answer by answer, #e86-#f26, with the options dropped; `hg cat -r
c87d1cf0b3fb ...` the 2026-12-03 evening's tour).  Issue numbers are
shared by every task; the next is in `TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-05; resume here after `/clear`)

* The user's #S1-#S9 run (2026-12-05 17:53, one hour, the user out;
  `hg` checkpoints only, to be replayed as one git commit per step,
  #S2 alone):
  * #S1 done: the package's 120 absolute imports relative.
  * #S2 done: `scraftcam/` holds `__init__.py`, `__main__.py` (`#!`,
    +x; run as a file it puts the checkout on the path, #h58),
    `README.md` (a short map), `program/` (all code), `layers/`
    (`README.md` and `SUMMARY.md`, the root page, for now: the
    documents' root is `layers/`; `guide/` was `docs/`,
    `example_shop/`, `example_notes/` with a `README.md`), `data/`
    (`schemas/`, `pins.toml`, `plot_template.html`).
    `program/places.py` holds every path (no `__file__` counting);
    `places.PROGRAM_NAME` for `-m`.  `python3 -m scraftcam`;
    `[project.scripts]` `scraftcam.__main__:console`; pre-commit hook,
    workflows, mypy.ini (a stale `show_demo.py` dropped) updated.
    Fast 639 OK; Qt as before (7 failing at `a3beffc` too:
    `test_gui_recorder`, `test_gui_layout` x3, `test_page_find`
    #h20, `test_play_tutorial`; `test_new_note_shown` only in the
    full run); pylint as before (9 duplicate-code, 2 size).
  * #S3 done for shared files: `program/formats.py` (`Format`,
    `Access`, `problem()`, `may_write()`); shop files `format =
    "1.0"` (was `version = "0.0.1"`; `shop_writer.item_text()`
    refuses a newer M), kind files `"1.0"`, outlines `"7.0"`,
    assemblies `"2.0"`, `_order.toml` and `_copies.toml` `"1.0"`
    (one-off scripts, the package and `~/scraftcam/shops/`).
    Left: the outline editor and `_copies.toml` writers do not yet
    refuse a newer M; `~/.scraftcam/` files keep their own versions.
  * #S4 begun: `program/layers.py` (`Layer`, `LayerKind`,
    `package_layers()`, `name_problem()`, `path_problem()`, `key()`,
    `union()` with `NAME.N`), `tests.fast.test_layers`; not yet in
    the tree.
  * A slip, undone: the #S2 rewrite first reached `TASKS/` (the
    user's `Details.md` files too); all restored with `hg revert`.
  * Committed and pushed (#h64): `ab35b46` #S1, `0eff8d7` #S2 (moves,
    221 renames), `bae5c73` #S3; `.gitignore`/`.hgignore` follow
    `.allow_edits` to `layers/example_shop/`.  #S4's `layers.py` not
    yet committed.
  * Asked (2026-12-05 evening): #h65 the root page into
    `guide/README.md` with `SUMMARY.md` (recommended; `layers/` only
    directories) or `scraftcam/README.md`; #h66 `~/.scraftcam/` holds
    caches, downloads and state (settings, layouts, history,
    recordings, `seen/`, `sources/`): `seen/` to `_seen.toml` (#S9),
    `sources/` with #S10, the rest keeps its own versions; #h67a
    everyday tree: Guide, each of the user's shops, the design; #h67b
    Browsing one merged tree, others marked by layer, `NAME.N`;
    #h67c compared with the shop last clicked; #h67d other layers'
    nodes `NAME (layer)` grey, read only.  These block #S4-#S9.
  * Answers: #h65.1 (root page into `guide/README.md`, `SUMMARY.md`
    with it, `layers/` only directories), #h66 as recommended, #h67a.1,
    #h67b.1, #h67c.1, #h67d.1 agreed.  Asked: #h68 machines run from
    read only layers too (recommended); #h69 notes shared by path
    across the user's shops, notes tree `guide/` and `shop/`
    (recommended) or per shop; #h70 the "Shops" node and its page
    dropped (recommended) or kept.
  * Answers: #h68.1, #h69.1, #h70.1 agreed; the user: do #S4-#S9,
    commit and push after each, one hour (19:47).
  * #S4: the root page merged into `layers/guide/README.md` (with
    `SUMMARY.md`); `layers/` only directories; `books.DOCS` is the
    Guide; `docs_html` writes each layer (`TOPS`); the tree: the
    Guide's pages, then "Shops", then the design.  "Shops" kept for
    now (its panel has [Add Shop], [New Shop], [Add Source]: where
    they go is the user's choice, asked); the library and sources
    stay in the tree until the Browsing tab (#S6).  The outline
    editor never saves over a newer 7.M (`writable()`).
  * #S5: notes are a tree, `~/scraftcam/notes/`, a file per page at
    its key, `guide/...` or `shop/...` (shared by all shops), the
    directory 700; `use_notes(home, history, shops)`.  The page
    copies are gone (`page_copies.py` keeps `PageRoots`,
    `package_roots()`, `copies_home()`); the start-up question and
    `settings.pages` gone (an old `pages =` is read past).  Not done:
    the first note asking where the notes tree goes (#h52).
  * #S9: `_seen.toml` at the notes root, a table per layer, each
    file's hash and when it was seen; `format = "1.0"`.
  * Not started: #S6 (the Browsing tab; `copying.copy_item()` already
    drops at the same relative path with what it needs), #S7, #S8.
  * Committed and pushed: `0c48ced` (#S4 and #S5, shared files),
    `3d996cb` (#S9).  Asked: #h71 where [Add Shop], [New Shop], [Add
    Source] go when "Shops" goes (root node's panel recommended);
    #h72 the notes location question now or later.
  * Asked (the user back): #h73 how the Browsing tab opens: [Browse]
    on the tree's top line, right of the tree tab (recommended), or
    always there glued second, or from a tree node.  #h71-#h73 block
    #S6-#S8.
  * Answers: #h71.1 (the shop buttons on the root node's panel),
    #h72.1 (the notes location asked now, with #S6-#S8), #h73.1
    ([Browse] on the tree's top line).  Asked: #h74 example notes
    drafted by Claude (recommended); #h75 a followed layer's name:
    "scraftcam" for the package's, else the directory's, until #S10
    (recommended).  Claude settles: six colours, the notes prompt
    (`notes =` in `settings.toml`), `git init` (skipped without git),
    a Browsing click opens the node's tab read only.
  * Answers: #h74.1 (Claude drafts the example notes), #h75.1; the
    user: 45 more minutes (from 19:20), commit and push per step.
  * #S4 finished (19:26): the "Shops" node and its kind gone
    (`SHOPS`, `SHOPS_PATH`); the shops sit under the root; [Add Shop]
    on the root's panel (#h71); `qt_app.unwrapped()` keeps children
    whose labels end in their kind; `test_press_beside_selects` now
    clicks a narrow row's name start (its middle is the page icon).
    `make_shops_directory()` still writes `~/scraftcam/shops/README.md`,
    which no node shows now.
  * #S4's finish committed and pushed (`git log`: "#S4 finished").
  * #S5 finished (19:27): the first note asks where the notes tree
    goes (`NoteBar._chosen_place()`, `prompt.ask_radio()` in the
    viewer: `~/scraftcam/notes/` recommended, or "Somewhere else"
    and a directory); kept as `notes =` in `settings.toml`
    (`Settings.notes`); `notes.use_tree()`, `NOTES_TREE`,
    `NOTES_SETTINGS`; unattended (tests, `--headless`) the default
    is taken.  `tests.qt.test_notes_place`.
  * Committed and pushed: `3834e06` (#S4 finished), `db0c552` (#S5
    finished), `58e3ca0` (#S8 begun: `layers/example_notes/guide/
    basics.md`, three notes for the user to revise; `notes.FOLLOWED`,
    `followed_notes()`; the page generator leaves notes layers alone).
  * #S6 (committed): `gui/browsing.py` (`BrowseView`, `browsed()`:
    the user's shop with the library and sources mixed in, `NAME
    (layer)`, `NAME.N`, then each layer's root alone for its
    buttons); [Browse] on the tree's top line opens "(Browsing)" as a
    tab (`Window.open_browsing()`, `Panel.hold_view()`); clicks open
    the node's tab (`select_browsed()`); `Window.item_at()`,
    `walked()`, `anchor_browsed` (New buttons, [Undo] focus);
    `App.browse_layers()`; `App.clear_new()` per shop.  MCP
    `browsing`, `browse_select`; `select` falls back to Browsing.
    The library and sources are out of the everyday tree.
  * #S7 (committed): `App.first_shop()`, `FIRST_SHOP`; a drop on it
    is allowed (`drops_problem`); `Window.make_first_shop()` asks
    where (radio, "Somewhere else" and a directory), `new_shop(...,
    holder)`, `git init`.  A tool dropped still needs its template
    (copying refuses otherwise): not changed (#h40 says the drop
    brings it; to check with the user).
  * #S8 (committed when its Qt run passes): `with_notes(...,
    followed)` labels "Note (NAME):"; `note_bar.LAYER_COLORS` (six),
    `layer_color()`; a row "Notes: [mine] [scraftcam]" of boxes
    (`layer_row`, `layer_boxes`), kept as `hidden_notes` in the
    settings (`notes.show_layer()`, `HIDDEN_LAYERS`); MCP
    `notes_layer`.  Left: #h43 (overlapped words: the followed note
    is left out, not underlined) and #h44 (stacked notes go in their
    words' order, not one's own first).
  * Asked: #h76 a dropped tool brings its template (recommended,
    #h40) or the refusal says to drop it first; #h77 finish #h43 and
    #h44 now; #h78 other layers' nodes grey in Browsing (#h67d).
  * #h76, #h77, #h78 (the user agreed; committed, 20:30): a dropped
    tool brings its missing template (`copying.with_templates()`);
    Browsing's other-layer items grey (`OTHER_LAYER_COLOR`); notes
    under a paragraph own first, then by layer (`with_notes()`
    rebuilt, `note_place()`; `noted()` gone).  Left of #h43: a
    followed note on words one's own holds is shown, its words not
    bolded again; underlined in its layer's colour since 20:35
    (`NoteBar.show_notes()`, `held`; `tests.qt.test_followed_layers`).
    Full Qt suite rerun: only the 8 old failures
    (`test_copy_between_shops` brought to #h76).
  * #S10 discussed before the tour (the user, 20:40): much exists
    (`sources.py`, #G8: archives, GitHub as archive, local
    directories, cache `~/.scraftcam/sources/`, [Add Source] and
    [Update Source] on a shop's panel, the list in the shop's
    `sources.toml`).  Asked: #h79 notes layers followed too, each
    layer's root a `_layer.toml` (`kind`, `name`, #h61); #h80 the
    list: shop sources in the shop's `sources.toml`, notes sources
    in `_sources.toml` at the notes root (recommended), or all
    private, or all in the shop; #h81 [Add Source]/[Remove Source]
    on the Browsing tab's top line, [Update]/[Remove] on each
    source's handle (recommended), or as now plus a notes button;
    #h82 fetch archives as now, not `git` (recommended).  Claude
    settles: `sources.toml` gets `format`, #f77 for sources, rank
    after the package, chips follow new layers.
  * The user's idea (20:45): test #S10 with a duplicate of our own
    layers.  Claude: a "Pat" copy of the example shop and notes, as
    a local-directory source, with deliberate differences (a changed
    file -> `NAME.1`; an item only Pat has; one with no template in
    the user's shop, #h76; Pat's notes: other words, words one's own
    holds #h43, two under a paragraph #h44).  Asked #h83: a test
    helper plus `python3 -m scraftcam.program.make_pat DIR` for the
    tour (recommended), or the helper only.  Order: #S10 before the
    tour, Pat its test data.
  * Answers: #h84.1 (the sweep and the deliberate differences, one
    command; settles #h83); #h85 withdrawn (no timestamps in files:
    hashes compare, git keeps times).  #h79, #h81 agreed; #h80
    agreed, the name asked (`_followed_notes.toml` recommended);
    #h82: archives, git and hg all fine (the user: Merkle trees;
    Claude: git and hg are them, no web-manifest protocol).  Asked
    #h86: [Add Source] with a "Kind" choice (archive, git, hg,
    directory), guessed, greyed when the tool is missing; GitHub
    stays an archive by default (recommended).
  * #S10 done (21:20; the user: "do #S10 now", Claude took the
    recommendations `_followed_notes.toml` and #h86.1):
    `sources.FetchKind` (archive, git, hg, directory), `guess_kind()`,
    `missing_tool()`, `clone()`; `Source.kind`; `sources.toml` and
    `_followed_notes.toml` say `format`; `read_source_list()`,
    `sources_text(key, about)`; `layer_in()` reads `_layer.toml`
    (`kind`, `name`; a shop without one is a shop); `fetch(url, dir,
    kind)` returns the layer's root.  The app: `add_source(place |
    None, name, url, kind)` (a notes layer into the notes root's
    `_followed_notes.toml`, a shop into its shop's `sources.toml`),
    `remove_source(url)`, `follow_notes_layers()` (`notes.FOLLOWED`,
    `use_followed()`), `source_names`.  GUI: [Add Source] on the
    Browsing tab (`BrowseView.add_button`), the form with "Kind"
    (git, hg greyed when missing); a source's root [Update Source]
    and [Remove Source] (`Panel.unfollow_button`); the note bar's
    boxes follow the layers.  `program/make_pat.py` (Pat's shop: a
    line added to every `.toml` but `tools/materials/`, an end mill
    only Pat has; Pat's notes on the basics page); tests
    `tests.qt.test_follow_pat`.  A `.N` goes at a tool label's end.
  * Tour (21:27, scratch home `scratchpad/tour/home`, Pat in
    `scratchpad/tour/pat`, GUI on MCP 8765, recording
    `/tmp/scraftcam_2026-12-05_21:27.rec`): "working pretty well".
    #h87: the [Preview] on hover jars: the window's content squirms;
    #h88: too few `README.md`s, so most previews say "No
    documentation present".  Tests asked, in order: #h89 the first
    shop by a drop, #h90 Browsing, #h91 follow Pat's shop, #h92 a
    drill dropped from Browsing brings its template, #h93 follow
    Pat's notes, #h94 the Pat box, #h95 [Remove Source].
  * Next: the user's tour, with Pat
    (`python3 -m scraftcam.program.make_pat DIR`).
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
