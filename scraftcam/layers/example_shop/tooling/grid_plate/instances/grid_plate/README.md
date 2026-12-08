<!-- Created by Claude 2026-12-07_16:20 -->

# Grid plate

Aluminum, made in the shop, with tooling holes for #10-32

A `grid_plate` of the example shop, as `grid_plate.toml` describes it.

## Its Data

| Key | Meaning | Value |
|---|---|---|
| `notes` |  | The example shop's work holding.  The grid plate is `tools.GRID_PLATE`, so that a setup naming it uses the same cached model. |
| `rows` | The number of rows of grid holes (along Y). | 20 |
| `columns` | The number of columns of grid holes (along X). | 10 |
| `pitch` | The distance between grid holes, along X and Y. | 1/2 in |
| `edge` | The distance from a side to the nearest holes; the plate's length and width follow from the grid. | 1/2 in |
| `thickness` | Its size along Z. | 1/2 in |
| `hole_diameter` | The diameter of the grid's holes. | 0.144 in |
| `corner_radius` | The radius of its four corners (square if not given). | 1/4 in |
| `chamfer_width` | How wide (and deep) the 45 degree chamfer on each grid hole's top edge is (none if not given). | 1/32 in |
| `edge_chamfer` | How wide (and deep) the 45 degree chamfer on the plate's top outer edge is (none if not given). | 1/32 in |
| `tooling_pitch` | The distance between tooling holes, along X and Y, each midway between four grid holes, as many as fit, centered (none if not given). | 3 in |
| `tooling_tap_diameter` | The diameter of the tooling holes to be threaded (the tap drill); the lower left one is one of these. | 0.159 in |
| `tooling_close_diameter` | The diameter of the close fit tooling holes, in a checkerboard with the tapped ones. | 0.196 in |
