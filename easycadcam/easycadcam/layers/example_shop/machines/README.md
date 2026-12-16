# Machines

<!-- Auto generated table of contents starts here. -->

* [Shop mill](shop_mill/README.md)
* [Shop router](shop_router/README.md)

<!-- Fingerprint: 6166cd01 -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `machine` Kind

A CNC mill or router (lathes, lasers and 3D printers later): its axes, table, spindle, controller and tool table.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `machine` |  | yes | What sort of machine it is. |
| `axes` |  | yes | One per axis. |
| `table` |  |  | The table that the work is held on. |
| `spindle` |  |  | The spindle. |
| `controller` |  | yes | Its own controller, copied from a template in `controllers/` (#141). |
| `tool_table` |  |  | The tools loaded. |
| `preferences` |  |  | How it is run. |
| `carousel` |  |  | Its tool changer's carousel, if it has one. |

<!-- Generated from the software ends here. -->
