# Summary of `T.toasl` Tools, Outlines and the Shop Layout

A tool's facts now live beside its kind's outline, and the shop's
directories are what the GUI's tree shows.  The example shop ships
in the package, `scraftcam/example_shop/`, read only unless a
checkout holds `.allow_edits` (#717); `~/.scraftcam/settings.toml`
keeps `shop_directories` and `last_shop`, and [Copy Shop] copies a
shop (#697-#710).  Tools are in a directory per kind beside the
kind's outline (`tools/drills/`, #711, #712); `stock/`,
`tools/materials/` and `tooling/` hold the rest (#744-#746).  The
outline is the template (#631): its letters with a `key` are the
tool's size fields, written by the letter, checked against the
tool's own shop's outline (#720-#729), and shown in a tool's
[Outline] tab as Letter, Name, Default, This tool (#735, #736);
each tool has its own `.svg` (#737, #739).  A kind's other fields,
summary and example are in `KIND.kind.toml` beside its outline,
read by `shops.declared_kind()` (#726, 2026-11-29); the end mill,
drill and chamfer mill came out identical to the old code.

Moved on closing (2026-11-29): #727 and #878 to `T.tfo~6.5`, with
#875 (a tool from a vendor's `.step`, put off until such files are
downloaded); #715/#764 and #753 to `T.mi~7`; #703/#708 and #877
(what the tree shows) to `T.g~6`; #654/#659 to `T.c~6.3`; #458,
#461, #464 to `T.d~8`.  #762 stays project-wide (rule `R.pcr`).
What concerns polygons together is `T.sa~6.11`.

Tags: `T.tfo~6.5`, `T.sa~6.11`, `T.g~6`, `T.mi~7`, `T.c~6.3`,
`T.d~8`, `T.tkis~6.7`.
