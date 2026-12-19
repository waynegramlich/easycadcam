# Trees: Hierarchical Data Collections

(Drafted by Claude, 2026-12-11, `T.ge~4` #S6, from the pages "Layers"
and "The Tree"; the user's to rewrite.  "Windows and Tabs" below is
the user's own text, kept as written.)

Data is kept in separate hierarchical trees, and the trees stay
separate: the GUI shows one tree-like view of selected parts of each.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="trees.dark.svg">
<img alt="Separate trees, and one view of parts of each" src="trees.svg">
</picture>

## Workspaces and Sources

(Updated by Claude, 2026-12-18, `T.was~7`: the words settled in
#w10-#w64.)

Everything the Workspace tab shows is a *workspace*: one file,
`~/.PROGRAM/workspaces/default.toml`, naming its *sources* and
whether each is switched on.  A source is one directory tree with a
`SOURCE.toml` at its top saying its *flavor* (a guide, notes, or an
application's own kind of tree) and its *mode*, `read-only` or
`read/write`; a workspace may ask a source for less than it allows,
never more.  A source of a flavor the program knows is *compatible*.

Sources are one's own trees and notes, the trees and notes one
follows, and what the program ships (its guides and examples).
Nothing is merged on disk: each source is its own top node of the one
tree, and only one's own trees and notes are ever written.

<picture>
<!-- Written from ![LABEL](layers.svg): edit only alt="..." -->
<source media="(prefers-color-scheme: dark)" srcset="layers.dark.svg">
<img alt="Layers: one&#x27;s shop and notes, those followed, and those shipped, each a top node of the one tree" src="layers.svg">
</picture>

* The Workspace tab shows one part at a time, by its sub-tabs:
  **[Sources]** (a box per source, and [Add Tree] and [Add Source]),
  **[Views]**, **[Tree]** (the tree itself, with Search and the
  new-node buttons) and **[Preferences]** (the editor command).  Each
  window remembers its sub-tab, and each sub-tab its place, from one
  run to the next.
* Under [Sources], untick a source's box to leave it out of the
  tree; click its name to see its top page.
* A source's label says its state: "off", "empty", "all hidden by the
  view"; one listed but not found says "source missing", its hover
  text why.
* A tree one's own tree lists in its `sources.toml` is asked about
  under [Sources] at every start, [Follow] or [Don't follow], until
  answered; nothing is fetched before [Follow].
* A followed source's top node has [Update Source], [Remove Source]
  and [Rename Source]; renaming keeps its notes.
* Something shipped is read only; to change it, copy it into one of
  your own trees first.

## Windows and Tabs

*easycadcam* organizes everything into a hierarchical tree.  Currently, the
tree only shows directories and files, but that could change in the future.
The *easycadcam* GUI (Graphical User Interface) basically provides access to
view"the tree".  The GUI supports 1 or more independent windows that can be
arranged on the screen as the user chooses.  Only the user is allowed to
change location and/or size of each window. 

Each window is organized as a set of horizontal tabs arranged in a row across
window top.  Each tab corresponds to a tree node and can be in one of three
states:
* Closed (color TBD):
  Only the tab is visible, no content is shown.
* Open (color TBD):
  The information about the tree node is shown immediately beneath the tab. 
* Preview (color TBD):
  A preview node is the same as an open node, but it is easier to switch to
  another node.  Upon clicking on the preview tab name, it becomes an open node.
A tab can be toggled between opened and closed by clicking on the tab name.
<!-- Claude, #g88 (2026-12-05): a tab has two states only, Closed and
Open.  Preview is no longer a tab state; it is the [Preview] region
beside the Workspace tab (see the Workspace tab paragraph). -->

<!-- Claude, #g88 (2026-12-05), proposed text: While the pointer is
over the Workspace tab or the [Preview], the [Preview] is shown immediately
right of the Workspace tab.  It shows the `README.md` of the node under the
pointer, or "No documentation present" when there is none; the node
must be under the pointer about 0.3 s before the [Preview] changes
(about 0.15 s once it is shown).  The only thing that can be done in
the [Preview] is rolling the mouse wheel to scroll it.  When the
pointer leaves both, the [Preview] goes away.  While it is shown, the
open tabs to its right are squeezed in proportion, and they get their
exact widths back when it goes.  The user drags its right border to
set its width, which is remembered (at first, the Workspace tab's width).
The window never widens for it.  Showing and hiding the [Preview] is
not an action: [Undo] skips it. -->


Every window always has a Workspace tab, which can be either open or closed.  The
Workspace tab attached to the window proper and can only be removed by closing the
entire window.  When open, the Workspace tab presents the tree in hierarchical form,
where each tree entry shows its name.  If a node name is preceded by a
triangle, it can be clicked upon toggle whether show or hide the associated
children nodes.   When the name in the hierarchical tree is clicked upon,
it will create a new tab in the "current" window for that node.
<!-- Claude, #g88 (2026-12-05), proposed text: The Workspace tab is glued
to the far left of its window: it can not be dragged, nothing can be
dropped to its left, and it never moves to another window.  A click
on a node in the tree opens its new tab immediately right of the Tree
tab, where the [Preview] was. -->

Each tab has the following:
* Name: The name associated with the tree node.
* Outline Color:
  * Red: Closed
  * Yellow: Preview Mode (which is easier to replace)
  * Green: Open
  * Blue: It is the Workspace tab.
<!-- Claude, #g88 (2026-12-05): Yellow (Preview Mode) goes, since
Preview is no longer a tab state; the colours themselves are #g89. -->
* Icons:
  * Yellow circle:
    It can be clicked upon to select/deselect one or more tabs.
    In addition, It can be dragged horizontally left or right to reorder tabs.
    It can also be dragged out of the window and "released" to create a new
    window with the selected tabs (and a new Workspace tab.)
  * X:
    The X can be clicked to remove the horizontal tab entirely.  A Workspace tab
    never has this X.  No associated data is lost, just the tab goes away.
  * Document Icon:
    This (color TBD) icon is present if the associated node has associated
    documentation.   Clicking on the icon creates a new tab to the immediate
    right that contains the document.
  * Private Note Icon:
    The note icon is actually two icons.
    * TBD1: No private notes present yet.
    * TBD2: On or more private notes are present.
    Clicking on whichever icon is present allows the user to enter the Private
    Note editor.
  * Keyboard/Mouse Input (TBD):
    Not all tabs can accept keyboard and mouse input.  Those that can are
    indicated by TBD.  Only one tab can receive keyboard/mouse input at a time
    and this is indicated by (TBD).

<!-- Claude, `T.g~6` #S8 (2026-12-08), proposed text for a "Views"
section: The tree's first section, **Views**, says how the tree is
seen, in this window.  A view is a named list of filters, run top to
bottom: each filter shows, hides or keeps the nodes it picks, and the
last one to speak of a node decides.  One click on a view makes it the
active one; the tree's tab names it, "TREE (Tidy)".  Under the active
view, its filters each have a box: untick one to leave it out, or drag
it onto another to run it just before that one.  **Marks** are
switches beside the views: a sign or a colour on the nodes they pick,
whatever the view.  "Always show Important issues" shows those nodes
whatever the view hides.  Every node's hover text says which filter
decided it.  A shipped view, filter or mark is read only; [Copy to
Mine] on its node makes a copy of your own. -->
