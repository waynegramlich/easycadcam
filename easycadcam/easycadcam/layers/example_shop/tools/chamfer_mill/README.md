# Chamfer mills

<!-- Auto generated table of contents starts here. -->

* [Chamfer mills: Instances](instances/README.md) (1 section)
  * [1/8 in 90 deg carbide chamfer mill](instances/1_8_in_90_deg_carbide_chamfer_mill/README.md)

<!-- Fingerprint: 9c4262a3 -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `chamfer_mill` Kind

A chamfer mill (a V-bit), which bevels top edges, its sizes the letters of `chamfer_mill.mechdraw.toml`.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `unique_id` |  | yes | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). |
| `description` |  |  | What it is, in a few words. |
| `diameter` | D | yes | The cutting diameter. |
| `tip_diameter` | TD | yes | The diameter at its tip. |
| `angle` | A | yes | The included angle (90 deg makes 45 deg bevels). |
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
