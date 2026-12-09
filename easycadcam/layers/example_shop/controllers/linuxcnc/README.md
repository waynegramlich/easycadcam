<!-- Created by Claude 2026-12-07_16:20 -->

# LinuxCNC

The baseline controller. The operator is told which tool to put in, and the program pauses (`M0`) until Start is pressed again.

A `controller` of the example shop, as `linuxcnc.toml` describes it.

## Its Data

| Key | Meaning | Value |
|---|---|---|
| `post_processor` | A program that rewrites easycadcam's G-code for this controller. | linuxcnc |
| `max_velocity` | The fastest any move goes, rapids too, as in LinuxCNC's settings; the simulator rapids at it. | 20 in/s |
| `max_acceleration` | How fast any move speeds up and slows down, as in LinuxCNC's settings; the simulator uses it. | 200 in/s^2 |
| `vendor` | Who makes it (#144). | LinuxCNC |
| `product` | The vendor's name for it. | LinuxCNC |
| `tool_change` | The lines that change the tool. | (MSG, Insert T{number:02d}: {description}) M0 T{number:02d} M6 G43 H{number:02d}  |
