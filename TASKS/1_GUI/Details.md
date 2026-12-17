# 1 GUI

(Redrafted by Claude, 2026-12-16, `T.ge~4` #u63, when the Geometry
Editor task closed and this task became `layeredtree`'s GUI task
again; the user's to revise.  The draft before, written for the one
shop program of 2026-11 (shops, machines, catalogs, tools), is `git
show ad79850:TASKS/1_GUI/Details.md`; that part is now
`easycadcam`'s.)

`layeredtree`'s generic GUI: everything an application built on it
gets without writing GUI code of its own, shown by its example
(`python3 -m layeredtree.example`, `./layeredtree.py`).

## What It Holds

* **Windows and tabs**: any number of windows of tabs, the tree tab
  glued at the left; one-open tab rows in panels and editors; one
  message line per panel (`R.ldr` Tabs, Messages).
* **The tree**: its top sections (Views, Layers, Tree), schemas,
  filters, views and marks; issue counts in the labels; nothing but
  real things, each state saying itself (`R.ldr` The Tree).
* **Pages**: the Preview, links, Back and Forward, [Edit], notes and
  issues after their paragraph, layers read only where shipped
  (`R.ldr2`).
* **Drawing editors**: `GeometryEditor` and `DiagramEditor`, built in
  `T.ge~4`; the guide's diagrams, light and dark.
* **MCP and recording**: every action an MCP call, recorded, replayed
  as a test or played as a tutorial (`R.ltr`).
* **Hooks**: `Application` and `Identity`, all an application needs
  to supply; `layeredtree` never imports an application.

Not here: `easycadcam`'s shop, machines, catalogs, tools and CAD
editor (`CADEditor`), in its own tasks; testing and coverage
(`T.t~5`); releases (`T.pr~6`, closed).

## Done When

* Every rule of `R.ldr` holds across the GUI, each checked by a test
  or open as a numbered issue.
* The example shows every feature an application can use, and its
  guide (`layeredtree/guide/`) says how to build one.
* The GUI's open issues are fixed, or parked with the user's
  agreement.

## Design Rules

Moved 2026-12-13 (`T.ge~4` #o85-#o90) to
`layeredtree/guide/building/design_rules.md`, the one place for the
rules of every application built on `layeredtree`; both sides load it
as the rule `R.ldr`.  The testing rules (2026-12-16, #u40):
`layeredtree/guide/building/testing_rules.md`, the rule `R.ltr`.

## Schemas, Filters and Views

Built 2026-12-08; the design as agreed (#k21-#k64) is in `History.md`
beside this file (moved 2026-12-15, #s73).  The shipped schemas,
filters and views, and the guide's `building/` pages, say how they
work today.
