# Design Rules

(Drafted by Claude, 2026-12-13, `T.ge~4` #o85-#o88, from `T.g~1`'s
Design Rules and the conventions agreed since; the user's to
rewrite.)

The rules every application built on `layeredtree` follows, and
`layeredtree` itself.  An application may add rules of its own (in a
page of its own), never ones that contradict these.  Claude loads
this page on every side as a rule (`RULES/`), a copy refreshed from
here; change it here only.

## Seeing and Doing

* Design from what the user sees at the moment of action, not from
  what is easiest to build.
* Prevent a mistake rather than refuse it afterwards: a control that
  would be refused is greyed (or locked) where it is, its tooltip
  saying why.
* Modeless: every action is available where its object is shown,
  with no mode to enter or leave.  Occasional exceptions are allowed
  when they earn it.  Modes only for real-world states (a machine
  running) and a drawing editor's tabs (see Tabs), always visible.
* No [Save]: every change is written at once, and one Undo and Redo
  cover the whole GUI.
* No hide and seek: a control is always shown, never only while the
  pointer rests on something.
* A prompt appears in the panel or tab that needs the answer (a
  table's in the tab holding the table), greying only that, never in
  a pop-up over the whole screen.
* Every action in the GUI can also be done over MCP.

## Messages

* A panel holding tabs has one message line, always there under the
  open tab's controls, so that nothing jumps when a message comes.
* A problem (a refusal, an error) is red.  It goes at the next action
  that works; else it fades from 60 seconds on, to a quarter of its
  contrast at 120 seconds.
* A long message is shortened in the middle, the whole of it in the
  line's tooltip.

## The Tree

* The tree shows only real things.
* No surprises: every node that looks or acts differently says why in
  its label (a layer "off", "empty" or "all filtered out", an
  orphaned note), and what to do in its tooltip.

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
* Where several are chosen to be moved together (tabs, a table's rows
  or columns), a click toggles a circle.
* What is chosen is also outlined, dashed, so that its whole extent
  shows (a box, an edge, an arrow), not only its circle.
* A lesser handle (the circle in the middle of an edge) is smaller
  than a corner's, so that the two are not mistaken.

## Tabs

Mode inconsistencies drive users crazy: every row of tabs behaves in
one of very few ways, and within a way, every tab alike.

* There are two tab behaviours in the whole GUI (at most four, ever):
  * Window tabs, the special ones: several open side by side, the
    tree tab glued at the left, dragged between windows or onto the
    desktop.
  * One open, every other row of tabs (a drawing editor's modes, a
    panel's [Fields] [Diagram]): exactly one tab is open, a click on
    another opens it instead, and a click on the open one is refused,
    saying why.
* Every tab is coloured by its state (closed light red, open light
  yellow, open and focused green) and carries a yellow circle; tabs
  are dragged to a new order, every chosen one together.
* A tab has rounded top corners and square bottom ones, so that it
  is never taken for a button.
* A drawing editor's tabs are modes.  A mode changes only which
  controls show and whether the drawing may change (a look only tab
  refuses a drag, saying why); never what the mouse does.  In every
  mode a press on a circle or a shape chooses and drags it, a press on
  empty space pans and lets everything go, and the wheel zooms.

## Buttons

* A button has all four corners rounded.
* A button says exactly what a press does.  When what it acts on
  changes, its label says what: `[Edit: Markdown]`, or `[Edit:
  Diagram]` with a drawing chosen.  There is one such button, never a
  second for the other case.
* A button whose label changes is as wide as its widest label, so
  that nothing around it moves.
* Resting on a button says what it does, on the message line (see
  Messages).
