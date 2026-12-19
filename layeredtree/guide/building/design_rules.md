# Design Rules

(Drafted by Claude, 2026-12-13, `T.ge~4` #o85-#o88, from `T.g~1`'s
Design Rules and the conventions agreed since; the user's to
rewrite.)

The rules every application built on `layeredtree` follows, and
`layeredtree` itself.  An application may add rules of its own (in a
page of its own), never ones that contradict these.  This is their
only copy: `CLAUDE.md` loads this page itself, and notes and comments
call it `R.ldr`.

## Running

(Agreed 2026-12-15, `T.pr~6` #s89; the discussion is in its
`History.md`.)

* Anyone can run an application with nothing but Python (3.13 or
  later): download the repository's `.zip` from GitHub, unpack it,
  and run `python3 NAME.py` at its top.  No `pip`, `uv` or virtual
  environment, and nothing installed into Python.
* `python3 NAME.py --generate-zipapp=NAME.pyz` writes `NAME.pyz`,
  one file that runs the same way: `python3 NAME.pyz`.
* Our own code is pure Python: no compiled parts and no build step.
* Everything else (the base `layeredtree` included, for an
  application) is fetched from PyPI by the program itself, the first
  time it is needed, pinned by SHA-256, for the machine's platform,
  into the application's home (`~/.NAME/`), never into Python and
  never into the zipapp.  Without the network, the program says what
  it could not fetch and why.
* `pip install NAME` works too, the usual way.
* The daily test run proves all of this: a fresh unpacked `.zip`, a
  generated `.pyz`, and a fresh virtual environment.

## Seeing and Doing

* Design from what the user sees at the moment of action, not from
  what is easiest to build.
* Prevent a mistake rather than refuse it afterwards: a control that
  would be refused is greyed (or locked) where it is, its hover
  text saying why.
* Modeless: every action is available where its object is shown,
  with no mode to enter or leave.  Occasional exceptions are allowed
  when they earn it.  Modes only for real-world states (a machine
  running) and a drawing editor's tabs (see Tabs), always visible.
* No [Save]: every change is written at once, and one Undo and Redo
  cover the whole GUI.
* No hide and seek: a control is always shown, never only while the
  pointer rests on something.
* Only the user resizes a window or moves its dividers: never the
  program on its own, nor Claude over MCP in a window the user has
  open, unless the user asks.
