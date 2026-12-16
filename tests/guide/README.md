<!-- Test data: a frozen copy of the GUI's guide, read by the test suites (`T.ge~4` #s42); every page here is used by them. -->

# Layered Trees

"What are layered trees?" and "Why should I care?"  You should care because you
are probably running a program that is using Layered Trees.  Layered Trees
allow you to view multiple file collections on your computer and present them
as a single tree like collection of data that is viewable on your computer
screen.

You can step through the documents in the table of contents below to get a
quick introduction about how it all works.

Table of Contents:
<!-- Auto generated table of contents starts here. -->

* [Using the Trees](using/README.md) (4 pages)
  * [Trees: Hierarchical Data Collections](using/trees.md)
  * [Views: Present Selected Tree Portions](using/views.md)
  * [Node Structure:](using/pages.md)
  * [Designs](using/designs.md)
* [Building Trees](building/README.md) (4 pages)
  * [Making a Tree](building/trees.md)
  * [Schemas](building/schemas.md)
  * [Filters](building/filters.md)
  * [Design Rules](building/design_rules.md)

<!-- Fingerprint: cf0ebf42 -->
<!-- Auto generated table of contents ends here. -->

<!-- Wayne: 2026-12-14: I shortened it down to just 1 paragraph and a table
of contents.

(Drafted by Claude, 2026-12-11, `T.ge~4` #S6; the user's to rewrite.)

*layeredtree* is a way of keeping, and looking at, many kinds of
data.  Three ideas carry it:

1. **Data is kept in separate hierarchical trees.**  Each tree is a
   directory with its files: your own, ones you follow, ones a
   program ships.  Each can be under version control on its own.
2. **The trees stay separate.**  Nothing is merged or copied on
   disk; the GUI shows one tree-like view of selected parts of each.
3. **Views change how it is shown.**  A view picks what to show and
   what to leave out, without touching a file.

The guide has two levels:

* [Using the Trees](using/README.md): working with trees, views and
  pages that already exist.
* [Building Trees](building/README.md): making and managing new
  trees and layers, with their schemas and filters.

This guide is written with *layeredtree*'s own tools: its pages are
Markdown, its diagrams drawn in the diagram editor.
-->
