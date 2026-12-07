# Filters

A filter hides part of the tree from view.  Nothing on disk changes:
the files are all still there, and unticking the filter shows them
again.  Filters only make the tree easier to read.

Each filter is a node under **Filters** in the tree, with a box:

* Ticked, the filter hides what it names, in this window.
* Unticked, everything it names shows again.

While any filter is ticked, the tree's tab reads "TREE (filtered)".
A search still looks everywhere: a hit in a hidden node is counted
apart, naming the filter that hides it, with a link that unticks it.

## The Filters Shipped

* **Hide Bookkeeping**: scraftcam's own files (declarations, `_`
  files, generated `.html`, editors' backups).  Ticked at first.
* **Hide Designs**: the Designs section at the tree's foot.
* **Hide Instances**: the tools, each with its own files.
* **Hide Pages**: each directory's `README.md`; its directory and
  the Preview still show it.  Ticked at first.
* **Hide Templates**: a template's own files and its `instances/`;
  its tools are lifted into the template's directory.

## How a Filter Is Written

A filter is a directory holding `NAME.filter.toml` and, if you like,
a `README.md` about it, which the Preview shows.  The `.toml` says
what it hides:

```toml
format = "1.0"
name = "Hide Pages"
description = "Each directory's `README.md`."
ticked_at_first = true

[[hide]]
glob = "README.md"
children = "prune"
```

Each `[[hide]]` table names one of:

* `glob`: file names, such as `*.kind.toml` (case ignored);
* `node_type`: `template` or `instance`;
* `section`: a whole top section of the tree, `designs`;

and, for `glob` and `node_type`, what becomes of a hidden node's
children: `lift` puts them in its place, `prune` hides them too.
