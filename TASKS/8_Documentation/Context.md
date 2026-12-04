# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-03 22:05 (ninth time; the
history in `hg` and `git`: `hg cat -r c87d1cf0b3fb
TASKS/8_Documentation/Context.md` holds the evening's notes tour
step by step, `hg cat -r 1aa468199627 ...` the afternoon's).  Issue
numbers are shared by every task; the next is in
`TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-03 22:05; resume here after `/clear`)

* The evening's notes tour is built, tested and committed (the
  commit made with this squeeze).  The user: notes now work end to
  end ("That is smooth", "The note works just fine").
* Resume with #e86: where a note shows in its page.  The user (22:00):
  "a Markdown issue: we want to insert our text immediately on the
  next line, but if the next line is indented, they merge together."
  Options put: a. inside the line after the words, yellow,
  `*[Note: ...]*` (recommended: never disturbs the page's layout);
  b. a marked quote block on its own line; c. as now, a list item,
  yellow.  Not answered.
* Then, in order: #e80 (edit and delete from the note's own line:
  Edit and Delete links, recommended); #e75 (the note editor: the
  side by side with the page's Markdown greyed, or just the
  paragraph; waits until #e74 is proven, which it now is); #e71 (a
  label: notes are never written into the page); #e62 (Emacs not
  raised on KDE Wayland, deferred); #e77 (#e63's preview start tab:
  the user closed it by hand once; check).  Then the shipped pages
  (#S14, the old #S11: ~45 min of drafting, then the user's review).
* Not yet tried by the user: #e39d-#e39i of the afternoon's tour.
* The user writes pages in Emacs; Claude never regenerates pages
  while the user edits (the `pre-commit` hook does, #d78); the hook
  stops a commit when the user's `.md` changed: `git add` the
  regenerated `.html` and commit again.
* The tour's set-up this evening: copy and home under the session's
  scratchpad `tour/`; notes in `tour/scraftcam/notes.md` (the user's
  note on "A green tab" kept; earlier runs in `notes.md.run3`,
  `.run4`, `.bug`); the user edited the copy's `docs/basics.md` in
  [Edit] (a line now ends "A name that matches the", told).

## Notes As Built This Evening (#e56-#e85)

* Attaching (#e74, the user's design): [Attach Private Note], never
  greyed, on the page's button row (and the [Edit] tab's) ->
  `note_bar.AttachGuide` under the buttons: "Use the mouse to
  highlight the text to attach the note to", then live while
  dragging "N places match: highlight more words" (red) or "Only
  this place matches: let go to attach the note" (green); release
  on green attaches, on red nothing; [Cancel] and Esc stop and clear
  the highlight (#e84).  The [Note] bubble and the greyed [Note]
  are gone (#e65, #e68 superseded).
* The note card (#e72a, #e78, #e79a): `NoteBar.card` over the page
  view's buttons (a pop-up may hide them), the page scrolled so the
  words sit just under it (near the page's top, the card goes under
  the words); "Note on: WORDS", the box (Emacs keys), `preview` of
  the note alone at each key, [Delete Note] (only for a note that
  had text), [Not Now] (keeps nothing typed since opening), [Accept].
  The page itself shows the note at [Accept] (#e73a).
* Saving (#e81, #e83, found with #e82's recording): a note is found
  again by its text as stored (stripped: a pause after a space had
  added a second note); a pending write keeps to the notes file its
  card opened from.
* In the page (#e85): punctuation alone after the words stays with
  them; a list just under at the same indent takes the note in, with
  its bullet, no blank line (`notes.noted()`).
* Recordings (#e82): `key_press` (target box by object name:
  `noteBox`, `editMarkdown`, `pageSearch`), `page_mouse` (press, one
  step per drag, release), `observed` (note made, opened, added,
  replaced, empty note removed; details as JSON); all replayable
  over MCP.  Read a run with a short `tomllib` script.
* The [Edit] tab (`gui/page_edit.py`, #e59a, #e64, #e66, #e68a):
  Markdown typed on the left (`QTextEdit`, Emacs keys Ctrl+A E F B
  N P D, `gui/emacs_keys.py`), the page as shown on the right, one
  scroll bar between in lock step at each chunk's first line (after
  blank lines, `scraftcam/lock_step.py`), [Fixed Pitch] on at
  first, [Attach Private Note] too.
* Editors (#e57-#e60b, #e63): the editor asked once in the tab
  (`ask_radio()`, the built-in first, "Recommended"); after
  `emacsclient`, Emacs is asked to raise its frame; a thread reaps
  the editor; the top line names it.  The start-up root tab is a
  preview (`Window.open_start_page()`).

## How Claude Works Here (the user, 2026-12-03)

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
  never written into it (`with_notes()` in `DocBrowser.loadResource()`):
  `***words***:`, the note a one-item `-` list, a blank line, the
  rest of the line at its indent; in a heading or table row after the
  line; gone words under "Detached notes" (#e85 refined this, see
  above).  Made with [Attach Private Note] (above); a click on a
  note's line opens its card; an empty note goes at [Accept];
  [Undo]/[Redo] put the card, text and words back
  (`Window.show_undone()` carries an open note to a new viewer).
  Found again by their words at start (`refind_notes()`);
  `rename_page()` waits for a GUI rename of pages (#e34).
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
