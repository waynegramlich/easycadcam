<!-- Created by Claude 2026-12-07_16:20 -->

# 15/64 in HSS jobber drill

Entry holes for the 1/4 in end mill

A `drill` of the example shop, as `15_64_in_hss_jobber_drill.toml` describes it.

![15/64 in HSS jobber drill](15_64_in_hss_jobber_drill.svg)

## Its Data

| Key | Meaning | Value |
|---|---|---|
| `unique_id` | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). | 5 |
| `D` | The cutting diameter. | 15/64 in |
| `FL` | How deep it can cut (LOC). | 2-5/8 in |
| `PA` | The included angle. | 118 deg |
| `peck_depth` | How deep each peck goes (0 for none). | 0.05 in |
| `OAL` | Its whole length (OAL). | 3-7/8 in |
| `holder` | What holds it, from the spindle to its bore (see Tool Holders). | r8, er32, 1/4 in |
| `material` | What it is made of. | HSS |
| `finish` | Its finish or coating (`uncoated`, `AlTiN`, ...). | black oxide |
| `manufacturer` | Who made it. | USA Made |
| `vendor` | Who sold it. | Shars Tool |
| `vendor_pn` | The vendor's part number. | 415-7938 |
| `cost` | What it cost. | 1.92 USD |
