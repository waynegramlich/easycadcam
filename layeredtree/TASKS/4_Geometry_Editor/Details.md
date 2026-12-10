# 4 Geometry Editor

(Draft by Claude, 2026-12-10, from the user's #m31-#m36; the user's
to revise.)

Documentation needs diagrams, and the outline editor already draws
2D geometry and writes it as `.svg`.  Its generic part becomes a base
editor in `layeredtree`, with one subclass on each side:

* **`GeometryEditor`** (`layeredtree`): the canvas, grid, snap, zoom
  and pan, corners and edges dragged, selection, one Undo, every
  change saved at once, the file format's common part, the SVG
  writer, the MCP calls.  Positions are plain coordinates; a
  subclass may compute them.
* **`DiagramEditor`** (`layeredtree`): overview diagrams for the
  documentation, in colour, with text, arrows and line styles; no
  dimensions, letters tables or solver.  `layeredtree`'s own guide
  gets its diagrams from it (#m31).
* **`DimensionedEditor`** (`easycadcam`, today's outline editor):
  letters, dimensions and the 2D solver, mirror and revolve, holes,
  cuts, hides and attachments, monochrome with hatching by material,
  the solid.

A drawing's `.svg` is generated beside its source and committed, as
each `.md`'s `.html` is, and shown with `![label](NAME.svg)` (#m34).

The task edits both `layeredtree/` and `easycadcam/`, so it is done
in the `layeredtree` clone as an interface change (`R.spr`,
`BOTH=1 git commit`), the `easycadcam` clone paused (#m33).

## Done When

* The outline editor is `DimensionedEditor`, a subclass of
  `GeometryEditor`, its tests passing unchanged in behaviour.
* `DiagramEditor` draws an overview diagram shown in `layeredtree`'s
  guide, on GitHub, in a browser and in the GUI's Preview.
