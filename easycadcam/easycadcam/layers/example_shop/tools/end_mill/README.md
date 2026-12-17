# End mills

<!-- Auto generated table of contents starts here. -->

* [End mills: Instances](instances/README.md) (7 sections)

<!-- Fingerprint: f439a474 -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `end_mill` Kind

An end mill: square, ball or bull nose (a square end with rounded corners), and perhaps a rougher, its sizes the letters of `end_mill.mechdraw.toml`.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `unique_id` |  | yes | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). |
| `description` |  |  | What it is, in a few words. |
| `diameter` | D | yes | The cutting diameter. |
| `length_of_cut` | LOC | yes | How deep it can cut (LOC). |
| `flutes` |  | yes | How many flutes. |
| `end` |  | yes | The shape of its end. |
| `corner_radius` | C |  | A bull nose's corners. |
| `center_cutting` |  |  | True if it can plunge straight down. |
| `roughing` |  |  | True for a rougher (serrated flutes). |
| `cutting` |  |  | Its own speed and feed for a material, which win over those worked out from `materials` (and are needed for a tool that is not HSS, cobalt or carbide). |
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
