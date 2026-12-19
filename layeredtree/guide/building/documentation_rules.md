# Documentation Rules

(Drafted by Claude, 2026-12-15, `T.ge~4` #s70, from `T.d~3`'s
requirements, closed; the user's to rewrite.  The history and the
issue numbers behind each rule: `T.d~3`'s `Details.md` and
`History.md`.)

How the pages, sources, notes and issues of every application built on
`layeredtree` work.  This is the rules' only copy: `CLAUDE.md`
loads this page itself, and notes and comments call it `R.ldr2`.

## Readers

* The same pages are read in four places: the GUI's Preview; GitHub
  (the `.md`); any browser, from `file://` too (the generated
  `.html`, no plugin); PyPI (the front page only, its links and
  images absolute, to the release's tag).
* Every page reads sensibly without the GUI, which may do more (play
  tutorials, show machines, search).  A tutorial page says at its top
  that the GUI plays it step by step.
* A browser that can not open hidden directories (snap Firefox) gets
  the `.html` copied to a visible directory first.

## Sources

* Only `.md` is written by hand; each `.html` is generated beside it
  (`docs_html`, the `pre-commit` hook) and committed; a test fails
  when one is out of date.
* CommonMark plus tables; images our own `.svg`; HTML comments the
  only HTML by hand, except a diagram's `<picture>` block (light and
  dark images), written by the GUI, its `alt=` edited by hand.  No
  symbolic links.
* Our file names are lower case with `_`; only `README.md`,
  `SUMMARY.md` and the framework's files (`SCHEMA.toml`) have
  capitals.
* A release is one tagged commit uploaded unchanged; its front page
  is the top-level `README.md`, generated from the application's.

## Structure

* Every node is a directory whose page is its `README.md`; links
  point only to the same directory or below.
* Order: alphabetical, directories first, unless `SCHEMA.toml` (or
  `_order.toml`) names some first; the GUI's tree uses the same rule.
* Generated, never edited: `SUMMARY.md`, each `README.md`'s table of
  contents (between the "Auto generated table of contents" comments,
  one level; the pair may be moved anywhere in the page), each
  `.html`'s [Home] [Up] [Prev] [Next].  Titles come from each page's
  first heading.  Remade after each save of an editable tree; editor
  files (`*~`, `#*#`, `.#*`) are skipped.
* A collection's owner says in its top `SCHEMA.toml`, under
  `[contents]`, how complete its pages must be: `enable` (false: the
  whole table is off), `missing_only` (the lists leave out what their
  page links to), and `nag_unlinked`, `nag_missing_readme`, `nag_stub`
  (a child never linked to, a directory without its page, a page with
  only a title).  Nags are Other issues, marked in the tree from the
  start, shown only to who can edit the collection.

## Workspaces and Sources

(Applied by Claude, 2026-12-18, `T.was~7` #w89.)

* What the Workspace tab shows is a workspace: one file,
  `~/.NAME/workspaces/NAME.toml` (`default` for most users), naming
  its sources and their switches; the person's preferences are in
  `~/.NAME/preferences.toml`.
* A source is one directory tree with `SOURCE.toml` at its top
  (`format`, `flavor`, `flavor_format`, `mode`, an optional suggested
  `name`): the package's (guides, examples), the user's own trees and
  notes, and sources followed.  Each is its own top node, nothing
  merged or mixed; each switched on or off on the [Sources]
  sub-tab.  One missing or incompatible is shown as such, never a
  failure at start.
* A source says the most it allows (`read-only` or `read/write`); a
  workspace may ask for less, never more.  Only the user's own trees
  and notes are written; the rest is read only, the refused action
  greyed saying why; changing it means copying it into one's own
  tree first, never silently.
* A source one's tree lists but one has not chosen to follow is
  asked about on the [Sources] sub-tab, at every start until
  answered; nothing is fetched before [Follow].

## Names and Formats

* Names keep their capitals and follow Windows' rules (none of `< >
  : " / \ | ? *` or control characters, no reserved name, no
  trailing space or dot, paths well under 260 characters), refused
  as typed; names differing only in case are the same name.
* Every TOML file says `format = "N.M"` (a string): N changes when an
  older program can not read it, M when something is only added.  An
  older program reads its N with a higher M, ignoring what it does
  not know, never writes it, reads no higher N, and says which
  release is needed.

## Notes and Issues

* Notes mirror the tree: a node's notes are at its path in a notes
  tree, per source, so they follow copies; never copied between trees.
  Shown after their paragraph between `***` lines, never written into
  the page; each followed source in its colour, "Note (NAME):"; one's
  own first, then the issues, Internal, then those followed.
* A checker reports, never fixes (`check_sources`, a test, at start
  and after each change).  Its issues are notes on whole nodes in the
  Important and Other sources (Claude's in Internal): a node, or its
  nearest open ancestor, ends `(Important:N, Other:M)!`, and its
  panel and Preview list them at the top.
