# Filters

(Drafted by Claude, 2026-12-11, `T.ge~4` #S6; the user's to rewrite.)

A filter picks nodes and says one verb about them; a view is a named
list of filters (see [Views](../using/views.md)).

<picture>
<!-- Written from ![LABEL](filters.svg): edit only alt="..." -->
<source media="(prefers-color-scheme: dark)" srcset="filters.dark.svg">
<img alt="A filter: what it picks, and one verb" src="filters.svg">
</picture>

* **Show**: what it picks is shown.
* **Hide**: what it picks is hidden.
* **Keep**: of what is shown so far, only what it picks stays.  A
  Keep also decides the sources that are not filtered (guides, notes):
  one whose top it does not pick is hidden whole.

It picks by `attribute`, `type`, `role` (the schemas' words), `glob`
(the file name; with `/`, the path's last names, `_diagrams/*.toml`),
`drawing` (`true`: a diagram's drawing), `state` (new, changed,
issues), `where` (an expression over an
item's values), or `section` (a top section).  Every selector given
must match; what it picks, it picks with everything under it.

```toml
# hide_diagram_drawings.filter.toml
format = "1.1"
name = "Hide Diagram Drawings"
description = "Each diagram's drawing beside the pages."
verb = "hide"
drawing = true
```

```toml
# documentation.view.toml
format = "1.0"
name = "Documentation"
description = "Only the guide to the layered tree, at a first start."
filters = ["Show all", "Keep Documentation", "Hide Bookkeeping",
    "Hide Pages", "Hide Diagram Drawings"]
```

Your own views and filters go in your home's `views/` and
`filters/`; one of the same name as a shipped one takes its place.
