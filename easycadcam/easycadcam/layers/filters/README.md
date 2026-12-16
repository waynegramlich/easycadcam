<!-- Created by Claude 2026-12-08 (`T.g~6` #S4), replacing the old
filters' page; the user's to revise. -->

# Filters

A filter picks nodes and says one thing about them:

* **Show**: what it picks is shown.
* **Hide**: what it picks is hidden.
* **Keep**: of what is shown so far, only what it picks stays.

It picks by what a node is like (an `attribute` its schema gives it,
such as `tool_kind` or `tool`), its `type`, its file's `role`, its file
name (`glob`), its state (new, changed, issues), or an expression over
an item's values (`where`).  What it picks, it picks with everything
under it.

The filters of a view run top to bottom, and the last one that speaks
of a node decides.  A node no filter shows is hidden, but the
directories leading to a shown node are shown, as its framework; a
framework directory a filter names in `lift` (`instances/`) is lifted
away.
