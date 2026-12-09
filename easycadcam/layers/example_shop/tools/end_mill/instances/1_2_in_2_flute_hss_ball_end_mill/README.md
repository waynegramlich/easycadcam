<!-- Created by Claude 2026-12-07_16:20 -->

# 1/2 in 2 flute HSS ball end mill

Ball nose, for 3D surfaces and rounded slots

A `end_mill` of the example shop, as `1_2_in_2_flute_hss_ball_end_mill.toml` describes it.

![1/2 in 2 flute HSS ball end mill](1_2_in_2_flute_hss_ball_end_mill.svg)

## Its Data

| Key | Meaning | Value |
|---|---|---|
| `unique_id` | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). | 12 |
| `D` | The cutting diameter. | 1/2 in |
| `LOC` | How deep it can cut (LOC). | 1 in |
| `flutes` | How many flutes. | 2 |
| `end` | The shape of its end. | ball |
| `center_cutting` | True if it can plunge straight down. | yes |
| `SD` | The shank diameter, if not `diameter`. | 1/2 in |
| `OAL` | Its whole length (OAL). | 3 in |
| `holder` | What holds it, from the spindle to its bore (see Tool Holders). | r8, 1/2 in |
| `material` | What it is made of. | HSS |
| `grade` | The grade (`M2`, `M42`, ...). | M2 |
| `manufacturer` | Who made it. | Import |
| `vendor` | Who sold it. | Shars Tool |
| `vendor_pn` | The vendor's part number. | 404-5956 |
| `cost` | What it cost. | 16.20 USD |
