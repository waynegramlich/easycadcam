<!-- Created by Claude 2026-12-11 (`T.ge~4` #S3, from `easycadcam`'s
filters' page); the user's to revise. -->

# Filters

A filter picks nodes and says one thing about them:

* **Show**: what it picks is shown.
* **Hide**: what it picks is hidden.
* **Keep**: of what is shown so far, only what it picks stays.

It picks by what a node is like (an `attribute` its schema gives it,
such as `favourite`), its `type`, its file's `role`, its file
name (`glob`), its state (new, changed, issues), or an expression over
an item's values (`where`).  What it picks, it picks with everything
under it.

The filters of a view run top to bottom, and the last one that speaks
of a node decides.  A node no filter shows is hidden, but the
directories leading to a shown node are shown, as its framework; a
framework directory a filter names in `lift` is lifted
away.

The shipped ones: **Show all**, **Hide Bookkeeping**, **Hide Pages**,
**Keep New and Changed**, **Keep Documentation**, **Hide Diagram
Drawings**; an application may ship more.  They are
read only; copy one to make your own.
