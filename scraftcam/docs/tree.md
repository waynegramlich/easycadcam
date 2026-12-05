## The Tree

*scraftcam* organizes everything into a hierarchical tree.  Currently, the
tree only shows directories and files, but that could change in the future.
The *scraftcam* GUI (Graphical User Interface) basically provides access to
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

Every window always has a Tree tab, which can be either open or closed.  The
tree tab attached to the window proper and can only be removed by closing the
entire window.  When open, the Tree tab presents the tree in hierarchical form,
where each tree entry shows its name.  If a node name is preceded by a
triangle, it can be clicked upon toggle whether show or hide the associated
children nodes.   When the name in the hierarchical tree is clicked upon,
it will create a new tab in the "current" window for that node.

Each tab has the following:
* Name: The name associated with the tree node.
* Outline Color:
  * Red: Closed
  * Yellow: Preview Mode (which is easier to replace)
  * Green: Open
  * Blue: It is a tree Tab.
* Icons:
  * Yellow circle:
    It can be clicked upon to select/deselect one or more tabs.
    In addition, It can be dragged horizontally left or right to reorder tabs.
    It can also be dragged out of the window and "released" to create a new
    window with the selected tabs (and a new Tree tab.)
  * X:
    The X can be clicked to remove the horizontal tab entirely.  A Tree tab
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
