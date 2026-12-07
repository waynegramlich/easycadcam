# 6 GUI

(Draft by Claude, 2026-11-20, when the GUI became a top-level task;
brought up to date 2026-11-22.)

One program, `python3 -m scraftcam.run`, through which a user sets up
and runs a shop without editing TOML or writing Python: it manages the
shop's files (in the user's own version controlled directories) and
drives the machines (the LinuxCNC simulator today).

## What It Holds

* **Windows and panels**: any number of windows, each a tree of the
  shop and the design driving panels; [Stop All] and [Exit] on every
  window; never close while a machine runs.
* **Shop data entry**: one panel per item, its fields checked as
  typed (never written bad), with its sketch, letters and help.
* **Machines**: the machines list and each machine's panel (Setup,
  Tools, G-code, Job, Execute), replacing the HMI (`lcnc_hmi.py`).
* **Outline editor and its SVG** (`T.oe~6.2`): parametric 2D outlines
  with letters, the diagrams in panels and documents.
* **Tools from outlines** (`T.tfo~6.5`) and hooking them into the
  shop (`T.tkis~6.7`).
* **Catalogs** (`T.c~6.3`): vendors' catalogs, marked with
  `catxtract`, from which shop items are made.
* Later: the GUI starting LinuxCNC itself, several simulators at once
  (`T.rslsao~5.8`), a job's carousel plan (`T.cpfj~5.7`), operator
  instructions and the time to the next intervention.

## Done When

* A new user can make a shop, add machines and tools (from a catalog
  or the outline editor), load a job and run it on the simulator, all
  from the GUI.
* `lcnc_hmi.py` is gone, and `scraftcam/gui/README.md` describes the
  GUI.

## Design Rules

(Drafted by Claude, 2026-11-29, from `T.d~8` #969; the user's to
revise.)

* Design from what the user sees at the moment of action, not from
  what is easiest to build.
* Prevent a mistake rather than refuse it afterwards: a control
  that would be refused is greyed (or locked) where it is, with a
  tooltip saying why.
* When a GUI behaviour is not settled, Claude puts the options to
  the user before building, ranked by how clear each is to the
  user; the effort is noted only as a cost.
* Modeless (2026-11-30, `T.d~8` #981-#986): every action is
  available where its object is shown, with no mode to enter or
  leave.  Occasional exceptions are allowed when they earn it.
* No [Save]: every change is written at once, and Undo/Redo covers
  the whole GUI, not only the outline editor.
* The tree shows only real things.
* Modes only for real-world states (a machine running), always
  visible.
* No surprises in the tree (2026-12-07, `T.d~8` #j63; drafted by
  Claude): every node that looks or acts differently says why in
  its label (a layer "off", "empty" or "all filtered out",
  "Designs (none)", an orphaned note), and what to do in its
  tooltip.  It is the first thing a user sees.
