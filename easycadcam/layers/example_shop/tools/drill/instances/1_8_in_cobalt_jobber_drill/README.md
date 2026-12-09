<!-- Created by Claude 2026-12-07_16:20 -->

# 1/8 in cobalt jobber drill

Split point, for hard material

A `drill` of the example shop, as `1_8_in_cobalt_jobber_drill.toml` describes it.

![1/8 in cobalt jobber drill](1_8_in_cobalt_jobber_drill.svg)

## Its Data

| Key | Meaning | Value |
|---|---|---|
| `unique_id` | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). | 6 |
| `D` | The cutting diameter. | 1/8 in |
| `FL` | How deep it can cut (LOC). | 1-5/8 in |
| `PA` | The included angle. | 135 deg |
| `split_point` | True if it has a split point. | yes |
| `peck_depth` | How deep each peck goes (0 for none). | 0.05 in |
| `OAL` | Its whole length (OAL). | 2-3/4 in |
| `holder` | What holds it, from the spindle to its bore (see Tool Holders). | r8, er32, 1/8 in |
| `material` | What it is made of. | cobalt |
| `grade` | The grade (`M2`, `M42`, ...). | M42 |
| `finish` | Its finish or coating (`uncoated`, `AlTiN`, ...). | straw |
| `manufacturer` | Who made it. | USA Made |
| `vendor` | Who sold it. | Shars Tool |
| `vendor_pn` | The vendor's part number. | 415-8998 |
| `cost` | What it cost. | 2.67 USD |

## `cutting`

### 6061 aluminum

| Key | Meaning | Value |
|---|---|---|
| `rpm` | The spindle speed to cut at. | 1200 rpm |
| `feed` | The feed to cut at. | 4 in/min |
| `notes` |  | A tool's own speed and feed for a material, which win over those worked out from `stock/materials/` and `tools/materials/`. |
