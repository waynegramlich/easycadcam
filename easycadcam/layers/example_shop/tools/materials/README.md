# Materials

<!-- Auto generated table of contents starts here. -->

* [Carbide](carbide/README.md)
* [Cobalt](cobalt/README.md)
* [HSS](hss/README.md)

<!-- Fingerprint: 5474ac50 -->
<!-- Auto generated table of contents ends here. -->

<!-- Generated from the software starts here. -->

## The `materials` Kind

The materials a shop cuts, and how to drill and mill them. Speeds and feeds worked out from these are only starting points; a tool's own `cutting` entries win.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `end_milling` |  | yes | How end mills feed. |
| `drilling` |  | yes | How drills feed. |
| `groups` |  | yes | The groups of materials that cut alike. |
| `materials` |  |  | The materials, each in a group: in a shop, the files in `stock/materials/` (other than this one). |

<!-- Generated from the software ends here. -->
