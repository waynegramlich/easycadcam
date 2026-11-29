# LLM Agent Context Log

Made 2026-11-24 from `T.toasl~6.8` #660-#668; reopened 2026-11-25
by the user, whose own text is now `Details.md`.  Designed
2026-11-25 (#765-#791).  Squeezed 2026-11-27 after #S6; the full
history is in `hg` and `git` (`52529b5`, `587c97a`, `56c63fd`,
`c60b13d`, `4cc0fc3`, `d0d2771` #S5, `a98c394` and the #S6
commit).  Issue numbers are shared by every task; the next is in
`TASKS/Issue_Counter.md`.

**Where we are (2026-11-27):** #S1-#S6 done; checkers clean over
the package.  None of #S5/#S6's GUI has been tried on screen by the
user yet ([New Circle], [Cut Line], [Polygons] Parent/Z, the
[Assembly] tab, "Used by", the File field, [Solid] on flat outlines
and assemblies).  The user is short of weekly tokens: 10 minute
chunks, timed with `date`.

## Outline Files (format 6, only 6 read, #773)

* `[[vertices]]` (`V1`, ... in the order made, never reused,
  #787); dimension ends, hide strips, angle edges (`"V2-V3"`) by
  name.  `[[polygons]]`: `name`, `role` (`Role`: cutting, support,
  keep_out, other), `vertices`, and for a flat outline `parent`
  and `z` (a formula: extruded from the parent's `z`, 0 for a root,
  up adds, down cuts, #766; `offers`, #783l, was this, #865).
  `[[circles]]`: name, role, `center` vertex, `diameter`, parent,
  z (#789; a counterbore is two).  `[[cuts]]`: capital letters, 3
  vertices (ends, then the side it looks toward), no dimensions
  needed (#776, #861).  No `material`/`color` on polygons (#840).
  Revolved outlines refuse parent, z, circles, cuts.  Old
  `[[holes]]` remain, refused by solids (#290).
* Letters have scopes (`Letter.polygon`, `internal`); formulas take
  `deg`, `mm` and `in` (#862, `values._python()`).
* Editor: [New Polygon], [New Circle], [Cut Line]; shared corners
  not deleted or filleted; overlaps red (#790), a child not wholly
  inside its parent red (#868, `parent_problem()`); "Vertex:"
  rename; [Show Names]; Values table [Dimensions], [Fillets],
  [Polygons] (Name, Role, Parent, Z, Corners / Diameter).  Deleting
  a center takes its circle, a cut vertex its cut.  "Used by:"
  links to assemblies; the File field (in [Edit], inside a shop)
  moves or renames the outline, its `.svg` and users following
  (#783h).  MCP: `Vertex V3`, `rename()`, `tab()`, `solid()`.

## Drawings and Looks

* `scraftcam/appearance.py`: `Color` (`R13% G32% B78% T40%`),
  `Hatch` (`A45 S2mm T0.25mm`, `+` crosshatch), `STANDARD_HATCHES`,
  `material_look()`; materials have `color` and `hatch` (#802); HSS
  black oxide (#822).
* Drawings are monochrome (#812): hatched only for a material (a
  tool's, HSS by default); SVG `<pattern>`s turned within 45
  degrees (#815); hide strips clip hatches.  A shared edge thin in
  drawings, thick in [Edit] (#845).  Circles thick with a center
  mark.  Sections (`gui/outline_section.py`, no Qt): slab by slab
  along the cut, hatched, beside the plan, "SECTION A-A", turned to
  look toward the side point.

## Solids

* `gui/outline_polygon.py`: `outline_solid()` = `outline_revolved()`
  (a `SolidRevolved` per polygon, cutting parts 20% clear, #826) or
  `outline_extruded()` (`Layer` tree -> `SolidRoundedPolygon`,
  several roots an assembly).  `solid_cacheable()` hashes each
  leaf's shape and placement (`.step` parts by contents).
  `real_corners(..., needed=solid_corners())`: cut vertices free.
* Viewer `gui/solid_viewer.py` (`VIEWER`, port 8080): uses or starts
  SolidCraft, shows the cached `.step` alone (#832, #855), stops it
  at exit if started here (#844).  [Solid] on any outline and on an
  assembly's tab; `prepare_solid()` builds in the background.
* Shipped: the drill (flutes + shank); `tooling/vises/`
  (`vise_block` with slot, counterbores, cut A; `vise_jaw`,
  keep_out); `tooling/z_setters/` (`z_setter_block`,
  `z_setter_plunger`).  `.step`s checked headless.

## Assembly Files (#S6, `gui/assembly_file.py`, no Qt)

* `KIND.assembly.toml` (`shops.ASSEMBLY_SUFFIX`, skipped by the shop
  reader), version 1: `[letters]` (exported, #783b), `[[parts]]`:
  `name`, `outline` (beside the file, `library:PATH` in the example
  shop #791, or a `.step`, #783f), `letters` (formulas in the
  assembly's), `on` (an earlier part), `at` (its vertex), `face`
  (its shape whose `z` it stands at), `turn`, `flip`, `slide`
  (along its own X: motions, #783d).  Placed in order, no solver
  (#783c, #769b); revolved parent: drawing Y is Z (#783k).
* `assembly_solid()`, `assembly_cacheable()`, `assembly_text()`,
  `used_by()`, `move_outline()`, `keep_out_zones()` (#783g: placed
  `geometry.RoundedPolygon`s in mm; `keepout.py` grows them by the
  cutter radius).  Tree `Kind.ASSEMBLY`, panel [Assembly] tab
  (`gui/assembly_panel.py`).
* Shipped `z_setter.assembly.toml` (plunger on the block's top) and
  `vise.assembly.toml` (jaws on the slot's floor, the moving one
  `slide = "JT + OPEN"`).
* Tests: `tests/qt/test_outline_tree.py`, `test_assembly_file.py`.

## Not Yet Built

* An [Alignment] gesture for mates (#769b, two points or a point and
  a vector); mates on side walls (the setter's dial, a vise jaw's
  face); anything standing on a `.step` (aligned by numbers, #783f);
  a part's material from its assembly entry (#840: one colour for
  the whole assembly now); assembly zones fed to a setup's checks
  (`T.kz~4`); editing assemblies in the GUI (the tab is read only).
* Deferred: ISO chain line on cutting edges (#830); a revolved
  outline's mirror half not hatched (#782); clicking a [Polygons]
  row does not light the polygon; same-named letters in different
  polygons.
* #681/#690: `T.tfo~6.5` waits to convert the other round tools
  (end mills, chamfer mills) like the drill.

## Direction (the user, 2026-11-29)

* `Polygon`, `Circle`, cut lines, text (with a scale) and later
  splines are subclasses of a `Shape2D`, which holds no Z: the
  `parent`/`z` fields on `outline_file.Polygon`/`Circle` (#766) are
  to be revisited (revolved outlines need none).  Tool bits as two
  solids (cutting and support) stands.  Open: #879-#883 (Claude's
  questions on where Z, parent and role go, and the format change).
* #879 (the user): `Path2D`, a sequence of segments (lines, arcs,
  later splines) each from a start to an end; closed when the last
  end is the first start; Hershey letters are Path2Ds.  A
  `RoundedPolygon` holds a Path2D of lines and arcs.  Solids: a
  recursive tree of (Z, [RoundedPolygon, ...]), each Z given once
  (no float equality).  Today: `_height()` (outline_polygon.py)
  rounds each polygon's own `z` formula to a millionth mm
  (`limit_denominator`); nothing compares z's explicitly.  Claude's
  questions #884-#888.
* Agreed 2026-11-29: #884 points stored once (a Path2D is points
  plus segment kinds; closed is a flag); #885 arcs by bulge; #886a
  `Level(z, [Region(polygon, children: [Level])])`; #887 Z
  absolute.  #888 (Claude's call): a glyph is a list of open
  Path2Ds; text is placed glyphs (anchor, scale, angle), for
  drawings and engraving; not in #S7.
* #S7 (proposed): `scraftcam/path2d.py`, `RoundedPolygon.path()`,
  `Level`/`Region` in `solid.py` in place of `Layer`, and
  `outline_extruded()` building levels from today's format 6
  (siblings grouped by equal z, until format 7).  #880, #881, #883
  (format 7, role on the level entry) are #S8.
* #S7 agreed (not started).  #S8 thinking (the user, 2026-11-29):
  attachment points (X, Y, orientation); rotations about and slides
  along an axis; Qt sliders driving them; later user Python for
  harder motions; very smooth movement in SolidCraft.  Today:
  `SolidCraftLink.place()` (solidcraft_link.py:173) moves an
  occurrence by a delta matrix with drift correction; assemblies
  are cached as one `.step` (cannot move parts).  Claude's questions
  #889-#893.
* Agreed 2026-11-29: #889 attachments (`at`, `toward`, angle);
  #890 joints (revolve/slide about/along an attachment axis,
  letter-driven, min/max); #891 motion only, no resizing from the
  assembly; #892 a component per moving part, coalesced moves,
  measure moves/s first; #893 `NAME.motions.py` later.  #S8 =
  format 7 + attachments (#880, #881, #883, #889) and their GUI;
  #S9 = joints, sliders, smooth motion (#890-#892).  #0: URDF's
  model is welcome, in TOML rather than XML.  Attachments stay 2D
  (X, Y, orientation); the level and face are the mate's.  Open:
  #894-#896.
* Agreed 2026-11-29: #891; #894 ([New Attachment], [Attachments]
  tab, `Attachment NAME` over MCP); #895b attachments are drawn in
  drawings and `.svg`s; #896a `.urdf` export later.  Web search:
  no ASME symbol for an attachment or mate point; nearest is
  Y14.5-2009's labeled datum reference frame axes (upper case X,
  Y, Z) and datum targets: our own symbol.  #0 URDF vocabulary in
  TOML.  Claude's planning additions #897-#901.
* Agreed 2026-11-29: #895b our own symbol (dot, thin X arrow,
  shorter Y arrow, name); #897 attachments on a revolved part's
  axis (try it); #898 assembly file version 2 (version 1 refused,
  shipped ones converted); #899 moving keep-outs only for tooling,
  only as needed (the sliding jaw now); #900 `.step` attachments
  wait until worked out with SolidCraft (its origin and
  orientation); #901 nesting needed; #S9 approved.  Open: #902
  (split #S8), #903 (`T.gc~6.10` still Open).
* #902 agreed: #S8 formats (outline 7, assembly 2, attachments as
  data, converter, shipped files); #S9 attachments GUI and drawing
  symbol; #S10 motion (was #S9: #890-#892, #899, #901).
* #S7 progress (2026-11-29): `scraftcam/path2d.py` (`Line`, `Arc`
  by bulge, `Path2D(points, steps, closed)`, `segments()`, `of()`),
  `solid.RoundedPolygon.path()`; `solid.Layer` replaced by
  `Region(polygon, dx, dy, levels, angle=, center=)` and
  `Level(z, regions)`; `SolidRoundedPolygon(name, root: Level)`
  (one region, `base()`).  Callers converted: `kurt_vise.py`,
  `parallel.py`, `outline_polygon.py` (format 6 siblings grouped by
  equal z; `_region_shape()` keeps the cache keys' form),
  `assembly_file.py` (`_regions()`, `_zone(span)`).  Tests: new
  `tests/fast/test_path2d.py`; `test_solid`, `test_outline_polygon`
  (stale #S5 message fixed), `test_parallel`, `test_outline_tree`
  (the vise block's slot and bores are one level).  Checkers clean.
  Live tests can not run: `solidcraft-cli` points at a missing
  `../solidcraft/solidcraft-linux-x86_64.AppImage` (#904).
* #S8 started 09:43 (2026-11-29).  Format 7 layout proposed to the
  user before coding: #905 `[[levels]]` (name, z once, regions each
  `{ shape, on }`), #906 role on the region entry, #907 revolved
  outlines' `[[revolved]]` (shape, role), #908 the converter groups
  format 6 siblings by identical z text (the vise block's slot `H -
  SD` and bores `H - CBD` stay two levels, though both are 1 in).
* Agreed 2026-11-29: #905, #906 (role per region), #907, #908 (try
  it).  #904: no `untracked/` directory exists and no SolidCraft
  AppImage is under `~` (depth 5); the user thought it was in
  `untracked/`.
* #S8 progress (2026-11-29, 09:51-10:02): outline format 7.
  `outline_file.py`: `Polygon(name, vertices)`, `Circle(name, center,
  diameter)`; `RegionEntry(shape, on, role)`, `LevelEntry(name, z,
  regions)`, `RevolvedEntry(shape, role)`; `Outline.levels`,
  `.revolved`, accessors `region_of()`, `parent_of()`, `z_of()`,
  `role_of()`, `set_role()`, `set_parent()`, `set_z()`, `place()`
  (a height joins the level of the same text), `new_level_name()`
  (`L1`...), `rename_shape()`, `drop_shape()`; reader `flat_only()`
  refuses a shape's role/parent/z, `levels()`, `region()`,
  `revolved()`, `tree()`; `outline_from_data()`; levels may have an
  empty `z` (a new circle's).  `gui/outline_convert.py` (format 6 to
  7, #908); the 8 shipped outlines converted.  Callers:
  `outline_polygon.py` (heights once per level), `outline_diagram`,
  `outline_values` (Polygons tab through the accessors),
  `outline_editor` (new polygon/circle, `drop_shape()`, undo
  snapshots carry levels, `drawing_from_text()` passes them: a test
  had saved a shipped outline without them).  qt 416 tests: 3 errors
  in `test_example_svgs` (#909: `KIND.kind.toml` taken as a tool, no
  `.kind.svg`; looks older than this); fast 435 OK.  Pre-existing
  mypy errors in `test_end_mill_outline`, `test_chamfer_mill_outline`,
  `test_gui_machines` (#910).  Left in #S8: assembly version 2 and
  attachments as data (#889, #897, #898).
* #S8 done (2026-11-29, 10:17-10:24): attachments as data and
  assembly version 2.  `outline_file.Attachment(name, at, toward,
  angle)`, `Outline.attachments`, `[[attachments]]` read (revolved:
  on the axis, no `toward`, #897) and written (`_attachment_lines()`);
  `Outline.rename_vertex()` follows a vertex's name in polygons,
  circles (was missed before), cuts and attachments; the editor's
  delete, undo and `drawing_from_text()` carry attachments.
  `assembly_file`: `ASSEMBLY_VERSION = 2`; `Part.at` is the parent's
  attachment, `Part.attach` the part's own ("" its origin);
  `attachment_frame(outline, name)` (real X, Y, angle: toward, then
  `angle`); `_mate()` = parent frame at face height, flip, turn,
  slide, then the own frame's inverse; `_own_frame()`.  Shipped:
  `vise_block` `slot_corner`, `z_setter_block` `plunger_seat` (both
  V5); both assemblies version 2, placements unchanged
  (`test_placed`).  New `tests/qt/test_attachments.py` (6 tests).
  qt 422: only #909's 3; fast 435 OK.  Next: #S9 (attachments GUI,
  [Levels] tab, the drawing symbol).
* #S9 (2026-11-29, 10:25-10:33): `gui/outline_attachments.py`
  (no Qt): `attachment_strokes()`, `drawn_angle()`,
  `symbol_strokes()` (dot, thin X arrow 4 text heights, Y arrow
  2.5, `X`/`Y`, the name under the X arrow); drawn by
  `outline_sheet()` ([Drawing], SVG) and
  `OutlineItem.paint_attachments()` ([Edit]).  The vise block's and
  Z setter block's `.svg`s regenerated (and the shank drill's, stale
  since 2026-11-24).  [New Attachment] (Draw tab; first chosen
  corner `at`, second `toward`; `Drawing.new_attachment()`,
  `attach1`...); Values tabs [Attachments] (`AttachmentsTable`:
  name, at, toward, angle) and [Levels] (`LevelsTable`: name, z
  once for its shapes, shapes shown).  [Polygons] keeps Role,
  Parent, Z (through the levels).  Not done: an `Attachment NAME`
  MCP click target (`button("New Attachment")` works).  Tests:
  `test_attachments` 9.  Not tried on screen.
* #S10 (2026-11-29, 10:34-10:40): `assembly_file.JointKind`
  (fixed, revolute, prismatic), `Axis` (x, y, z), `Part.joint`,
  `.axis`, `.value`, `.lower`, `.upper` (`slide` refused, pointing
  at the joint; version stays 2, an hour old); `_joint_motion()`
  after flip and turn, before the own attachment; `_joint_problem()`
  (a table of checks).  `motion_letters()` (in a joint's value, in
  no part's letters), `joint_range()`, `letter_range()` (search out
  from the value, bisection), `assembly_placements(assembly,
  directory, outlines)` (no solids; `assembly_solid()` uses it).
  Vise: moving jaw `joint = "prismatic"`, `value = "JT + OPEN"`,
  `lower = "JT"`, `upper = "L - 2 * E - JT"`; OPEN 0 to 2 in.
  `assembly_panel.AssemblyView`: a slider per motion letter
  (`SLIDER_STEPS` 1000), value label in the letter's unit, `place()`
  and a `moved(placements)` hook for SolidCraft (#892), not saved.
  Keep-outs follow the letters (`keep_out_zones()` uses the
  placements).  Tests: `MotionTest` (3).  Left: #892 SolidCraft
  side (a component per moving part, coalesced
  `occurrence.move`s, moves per second), blocked by #904; #901
  nesting (an assembly as a part, its attachments and motion
  letters exported).
* #S10 nesting (#901, 10:41-10:44): a part's `outline` may be an
  `*.assembly.toml`; `Body = Outline | Nested` (`Nested(assembly,
  directory, bodies, placements)`); `part_body()`,
  `_place_nested()` (letters from the part's formulas, placed again
  each call); `Assembly.attachments` (`Offered(name, part,
  attachment, face)`, `[[attachments]]` read by `_offered()`,
  written); `_frame_on(body, name, face, label)` replaces
  `_own_frame()`; `_face_height(outline, face, label)`.
  `assembly_solid()` nests a `SolidAssembly`; `keep_out_zones()`
  takes a nested assembly's, moved (`_moved_zone()`);
  `motion_letters(assembly, directory)` and `letter_range(...,
  directory)` (`_limits_hold()`) look into assembly parts.  The
  panel passes its directory.  Test `NestingTest` (a setup with the
  vise as a part and a Z setter block on its offered `corner`).
  Left: #892 (SolidCraft, #904).
* #S10 #892 (10:48-10:51), against a stand-in (SolidCraft missing,
  #904): `solidcraft_link.move_occurrence(solidcraft, occurrence,
  old, new)` (delta move, drift put back; `SolidCraftLink.place()`
  uses it).  `gui/assembly_motion.py`: `MovingLeaf`,
  `moving_leaves()` (outline parts through nesting, placed in the
  whole), `AssemblyMotion(viewer, assembly, directory, name)`:
  `show()` inserts each leaf as its own component at its place
  (`cache.insert(..., matrix=)`), hiding others; `move()` moves only
  changed leaves.  `AssemblyView`: [Solid] with sliders calls
  `show_moving()`; `move_soon()` merges slider moves into one
  `QTimer.singleShot(0)` `send_move()`.  Tests:
  `tests/qt/test_assembly_motion.py` (fake viewer, cache,
  occurrences).  Still to do with SolidCraft back: try it, measure
  moves per second, see whether `occurrence.move` takes the
  inserted occurrence's id.
* 2026-11-29: no #S11 was planned.  Claude's options for what next:
  #911 (SolidCraft back, finish #S10 on screen), #912 (try #S5-#S10
  GUI), #913 (#909/#910 cleanups), #914 (assembly editing in the
  GUI as #S11), #915 (close the task, leftovers moved), #916
  ([Polygons] drops Parent/Z/Role now [Levels] exists).
* 2026-11-29 (the user): #914 waits (the task is Suspended before
  assembly editing in the GUI); the next major task is Documentation;
  aim: 6.11 in a clean Suspended state.  #911 done: SolidCraft
  v0.52.0's AppImage downloaded with `gh release download` into
  `untracked/solidcraft/` (SHA256 checked), extracted
  (`--appimage-extract`, `squashfs-root/usr/bin/solidcraft-cli`);
  `scraftpybind.SOLIDCRAFT_DIRECTORY`, `SOLIDCRAFT_APPIMAGE`,
  `SOLIDCRAFT_CLI` used by `solid_viewer.py`, `show_demo.py` and five
  `tests/solidcraft/` files; `~/.local/bin/solidcraft-cli` repointed
  (old copy in the scratchpad).  The live tests of today's changes
  pass (53, 15 s).  #913 done: #909 (`tool_svgs.kind_tools()` skips
  `KIND.kind.toml`), #910 (mypy clean over `scraftcam/` and
  `tests/`).  #916 done: [Polygons] is Name and Corners / Diameter;
  [Levels] a row per shape (Shape, Level chosen or `(new)`, Z typed
  once for its level, On, Role); `Outline.move_to_level()`.  All
  four checkers clean; qt 432 OK, fast OK.  Next: #912, an MCP tour
  pausing for the user.
