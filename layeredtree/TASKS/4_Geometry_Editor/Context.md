# LLM Agent Context Log

Made 2026-12-10 (#m31-#m36); squeezed 2026-12-14 15:30 (third time).
The file before this squeeze, with every round since 2026-12-11 logged
step by step (the fifth to seventh rounds, the coverage experiment,
the top-down editor #q50-#q80, #S1-#S14 of 2026-12-14, the audit), is
`hg cat -r 69b018f39de9 layeredtree/TASKS/4_Geometry_Editor/Context.md`;
before that `6cfd82b4fabe`, `e24ff45c5c62`.  Issue numbers: this
side's counter, `layeredtree/TASKS/Issue_Counter.md` (#s series; next
#s09).  Steps are #Sn, new each round.

## Resume Here (2026-12-14 15:30, before the user's `/clear`)

* Everything is committed and pushed (last code commit `035556d`).
  The user (15:30): "The diagram editor works great."  The GUI is up
  on the user's screen (port 8766).
* `easycadcam` is totally paused for the whole refactor (the user,
  13:20; `~/public_html/SHARED_NOTES.md` says so).  Every commit that
  touches both parts is `BOTH=1`.
* Uncommitted on purpose: #S9c, a draft of `design_rules.md`'s
  Circles (a drag moves all chosen; the ⊕ and an arrow's middle
  circle) and its `.html`.  Redraft it in #S19 with the binding rules
  (bound only where dropped), show the user the changed lines, commit
  only when they agree.
* Next steps (proposed after the audit, ~4 h; the user picks the
  chunk):
  * #S15 (~90 min, `BOTH=1`): the CAD view (`OutlineView`) on the
    base's one way of choosing: its own `press_empty()` and
    `after_release()` extend the base's (today they replace it, so
    #S8-#S14 never reach CAD); ⊕ middle circles and whole-shape drags
    (#s08), dimensions stretching (#q93 A); a corner drag moving all
    chosen (#s01) through its `drag_corner()` snapping; mirrored
    halves bind to real shapes only (#s05); holes (`Hole.at`) bound as
    labels (#s04); `shape_layout()` overridden with circles' radii as
    drawn (formulas); keep [Dimension]'s last-two order (`wanted`),
    the armed fillet click (`corner_clicked()`), origin and axes,
    [Hide]'s band; `state` text may change (#s07).  Labels and arrows
    in CAD stay out (#s06, #m76).
  * #S16 (~30): #q91 the halo on what is chosen (a translucent band
    in the circles' yellow, bold text for a label), what is bound to
    a chosen shape lighter; the dashed outline kept; a hook for CAD.
  * #S17 (~40): #q89 circles never on one another (each a preferred
    spot, nudged after every change or zoom: corners, edge middles,
    arrow ends, arrow middles, label circles, ⊕ last), #q90 a label's
    circle left of its first line.
  * #S18 (~15): #q88 an always shown "Text:" field and [Set Text] on
    the tab line (greyed unless a label is chosen; Enter the same),
    [New Label] using it.
  * #S19 (~30): `design_rules.md` (Circles, the halo, binding),
    shown to the user first; the full suites; these notes.
  * Then #S11 (#q75): the room above the drawing, with the user's
    eyes; the rest of the tour.

## Decided (2026-12-14, in force)

* The editor (#q50-#q80): entered from the page bar's [Edit: Diagram]
  (or [Edit: Mechdraw]); read top down: a row of mode tabs, the open
  mode's controls, one message line, the drawing.  Two tab behaviours
  in the whole GUI (window tabs; one-open tabs), at most four ever
  (#q80).  One-open tabs: exactly one open, a click on it refused
  saying why, reordered by drag, order and last mode kept per user and
  editor kind (#q63, #q73), barred tabs greyed saying why.  Tabs have
  rounded tops and square bottoms, buttons four rounded corners
  (#q77).  The mouse is the same in every mode (#q64, #q67 E): a
  press on a circle or a shape chooses and drags it, on empty space
  pans and lets everything go, the wheel zooms; a mode changes only
  the controls shown and whether the drawing may change.  A red
  message goes at the next action that works, else fades from 60 s to
  25% of its contrast at 120 s (#q78 C).  The CAD editor's row:
  [Drawing] [SVG] [Most Common] [Draw] [View] (#q79); the diagram
  editor's: [SVG] [Most Common] [Draw] [Ink] [Fill] [View] [Letters].
  Undo, Redo, Delete, Fit on the tab line (#q68, Claude's pick).
* Choosing (#q52, #s01, #s02): every circle adds its thing to what is
  chosen; a click on one chosen, undragged, lets it go (corners and
  edges too); a drag moves all that is chosen (a corner drag too);
  empty space lets all go.  An arrow's end drags that end alone; its
  middle circle (`LINE`, smaller) the whole arrow (#q51).
* Binding (#q86-#q99, #s03-#s08): a thing is bound only where it is
  itself dropped or made, never by something moved over it.  Anchors:
  a corner, an edge (by its two corners and how far along: a shared
  edge belongs to neither), a shape, or nothing; `locate()` takes the
  most exact within `REACH_PIXELS` (6) on screen.  A shape's parent is
  its own `on` (diagram 1.3, outline 7.2): a dropped shape stands on
  the smallest shape wholly holding it; the ⊕ means "the shape and
  everything on it".  What moves: the chosen shapes and those standing
  on them whole; a polygon sharing a moving corner, not chosen,
  stretches (#q93 A; expect cases not foreseen: each a numbered
  issue, a failing test first); a rider moves by its anchor's share.
  One foundation for both editors, CAD adopting it now, not later
  (#q94-#q95, the user).
* Issue numbers: the base's series #m, #o, #q, #s (a letter and two
  digits, never three: after #q99 comes #s01).

## Where Things Are

* No Qt: `layeredtree/tab_policy.py` (`TabStrip`, `TabPolicy`,
  `OneOpen`, `ALWAYS_ONE`), `layeredtree/kept_tabs.py`,
  `layeredtree/drawing/anchors.py` (`Anchor`, `Place`, `KEYWORDS`),
  `layeredtree/drawing/bindings.py` (`Layout`, `layout_of()`,
  `locate()`, `fraction_along()`, `standing_on()`, `Moves`, `moves()`,
  `rider_shift()`), `layeredtree/drawing/values.py`
  (`strictly_inside()`, `on_loop_edge()`, `edge_distance()`,
  `poking_out()`, `circle_in_loop()`), `geometry_file.py` (`Polygon.on`,
  `Circle.on`, `shapes()`, `shape_named()`, `parent_of()`,
  `set_parent()`, `parents()`, `change_anchors()`, `rename_shape()`,
  `drop_shape(shape, parent)`; reader `parent_named()`,
  `parents_check()`, anchors in `shape()`).
* Qt: `layeredtree/gui/mode_tabs.py` (`ModeTabs`, `ModeTab`),
  `gui/panel_tabs.py` (`PanelTabs`, a panel's [Fields] [Diagram] ...),
  `gui/message_line.py` (`MessageLine`, `HintWatcher`), `gui/tab_bar.py`
  (`paint_tab()`, `TAB_CORNERS`, `show_mark_at()`), `gui/flow_layout.py`
  (`ShownStack`), `gui/editor_exposed.py` (MCP `editors`, `state`,
  `click`, `drag`, `button`, `label`, `editor_tab`).
* `layeredtree/gui/geometry_editor.py`: `GeometryView` (`press_empty()`,
  `press_thing()`, `grab_handle()`, `drag_chosen()`, `move_chosen()`,
  `settle()`, `container()`, `bind_reach()`, `shape_layout()`,
  `chosen_corner_names()`, `corner_moved()`/`set_corner()`,
  `let_go_point()`, `let_go_edge()`, `circle_look()`,
  `circle_chosen()`), `LookHandle` (`MIDDLE`, `START`, `END`, `LINE`),
  `MiddleCircle` (⊕), `CornerCircle` (`was_chosen`), `EdgeHandle`;
  `GeometryEditor` (`mode_tabs`, `mode_pages`, `tab_row`, `always_row`,
  `status`, `picture`/`stack` for [SVG], `apply_mode()`, `show_svg()`,
  `BUTTON_TABS`, `BUTTON_HELP`, `LOOK_ONLY_MESSAGE`).
* `easycadcam/program/gui/outline_editor.py`: `OutlineView` (its own
  choosing: `make_squares()`, `select_point()` codes with mirrors and
  `ORIGIN`, `select_edge()` with axes, `press_empty()`,
  `after_release()`, `drag_corner()`, `wanted`, `armed`, `restyle()`;
  57 uses of the corner lists, 54 in its tests), `CADEditor`
  (`CHANGING_MODES`, `set_read_only()` bars them, `fill_tab()`);
  `outline_file.py` (`Outline`: levels of `RegionEntry(shape, role)`,
  `place()`, `set_parent()` makes a region in a flat outline).
* Tests: `layeredtree/tests/qt/test_diagram_editor.py` (`BindingTest`,
  `ModeTabsTest`, `SvgModeTest`, `CircleLookTest`, ...),
  `tests/fast/test_bindings.py`, `test_diagram_file.py`
  (`ParentsTest`, `AnchorsTest`), `test_tab_policy.py`,
  `test_kept_tabs.py`; `tests/qt/test_mode_tabs.py`,
  `test_message_line.py`, `test_panel_tabs.py`;
  `easycadcam/tests/qt/test_outline_editor.py`, `test_outline_tree.py`,
  `test_outline_file.py`.

## How Claude Works Here (this task)

* The user gives a chunk of steps and a time limit (wall clock by
  `date`); a `git pull --rebase`, commit and push before each step and
  at each pause, the transcript script after each commit.
* Each step: targeted tests; every new test mutation-checked (the
  scratchpad `mut.py TEST[,TEST2] FILE OLD NEW`, gone at a new session:
  replace once, run `python3 -B` with a 120 s timeout, restore in
  `finally`); survivors get a case, or dead code goes.  Both parts'
  full suites (`python3 -m layeredtree.example coverage`, `python3 -m
  easycadcam coverage`, ~10 min, in the background) before a commit
  that changes shared behaviour or formats.
* Known in the suites: `easycadcam`'s `solidcraft` group fails
  (#q46), `lcnc` not run here; coverage `layeredtree` 90%,
  `easycadcam` 86%.  A pre-existing pylint finding:
  `test_outline_editor.py:1911` W0621 (`strip`).
* Drafting scripts in the scratchpad and applying them is fast; a
  `ruff format` run reflows code, so re-read before patching again.
  The two parts' tests never share a process.

## Open, Not Yet Planned

* #j67 the GUI exits unseen (found exited three times on 2026-12-14).
* #q49 `test_tab_bar.PanelTest.test_long_message_shortened`, flaky.
* #o70 `test_outline_exposed.test_editors` after `test_diagram_panel`
  in one run; #o74 a long label hides its issue mark in a narrow tree.
* #m76 CAD labels and arrows (no buttons; its `.svg` leaves them
  out); #m77, #m82 views turning features on and off; #m98 the Keep
  rule for whole layers; #q70 the letters table under the drawing
  (Claude's pick, kept).
* The tour items of 2026-12-13 not yet seen by the user: the
  Preview's bar, links, Back/Forward, [Edit], the renamed buttons
  (#o58-#o63).
