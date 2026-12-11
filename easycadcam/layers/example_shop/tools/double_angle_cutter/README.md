# Double angle cutters

<!-- Auto generated table of contents starts here. -->

* [Double angle cutters: Instances](instances/README.md) (1 section)
  * [1/4 in 90 deg double angle shank cutter](instances/1_4_in_90_deg_double_angle_shank_cutter/README.md)

<!-- Fingerprint: f56e284b -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `double_angle_cutter` Kind

A pointed double angle shank cutter: a cone above and a cone below its widest point, on a thin neck, so it can chamfer bottom edges (back chamfering) as well as top ones; its sizes the letters of `double_angle_cutter.mechdraw.toml`.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `unique_id` |  | yes | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). |
| `description` |  |  | What it is, in a few words. |
| `diameter` | D | yes | The cutting diameter. |
| `angle` | A | yes | The included angle of the two cones together. |
| `width` | W | yes | The height of the cutter (L2), point to point. |
| `neck_diameter` | ND |  | The neck's diameter. |
| `neck_length` | NL |  | The neck's length (L3), from the shank to the cutter. |
| `flutes` |  |  | How many flutes. |
| `shank` | SD |  | The shank diameter, if not `diameter`. |
| `overall_length` | OAL | yes | Its whole length (OAL). |
| `holder` |  |  | What holds it, from the spindle to its bore (see Tool Holders). |
| `material` |  | yes | What it is made of. |
| `grade` |  |  | The grade (`M2`, `M42`, ...). |
| `finish` |  |  | Its finish or coating (`uncoated`, `AlTiN`, ...). |
| `manufacturer` |  |  | Who made it. |
| `manufacturer_pn` |  |  | The maker's part number. |
| `vendor` |  |  | Who sold it. |
| `vendor_pn` |  |  | The vendor's part number. |
| `cost` |  |  | What it cost. |
| `acquired` |  |  | When it was bought (`2026-10-27`). |
| `rpm` |  |  | The spindle speed to cut at. |
| `feed` |  |  | The feed to cut at. |
| `plunge` |  |  | The feed going straight down. |

<!-- Generated from the software ends here. -->
