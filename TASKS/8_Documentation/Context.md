# LLM Agent Context Log

Made 2026-11-24 (#651); squeezed 2026-12-02 22:15 (sixth time; the
history in `hg` and `git`: `git show
9b863cc:TASKS/8_Documentation/Context.md` holds The Layout's step
by step notes, `3154222` and `33ba4c3` earlier ones).  Issue numbers
are shared by every task; the next is in `TASKS/Issue_Counter.md`.

## Where It Stands (2026-12-02 22:15; resume here after `/clear`)

* The Layout (`Details.md`, #L1-#L7) is done and pushed: `b1b9ba7`
  (#L1), `1b5a607` (#L2), `c7cb3c5` (#L3, #L4), `7b0ea11` (#L5),
  `36abcf6` (#L6, #L7); the tour's MCP (#d39-#d42) `9b863cc`.
* Next, in order (the user): the tour on the new layout (with
  #972); then #D14 (the shipped pages) with #S10 (a sorted-out draft
  of the root page for the user); #S14 search and #S15-#S17
  tutorials separately.  #d27 (how a page links back up) deferred.
* Not yet seen on screen: all of The Layout.  The user's
  `~/scraftcam/shops/test` is converted; backups of the older
  layouts are in the session's scratchpad (gone after a reboot).

## Tour, 2026-12-02 night (resume here)

* Set up on port 8765 (`.mcp.json`'s, so Claude calls it directly):
  scratch repo, home `.../scratchpad/tour/user/.scraftcam`, shops
  `.../tour/user/scraftcam/shops/test` (a copy of the user's).
* #d58 (built, checkpointed, not committed): [A−] [A+] gone
  (Ctrl+wheel stays); [Edit] on every page, shipped ones too; Emacs
  is `konsole -e emacsclient -t -a '' {file}` (the user's Emacs
  needs `server-start`, else a second one starts).  The user: works
  well enough.
* Open: #d45-#d49 (tree observations: the `test` shop's nodes show
  the example shop's pages; tools point at their kind's page; "?"
  everywhere; "(file)" label suffixes; no git in the scratch shop),
  #d50-#d56 (things to try), #d59 ([Edit] on shipped pages greyed
  for real users later?).
* #d60 (2026-12-03, before the tour, so the user can write pages in
  parallel): Emacs is `emacsclient --reuse-frame --no-wait -a emacs
  {file}`, the user's own running Emacs (it needs `server-start`;
  without a server a new Emacs starts).  A settings file holding
  the old `konsole -e emacsclient -t` command is not converted: the
  tour's set-up writes a fresh one.
  Tried 2026-12-03: the page opens in the user's frame (#d63);
  commit after the tour (#d64).
* Tour 2026-12-03 07:18: port 8765, this session's scratchpad
  `tour/` (repo copied without `untracked/`, `SharsMD/`, `build/`:
  `/tmp` is a 4.9G tmpfs, 4.3G of it old sessions' scratchpads,
  #d65).  No editor set, so the first [Edit] asks.
* Tour results (2026-12-03): #d50, #d51 [Edit] opens the page in
  the user's Emacs; #d53 [Add Shop] (Foo) and [Copy Shop] (Bar)
  work; #d54 drags unchanged; #d55 the window never widens (#972
  not seen); #d56 light/dark is a command-line flag, not a GUI
  control.  #d65 `/tmp` scrubbed (old scratchpads and recordings).
* #D15-#D17 built 2026-12-03 08:17-08:30, checked, tested,
  mutation-checked, checkpointed; not committed, not yet tried by
  the user.  `scraftcam/names.py` (`problem()`, `free()`,
  `taken_in()`); `doc_pages.object_of()`, `copy_name()`,
  `copy_files()`, `copy_page(name=)` (a name copies the object
  whole; "" the page alone; origins "Home shop"); a page shown
  from the user's own shop copies the page alone
  (`App.page_copy_name()`); `views.Reveals` (the tree's reveal);
  `Panel.page_copy_name` (the field); MCP `panel_copy_name`,
  `panel_state` `copy_name`; recorded as `panel_copy_name`;
  `app.copy_problem()` ([New Shop], [Copy Shop]) uses the rule, the
  form's name red; `doc_check` allows capitals in directories.
  Until #D18, a kind's template is copied only under its own exact
  name (greyed otherwise, #d73).
* Planned (the user, 2026-12-03; after the documents work):
  * #D18 (#d73): a copy is right or does not happen: built aside,
    the references the schema knows (`kind = ...`) renamed, checked
    by the shop reader, compared with the original but the name,
    then moved in with one [Undo].  The user: a template's identity
    is its hash in `_copies.toml`, not its name, so a copy under any
    name, and tools copied later, are matched to the right template
    by hash.
  * #D19 (#d17): the page alone is copied only onto the same
    template: unchanged by hash, else the same fields and letters;
    greyed otherwise, the tooltip in words ("template dimension
    options differ"), never bare letters like `TD`.
  * Then a tour of #D15-#D19 (#d74), then #D14.
  * #D18 settled (#d79-#d84, 2026-12-03): a renamed template is a
    variant of its kind (files keep `kind = "drill"`, only names
    change); a template copies with an empty `instances/`; refused
    when the shop has one whose defining `.toml` text (kind,
    outline, assembly, part outlines; CRLF taken as LF, nothing
    else) is identical, under any name; a tool copies only into the
    one template matching its own by that hash, else greyed ("Copy
    the drill template into your shop first"), no template brought
    along any more; built aside, checked, moved in, one [Undo].
    #D19 uses the same test.
  * #D18, #D19 built 2026-12-03 09:15-09:23 (checked, tested,
    mutation-checked, checkpointed, not committed):
    `copying.template_hash()`, `templates()`, `place_in()`,
    `carried_templates()`, `held_elsewhere()`, `copy_targets()`;
    `needs()` no longer brings templates; a drop carrying a template
    puts its tools there; a directory with no defining files (the
    package's kind) is matched by its place.  `doc_pages`: built
    aside (`_build_aside()`), refused when held ("as NAME"), #D19
    "differs from ours"; [Undo] removes the whole copy.  Tests:
    `qt_app.drill_template()`.  Pre-existing: #b80 duplicate-code.
* #D18 redesigned (#d88, #d89, the user): the template's directory
  name IS its name; a tool's `kind =` is that name, rewritten on a
  tool copy to the matching template's directory; a smart hash
  (parsed TOML, comments and the self-name ignored) identifies
  templates; the reader finds a kind through the shop's template,
  matched to ours by hash.  The first #D18 build (09:15-09:23,
  file-text hash, `kind` kept) is in the working tree, superseded:
  to be reworked, not committed as it is.
* #d90-#d92: every kind gets template text first.  Done 10:01-10:05
  (one tool, to estimate): `double_angle_cutter.outline.toml`
  (letters D, W, HW = W / 2, A, HA = A / 2, ND, NL, SD, OAL; the
  lower cone's angle `from = "x_axis"`, the upper's `to`), its
  `.kind.toml` (out of `shops.py`), the example tool keyed by
  letters, drawings, `Shops.md`, schema; test
  `tests/qt/test_double_angle_cutter_outline.py` (shared helper
  `test_drill_outline.revolved_tool()`), mutation-checked.
* 10:27-10:38: the other three too: `single_countersink`,
  `double_countersink` (the same mirrored; its top angles `from =
  "y_axis"`), `corner_rounding_mill` (the first tool fillet: `R` a
  vertical and a `radius` on V3).  Their `.kind.toml` were made from
  `shops.py`'s old definitions (one-off script), the example tools
  keyed by letters, drawings, schemas, `Shops.md`, pages.  One test
  for all four: `tests/qt/test_round_tool_outlines.py` (a fillet
  drawn as the old model's `ARC_STEPS`).  Test helpers
  `qt_app.drill_template()`, `copied_drill()`,
  `garage_with_drill()`.  Not run: `tests/solidcraft/` (SolidCraft).
  Every kind now has template text: #D18 needs no special case.
* Next (the user, #0): the documents themselves: how they are
  organized, `SUMMARY.md`, so the user can edit pages while Claude
  codes.
* The Steps left (the user codes by #Dnn), in order:
  * #D15 (#d66): after [Copy to my shop] the tree opens down to the
    copy, scrolls to it, highlights it; after 5 s closes what it
    opened and scrolls back; a press in the tree meanwhile leaves it.
    MCP call and tests.
  * #D16 (#d69-#d71): one name checker for every name field ([Copy
    to my shop], [New Shop], [Copy Shop], new items): names
    `[A-Za-z0-9_]+`, no leading or trailing `_`, case kept but
    compared ignoring case (Windows); a bad or taken name turns the
    field red, its button greyed with a tooltip; filled with the
    same name or the next free one (`vise_2`).  `doc_check`'s #a73
    rule relaxed to allow capitals in item and shop directories
    (case twins still flagged); shipped page files stay lower case.
  * #D17 (#d67): [Copy to my shop] on a page copies the object the
    page belongs to and everything under it (a template: outlines,
    `.kind.toml`, `README.md`, `instances/`) under the chosen name,
    files named after the object renamed with it; each file in
    `_copies.toml`, the origin the shop's name ("Home shop").
  * #D14: the shipped pages, with #S10 (the root page's draft).
  * Separately: #S14 search, #S15-#S17 tutorials, #d61 user notes,
    #d27 deferred.  #d68 agreed: Claude reads the tour's `.rec`.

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
  scratchpad (`rsync`, no `.git`/`.hg`; `home/packages` linked to
  `~/.scraftcam/packages`), `python3 -m scraftcam.run --mcp 8790
  --wait` in the background, `client --port 8790 call start home=
  shop=`.  The user presses; Claude never stops the GUI, starts no
  second one (`client call status` first).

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
  (#c88a, #D12).  Search (#929): a pure Python index, built at each
  start (#S14, not built).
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
