# Materials

<!-- Auto generated table of contents starts here. -->

* [1018 mild steel](1018_mild_steel/README.md)
* [304 stainless](304_stainless/README.md)
* [4140 alloy steel](4140_alloy_steel/README.md)
* [6061 aluminum](6061_aluminum/README.md)
* [Acetal](acetal/README.md)
* [Acrylic](acrylic/README.md)
* [Aluminum](aluminum/README.md)
* [Brass](brass/README.md)
* [Cast iron](cast_iron/README.md)
* [Copper](copper/README.md)
* [Cutting data](cutting_data/README.md)
* [Hdpe](hdpe/README.md)
* [Medium cast iron](medium_cast_iron/README.md)
* [O1 tool steel](o1_tool_steel/README.md)
* [Plastic](plastic/README.md)
* [Soft cast iron](soft_cast_iron/README.md)
* [Stainless steel](stainless_steel/README.md)
* [Steel](steel/README.md)
* [Titanium](titanium/README.md)
* [Wood](wood/README.md)

<!-- Fingerprint: 751c8f80 -->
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

## The `material` Kind

A material the shop cuts.

| Key | Letter | Required | Meaning |
|---|---|---|---|
| `group` |  | yes | The group it cuts with. |
| `color` |  |  | Its colour in drawings and solids (#803). |
| `hatch` |  |  | Its hatch in drawings (#804); one is given if none. |

<!-- Generated from the software ends here. -->
