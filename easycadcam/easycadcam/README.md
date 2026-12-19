# Easy CAD/CAM

(Drafted by Claude, 2026-12-12, `T.ge~4` #S1; the user's to rewrite.)

Welcome.  *Easy CAD/CAM* (`easycadcam`) is a work in progress, not
yet ready for use.

## What It Does

You describe your shop once (its machines, tools, tool holders and
stock), and *Easy CAD/CAM* turns a design into the G-code that mills
it on those machines, checked against what you actually have.  Your
shop is kept as plain files in your own directories, under version
control, and every change is made in the program's window, never by
editing a file by hand.

## Before You Start

*Easy CAD/CAM* is built on *LayeredTree*: everything you see, your
shop, the example shop and these pages alike, is a tree of files,
and you need a basic understanding of how those trees are shown.
Please read
[LayeredTree Brief Introduction](https://github.com/waynegramlich/layeredtree/blob/main/layeredtree/guide/README.md)
first.

## Next

* [Downloading Easy CAD/CAM](layers/guide/downloading.md)
* [The Guide](layers/guide/README.md): the longer pages, being
  rewritten.
* [The License](LICENSE) (MIT No Attribution).

<!-- Auto generated table of contents starts here. -->

* [Introduction](layers/guide/introduction.md)
* [easycadcam Basics](layers/guide/basics.md)
* [Shops](layers/guide/shops.md)
* [Outline Editor](layers/guide/outline_editor.md)
* [Tool Models](layers/guide/tool_models/README.md)

<!-- Fingerprint: c460b2cd -->
<!-- Auto generated table of contents ends here. -->

<!-- Moved here by Claude, 2026-12-16 (`T.d~3` #u83), the user's
to sort out: the old text of `layers/guide/README.md`, its intro
and the former top-level README.md appended to it.

# *easycadcam*

*easycadcam* stands for SolidCraft Computer Aided Machining.
[SolidCraft](https://solidcraft.io/) is a program that provides a way to
produce and render multiple 3D Solid models.  `easycadcam` adds the ability
to produce CNC (Computer Numerical Control) files for manufacturing the 3D
solids using CNC mills, laser cutters, CNC routers, 3D printers, etc.

(Below: the former top-level README.md, appended 2026-11-30 to be sorted out.)

# `easycadcam`: 3-Axis CNC Milling for SolidCraft

`easycadcam` writes RS-274 G-code for a 3-axis CNC mill from shapes
described in Python, and can show the part and its tool path in
[SolidCraft](https://github.com/tangency-labs/solidcraft), an open
source CAD program.  It drives SolidCraft through its
Python bindings, `easycadcam/program/pybind/`.

What it does today:

* Outlines in the XY plane made of straight edges whose corners each
  have their own radius (`RoundedPolygon`), each with a range of
  heights, going up (material) or down (a hole), and children that
  start on its surface, such as islands with holes of their own.
* Outside and inside profiles, climb milled, with half circle lead-ins
  and lead-outs, in passes down to depth, and through cuts that go a
  little below the part.
* Pockets, with islands left standing, cleared by rings that step in
  from the walls.
* Entry holes drilled first (canned cycles or pecks), so the end mill
  drops into a hole instead of plunging; or a ramped entry.
* Top edges beveled with a V-bit or rounded over with a corner
  rounding bit.
* A shop described in TOML files (its machines, their tool tables
  and the tools on hand, taken from a real catalog), where every
  number carries its unit (`"1/4 in"`, `"12 in/min"`), so inches and
  millimeters can not be mixed up.  `Shops.md` describes the files.
* A tool path viewer: a self-contained HTML page that plays the path
  back in 3D.

## Status

An early, unofficial project, not affiliated with the SolidCraft
developers.  It is published to see whether other SolidCraft users
want CNC support; comments are welcome in the issues.

**Never run its G-code on a real machine without checking it first**
(in a simulator, and by cutting air).  It has only been checked on
screen.

## Requirements

* Python 3.11 or newer; nothing outside the standard library, except
  for the HMI (`easycadcam/program/hmi/`), which fetches Qt (`PySide6`, about
  250 MB) from PyPI the first time it starts, and the catalog
  extractor (`easycadcam/program/catalog/`), which fetches `pdfplumber` and
  `pypdfium2` the first time it opens a PDF (a network connection is
  needed then).  They go into `~/.easycadcam/packages/`, never into
  Python itself, each in a directory of its own (`PySide6` checked
  against the SHA-256 digests in `easycadcam/data/pins.toml`); `pip` is
  fetched too, since some Pythons (e.g. Ubuntu's) have none.
* `git`, to get the code.
* SolidCraft, only to see the part: its GUI, or `solidcraft-cli` on
  the `PATH` for sessions with no window.  Downloads are on the
  [SolidCraft releases](https://github.com/tangency-labs/solidcraft/releases)
  page.

## Getting It

One repository holds everything: the Python bindings for SolidCraft
(`easycadcam/program/pybind/`) and the LinuxCNC side (`easycadcam/program/lcnc/`)
included.  Everything is run from its top directory, with `python3 -m`;
nothing is installed:

```
git clone https://github.com/waynegramlich/easycadcam.git
cd easycadcam
```

## Trying It

`easycadcam/program/demo.py` makes a notched 4 x 3 inch plate, 1/2 inch
thick, with a hole through it and a pocket around three islands.
Each step below needs a little more than the one before it.

1. The G-code alone (no SolidCraft needed):

   ```
   python3 -m easycadcam.program.demo > demo.ngc
   ```

   It prints an estimate of the run time (about 12 minutes).

2. The tool path viewer (no SolidCraft needed):

   ```
   python3 -m easycadcam.program.demo --plot demo.html > demo.ngc
   ```

   Open `demo.html` in a web browser.  Drag to turn the view, play
   the path back, and watch the G-code line by line.

3. The part, modeled in SolidCraft with no window (needs
   `solidcraft-cli` on the `PATH`):

   ```
   python3 -m easycadcam.program.demo headless > demo.ngc
   ```

   It prints the number of closed profiles it sketched (6).

4. The part and its tool path in the SolidCraft GUI, started first
   with a control port (on Linux, as below; elsewhere, start the
   installed program with `--control 8080`):

   ```
   solidcraft --control 8080 &
   python3 -m easycadcam.program.demo 8080 > demo.ngc
   ```

   The plate is see-through, so the tool path shows inside it (it
   takes 15 to 35 seconds to build).  The cuts and the rapids are
   separate sketches, which can be hidden one at a time.

5. All of it connected, in one command, on Linux, with LinuxCNC's
   simulator (installed by `python3 -m
   easycadcam.program.lcnc.install_linuxcnc`) and no other SolidCraft on its
   port:

   ```
   python3 -m easycadcam --show-demo
   ```

   It starts LinuxCNC, SolidCraft with the plate in it (on the table,
   vise, parallels and grid plate drawn by the HMI from the program's
   `(SCC: ...)` setup comments), and the HMI, stopped.  Press Start in the HMI, and the tool cuts
   the plate in SolidCraft.  The HMI's Quit button closes everything.

   Keep the mouse pointer out of SolidCraft's window while it runs:
   SolidCraft makes what is under the pointer see-through, so a pointer
   resting over the plate or the vise makes them flicker translucent.
   SolidCraft also opens a series of panels while it builds everything;
   leave them be.

   `python3 -m easycadcam --show-demo --headless` runs the same
   thing with no windows
   (a headless SolidCraft session, the HMI drawn offscreen),
   presses Start itself, and prints what was built, with bounding
   boxes.

## The Files

The CAD/CAM code is `easycadcam/program/`:

* `gcode.py`: `CNC`, which writes the G-code (profiles, pockets,
  drilling, edge finishing).
* `layeredtree/drawing/` (the base's, `T.ge~4`): `geometry.py`,
  outlines (`RoundedPolygon`, `Loop`) and the offsets that tool paths
  are made from; `diagram.py`, sheets of strokes written as SVG;
  `appearance.py`, colours and hatches; `hershey.py`, stroke text;
  `geometry_file.py`, the corners, polygons, circles, letters and
  dimensions every drawing's file holds (`gui/outline_file.py`
  extends it); `letters.py`, `values.py` (letters worked out, fillets
  checked) and `dimensions.py` (the 2D solver); `units.py`, plain
  numbers of grid steps and degrees, to which `gui/cad_units.py` adds
  inches and millimeters for outlines.
* `layeredtree/gui/geometry_editor.py` (the base's): `GeometryView`
  (grid, zoom, pan, fit, the mouse, the selection, corners' names
  shown and renamed, [Rotate Diagram]), its `CornerCircle` and
  `EdgeHandle` (corners dragged, corners pulled out of edges) and
  `GeometryEditor` (buttons in tabs, greyed while read only, the
  chosen corner's name field);
  `gui/outline_editor.py`'s `OutlineView` and `CADEditor` (the
  outline editor) extend them.
* The diagram editor (the base's, `T.ge~4` #S4): overview diagrams in
  colour for the documents, `NAME.diagram.toml` drawn as `NAME.svg`
  (`layeredtree/drawing/diagram_file.py`, `diagram_svg.py`;
  `layeredtree/gui/diagram_editor.py`; every drawing editor's MCP
  calls, `editor_exposed.py`, `T.ge~4` #m72); a panel shows one in its [Diagram] tab, and
  `python3 -m easycadcam diagram FILE` opens one alone.
* `polygon_model.py`: rounded polygons drawn into SolidCraft's
  sketches and extruded.
* `solid.py`: parts and assemblies built in SolidCraft: `SolidStep`
  (a `.step` file), `SolidRoundedPolygon` (a tree of planar polygons
  extruded to absolute heights, adding or cutting), `SolidRevolved`
  (a half profile turned, for round tools) and `SolidAssembly` (solids
  placed by position and quaternion, nested in SolidCraft's tree).
  `gui/outline_polygon.py` makes them from outline files.
* `shops.py` (with `Shops.md` and `easycadcam/layers/example_shop/`): the shop
  description files, their reader (every problem reported at its file
  and line), and the example shop that the demonstration uses.
* `model_cache.py`: keeps models of tools and tooling as STEP files in
  `~/.easycadcam/tool_cache/`, so the second start is much faster.  One
  not used for a week is deleted, and deleting them all is always safe.
* `setups.py` (with `easycadcam/data/setups/`): a whole setup, read from JSON:
  where each piece of tooling, material and finished part goes.
* `keepout.py`: checks every move of a program against a setup's
  keep-outs, and that rapids stay at `z_safe`.  Run it to check two
  programs in `easycadcam/data/setups/`: the demonstration plate is clear of
  everything, and the grid plate's long edges deliberately are not.
* `machine.py`: the machine and its tools as the G-code side sees
  them.
* `plot.py` and `plot_template.html`: the tool path viewer, and the
  tool path drawn as SolidCraft sketches.
* `demo.py`: the demonstration above.
* `tooling/`: 3D models of tools and tooling.
  * `tools.py`: tooling (mill tables, drills, a vise, a grid plate)
    and the keep-out regions around them.  Run it to see them in
    SolidCraft.
  * `kurt_vise.py`, `vise_setup.py`: the Kurt DX6 vise as an
    assembly (base, fixed jaw, movable jaw placed by the gap), and the
    vise with a parallel against each jaw.
  * `cutter_models.py`: each cutter in the shop's tools files, with
    its holder.
  * `mount.py`: stacks of tooling and material that hold work on a
    machine, with their keep-out regions.  Run it to see the first
    one.
  * `tool_models.py` (with `Tool_Models.md` and `guide/tool_models/`):
    how to make each model, with its sketch, all written from the
    code.
* `pybind/`: `scraftpybind.py`, the Python bindings for SolidCraft,
  written by `scraftpybind_generate.py`.
* `controller.py` and `sim_controller.py`: a machine's controller,
  in LinuxCNC's vocabulary: `SimulatedController`, our own simulator
  of the G-code `easycadcam` writes, timed by length / feed, on every
  platform (the GUI's default); or `LinuxCNCController`, LinuxCNC
  itself (`python3 -m easycadcam --linuxcnc`).
* `lcnc/`: LinuxCNC's simulator (`install_linuxcnc.py`), the bridge
  and server that drive it, and the simulations that show it in
  SolidCraft.  Needed only for `--linuxcnc`, `show_demo.py` and
  `tests.lcnc`.
* `run.py` and `gui/`: the one GUI for the shop, the designs and the
  machines, being built (`python3 -m easycadcam`); see
  `easycadcam/program/gui/README.md`.
* `hmi/`: the operator's machine panel (`machine_panel.py`, in Qt),
  and its link to LinuxCNC with everything else it does but draw
  (`hmi_machine.py`).
* `catalog/`: `catxtract.py`, which pulls titles, text, images and
  tables out of a vendor's PDF catalog into a Markdown file per page
  (in a [Pages] tab of the GUI: [Open Pages], or `--pages CATALOG`),
  and `pdf.py`, the only module that touches the PDF packages.

`easycadcam/program/show_demo.py` (`python3 -m easycadcam --show-demo`)
is the demonstration that connects everything.

Beside `easycadcam/`, `layeredtree/` is the generic GUI that
`easycadcam` is built on (to become its own project): the tree of
layers, tabs, pages, notes, issues, filters, tutorials and the MCP
interface, with CAD/CAM added through the hooks of its
`application.py`.  Its own example runs with no `easycadcam`
(`python3 -m layeredtree.example`).  Among its modules:

* `home.py`: `~/.easycadcam/`, where `easycadcam` keeps everything it
  writes for itself (the package is treated as read only); created on
  first use, with a message, and hidden on Windows.
* `packages.py`: fetches optional packages from PyPI into
  `~/.easycadcam/packages/` the first time they are needed.
* `drive_editor.py` (`--drive-editor`): opens an outline for Claude to
  drive.

`tests/` holds the tests of both; each package's `TASKS/` and the
top's `RULES/` the plans
and work log kept with
[`ai_contexts`](https://github.com/waynegramlich/aicontexts) while the
code was written with Claude Code.

## Testing

```
python3 -m unittest discover -s tests/fast -t .
python3 -m unittest discover -s tests/qt -t .
```

The tests are grouped by what they need: `tests/fast` nothing,
`tests/qt` Qt (no display: they run off screen), `tests/solidcraft`
SolidCraft, `tests/lcnc` LinuxCNC.  One of those follows the whole
path, from the demonstration's G-code, through the headless machine
panel (`easycadcam/program/hmi/`) and `serve_linuxcnc`, to a real
LinuxCNC simulator, in about two minutes, when asked (it needs
LinuxCNC, from `python3 -m easycadcam.program.lcnc.install_linuxcnc`):

```
EASYCADCAM_LINUXCNC=1 python3 -m unittest -v tests.lcnc.test_lcnc_end_to_end
```

## License

MIT No Attribution (`LICENSE`).  SolidCraft itself is MIT licensed.
-->
