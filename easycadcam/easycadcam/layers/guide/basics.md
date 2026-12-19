# *easycadcam* Basics

When you first start *easycadcam* you are presented with a simple window
that is loosely modeled on a typical web browser with tabs.  It contains:
* Some standard buttons that are discussed in a section further below.
* A green tab named `[Tree]` that contains a hierarchical tree where each
  tree node has a name.
  * Leaf tree nodes just have a name with no additional decoration.
  * Non leaf tree nodes have a triangle that points to the right to hide the
    children nodes and down to expose the children nodes.

Each time you click on a tree node, the a new whitish tab is added to the
right of the green `[Tree]` tab.  To dismiss a tab, click on the `X` in the
tab.  Note, that the green `[Tree]` tab can only removed by closing the entire
by clicking on the `X` in the upper right corner.

Each tab has the following:
- A name that matches the corresponding tree node shown in the `[Tree]` tab.
- It has a "eye" icon that can be toggled between open and closed by clicking
  on it.  When open, the tree node content is shown below the tab.  When
  closed, the content is no longer shown and other tabs may expand to show
  more of their content.
- There is a little "document" icon that allows you to edit the document.  The
  icon is red if the document is empty and white otherwise. If you click on it,
  another tab shows up to the right of the current tab containing a basic
  text editor.  A "red" icon means document is empty and it is white otherwise.
- There is a little music note icon used to access personal notes about the
  document.  Note content is present if there are two oval noteheads on the
  staff line and one oval notehead otherwise.  Notes are discussed in greater
  detail else where in this document.
- There is a little `X` that removes tab from the current window when clicked.
- There is yellow "drag circle" that is discussed immediately below.

A yellow "drag circle" drag circle shows up in various places (like tabs) and
can used for up to two purposes:
- It can be clicked to select and deselect the object is attached to.
- It can be used to drag the object to another location.
For window tabs, the yellow drag circle can be dragged:
- left and right to rearrange tabs in the same window.
- onto the screen background to create a new window with the tab in it.
- into another window with tabs to move the tab from one window to the other.

<!-- The stuff below is old and is scheduled to be eventually deleted. -->

 a hierarchical tree.  Each node present in this tree can be
viewed by simply clicking on the text of the tree node.  If a node has
children, it has a triangle just to the left of the text.  Clicking on
the triangle toggles whether children are shown or not.

Each node in the hierarchical tree has a viewer that appropriately presents
the node information.  When you click on the text a node (not the triangle)
it will place the appropriate viewer for to the right of the hierarchical tree.
Multiple views can be present in present in the same window.

Eventually, your viewer gets pretty long horizontally.  You can create a new
window by clicking and dragging a tab from inside of the window and dropping
it onto the background, which causes a new window to appear with the tab
dropped tab present.  Tabs can be reorganized by dragging tabs left and right
within the window.  Also, you can drag a tab from one window to another.  To
delete a tab, just drag it back to anywhere on the hierarchical tree and it
goes away.


<!-- Proposed Replacement -->

*easycadcam*'s windows work much like a web browser's.  Each window has
a row of tabs, and under it the views of the tabs that are open.
* **The Workspace tab** is every window's first tab, its sub-tabs
  [Sources] [Views] [Tree] [Preferences]; [Tree] holds the tree of
  shops and documents.  Click a node to open its tab, or to go to its
  tab if it already has one (a node has at most one tab, in one
  window).
* **The eye** at the left of a tab shows or hides its view, so that
  several views sit side by side; drag the bars between them to share
  the width.  A window always shows at least one view.
* **The X** at the right of a tab closes it.  The Workspace tab has none:
  a window goes away only by its own close button.
* **Yellow circles** mark what can be dragged:
  * a tab, left or right to reorder it, onto another window's tabs to
    move it there, or onto the desktop for a new window;
  * a tree node, onto a window's tabs to open it there, onto the
    desktop for a new window, or onto another shop to copy it there.
* **[Undo] and [Redo]** on the top row take back any change, and the
  tabs it closed come back too.
* **A running machine's tab** is marked "▶" in red, and may not be
  hidden while its controller says so; [Stop All] stops every
  machine.
* The common browser keys work: Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+W.


