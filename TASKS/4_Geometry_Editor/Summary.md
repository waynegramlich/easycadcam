# Summary of `T.ge` Geometry Editor

Built 2026-12-10 to 2026-12-16, as an interface change in the
`layeredtree` clone (`BOTH=1` commits, the `easycadcam` clone
paused).  `layeredtree/gui/geometry_editor.py` holds
`GeometryEditor` and `GeometryView` (canvas, grid, snap, zoom and
pan, choosing and dragging, binding, one Undo, every change saved
at once, SVG, MCP).  `DiagramEditor` draws the guide's diagrams,
light and dark (`_diagrams/NAME.diagram.toml`, `NAME.svg`,
`NAME.dark.svg`, a `<picture>` block).  The outline editor became
`easycadcam`'s `CADEditor`, a subclass (planned as
`DimensionedEditor`).  On the way, the task settled much of the GUI
as a whole: tabs, modes, circles, halos, buttons and messages, now
the design rules `R.ldr`; the testing rules `R.ltr` (hang guard,
`affected`, kept logs, batched mutation checks); recording format 3
(`gesture` steps); outline format 7.4.

Closed 2026-12-16 (#u58-#u63), both "Done When" met.  What was left
went on: the GUI's open items and the editors' notes to `T.g~1`
(reopened as `layeredtree`'s GUI task, its `Details.md` redrafted);
#u56, #q49, #o70 to `T.t~5`; the CAD items #m76, #m77, #m82, #q70 to
`easycadcam` by the shared note.  The step by step notes: `hg cat -r
f8e18dacafec TASKS/4_Geometry_Editor/Context.md`.

Tags: `T.g~1`, `T.t~5`, `T.pr~6`.
