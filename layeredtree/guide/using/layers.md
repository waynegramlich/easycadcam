# Layers

(Drafted by Claude, 2026-12-10, `T.ge~4` #S4, as the first diagram
drawn with the diagram editor; the user's to revise.)

Every tree the GUI shows is a layer with the same layout: one's own
shop and notes, the shops and notes one follows, and what the
application ships (its guide and examples).  Nothing is merged on
disk: each layer is its own top node of the one tree, and only one's
own shop and notes are ever written.

![Layers: one's shop and notes, those followed, and those shipped, each
a top node of the one tree](diagrams/layers.svg)

The drawing is `diagrams/layers.diagram.toml`, drawn in the diagram
editor (its [Diagram] tab, or `python3 -m APPLICATION diagram
diagrams/layers.diagram.toml`); `diagrams/layers.svg` is made from
it.
