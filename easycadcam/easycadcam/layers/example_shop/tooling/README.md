# Tooling

<!-- Auto generated table of contents starts here. -->

* [Grid plates](grid_plate/README.md) (2 sections)
  * [Grid plates: Instances](grid_plate/instances/README.md) (1 section)
* [Vises](vise/README.md)
* [Z setters](z_setter/README.md)

<!-- Fingerprint: ec5ab8dd -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `grid_plate` Kind

A grid plate: a plate with a grid of holes, for holding work down, perhaps with chamfered holes and tooling holes. `Tool_Models.md` draws one, with each size. Chamfers take SolidCraft minutes to model, once; the model cache keeps the result.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `description` |  |  | What it is, in a few words. |
| `rows` | R | yes | The number of rows of grid holes (along Y). |
| `columns` | C | yes | The number of columns of grid holes (along X). |
| `pitch` | P | yes | The distance between grid holes, along X and Y. |
| `edge` | E | yes | The distance from a side to the nearest holes; the plate's length and width follow from the grid. |
| `thickness` | T | yes | Its size along Z. |
| `hole_diameter` | H | yes | The diameter of the grid's holes. |
| `corner_radius` | Cr |  | The radius of its four corners (square if not given). |
| `chamfer_width` | Cw |  | How wide (and deep) the 45 degree chamfer on each grid hole's top edge is (none if not given). |
| `edge_chamfer` | Ec |  | How wide (and deep) the 45 degree chamfer on the plate's top outer edge is (none if not given). |
| `tooling_pitch` | Tp |  | The distance between tooling holes, along X and Y, each midway between four grid holes, as many as fit, centered (none if not given). |
| `tooling_tap_diameter` | Tt |  | The diameter of the tooling holes to be threaded (the tap drill); the lower left one is one of these. |
| `tooling_close_diameter` | Tc |  | The diameter of the close fit tooling holes, in a checkerboard with the tapped ones. |
| `manufacturer` |  |  | Who made it. |
| `vendor` |  |  | Who sold it. |
| `cost` |  |  | What it cost. |
| `acquired` |  |  | When it was bought or made. |

<!-- Generated from the software ends here. -->
