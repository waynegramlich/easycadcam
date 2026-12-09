<!-- Created by Claude 2026-12-07_16:20 -->

# Cutting data

<!-- Auto generated table of contents starts here. -->
<!-- Fingerprint: e3b0c442 -->
<!-- Auto generated table of contents ends here. -->

The materials the shop cuts, and how to drill them; the drilling data is from the user's `drill_rules.md`, the feed factors Claude's guesses. How fast each tool material cuts, as a share of HSS's, is in `tools/materials/`.

A `materials` of the example shop, as `cutting_data.toml` describes it.

## `end_milling`

* `plunge_factor`: 50 %
* `notes`: End mill feed per tooth (chip load) by diameter, times the group's `feed_factor`: Claude's starting points, from the usual .001-.002 in/tooth at 1/4-1/2 in.  Plunging at half the feed.
* `chip_loads`: {'below': '1/8 in', 'chip_load': '0.0005 in/tooth'}, {'below': '1/4 in', 'chip_load': '0.001 in/tooth'}, {'below': '1/2 in', 'chip_load': '0.0015 in/tooth'}, {'below': '1 in', 'chip_load': '0.002 in/tooth'}

## `drilling`

* `notes`: Drill feed per revolution: the middle of the catalog range for the drill's diameter, times the group's `feed_factor`.
* `feed_ranges`: {'below': '1/8 in', 'feed': '0.002 in/rev', 'notes': 'feed: 0.001 to 0.003'}, {'below': '1/4 in', 'feed': '0.004 in/rev', 'notes': 'feed: 0.002 to 0.006'}, {'below': '1/2 in', 'feed': '0.007 in/rev', 'notes': 'feed: 0.004 to 0.010'}, {'below': '1 in', 'feed': '0.011 in/rev', 'notes': 'feed: 0.007 to 0.015'}

## `groups`

| `description` | `hss_surface_speed` | `feed_factor` | `name` | `notes` |
|---|---|---|---|---|
| Aluminum, brass, acetal | 250 sfm | 150 % | soft | Groups of materials being cut (HSS surface speed). |
| Mild steel, soft cast iron | 100 sfm | 100 % | mild |  |
| Medium and hard cast iron | 80 sfm | 80 % | cast |  |
| Tool and alloy steel | 40 sfm | 70 % | alloy |  |
| Stainless, titanium, hardened steel | 20 sfm | 50 % | hard |  |
