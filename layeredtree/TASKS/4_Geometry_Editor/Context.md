# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed 2026-12-10 22:30 (first time).
The file before this squeeze, with the survey, every answer round
and each step logged, is `hg cat -r e24ff45c5c62
layeredtree/TASKS/4_Geometry_Editor/Context.md`.  Issue numbers:
this side's counter, `layeredtree/TASKS/Issue_Counter.md` (next
#m71).  Steps are #Sn, new each round.

## Resume Here (2026-12-10 23:50, end of the 2.5 hour run)

* #S6, #S7, #S8 (part), #S9, #S10, #S11, #S12 done and pushed, each
  with its suites run (`7fa1b65`, `38f6681`, `966e4b4`, `70dfd70`,
  `b2b0a53`, `6497def`, and #S12's); the user asked for #S6-#S12 in
  2.5 hours (22:33-01:03 by `date`).
* Open, numbered for the user (#m71-#m79, below); the `easycadcam`
  clone may go on (told in `SHARED_NOTES.md`).
* The only failures in the suites: `test_note_bar.test_new_note_shown`
  (order dependent, known) and `test_docs_html.test_up_to_date`, from
  the stray edit in `layeredtree/guide/layers.md` (#m74).  Each
  commit set that edit aside (`git restore`, commit, copy back), so
  it is still in the working tree, uncommitted.

## Third Round (2026-12-10 22:33-23:50)

* #S6: `layeredtree/drawing/dimension_diagram.py` (the dimensions',
  marks' and fillets' strokes; `Geometry.mirrored()`),
  `layeredtree/gui/dimension_items.py` (`DimensionItem`,
  `DimensionHandle`, `make_dimensions()`); `GeometryView` holds the
  dimensions' state, `point()`, `corner_near()`, `step_font()`,
  `toggle_marks()`, the mirror codes; [Show Dimensions] (#m58,
  `Geometry.show_dimensions`).
* #S7: `layeredtree/drawing/looks.py`; every `Geometry` has
  `styles`, `labels`, `arrows` (outline files keep them too);
  `GeometryView`/`GeometryEditor` are the diagram view and editor
  (`DiagramView`, `DiagramEditor` gone; `draws_itself`,
  `look_marks()`, `LooksItem`, `LookHandle`); the middle circle
  (`MiddleCircle`, `geometry.polygon_middle()`, [Middles]).
* #S8 (part): `CADEditor`; the CAD view's labels and arrows
  `monochrome`.
* #S9: "Diagrams (N)" (`tree.diagrams_node()`), [New Diagram]
  (`views.diagrams_place()`, `new_diagram()`); `easycadcam` skips
  `diagrams/` (`item_dirs.loose_items()`, the README check).
* #S10: `Label.inside`, `Arrow.start_on`/`end_on`; `carry()`,
  `settle()`, `shape_at()`; [New Label] in the chosen shape.
* #S11: `also`, `everything_chosen()`, Shift presses; [Duplicate];
  keys (`keys_taken`, off in the CAD view).
* #S12: `Style.rounding`, `diagram_svg.rounded()`, [Rounded]; a
  diagram's stale `.svg` was already reported (tested now).
* How it went: scripts drafted in the scratchpad while the suites ran
  (~8 min each), applied after; every new test mutation-checked.

## Open (#m71-#m79, for the user)

* #m71: `.outline.toml` to `.mechdraw.toml` (#S8b, #m59) not done:
  the suffix is matched in ~10 modules (globs, `removesuffix`,
  `item_dirs.OUTLINE`), named in every `.kind.toml` and
  `.assembly.toml`, both `SCHEMA.toml`, `shop.schema.json` and ~20
  pages.  Options: A rename all, the readers taking both (~45 min);
  B new files only (`.mechdraw.toml` for new outlines, both read);
  C drop the rename.
* #m72: the MCP calls not merged (#S7): the `diagram_*` calls stay;
  merging means moving the outline's `click`, `drag`, `button`,
  `state` into `layeredtree`.
* #m73: the letters table (`outline_values.py`) not in the base
  (#S6): its `ValuesTable` mixes the CAD tables (tools, levels,
  attachments).
* #m74: `layeredtree/guide/layers.md` has an uncommitted pasted
  table (the step estimates), not Claude's: keep (then regenerate
  its `.html`) or remove?
* #m75: the guide's `layers` diagram not moved into `diagrams/`
  (#S9), waiting on #m74.
* #m76: the CAD editor shows labels and arrows but has no buttons
  for them, and its `.svg` (`outline_sheet()`) leaves them out.
* #m77: [Edit Diagram] for a page's missing diagram (#m44), and the
  schemas' words for `diagrams/`, not built.
* #m78: formats not bumped for what was added (`show_dimensions`,
  `rounding`, `inside`, `start_on`, `end_on`, looks in outlines):
  diagram 1.1 to 1.2 and outline 7.0 to 7.1, as #f73 says?
* #m79: the middle circles and Shift presses are the base view's
  only; the CAD view keeps its own selection.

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

## Steps, Second Round (done but #S8b; see Third Round)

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
