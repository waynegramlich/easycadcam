# Controllers

<!-- Auto generated table of contents starts here. -->

* [LinuxCNC](linuxcnc/README.md)

<!-- Fingerprint: 8d78987a -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `controller` Kind

The controller of a machine (e.g. LinuxCNC), and how its G-code is written. LinuxCNC is the baseline. (To come: every code it accepts, its canned cycles, and tool length offsets.) `tool_change` is a Python `str.format()` template, filled in with the tool's `number` and `description`; it may hold several lines, each words or a whole-line comment, such as a `(MSG, ...)` line and `M0`, so the operator is told which tool to put in.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `post_processor` |  |  | A program that rewrites easycadcam's G-code for this controller. |
| `tool_change` |  |  | The lines that change the tool. |
| `template` |  |  | In a machine's copy: the template in `controllers/` it was copied from (#141). |
| `max_velocity` |  |  | The fastest any move goes, rapids too, as in LinuxCNC's settings; the simulator rapids at it. |
| `max_acceleration` |  |  | How fast any move speeds up and slows down, as in LinuxCNC's settings; the simulator uses it. |
| `vendor` |  |  | Who makes it (#144). |
| `product` |  |  | The vendor's name for it. |
| `vendor_version` |  |  | Its version, as the vendor writes it (e.g. "R3.043.066"). |
| `vendor_triple` |  |  | Our reading of `vendor_version`, MAJOR.MINOR.PATCH (e.g. "3.43.66"; "0.0.0" when unknown), filled in when `vendor_version` is entered. |
| `keep_shown_while_running` |  |  | True (the default) to keep a running machine's tab in view: its eye can not close while it runs (`T.g~6` #b07a). A 3D printer or laser may set it false. |
| `support_ended` |  |  | When the vendor stopped updating it (left out: unknown). |

<!-- Generated from the software ends here. -->
