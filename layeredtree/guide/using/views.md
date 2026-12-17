# Views: Present Selected Tree Portions

(Drafted by Claude, 2026-12-11, `T.ge~4` #S6; the user's to rewrite.)

A view decides what the tree shows, in one window.  Nothing on disk
changes: another view shows the files again.

<picture>
<!-- Written from ![LABEL](views.svg): edit only alt="..." -->
<source media="(prefers-color-scheme: dark)" srcset="views.dark.svg">
<img alt="A view runs its filters top to bottom; the last to speak of a node decides" src="views.svg">
</picture>

* The tree's first section, **Views**, lists them.  One click makes a
  view the active one; the tree's tab names it, "TREE (Tidy)".
* A view is a named list of **filters**, run top to bottom.  Each
  filter shows, hides or keeps the nodes it picks, and the last one
  to speak of a node decides.
* Under the active view, each filter has a box: untick one to leave
  it out, or drag it onto another to run it just before that one.
  Both are kept with the window's layout.
* **Marks** are switches beside the views: a sign or a colour on the
  nodes they pick, whatever the view.
* Every node's hover text says which filter decided it.  A search still
  looks everywhere: a hit in a hidden node names the filter hiding
  it.

The views every program has:

* **Documentation**: only this guide; the view at a first start.
* **Tidy**: everything but the program's own files, the pages (their
  directories show them) and the diagrams' drawings.
* **Everything**: every node.

A program may ship more (*easycadcam*: Tools, Tool Kinds, Shopping).
The shipped views are read only; [Copy to Mine] on a view's node
makes one of your own to change.
