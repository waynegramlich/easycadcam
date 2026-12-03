# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-03 11:10 (seventh time;
the history in `hg` and `git`: `hg cat -r 0c07e3eb6bb1
TASKS/8_Documentation/Context.md` holds 2026-12-03's notes item by
item, `git show 9b863cc:...` The Layout's).  Issue numbers are shared by
every task; the next is in `TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-03 11:10; resume here after `/clear`)

* Committed today: `e4a670c` ([Edit] uses the user's running
  Emacs: `emacsclient --reuse-frame --no-wait -a emacs {file}`,
  #d60; [A−] [A+] gone, #d58); `66a1536` (#D15-#D17: [Copy to my
  shop] copies a page's whole object under a checked name, the tree
  reveals the copy; one name rule, `scraftcam/names.py`);
  `88b39a6` (every tool kind has an outline and a `.kind.toml`).
* Next: this round's steps (below); #S1-#S3 built and committed
  2026-12-03 (`c9beb8c`); #S4-#S6 built and checkpointed
  #S7, #S8 committed (`7e2203a`);
  #S9 (was #D18) and #S10 (was #D19) built and checkpointed, not
  committed; #S11 (was #D14) next.  Coding steps are #Sn, never #Dn
  (the user, 2026-12-03).  Open questions: #e28-#e32.  The user writes
  pages in Emacs meanwhile; Claude never regenerates pages while
  the user edits (the `pre-commit` hook does, #d78).
* Set aside: the first #D18 build (file-text hash, `kind` kept),
  superseded; in the working tree, uncommitted, and in
  `untracked/d18_first_build.patch`.  Rework it after the steps.

## This Round's Steps (#e23; steps are temporary, #S1-#Sn each round)

Estimates are Claude's, 2026-12-03, for checked, tested and
checkpointed work.
* #S1 (~25 min; built 2026-12-03 in ~6 min, `page_copies.py`,
  checkpoint `706718149804`; the root page went to
  `~/scraftcam/README.md`, its `example_shop/` links pointed at
  `library/`, so its links work): at first start copy the pages: the root page and
  the Guide to `~/scraftcam/docs/`, the Home shop's pages to a
  page-only `~/scraftcam/library/` (#e15.2, #e19.1); the root,
  Documents and Shops nodes map to those (#e04.1).  Running from a
  source checkout is detected; the user is asked in the panel
  whether to show the package's own pages, and the answer is kept
  in the settings (#e17).
* #S2 (~20 min; built 2026-12-03 with #S3 in ~7 min: origins in
  `~/scraftcam/_copies.toml`, `page_copies.page_state()` etc., the
  panel's copy line, [Update], side by side for the page shown):
  copied pages update as copies do ([Update], side
  by side, #e20.1), compared without their generated sections
  (#e21.1).
* #S3 (~20 min; built, `page_search.py`: `Glob`, `shown_text()`
  by `markdown-it-py`, `page_hits()`; stars at a glob's ends
  dropped, only stars finds nothing): the glob matcher and pages as shown text (#d99.1,
  #e22.1): `*` within a line, `?`, `[abc]`, case ignored, a bare
  word matches anywhere, spaces literal; no index, scanned each
  time (#e02.1; an index, if ever, is the pages joined with their
  offsets).  The same matcher finds a note's words.
* #S4 (~30 min; built: `gui/page_find.py`, the search row above
  the tree, [Next Hit], MCP `search`, `search_hit`; a note's hits
  count for its page's node): search in the GUI (#e01): one field, no shortcut;
  the current page's hits first, [Next] on to the next node with
  hits in tree order, wrapping; counts on visible nodes; notes
  searched too (#e14.1).
* #S5 (~25 min; built: `notes.py`, `refind_notes()` at a shown
  start; `rename_page()` waits for a GUI rename of pages, which
  does not exist yet; #e34 deferred by the user, maybe met in
  #S6/#S7): the notes file `~/scraftcam/notes.md`, mode 600,
  one Markdown file for all notes (#e08, #e24); a note keeps the
  words selected, a few around them and its heading, found again
  by the matcher; one not found is "detached", never dropped
  (#d96.1); a rename in the GUI rewrites its paths, one outside is
  re-found by its words (#e26); the GUI re-reads before each write
  (#e27).
* #S6 (~35 min; built in ~5: `gui/note_bar.py` in `DocView`, MCP
  `page_select`, `note_type`, `note_pick`; [Edit Notes] in the box's
  row): notes in the GUI (#e11.1): [Note] in the page's
  row for selected words, a text box under the page, a yellow
  underline, a [Notes] list; [Edit] opens the notes file.
* #S7 (~20 min; built in ~3: the top page a prefix chapter,
  `books.AFFIX`; each user shop's `SUMMARY.md` from `shop_html()`;
  `test_mdbook` skips, mdbook not installed): `SUMMARY.md` by mdBook's rules (#e03.1), generated
  for the package and each shop; `mdbook build` tested when
  installed.  The user reads
  https://rust-lang.github.io/mdBook/format/summary.html.
* #S8 (~20 min; built in ~6: `NoteBar.save()` in the History,
  typing one step until the box closes, `after_history()` puts the
  box, its text and the words back; #e35, the user 2026-12-03): full [Undo]/[Redo] for
  notes: [Undo] gets the user back to where they were (all but
  window placement, which Wayland does not allow): a note made,
  its text changed, the box and selection as they were.
* #S9, was #D18 (~40 min; built: `template_id.py` (hash of
  parsed TOML, the declaration's `kind` left out; `template_kind()`
  by hash, else the declaration's), `copying.renamed_kind()` on
  copy and [Update], item hashes leave out `kind =`, the reader
  resolves a tool's `kind` through its template,
  `shop_writer.item_file_text()` keeps the template's name; the
  first build's copy aside, `_N` and empty `instances/` kept): a template's directory name is
  its name; a tool's `kind =` names its template, rewritten on a
  tool copy to the matching template; a smart hash (parsed TOML,
  comments and the self-name ignored) identifies templates; the
  reader finds a kind through the shop's template, matched to ours
  by hash; a template copies with an empty `instances/`, not twice
  under any name, `_N` on a clash; tools only into a matching
  template; built aside, checked, moved in, one [Undo] (#d79-#d89).
* #S10, was #D19 (~10 min; built: `doc_pages.page_template()`,
  `page_copy_place()`, `template_id.dimension_options()`): our page
  alone only onto the same template, under any name; greyed
  otherwise ("dimension options differ", never bare letters).
* #S11, was #D14: the shipped pages, with the root page's draft.
* Later: #e06 (the link checker: no `..`), #e07 (going up), #e09
  (PDF), #e12 (search result details); tutorials; #d27 (a page's
  link back up); #d61 is #S5-#S6.

## Pages: The Architecture (the user, 2026-12-03)

* A `README.md` per tree node; more `.md` and `.svg` beside it, or
  in a `docs/` subdirectory, which is not a node and needs no page
  (#e05.1).  Links only to the same directory or below, never `..`.
* Notes are private and local: never uploaded, never copied with a
  shop or page.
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
* The tour's setup (#c99b): a scratch copy and home under the
  scratchpad (`rsync`, no `.git`/`.hg`, and without `untracked/`,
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
