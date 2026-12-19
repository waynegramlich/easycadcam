# Making a Tree

(Drafted by Claude, 2026-12-11, `T.ge~4` #S6; the user's to rewrite.)

A tree is a directory: its subdirectories and files are its nodes.
Shown in the GUI, it is a *source*, with a `SOURCE.toml` at its top
(its `flavor`, `flavor_format`, `mode`, and the `name` suggested
when someone follows it).

<picture>
<!-- Written from ![LABEL](trees.svg): edit only alt="..." -->
<source media="(prefers-color-scheme: dark)" srcset="trees.dark.svg">
<img alt="A tree is a directory, its nodes its files" src="trees.svg">
</picture>

* **Its nodes.**  Every object is a directory, its page that
  directory's `README.md`; its data is in files beside it.
* **Its schema.**  A `SCHEMA.toml` says what the nodes are (see
  [Schemas](schemas.md)); without one, a directory reads
  "(directory)".
* **Its history.**  Each tree is under version control of its own
  (`git`), so that it can be followed by others, and changes undone.
* **Names** follow Windows' rules, so that a tree works everywhere:
  none of `< > : " / \ | ? *`, no reserved name (`CON`, `NUL`, ...),
  no trailing space or dot, paths well under 260 characters.  Names
  differing only in case are the same name.
* **Formats.**  Every TOML file says its format, `format = "N.M"`: N
  changes when an older program can not read it, M when something is
  only added.

* **Its links.**  A page links to another of its own tree by a
  relative link, `[Shops](shops.md)`, and to a page of another source
  by that source's name, `[Views](/LT/using/views.md)`.  Its
  `SOURCE.toml` says which sources it calls by name, and where it is
  published itself:

  ```toml
  url = "https://github.com/ME/MINE/blob/main/guide"

  [neighbors]
  LT = "https://github.com/waynegramlich/layeredtree/blob/main/layeredtree/guide"
  ```

  See the [Documentation Rules](documentation_rules.md#links-between-sources).

A tree is added as a source with [Add Source] on the tree's top line:
a directory, or a `git` URL to follow.

The checker (`python3 -m PROGRAM check_sources`) looks over every
source and reports what it finds as
issues on the nodes, never fixing anything: bad names, unreadable
files, a missing page, a stale `.html`, a diagram no page shows.
