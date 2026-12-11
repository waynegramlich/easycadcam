# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed 2026-12-10 22:30 (first time).
The file before this squeeze, with the survey, every answer round
and each step logged, is `hg cat -r e24ff45c5c62
layeredtree/TASKS/4_Geometry_Editor/Context.md`.  Issue numbers:
this side's counter, `layeredtree/TASKS/Issue_Counter.md` (next
#m71).  Steps are #Sn, new each round.

## Resume Here (2026-12-10 22:30, before the user's `/clear`)

* Second round #S1-#S5 done and pushed (`f8e6cd4`, `7c654c6`,
  `4de7cf6`, `c7fecf5`, `f182d44`); next #S6, then #S7-#S12 below.
  The user asked for each step to be committed and pushed
  (`BOTH=1 git commit`, `git pull --rebase`, push, transcript).
* The `easycadcam` clone is paused (#m66) until this task reaches a
  reasonable point (about #S9); tell it in
  `~/public_html/SHARED_NOTES.md` when it may go on.
* Way of working that paid off: run both sides' suites in the
  background (`scratchpad/suites.sh`: `layeredtree` fast and Qt,
  `easycadcam` fast and Qt, ~10 min; fakes first on `PATH`), and
  meanwhile draft the next step on copies in the scratchpad, applied
  once the suites pass.  The only known failure:
  `test_note_bar.test_new_note_shown` (order dependent).  Editing a
  `.md` under `easycadcam/layers/guide/` needs `python3 -m
  easycadcam docs_html` (else `test_up_to_date` fails).  Imports
  rewritten by script need `ruff check --select I --fix`.

## Decided

* The split (#m32, #m57 A, #m63): one base editor in `layeredtree`
  with every generic feature (corners, polygons, circles, letters,
  dimensions and the 2D solver, fillets, marks, hatching as a fill,
  colours, line styles, text, arrows, vertex names);
  `DiagramEditor` folds into `GeometryEditor` (#S7).  The
  `easycadcam` subclass keeps only CAD/CAM: revolve and its mirror
  half, holes, levels, attachments, cuts, hide strips, the solid and
  SolidCraft, tool values, material hatches, monochrome by default.
* Names (#m59): the base stays `GeometryEditor`;
  `DimensionedEditor` becomes `CADEditor`; `.outline.toml` becomes
  `.mechdraw.toml`, the reader still taking the old suffix (#m49,
  #m41); a tool's drawing stays in its item's directory (#m69).
* Dimensions (#m58 A): [Show Dimensions] per drawing: kept in the
  file and still constraining when off, only left out of the `.svg`.
* Units (#m65, #m70): the base reads plain numbers as grid steps,
  angles in degrees; `easycadcam` adds and enforces its units.
* Moving a polygon (#m64, #m68 A): a middle circle, always shown,
  drawn apart, hidden by [Middles]; it sits well inside the polygon:
  shrink it (`geometry.inset()`) until an obvious middle is left.
  Corner and edge circles as in the outline editor.
* Diagrams' place (#m60, #m61 A): a node's diagrams in
  `NODE/diagrams/` (`NAME.diagram.toml`, `NAME.svg`), pages linking
  `![text](diagrams/NAME.svg)`; the tree shows "Diagrams (N)", each
  diagram a child; filters may hide such directories.  [Edit
  Diagram] makes a diagram that does not exist, then edits it
  (#m44); its place follows from `diagrams/` (#S9).
* MCP: the merged calls keep the outline editor's names (`click`,
  `drag`, `button`, `state`); the `diagram_*` calls go (#S7).
  `.diagram.toml` is format 1.1.
* Agreed enhancements: #m50 connected arrows, #m51 text in a box,
  #m52 several chosen, #m53 [Duplicate] (a button too), #m54 keys,
  #m55 rounded boxes, #m56 the checker reports a stale `.svg`.
* #m62 A: SolidCraft is the `easycadcam` side's: downloaded
  automatically into `~/.easycadcam/solidcraft/` (told in
  `SHARED_NOTES.md`; `CLAUDE.md` imports that file for both clones).
* Earlier: #m37-#m40 (Hershey text only, stroke widths, slant for
  italics); every `.svg` generated beside its source and committed
  (#m34).

## Where Things Are

* `layeredtree/drawing/`: `geometry.py`, `diagram.py`, `appearance.py`
  (hatches), `hershey.py`; `geometry_file.py` (`Geometry`: points,
  names, polygons, circles, text_height, turns, letters, dimensions,
  note_radius; `snapshot()`, `restore()`, `insert()`, `remove()`,
  `new_circle()` with hooks `circle_diameter()`, `circle_placed()`,
  `forget_vertex()`, `loop_with()`; `letter_lines()`,
  `dimension_lines()`, `GeometryReader`); `dimensions.py` (the
  solver), `letters.py`, `values.py`, `units.py` (`use_lengths()`);
  `diagram_file.py`, `diagram_svg.py`.
* `layeredtree/gui/geometry_editor.py`: `GeometryView` (grid, zoom,
  pan, the mouse with `press_empty()` / `after_release()` /
  `refuse()`, selection, [Names], `rename_corner()`,
  `rotate_diagram()`, `removal_problem()`; hooks `shown_drawing()`,
  `remember_before()`, `corner_moved()`, `corner_dropped()`,
  `corner_clicked()`, `pull_corner()`, `corner_added()`,
  `drawing_changed()`, `selection_changed()`, `reserved_names()`),
  `CornerCircle`, `EdgeHandle` (hooks `to_corner()`, `from_corner()`,
  `shown()`), `GeometryEditor` (button tabs, `vertex_name`,
  `lock_changes()`, `show_message()`, hook `view_shown()`),
  `History`, `snap()`, `stroke_box()`, `stroke_path()`,
  `arrowhead()`.  `diagram_editor.py`, `diagram_exposed.py`.
* `easycadcam/program/gui/`: `outline_editor.py` (`Drawing`,
  `OutlineView`, `DimensionedEditor`, its circles subclassing the
  base's for the mirror half and fillets), `outline_file.py`
  (`Outline(Geometry)`), `cad_units.py`.
* Tests: `layeredtree/tests/fast/` (`test_geometry_file`,
  `test_geometry_edits`, `test_units`, `test_diagram_file`, ...);
  `layeredtree/tests/qt/` (`test_diagram_editor`, helper
  `layeredtree/tests/qt_app.py`); `easycadcam/tests/qt/`
  (`test_outline_editor`, `test_diagram_panel`, `test_letters`,
  `test_mcp_audit` searching both parts).

## Steps, Second Round

* Done: #S1 Qt tests of `layeredtree`'s own; #S2 letters, dimensions,
  solver and units in the base format; #S3 model edits and snapshots;
  #S4 corner circles, edge handles, selection; #S5 the mouse, names,
  rename, rotate, read only.
* #S6 dimensions in the base view: `DimensionItem`,
  `DimensionHandle`, the letters table (`outline_values.py`),
  `step_font()`, [Show Dimensions] (#m58); ~25 min, may be split.
* #S7 `DiagramEditor` into `GeometryEditor`: colours, text, arrows,
  lines, hatch fills in `Style`; the middle circle (#m64, #m68); the
  MCP calls merged; one `save()` (the outline's keeps the shop's
  History and the newer-file check); ~20 min.
* #S8 `CADEditor`, `.mechdraw.toml`, monochrome by default; ~12 min.
* #S9 `diagrams/`: "Diagrams (N)", [New Diagram], [Edit Diagram],
  `layers` moved, the shop reader and schemas; ~20 min.
* #S10 connected arrows, text in a box; ~20 min.
* #S11 several chosen, [Duplicate], keys; ~20 min.
* #S12 rounded boxes, the checker's stale `.svg`; ~12 min.
* Estimates: #S1-#S5 took 67 min against ~210 estimated (~13 min a
  step, suites overlapped); the above are revised from that.

## Open (for the user)

* #m43: `T.d~3` #j70 (a page's `.svg` not in the Preview) not
  reproduced offscreen; what was seen?
* #m45 (later): the tour of the diagram editor (a chosen dashed
  shape's outline hard to see; circles on every point may be busy).
* #m46: six inks and six fills for now; maybe a colour chooser later.
* #m47: `layeredtree/layeredtree/guide/layers.md` and its diagram are
  Claude's draft.
* #m67 was not answered; Claude took A (`layeredtree/tests/qt/`).
