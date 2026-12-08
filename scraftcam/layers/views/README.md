<!-- Created by Claude 2026-12-08 (`T.g~6` #S6), from the filters'
page; the user's to revise. -->

# Views

A view shows the tree its way: it hides some nodes, lifts others, or
picks some out with a colour or a mark.  Nothing on disk changes: the
files are all still there, and switching the view off shows them
again.

Each view is a node under **Views** in the tree, with a box:

* Ticked, the view is on, in this window.
* Unticked, it is off.

While any view is on, the tree's tab reads "TREE (views on)".  A
search still looks everywhere: a hit in a hidden node is counted
apart, naming the view that hides it, with a link that switches it
off.

## When Views Disagree

The views are ranked: the one higher under **Views** wins.  Drag a
view onto another to put it before that one.

* Hiding, lifting and showing: the highest view that speaks wins,
  but a view that reveals a node shows it whatever hides it.
* Colours: the highest view's colour is behind the node, the next
  view's colour is a line under it.
* Marks: every view's mark is shown.
* Open or closed: the highest view that speaks wins.

A node's tooltip says which views spoke of it, and which lost.

## The Views Shipped

* **Hide Bookkeeping**: scraftcam's own files (declarations, `_`
  files, `SCHEMA.toml`, generated `.html`, editors' backups).  On at
  first.
* **Hide Designs**: the Designs section at the tree's foot.
* **Hide Instances**: the tools, each with its own files.
* **Hide Pages**: each directory's `README.md`; its directory and
  the Preview still show it.  On at first.
* **Hide Templates**: a template's own files and its `instances/`;
  its tools are lifted into the template's directory.
* **New and Changed**: a ● before each node new to you, or changed
  since you saw it.  On at first.
* **Show Important Issues**: every node with an Important issue
  shown, whatever hides it.  On at first.
* **Small End Mills**: end mills under 1/4 in, in yellow; a sample
  of `where`.

## How a View Is Written

A view is a directory holding `NAME.view.toml` and, if you like, a
`README.md` about it, which the Preview shows.  The `.toml` lists its
rules:

```toml
format = "1.0"
name = "Small End Mills"
description = "End mills under 1/4 in, in yellow."
on_at_first = false

[[rule]]
type = "instance"
glob = "*end_mill*"
effect = "highlight"
colour = "yellow"
mark = "◆"
```

A rule picks nodes by any of these, all that are given:

* `glob`: file names, such as `*.kind.toml` (case ignored);
* `type`: the node's type, `template` or `instance`, from the
  directory's `SCHEMA.toml`;
* `role`: a file's role there: `page`, `outline`, `drawing`, `data`,
  `declaration` or `assembly`;
* `state`: `new`, `changed`, `important` (an Important issue) or
  `issues` (any issue);
* `where`: an expression the item's own values must meet, such as
  `kind == 'end_mill' and D < '1/4 in'`: comparisons (`==`, `!=`,
  `<`, `<=`, `>`, `>=`, `in`, `not in`), `and`, `or`, `not`, the
  item's keys and `file` (its file name), quoted text, numbers,
  `true` and `false`.  Lengths are compared with their units.  It
  only reads: nothing else is allowed;
* `section`: a whole top section of the tree, `designs` (alone, to
  hide it).

and does one thing to them, its `effect`: `hide` (the node and all
under it), `lift` (the node goes, its children take its place),
`reveal` (shown, whatever hides it), `highlight` (with a `colour`, a
`mark`, or both), `expand` or `collapse`.  In one view, the first
rule that picks a node speaks for the view.
