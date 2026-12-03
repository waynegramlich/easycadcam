# Materials

<!-- Generated from the software starts here. -->

## The `materials` Kind

The materials a shop cuts, and how to drill and mill them. Speeds and feeds worked out from these are only starting points; a tool's own `cutting` entries win.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `end_milling` |  | yes | How end mills feed. |
| `drilling` |  | yes | How drills feed. |
| `groups` |  | yes | The groups of materials that cut alike. |
| `materials` |  |  | The materials, each in a group: in a shop, the files in `stock/materials/` (other than this one). |

## The `material` Kind

A material the shop cuts.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `group` |  | yes | The group it cuts with. |
| `color` |  |  | Its colour in drawings and solids (#803). |
| `hatch` |  |  | Its hatch in drawings (#804); one is given if none. |

<!-- Generated from the software ends here. -->
