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

## Schemas, Filters and Views

(Drafted by Claude, 2026-12-08, from the user's answers #k21-#k40,
#k51-#k64; the user's to revise.  Schemas are built (#S2-#S4);
filters and views replace the views built in #S5-#S8, which hid only,
and were the wrong base: "show only these" can not be said by
hiding.)

A framework of the overlay tree GUI (`overlay_tree_gui`), not of
scraftcam: an application only ships the files, and no type or
attribute name is written in the code (#k62).  The goal: a user
finds what they want with very few clicks; filters are the bricks,
views the ready-made ways of seeing the tree.  The framework's own
files have capitalized names (`SCHEMA.toml`, as `README.md` and
`SUMMARY.md`).

### Facts: `SCHEMA.toml`

Says what things are, never what to show (#k26).

* A directory's `SCHEMA.toml` gives its own type, label and
  attributes, and its children's by pattern (a path glob, one segment
  each; ending `/` for directories only), so one file high up
  describes a whole sub-tree; a deeper one overrides it.
* A node has one `type` (what it is) and any number of `attributes`
  (what it is like, #k63): deeper schemas and later rules add to the
  attributes, while a type or label is replaced.
* An item's own `.toml` may add attributes of its own (`attributes =
  ["favourite"]`, #k64): its format goes to "1.1".
* Each file has a role: page, outline, drawing, data, declaration,
  assembly.
* It takes in `_order.toml` (the children's order).
* Labels come from the schema, so they do not change when a view is
  chosen.  With no schema, a directory reads "(directory)", and the
  checker offers the shipped schemas; nothing is guessed in code
  (#k62: scraftcam's `guessed_type()` goes).

```toml
# tools/SCHEMA.toml (a sketch)
format = "1.0"
label = "tool families"

[[child]]                    # each family directory
glob = "*/"
type = "family"
label = "tool family"

[[child]]
glob = "*/*.outline.toml"
type = "template"
role = "outline"
attributes = ["tool"]

[[child]]
glob = "*/*.svg"
role = "drawing"

[[child]]                    # each tool
glob = "*/instances/*/*.toml"
type = "instance"
role = "data"
attributes = ["instance", "cutter"]

[[child]]
glob = "materials/"
type = "materials"
label = "tool materials"
```

### Filters: Show, Hide, Keep

A filter picks nodes and says one verb about them (#k55):

* **Show**: what it picks is shown.
* **Hide**: what it picks is hidden.
* **Keep**: of what is shown so far, only what it picks stays.

It picks by `attribute` (a node carrying it), `type`, `role`, `glob`
(file names, case ignored), `state` (new, changed, important,
issues), `where` (a read only expression over an item's values, `D <
'1/4 in'`), or `section` (a top section, `designs`); every selector
given must match.  The names it matches are the schemas' data, never
the code's.

```toml
# show_instances.filter.toml (a sketch)
format = "1.0"
name = "Show instances"
description = "Every tool, each with the directories leading to it."
verb = "show"
attribute = "instance"
lift = ["instances"]      # framework directories lifted away
```

* Shipped filters: **Show all**; **Show tools** (the tool templates:
  each family's outline, or assembly for tooling, by the attribute
  `tool`); **Show instances** (the tools themselves, by `instance`);
  **Show New and Changed**; **Keep New and Changed**; then the
  **Hide ...** filters (Bookkeeping, Pages, Designs).
* Marks are not filters (#k59): the ● of New and Changed, and
  highlights (a colour, a mark, from a `where`), are switches of
  their own, beside the views, whatever the view shows.

### Views

A view is a named, ordered list of filters (#k57, #k61),
`NAME.view.toml`:

```toml
format = "1.0"
name = "Shopping"
description = "Every tool and template not yet looked at."
filters = ["Show tools", "Show instances", "Keep New and Changed"]
```

* The filters run top to bottom; the last one that speaks of a node
  decides (#k55).  A node no filter shows is hidden; a view with no
  Show starts from Show all (so Hide filters alone work as before).
* Framework (#k56): the directories leading to a shown node are
  shown, nothing else of them; a directory that is only framework
  and named in a filter's `lift` (`instances/`) is lifted away, so
  "Show instances" reads `tools › end_mill › 1/4 in 2 flute carbide
  end mill`, with no `materials/`.
* The GUI: a **Views** section in the tree; one view is active per
  window, made so by one click, kept with the layout; the tree tab
  names it ("TREE (Shopping)").  Opening a view shows its filters in
  order, each with a box, dragged up or down to reorder.  Every
  node's tooltip says which filter decided it.
* Shipped views, also the examples users copy (#k57): Everything
  (Show all); Tidy, the default (Show all, Hide Bookkeeping, Hide
  Pages); Tools and Instances (Show tools, Show instances); Tools;
  Instances; Shopping (Show tools, Show instances, Keep New and
  Changed: what is new in the shops followed, ready to drag over).

### Who Can Change What

(#k58, as for layers: imported content is read only, one's own
shops are read and write.)

* Shipped and followed views, filters and schemas are read only,
  their edits greyed, saying why; [Copy to Mine] makes an editable
  copy in `~/scraftcam/views/` or `~/scraftcam/filters/`, under the
  user's own name for it.
* The user may override a read only one in place, but is
  discouraged: the GUI asks first and says the change is lost at
  the next update.

### Order of Evaluation

* For every node: the schema gives its facts (type, role,
  attributes); the active view's filters, in order, decide whether
  it shows; the framework is added; the marks are drawn.  A pure
  function, tested as tables of cases with no Qt (#k37).
* A hidden node's marks go to its nearest shown ancestor (#k34);
  the node of the focused tab is always shown, and a node with an
  Important issue (a switch, on at first), with their framework
  (#k35).  Rules for these will change as they are used.
* A search covers everything; a hit in a hidden node says which
  filter hides it (#j13; whether hits are shown instead, #k49).
* The checker reports a filter that picks nothing anywhere, as a
  hint: some pick only what a user's shop holds (#k36, #k50).
