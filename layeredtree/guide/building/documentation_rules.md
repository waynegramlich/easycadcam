# Documentation Rules

(Drafted by Claude, 2026-12-15, `T.ge~4` #s70, from `T.d~3`'s
requirements, closed; the user's to rewrite.  The history and the
issue numbers behind each rule: `T.d~3`'s `Details.md` and
`History.md`.)

How the pages, sources, notes and issues of every application built on
`layeredtree` work.  This is the rules' only copy: `CLAUDE.md`
loads this page itself, and notes and comments call it `R.ldr2`.

## Readers

* The same pages are read in four places: the GUI's Preview; the
  user's own browser, with [Open in Browser] (the GUI serves every
  source, see Links Between Sources); GitHub (the `.md`); PyPI (the
  front page only, its links and images absolute, to the release's
  tag).  The generated `.html` can be read without the GUI, from
  `file://` too.
* Every page reads sensibly without the GUI, which may do more (play
  tutorials, show machines, search).  A tutorial page says at its top
  that the GUI plays it step by step.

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
  point only to the same directory or below, but for links to another
  source (Links Between Sources).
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

## Links Between Sources

(Drafted by Claude, 2026-12-19, `T.d~3` #S1-#S7, from the user's
decisions; the user's to rewrite.)

* A page links to a page of another source as `/NAME/path`:
  `[Views](/LT/using/views.md)`, the same from every page.  `/NAME/`
  is that source's top.  Within its own source a page uses relative
  links.
* A source's `SOURCE.toml` says where it is published (`url`), and
  names the sources its pages link to (`[neighbors]`, each a name and
  that source's `url`).  A package's front page uses its guide's.
* The name leads to the source wherever it is on this machine, in the
  Preview and in the user's browser; to its published address when it
  is not here.
* In a commit the link is the published address, so that it works on
  GitHub and PyPI; git changes it there and back (the `links` filter),
  so that its writer only ever sees the short one.  Each clone turns
  the filter on once (`git_hooks/setup_clone.sh`); the `pre-commit`
  hook refuses a short link on its way into a commit.
* [Open in Browser] opens the page at an address of this machine,
  `http://127.0.0.1:PORT/SOURCE/page.html`, made HTML as it is read,
  so that a reload shows what was last saved.  It works while the GUI
  runs.  Only sources that are switched on are there, read only, never
  one's notes; the port is the application's own, so that bookmarks
  last, or any free one when it is taken.
* `doc_check` reports a link whose page, heading or source's name does
  not exist.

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
