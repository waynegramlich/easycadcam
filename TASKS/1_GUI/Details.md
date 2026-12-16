# 1 GUI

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

Moved 2026-12-13 (`T.ge~4` #o85-#o90) to
`layeredtree/guide/building/design_rules.md`, the one place for the
rules of every application built on `layeredtree`; both sides load it
as the rule `R.ldr`.  The testing rules (2026-12-16, #u40):
`layeredtree/guide/building/testing_rules.md`, the rule `R.ltr`.

## Schemas, Filters and Views

Built 2026-12-08; the design as agreed (#k21-#k64) is in `History.md`
beside this file (moved 2026-12-15, #s73).  The shipped schemas,
filters and views, and the guide's `building/` pages, say how they
work today.
