# Schemas

(Drafted by Claude, 2026-12-11, `T.ge~4` #S6; the user's to rewrite.)

A schema says what things are, never what to show.  It is a
directory's `SCHEMA.toml`.

<picture>
<!-- Written from ![LABEL](schemas.svg): edit only alt="..." -->
<source media="(prefers-color-scheme: dark)" srcset="schemas.dark.svg">
<img alt="A schema gives a node its type, attributes, label and role" src="schemas.svg">
</picture>

* A node has one **type** (what it is) and any number of
  **attributes** (what it is like).  Deeper schemas add attributes;
  a type or label is replaced.
* A schema speaks of its own directory, and of its children by
  pattern (a path glob, one segment each; ending `/` for directories
  only), so one file high up describes a whole sub-tree.
* **Labels** come from the schema, so they do not change with the
  view.  Each file has a **role**: page, drawing, data, ...
* `order` lists the children shown first.

```toml
# A sketch: a tree of recipes.
format = "1.0"
label = "recipes"
attributes = ["documentation"]
order = ["breakfast", "dinner"]

[[child]]
glob = "*/"
type = "recipe"
label = "recipe"

[[child]]
glob = "*/*.toml"
role = "data"
attributes = ["favourite"]
```

The schema at the top of a collection may also say how complete its
pages must be.  A key left out is false:

```toml
[contents]
enable = true              # false: this whole table is off
missing_only = true        # list only what a page does not link to
nag_unlinked = true        # a child its parent's page never links to
nag_missing_readme = true  # a directory with pages but no README.md
nag_stub = true            # a page with a title and nothing else
```

What it nags about is marked in the tree, `(Other:N)!`, and only where
you may edit.

This guide's own `SCHEMA.toml` gives it the attribute
`documentation`, which the Documentation view keeps.
