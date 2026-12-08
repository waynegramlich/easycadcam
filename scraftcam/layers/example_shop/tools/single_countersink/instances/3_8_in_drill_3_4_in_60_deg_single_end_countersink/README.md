<!-- Created by Claude 2026-12-07_16:20 -->

# 3/8 in drill, 3/4 in 60 deg single end countersink

Drills and countersinks in one pass

A `single_countersink` of the example shop, as `3_8_in_drill_3_4_in_60_deg_single_end_countersink.toml` describes it.

![3/8 in drill, 3/4 in 60 deg single end countersink](3_8_in_drill_3_4_in_60_deg_single_end_countersink.svg)

## Its Data

| Key | Meaning | Value |
|---|---|---|
| `notes` |  | One of each kind of countersink, so that every kind of tool in the tools files is in the example (sizes from `Tool_Models.md`'s samples). Each is held in a 3/4 in R8 collet: the single end by its shank, the double end by its body.  Neither can be in a `tool_table` yet. |
| `unique_id` | Its unique id, a number from 1, unique among all the tools of the shop (this is not a T number). | 13 |
| `D` | The cutting diameter. | 3/4 in |
| `DD` | The diameter of the small drill at its tip. | 3/8 in |
| `DL` | How far the small drill reaches from its tip (its diameter if not given). | 1/2 in |
| `A` | The countersink's included angle. | 60 deg |
| `PA` | The included angle of the small drill's point (90 deg if not given). | 90 deg |
| `SD` | The shank diameter, if not `diameter`. | 3/4 in |
| `OAL` | Its whole length (OAL). | 2-1/2 in |
| `holder` | What holds it, from the spindle to its bore (see Tool Holders). | r8, 3/4 in |
| `material` | What it is made of. | HSS |
| `finish` | Its finish or coating (`uncoated`, `AlTiN`, ...). | uncoated |
