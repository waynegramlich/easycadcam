<!-- Created by Claude 2026-12-07_16:20 -->

# Shop router

An example of a 5 by 10 foot CNC router, sharing the mill's controller file. Its spindle takes ER20 collets itself.

A `machine` of the example shop, as `shop_router.toml` describes it.

## Its Data

| Key | Meaning | Value |
|---|---|---|
| `machine` | What sort of machine it is. | router |

## `axes`

| `letter` | `travel` | `max_feed` | `max_acceleration` | `limit_switches` | `brake` |
|---|---|---|---|---|---|
| X | 10 ft | 600 in/min | 20 in/s^2 | yes | no |
| Y | 5 ft | 600 in/min | 20 in/s^2 | yes | no |
| Z | 6 in | 300 in/min | 20 in/s^2 | yes | no |

## `table`

* `length`: 10 ft
* `width`: 5 ft

## `spindle`

* `interface`: ER20
* `min_rpm`: 8000 rpm
* `max_rpm`: 24000 rpm
* `reversible`: no
* `flood`: no
* `mist`: no
* `air`: yes

## `tool_table`

* `notes`: The tools loaded in the shop router.
### tools

| Key | Meaning | Value |
|---|---|---|
| `1` |  | 1/2 in 2 flute carbide end mill |


## `preferences`

* `z_safe`: 1 in
* `clearance`: 0.05 in
* `tool_change_z`: 3 in
* `rapid_speed`: 600 in/min
* `drill_cycle`: G83
* `through_overcut`: 2 %
* `stepover`: 40 %
* `ramp_angle`: 3 deg
* `finish_allowance`: 0.05 in
* `notes`: How the router is run (guesses: it cuts through into a spoil board).

## `controller`

* `name`: LinuxCNC
* `template`: LinuxCNC
* `post_processor`: linuxcnc
* `max_velocity`: 20 in/s
* `max_acceleration`: 200 in/s^2
* `tool_change`: (MSG, Insert T{number:02d}: {description}) M0 T{number:02d} M6 G43 H{number:02d}
