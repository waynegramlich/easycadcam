# Corner rounding mills

<!-- Auto generated table of contents starts here. -->

* [Corner rounding mills: Instances](instances/README.md) (1 section)
  * [1/16 in radius carbide corner rounding mill](instances/1_16_in_radius_carbide_corner_rounding_mill/README.md)

<!-- Fingerprint: e2923557 -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `corner_rounding_mill` Kind

A corner rounding mill, which rounds top edges over to its radius. Its tip (a pilot) rides along the wall below; its sizes the letters of `corner_rounding_mill.mechdraw.toml`.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `unique_id` |  | yes | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). |
| `description` |  |  | What it is, in a few words. |
| `radius` | R | yes | The radius it rounds edges to. |
| `tip_diameter` | TD | yes | The diameter at its tip. |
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
