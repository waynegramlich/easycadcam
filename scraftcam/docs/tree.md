## The Tree

scraft organizes everything into a tree.  The tree currently only shows
directories and files.

The GUI (Graphical User Interface) basically provides access to "the tree".
The GUI supports 1 or more independent windows that can be arranged on the
screen as the user chooses.  Only the user can change location and size of
each window. 

Each window is organized as a set of horizontal tabs arranged in a row at the
top of the window.  Each tab corresponds to a tree node and can be in one of
three states:
* Closed (color TBD):
  Only the tab is visible, both now node content is shown
* Open (color TBD):
  The information about the tree is shown immediately beneath the tab. 
* Preview (color TBD):
  A preview node is the same as an open node, but it is easier to switch to
  another node.
Only one tab can receive keyboard input, this is shown by (TBD).

Every window always has a Tree tab, which can be either open or closed.  The
tree tab itself can only be removed by closing the entire window.  When open,
it presents the tree in hierarchical form.  Each tree entry shows its name.
If a node name is preceded by a triangle, it can be clicked to toggle whether
children are visible or not.  When the name is click it will create a tab in
the "current" window

Each tree tab has a:
* Name: The name associated with the tree node.
* Outline Color:
  * Red: Closed
  * Yellow: Preview Mode (which is easier to replace)
  * Green: Open
  * Blue: It is a Tree tab.
* Icons:
  * Yellow circle:
    It can be clicked to select multiple tabs.  It can be dragged horizontally
    left or right to rearrange the window tabs.
    It can also be dragged out of the window and "released" outside the
    window to create a new window with the selected tabs (and a Tree tab.)
  * [X]:
    The X can be clicked to remove the horizontal tab entirely.  A Tree tab
    never has this [X].
  * Document Icon:
    Clicking on the document icon create a new tab to the immediate right 
    This (color TBD) if there is an associated document.  Click on this icon
    to open a new tab to read the document.
  * 
  
In addition, each 
