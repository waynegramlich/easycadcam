# Double countersinks

<!-- Auto generated table of contents starts here. -->

* [Double countersinks: Instances](instances/README.md) (1 section)
  * [3/8 in drill, 3/4 in 60 deg double end countersink](instances/3_8_in_drill_3_4_in_60_deg_double_end_countersink/README.md)

<!-- Fingerprint: dfd7badd -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `double_countersink` Kind

A combined drill and countersink, cut at both ends (a center drill). Its `shank` means nothing, since it is cut at both ends. It can not go in a `tool_table` yet; its sizes the letters of `double_countersink.mechdraw.toml`.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `unique_id` |  | yes | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). |
| `description` |  |  | What it is, in a few words. |
| `diameter` | D | yes | The cutting diameter. |
| `drill_diameter` | DD | yes | The diameter of the small drill at its tip. |
| `drill_length` | DL |  | How far the small drill reaches from its tip (its diameter if not given). |
| `angle` | A | yes | The countersink's included angle. |
| `point_angle` | PA |  | The included angle of the small drill's point (90 deg if not given). |
| `flutes` |  |  | How many flutes (2 if not given). |
| `shank` | S |  | The shank diameter, if not `diameter`. |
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