* A prompt appears in the panel or tab that needs the answer (a
  table's in the tab holding the table), greying only that, never in
  a pop-up over the whole screen.
* Every action in the GUI can also be done over MCP, and is recorded
  as that call (the [Testing Rules](testing_rules.md)).

## Messages

* Hover text is what shows while the pointer is parked on something.
  It shows on the message line, never in a pop-up over what the user
  is looking at: the window's, between [Redo] and [Add Tree], or a
  drawing editor's own.
* A message line is one line, always there (a panel holding tabs has
  its own, under the open tab's controls), so that nothing jumps when
  a message comes.  When one gets crowded, its buttons go to another
  row, by design, never by themselves.
* A problem (a refusal, an error) is red.  It goes at the next action
  that works; else it fades from 60 seconds on, to a quarter of its
  contrast at 120 seconds.  Hover text is in the GUI's own colour, why
  a control is greyed too; only why a drop would be refused is red.
* Hover text changes only once the pointer rests, so that it can pass
  over other things.  When the pointer leaves, a problem the text
  covered comes back; else the text stays, dimmed, until the next
  message or hover text.
* A long message is shortened in the middle; parking the pointer on
  it shows the whole of it in a pop-up, the only one.

## The Tree

* The tree shows only real things.
* No surprises: every node that looks or acts differently says why in
  its label (a source "off", "empty" or "all filtered out", an
  orphaned note), and what to do in its hover text.

## Circles

Every circle that chooses or drags something looks and acts alike:
tabs, a page's images, a drawing editor's corners and handles, a
table's rows and columns.

* A circle that can be chosen or dragged is yellow: hollow when not
  chosen, filled when chosen.
* A circle is grey only when it can be neither chosen nor moved (a
  read only drawing, an image with no source); resting on it says
  why.
* On a page or in a drawing editor, a click on a thing's circle
  chooses it, and a click anywhere else lets everything go.  In a
  drawing editor each click on a thing adds it to what is chosen.
* In a drawing editor a drag moves everything chosen, a corner's
  circle too; a click on a corner or an edge already chosen, not
  dragged, lets it go.
* A thing is bound only where it is itself dropped or made, never by
  something moved over it: a label by its middle, an arrow by each
  end, a hole by its center, to the most exact place within a few
  pixels: a corner, an edge (and how far along it), a shape, or
  nothing.  A shape dropped stands on the smallest shape wholly
  holding it.
* A shape's middle circle (⊕) grabs the shape and everything standing
  on it, with what is bound to them.  A shape sharing a moving corner,
  not itself chosen, stretches; a thing bound to an edge moves as much
  as its spot on the edge does.  An arrow's middle circle grabs the
  whole arrow; its ends are bound again where it is dropped.
* Where several are chosen to be moved together (tabs, a table's rows
  or columns), a click toggles a circle.
* What is chosen has a halo, a band in the circles' yellow (a label's
  text bold), and a dashed outline, so that its whole extent shows (a
  box, an edge, an arrow), not only its circle.  What is bound to it,
  and so moves with it, has a lighter halo.
* A lesser handle (the circle in the middle of an edge or an arrow)
  is smaller than a corner's, so that the two are not mistaken.
* Circles never lie on one another.  A corner's and an arrow end's
  stay on their points; an edge's or an arrow's middle slides along
  its line; a label's (left of its text) and a ⊕ move out around
  their spots.  They are placed again after every change and zoom.

## Tabs

Mode inconsistencies drive users crazy: every row of tabs behaves in
one of very few ways, and within a way, every tab alike.

* There are two tab behaviours in the whole GUI (at most four, ever):
  * Window tabs, the special ones: several open side by side, the
    Workspace tab glued at the left, dragged between windows or onto
    the desktop.
  * One open, every other row of tabs (the Workspace tab's
    [Sources] [Views] [Tree] [Preferences], a drawing editor's modes,
    a panel's [Fields] [Diagram]): exactly one tab is open, a click
    on another opens it instead, and a click on the open one (green)
    does nothing, quietly, its hover text saying why.
* Every tab is coloured by its state (closed light red, open light
  yellow, open and focused green) and carries a yellow circle; tabs
  are dragged to a new order, every chosen one together, and stay
  chosen where they are dropped.  A chosen tab has the halo; a click on
  the row's empty space lets every chosen tab go.
* A tab has rounded top corners and square bottom ones, so that it
  is never taken for a button.
* A drawing editor's tabs are modes.  A mode changes only which
  controls show and whether the drawing may change (a look only tab
  refuses a drag, saying why); never what the mouse does.  In every
  mode a press on a circle or a shape chooses and drags it, a press on
  empty space pans and lets everything go, and the wheel zooms.

## The Workspace Tab

(Added by Claude, 2026-12-18, `T.was~7` #w75-#w86.)

* Every window's leftmost tab is the Workspace tab: what the tree
  shows, one section to a sub-tab, [Sources] [Views] [Tree]
  [Preferences].  Each sub-tab carries only its own controls (Search
  and the new-node buttons with [Tree]; [Add Tree] and [Add Source]
  with [Sources]).
* Choosing a source under [Sources] shows its top page.
* Each window remembers its open sub-tab, and each sub-tab its
  scroll position and open nodes, across runs, in the changing state
  beside the workspace, never in the workspace file.  The first run
  opens [Tree], or [Sources] when a source waits to be followed or
  is missing.
* A sub-tab of an application's own comes only when an application
  needs one.

## Buttons

* A button has all four corners rounded.
* A button says exactly what a press does, and its label never
  changes (but for its translation), so that nothing around it
  moves.
* When what a press acts on changes, a text after the button says
  what (`[Edit]: Markdown`, or `[Edit]: Diagram` with a drawing
  chosen), only when the button is the last of its row, so that the
  changing text moves no other button.
* A button's hover text says what it does (see Messages).
