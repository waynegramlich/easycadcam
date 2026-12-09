# The Shop

<!-- Auto generated table of contents starts here. -->

* [Controllers](controllers/README.md) (1 section)
  * [LinuxCNC](controllers/linuxcnc/README.md)
* [Machines](machines/README.md) (2 sections)
  * [Shop mill](machines/shop_mill/README.md)
  * [Shop router](machines/shop_router/README.md)
* [Stock](stock/README.md) (21 sections)
  * [Materials](stock/materials/README.md) (20 sections)
* [Tooling](tooling/README.md) (5 sections)
  * [Grid plates](tooling/grid_plate/README.md) (2 sections)
  * [Vises](tooling/vise/README.md)
  * [Z setters](tooling/z_setter/README.md)
* [Tools](tools/README.md) (33 sections)
  * [Chamfer mills](tools/chamfer_mill/README.md) (2 sections)
  * [Corner rounding mills](tools/corner_rounding_mill/README.md) (2 sections)
  * [Double angle cutters](tools/double_angle_cutter/README.md) (2 sections)
  * [Double countersinks](tools/double_countersink/README.md) (2 sections)
  * [Drills](tools/drill/README.md) (3 sections)
  * [End mills](tools/end_mill/README.md) (8 sections)
  * [Materials](tools/materials/README.md) (3 sections)
  * [Shank drill](tools/shank_drill/README.md)
  * [Single countersinks](tools/single_countersink/README.md) (2 sections)

<!-- Fingerprint: 76efab56 -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `shop` Kind

A shop: `shop.toml`, at the top of the shop's directory. Its machines, tools, tooling and materials are the files in the directories beside it (`SHOP_DIRECTORIES`); the reader fills in `machines`, `tools`, `tooling` and `materials` from them, so `shop.toml` itself has none of them.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `location` |  |  | Where the shop is. |
| `units` |  |  | The units the shop prefers: `in` (imperial) or `mm` (metric). |
| `machine_kinds` |  |  | The kinds of machines the shop has, computer controlled or manual (for prep work). |
| `machines` |  |  | The machines in the shop: the files in `machines/`. |
| `tools` |  |  | The tools on hand, shared by the machines: the files in `tools/`. |
| `tooling` |  |  | The work holding on hand (grid plates for now), shared by the machines: the files in `tooling/`. |
| `materials` |  |  | The materials it cuts, and how to drill and mill them: the files in `stock/materials/`. |
| `tool_materials` |  |  | What its tools are made of, and how fast each cuts: the files in `tools/materials/`. |
| `catalogs` |  |  | The vendors' catalogs the shop's products come from: the files in `catalogs/`, one in each edition's directory. |

<!-- Generated from the software ends here. -->
