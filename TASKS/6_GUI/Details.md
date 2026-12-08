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

## Schemas and Views

(Drafted by Claude, 2026-12-08, from the user's answers #k21-#k37;
the user's to revise.  Nothing is built yet.)

A framework of the overlay tree GUI (`overlay_tree_gui`), not of
scraftcam: an application only ships the files.  It replaces today's
guessing of node types in code (`node_type()`) and the filters that
can only hide.  The framework's own files have capitalized names
(`SCHEMA.toml`, as `README.md` and `SUMMARY.md`).

### Facts: `SCHEMA.toml`

Says what things are, never what to show (#k26).

* A directory's `SCHEMA.toml` gives its own type and label, and its
  children's by pattern, so one file high up describes a whole
  sub-tree; a deeper one overrides it.  `README.md` handling,
  `instances/` and `materials/` are described here too.
* Each file has a role: page, outline, drawing, data, declaration.
* It takes in `_order.toml` (the children's order).
* Labels come from the schema, so they do not change when a view is
  switched.  With no schema, a directory reads "(directory)" as
  today, and the checker reports it (Internal).

```toml
# tools/SCHEMA.toml (a sketch)
format = "1.0"
label = "tool families"

[[child]]                    # each family directory
glob = "*"
type = "family"
label = "tool family"

[[child.file]]
glob = "*.outline.toml"
role = "outline"

[[child.file]]
glob = "*.svg"
role = "drawing"

[[child.child]]              # instances/
glob = "instances"
type = "instances"

[[child.child.child]]        # each tool
glob = "*"
type = "instance"
label = "{kind}"             # e.g. "(end mill)"

[[child]]
glob = "materials"
type = "materials"
```

### Views: the Heavy Lifting

A view (today's filter, renamed) is a list of rules, each a selector
and an effect (#k27).  The schema never names a view.

* Selectors: type, role, name pattern, state (new, changed, has
  issues), and an expression over an item's data.
* Effects: hide (prune), lift, highlight (colour, mark, badge),
  expand or collapse, later sort; and reveal (below).
* New/Changed (●) and the issue marks (`!`) become shipped views
  that highlight, no longer special code (#k28).
* Expressions are a small read only language, returning only a
  limited set of results; no Python from a view file (#k29).

```toml
# Hide Instances (a sketch)
format = "1.0"
name = "Hide Instances"
on_at_first = false

[[rule]]
type = "instance"
effect = "hide"

# Small End Mills (a sketch)
[[rule]]
type = "instance"
where = "kind == 'end_mill' and D < 0.25 in"
effect = "highlight"
colour = "yellow"
```

### Order and Conflicts

* For every node: the schema gives its facts, each view switched on
  adds its effects in rank order, the tree draws the result (#k30).
  A pure function, tested as tables of cases with no Qt (#k37).
* Effects fall in channels; only effects in one channel conflict
  (#k32):

| Channel | Effects | When views disagree |
|---|---|---|
| Visibility | show, hide, lift | the higher ranked view wins |
| Colour | highlight colour | the higher's colour, the next one's underline |
| Marks | ●, `!`, badges | they add up, each in its own slot |
| Expansion | expand, collapse | the higher ranked view wins |
| Order | sort | the higher ranked view wins |

* Rank is the views' order under "Views (N of M on)", set by
  dragging; the package ships an order (#k33).
* The tree's shape (#k34): a pruned node takes its sub-tree, and
  anything said below it is moot; a lifted node is replaced by its
  visible children in its place; nodes lifted into one parent with
  the same name are both kept, told apart by origin (as `NAME
  (Pat)`); a mark on a hidden node goes to its nearest shown
  ancestor.
* Reveal beats hide and lift from any view, for a short named list:
  a search hit, the node of the tab just focused, a node with an
  Important issue (#k35).  The rules will change as they are used.
* Every resolution says itself in the node's tooltip ("lifted by
  Hide Templates; Hide Instances would hide it, but ranks lower");
  the checker reports a rule that never takes effect (#k36).
