# Drills

<!-- Auto generated table of contents starts here. -->

* [Drills: Instances](instances/README.md) (2 sections)
  * [15/64 in HSS jobber drill](instances/15_64_in_hss_jobber_drill/README.md)
  * [1/8 in cobalt jobber drill](instances/1_8_in_cobalt_jobber_drill/README.md)

<!-- Fingerprint: 1e67419d -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `drill` Kind

A twist drill, its sizes the letters of `drill.mechdraw.toml`.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `unique_id` |  | yes | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). |
| `description` |  |  | What it is, in a few words. |
| `diameter` | D | yes | The cutting diameter. |
| `length_of_cut` | FL | yes | How deep it can cut (LOC). |
| `flutes` |  |  | How many flutes (2 if not given). |
| `point_angle` | PA | yes | The included angle. |
| `shank_length` | Sl |  | How far its shank comes down from its top; if not given, a `shank` starts where its flutes stop. |
| `split_point` |  |  | True if it has a split point. |
| `peck_depth` |  |  | How deep each peck goes (0 for none). |
| `cutting` |  |  | Its own speed and feed for a material, which win over those worked out from `materials` (and are needed for a tool that is not HSS, cobalt or carbide). |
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
