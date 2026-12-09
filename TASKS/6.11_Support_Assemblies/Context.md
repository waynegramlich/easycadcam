# LLM Agent Context Log

Made 2026-11-24 from `T.toasl~6.8`; reopened 2026-11-25 by the user,
whose own text is `Details.md`.  Squeezed 2026-11-29 when Suspended
(the user's next major task is Documentation); the full history is in
`hg` and `git` (#S1-#S6 to `3e771db`; #S7 `9091320`, #S8 `9e6d0ce`
and `eaca5e9`, #S9 `1f372df`, #S10 `14883e2`, cleanups `2fef30d` and
the suspending commit).  Issue numbers are shared by every task; the
next is in `TASKS/Issue_Counter.md`.

**Where we are:** #S1-#S10 done, all four checkers clean, `qt`,
`fast` and the live SolidCraft tests pass.  The user toured #S7-#S10
over MCP and on screen (2026-11-29) and liked it.  Waiting: editing
assemblies in the GUI (#914), when the task is opened again.

## Decided

* Shapes are 2D (#879): a `Polygon` is a name and vertices, a
  `Circle` a name, centre and diameter; heights, what a shape
  stands on and its role are its region's.  `Path2D`
  (`easycadcam/path2d.py`): points stored once, `Line`s and `Arc`s by
  bulge, a `closed` flag (#884, #885); `RoundedPolygon.path()`.
  Hershey glyphs will be open `Path2D`s (#888).
* Solids are trees of `Level(z, regions)` and `Region(polygon, dx,
  dy, levels)` (`solid.py`, #886a): each `z` absolute, given once
  for all the regions at it (#887).
* Outline format 7 (#905-#908): `[[levels]]` (name, `z` formula,
  regions `{ shape, on, role }`), `[[revolved]]` (shape, role) for
  revolved outlines, `[[attachments]]`; format 6 refused,
  `gui/outline_convert.py` converts (siblings share a level only
  when their `z` texts match).
* Attachments (#889, #897): a vertex, a `toward` vertex and an
  `angle` formula; on the axis (no `toward`) when revolved; drawn
  with our own symbol (#895b: dot, X and Y arrows, the name).
* Assembly files version 2 (#898): a part's `at` is its parent's
  attachment, `attach` its own; `face`, `flip`, `turn`; joints in
  URDF's words (#890): `joint` (fixed, prismatic, revolute), `axis`,
  `value`, `lower`, `upper`; `.urdf` export later (#896a).
* Motion letters (#891): named by a joint's value, sizing no part;
  a slider each; motion only, no resizing from an assembly.
* Assemblies nest (#901): a part may be an `*.assembly.toml`, which
  offers attachments in `[[attachments]]` (name, part, attachment,
  face).
* Smooth motion (#892): each part its own SolidCraft component,
  moved by `occurrence.move` deltas (`solidcraft_link.
  move_occurrence()`, drift put back), slider moves merged per Qt
  pass.  Works on screen with SolidCraft v0.52.0.
* Moving keep-outs only for tooling, as needed (#899).  Tool bits
  are cutting plus support solids (the drill so far).

## Code (beyond #S6's)

* `gui/outline_file.py`: `RegionEntry`, `LevelEntry`,
  `RevolvedEntry`, `Attachment`; `Outline` accessors `region_of()`,
  `parent_of()`, `z_of()`, `role_of()`, `set_*()`, `place()`,
  `move_to_level()`, `rename_shape()`, `drop_shape()`,
  `rename_vertex()`; `outline_from_data()`.
* `gui/outline_attachments.py` (the symbol), `gui/outline_values.py`
  tabs [Polygons] (Name, Corners / Diameter), [Attachments], [Levels]
  (a row per shape: Level or `(new)`, Z, On, Role, #916); the
  editor's [New Attachment] (button tab [Draw]).
* `gui/assembly_file.py`: `Offered`, `Nested`, `Body`, `JointKind`,
  `Axis`, `part_body()`, `assembly_placements()`,
  `attachment_frame()`, `_frame_on()`, `motion_letters()`,
  `letter_range()`, `keep_out_zones()` through nesting.
  `gui/assembly_panel.py`: sliders, `show_moving()`, `move_soon()`.
  `gui/assembly_motion.py`: `moving_leaves()`, `AssemblyMotion`.
* `gui/solid_viewer.py`: `twice()`, `forget()`, `put_in()`: a
  SolidCraft that went away is started again (#925).
* `gui/dimensions.placement_problem(..., free=)`: cut-line vertices
  may float (#918).
* SolidCraft lives in `untracked/solidcraft/` (`gh release download`,
  extracted `squashfs-root`), found through
  `scraftpybind.SOLIDCRAFT_DIRECTORY` (#911);
  `~/.local/bin/solidcraft-cli` points there.
* Shipped: vise (`slot_corner`, prismatic moving jaw, OPEN 0-2 in,
  letter `EN` not `E`, which SolidCraft keeps, #917), Z setter
  (`plunger_seat`).  Tests: `test_path2d`, `test_attachments`,
  `test_assembly_file` (`MotionTest`, `NestingTest`),
  `test_assembly_motion`, `test_outline_tree`.

## Left

* #914 editing assemblies in the GUI (add parts, choose mates and
  joints): the next Step when the task is opened again.
* Moves per second not measured (#892); `.step` parts are not shown
  a part at a time, and nothing stands on a `.step` (#900, with
  SolidCraft's frames).
* Elsewhere: the editor's UX issues #919-#924, drawing text #923,
  in `T.oe~6.2`; assembly keep-outs into setup checks, `T.kz~4`;
  other round tools as two solids, `T.tfo~6.5`; #830, #782 deferred.
* The user will clean up all the shipped drawings later (#926).
