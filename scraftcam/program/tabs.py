"""The GUI's windows and their tabs, without any widgets (`T.g~6` #G11).

The windows work much like a web browser's (the user, 2026-12-01):
each window holds a row of tabs, and each tab shows one tree node.
Unlike a browser, several tabs show side by side: a tab's eye shows
or hides its view.  The rules, kept here so that they are tested
without Qt:

* A node has at most one tab, in exactly one window (#b08).
* Every window has one tree tab, with no X, glued at the far left
  (#b08d, `T.g~6` #g88t).
* A window may have one preview tab, glued right of the tree tab
  (`T.d~8` #i42): a lookout showing the node the pointer rests on,
  never a node's own tab, so the one tab per node rule leaves it
  out.  Its Keep makes the node's own tab beside it (#i62).
* A window always has a tab whose eye is open (#b08i): when its last
  open tab is closed, hidden or moved away, the tree tab's eye
  opens; the tree tab's eye can not close while it is the only one
  open.
* A tab moved to another window, or onto the desktop, keeps its eye,
  open or closed, and has the focus (#b08d, #b08f, #c33, #c34).
* A closed tab owns nothing below the bar (`T.g~6` #g42): a run of
  closed tabs hangs over the border of the open views beside it,
  half over each, or over the one open view at an end; open tabs
  span their views and give way to them (`overhangs()`,
  `bar_places()`).

Windows are named by their place in `Tabs.windows`, from 0, as
`window.WINDOWS` names them.  This module knows nothing of Qt.
"""

from dataclasses import dataclass, field

# The tree tab's node, which no real node uses.
TREE: str = "(tree)"

# The preview tab's node, which no real node uses (`T.d~8` #i42).
PREVIEW: str = "(preview)"

# Why Keep is greyed (`T.d~8` #i61).
ALREADY_OPEN: str = "Already open: click its tab"

# Why the last open eye can not close (#b08i).
LAST_EYE: str = "A window always shows at least one tab."


# Function `closed_runs()`:
def closed_runs(eyes: list[bool]) -> list[tuple[list[int], int, int]]:
    """Return each run of closed tabs with the open tabs either side
    (`T.g~6` #g42).

    Arguments:
    * `eyes` (`list[bool]`): Each tab's eye, left to right.

    Returns:
    * (`list[tuple[list[int], int, int]]`): Per run, its places, and
      the open tab's place on its left and on its right (-1 for none:
      the run is at that end).
    """
    runs: list[tuple[list[int], int, int]] = []
    run: list[int] = []
    left: int = -1
    place: int
    eye: bool
    for place, eye in enumerate(eyes):
        if not eye:
            run.append(place)
            continue
        if run:
            runs.append((run, left, place))
            run = []
        left = place
    if run:
        runs.append((run, left, -1))
    return runs


# Function `overhangs()`:
def overhangs(eyes: list[bool], leasts: list[int]) -> dict[int, int]:
    """Return the room each open view keeps for the closed tabs hanging
    over it (`T.g~6` #g42): a run between two open views half over
    each (the left one the odd pixel), a run at an end all over the
    open view beside it.  A closed tab owns nothing below the bar.

    Arguments:
    * `eyes` (`list[bool]`): Each tab's eye, left to right.
    * `leasts` (`list[int]`): Each tab's least width.

    Returns:
    * (`dict[int, int]`): Extra least width, by open view's place.
    """
    extra: dict[int, int] = {}
    run: list[int]
    left: int
    right: int
    for run, left, right in closed_runs(eyes):
        width: int = sum(leasts[place] for place in run)
        if left >= 0 and right >= 0:
            extra[left] = extra.get(left, 0) + width - width // 2
            extra[right] = extra.get(right, 0) + width // 2
        elif left >= 0:
            extra[left] = extra.get(left, 0) + width
        elif right >= 0:
            extra[right] = extra.get(right, 0) + width
    return extra


# Function `bar_places()`:
def bar_places(
    eyes: list[bool],
    leasts: list[int],
    spans: list[tuple[int, int] | None],
    width: int,
) -> list[tuple[int, int]]:
    """Return where each tab sits in the bar (`T.g~6` #g38, #g42): an
    open tab over its view; a run of closed tabs, each at its least
    width, centred over the border between two open views, or at the
    bar's end beside the last open one; open tabs give way to them,
    so that the tabs fill the bar.

    Arguments:
    * `eyes` (`list[bool]`): Each tab's eye, left to right.
    * `leasts` (`list[int]`): Each tab's least width.
    * `spans` (`list[tuple[int, int] | None]`): Each open view's left
      edge and width in the bar (`None` for a closed tab's).
    * `width` (`int`): The bar's width.

    Returns:
    * (`list[tuple[int, int]]`): Each tab's left edge and width.
    """
    # Open tabs over their views first.
    places: list[list[int]] = [[0, 0] for _ in eyes]
    place: int
    for place, span in enumerate(spans):
        if eyes[place] and span is not None:
            places[place] = [span[0], span[0] + span[1]]

    # Each closed run where it hangs; its open neighbours give way.
    run: list[int]
    left: int
    right: int
    for run, left, right in closed_runs(eyes):
        size: int = sum(leasts[place] for place in run)
        start: int
        if left >= 0 and right >= 0:
            start = (places[left][1] + places[right][0] - size) // 2
        elif left >= 0:
            start = width - size
        else:
            start = 0
        if left >= 0:
            places[left][1] = min(places[left][1], start)
        if right >= 0:
            places[right][0] = max(places[right][0], start + size)
        for place in run:
            places[place] = [start, start + leasts[place]]
            start += leasts[place]
    return [(edge, end - edge) for edge, end in places]


# Every window's tabs, for [Undo] (#b54): per window, its tabs as
# (node, eye), then the focused one's place.
Snapshot = tuple[tuple[tuple[tuple[str, bool], ...], int], ...]


# Class `TabsError`:
class TabsError(Exception):
    """A change the rules refuse; its message says why."""


# Class `Tab`:
@dataclass(slots=True)
class Tab:
    """One tab: the node it shows, and whether its view shows.

    Attributes:
    * `node` (`str`): The node's path, or `TREE` for the tree tab.
    * `eye` (`bool`): True when its view shows.

    Constructor:
    * `Tab(node, eye)`
    """

    # Constructor arguments:
    node: str = field(init=True)
    eye: bool = field(init=True)

    def is_tree(self) -> bool:
        """Return whether this is its window's tree tab.

        Returns:
        * (`bool`): True for the tree tab.
        """
        tree: bool = self.node == TREE
        return tree

    def is_preview(self) -> bool:
        """Return whether this is its window's preview tab.

        Returns:
        * (`bool`): True for the preview tab (`T.d~8` #i42).
        """
        preview: bool = self.node == PREVIEW
        return preview

    def is_glued(self) -> bool:
        """Return whether this tab is glued at the left: the tree tab
        or the preview tab, neither a node's own tab.

        Returns:
        * (`bool`): True for either.
        """
        glued: bool = self.node in (TREE, PREVIEW)
        return glued


# Class `TabWindow`:
@dataclass(slots=True)
class TabWindow:
    """One window's tabs, in order, and the one with the focus.

    Attributes:
    * `tabs` (`list[Tab]`): The tabs, left to right; one is the tree
      tab.
    * `focus` (`int`): The focused tab's place in `tabs`.

    Constructor:
    * `TabWindow(tabs, focus)`
    """

    # Constructor arguments:
    tabs: list[Tab] = field(init=True)
    focus: int = field(init=True)

    def tree_place(self) -> int:
        """Return the tree tab's place.

        Returns:
        * (`int`): Its index in `tabs`.
        """
        place: int = next(
            index for index, tab in enumerate(self.tabs) if tab.is_tree()
        )
        return place

    def preview_place(self) -> int:
        """Return the preview tab's place, -1 for none.

        Returns:
        * (`int`): Its index in `tabs`, or -1.
        """
        place: int = next(
            (index for index, tab in enumerate(self.tabs) if tab.is_preview()),
            -1,
        )
        return place

    def first_free(self) -> int:
        """Return the first place right of the glued tabs, where a
        node's tab may go.

        Returns:
        * (`int`): The tree tab's place plus one, plus one more with
          a preview tab.
        """
        free: int = self.tree_place() + 1
        if self.preview_place() >= 0:
            free += 1
        return free

    def open_count(self) -> int:
        """Return how many tabs show their view.

        Returns:
        * (`int`): The number with the eye open.
        """
        count: int = sum(1 for tab in self.tabs if tab.eye)
        return count

    def keep_shown(self) -> None:
        """Open the tree tab's eye when no eye is open (#b08i)."""
        if self.open_count() == 0:
            self.tabs[self.tree_place()].eye = True

    def fix_focus(self) -> None:
        """Keep `focus` on a tab after one left."""
        self.focus = min(max(self.focus, 0), len(self.tabs) - 1)


# Class `Closed`:
@dataclass(slots=True, frozen=True)
class Closed:
    """A tab closed because its node went, kept so [Undo] can put it
    back (#b12).

    Attributes:
    * `node` (`str`): The node's path.
    * `window` (`TabWindow`): Its window, itself: places move when an
      earlier window closes (#b31).
    * `place` (`int`): Its place in that window.
    * `eye` (`bool`): Whether its view showed.
    * `focused` (`bool`): Whether it had its window's focus.

    Constructor:
    * `Closed(node, window, place, eye, focused)`
    """

    # Constructor arguments:
    node: str = field(init=True)
    window: TabWindow = field(init=True, compare=False)
    place: int = field(init=True)
    eye: bool = field(init=True)
    focused: bool = field(init=True)


# Class `Tabs`:
@dataclass(slots=True)
# One public method per rule the GUI's tabs follow; splitting them
# would scatter the rules.
# pylint: disable-next=too-many-public-methods
class Tabs:
    """Every window's tabs, kept to the rules in the module docstring.

    Attributes:
    * `windows` (`list[TabWindow]`): The windows, in order.

    Constructor:
    * `Tabs()`
    """

    # Remaining attributes (alphabetized):
    windows: list[TabWindow] = field(init=False, default_factory=list)

    def new_window(self, *, tree_eye: bool = True) -> int:
        """Add a window holding only its tree tab.

        Arguments:
        * `tree_eye` (`bool`):
          Whether the tree tab shows.

        Returns:
        * (`int`): The new window's place.
        """
        self.windows.append(TabWindow([Tab(TREE, tree_eye)], 0))
        return len(self.windows) - 1

    def close_window(self, window: int) -> list[str]:
        """Close a window and all its tabs (#b08e).

        Arguments:
        * `window` (`int`):
          The window's place.

        Returns:
        * (`list[str]`): The nodes whose tabs closed with it.
        """
        gone: TabWindow = self._window(window)
        del self.windows[window]
        nodes: list[str] = [
            tab.node for tab in gone.tabs if not tab.is_glued()
        ]
        return nodes

    def number(self, holder: TabWindow) -> int:
        """Return a window's place, found by identity (two windows'
        tabs may be equal).

        Arguments:
        * `holder` (`TabWindow`):
          The window's tabs.

        Returns:
        * (`int`): Its place in `windows`.

        Raises:
        * `TabsError`: when it is not one of them.
        """
        place: int
        for place, other in enumerate(self.windows):
            if other is holder:
                return place
        raise TabsError("That window is closed.")

    def find(self, node: str) -> tuple[int, int] | None:
        """Find a node's tab.

        Arguments:
        * `node` (`str`):
          The node's path.

        Returns:
        * (`tuple[int, int] | None`): Its window's place and its place
          there, or `None` when it has no tab.
        """
        found: tuple[int, int] | None = None
        for number, holder in enumerate(self.windows):
            for place, tab in enumerate(holder.tabs):
                if tab.node == node and not tab.is_glued():
                    found = (number, place)
        return found

    def click(self, window: int, node: str) -> int:
        """Show a node clicked in a window's tree (#b08a, #b08b).

        Its tab, wherever it is, shows and takes the focus (#h18); a
        node with no tab gets one in `window`, just right of the tree
        tab, where the preview was (#g88q).

        Arguments:
        * `window` (`int`):
          The place of the window whose tree was clicked.
        * `node` (`str`):
          The node's path.

        Returns:
        * (`int`): The place of the window holding its tab, which
          the GUI brings to the front when it is another.

        Raises:
        * `TabsError`: when `node` is the tree's own name.
        """
        if node in (TREE, PREVIEW):
            raise TabsError(f"{node} names no node.")

        # A node shown already: its tab, wherever it is.
        found: tuple[int, int] | None = self.find(node)
        if found is not None:
            self.click_tab(*found)
            return found[0]

        # A new tab, right of the tree tab and the preview (#g88q).
        holder: TabWindow = self._window(window)
        holder.focus = holder.first_free()
        holder.tabs.insert(holder.focus, Tab(node, True))
        return window

    def set_preview(self, window: int, *, shown: bool) -> None:
        """Tick or untick a window's Preview: its preview tab opens,
        glued right of the tree tab, or goes (`T.d~8` #i42, #i60).

        Arguments:
        * `window` (`int`):
          The window's place.
        * `shown` (`bool`):
          True to open it, False to close it.
        """
        holder: TabWindow = self._window(window)
        place: int = holder.preview_place()
        if shown and place < 0:
            place = holder.tree_place() + 1
            if holder.focus >= place:
                holder.focus += 1
            holder.tabs.insert(place, Tab(PREVIEW, True))
        elif not shown and place >= 0:
            self.close(window, place)

    def keep_problem(self, node: str) -> str:
        """Say why the preview's Keep is greyed, "" when it is not.

        Arguments:
        * `node` (`str`):
          The node previewed; "" for none.

        Returns:
        * (`str`): The reason (`T.d~8` #i61).
        """
        if not node:
            return "Nothing is previewed yet."
        return ALREADY_OPEN if self.find(node) is not None else ""

    def keep(self, window: int, node: str) -> None:
        """Tick the preview's Keep: the node gets its own tab where
        the preview was, open and focused, and a new preview opens in
        its place (`T.d~8` #i62).

        Arguments:
        * `window` (`int`):
          The window's place.
        * `node` (`str`):
          The node previewed.

        Raises:
        * `TabsError`: when `keep_problem()` gives a reason, or the
          window has no preview tab.
        """
        problem: str = self.keep_problem(node)
        if problem:
            raise TabsError(problem)
        holder: TabWindow = self._window(window)
        place: int = holder.preview_place()
        if place < 0:
            raise TabsError("This window shows no preview.")
        holder.tabs.insert(place + 1, Tab(node, True))
        holder.focus = place + 1

    def click_tab(self, window: int, place: int) -> None:
        """Click a tab's name: it shows and takes the focus (#b09).

        Arguments:
        * `window` (`int`):
          The window's place.
        * `place` (`int`):
          The tab's place in it.
        """
        holder: TabWindow = self._window(window)
        self._tab(holder, place).eye = True
        holder.focus = place

    def eye_problem(self, window: int, place: int) -> str:
        """Say why a tab's eye can not be clicked, "" when it can.

        Arguments:
        * `window` (`int`):
          The window's place.
        * `place` (`int`):
          The tab's place in it.

        Returns:
        * (`str`): The reason, for the greyed eye's tooltip.
        """
        holder: TabWindow = self._window(window)
        tab: Tab = self._tab(holder, place)
        problem: str = ""
        if tab.is_tree() and tab.eye and holder.open_count() == 1:
            problem = LAST_EYE
        return problem

    def toggle_eye(self, window: int, place: int) -> bool:
        """Click a tab's eye: its view shows or hides; the focus stays
        where it is (#b09).

        Arguments:
        * `window` (`int`):
          The window's place.
        * `place` (`int`):
          The tab's place in it.

        Returns:
        * (`bool`): Whether its view now shows.

        Raises:
        * `TabsError`: when `eye_problem()` gives a reason.
        """
        problem: str = self.eye_problem(window, place)
        if problem:
            raise TabsError(problem)
        holder: TabWindow = self._window(window)
        tab: Tab = holder.tabs[place]
        tab.eye = not tab.eye
        holder.keep_shown()
        return tab.eye

    def close(self, window: int, place: int) -> str:
        """Click a tab's X: it closes (#b05).

        Arguments:
        * `window` (`int`):
          The window's place.
        * `place` (`int`):
          The tab's place in it.

        Returns:
        * (`str`): The node whose tab closed.

        Raises:
        * `TabsError`: for the tree tab, which has no X.  (The
          preview tab's X unticks Preview, `T.d~8` #i60.)
        """
        # The tree tab has no X.
        holder: TabWindow = self._window(window)
        if self._tab(holder, place).is_tree():
            raise TabsError("The tree tab can not be closed.")

        # The focus stays on the tab it was on, or its neighbour; a
        # view still shows.
        tab: Tab = holder.tabs.pop(place)
        if holder.focus > place:
            holder.focus -= 1
        holder.fix_focus()
        holder.keep_shown()
        return tab.node

    def move(self, window: int, place: int, *, to: int, at: int) -> None:
        """Drop a tab onto a window's tab bar (#b08d, #b08f, #b08g).

        Within its own window it is reordered and keeps its eye;
        moved to another window it shows and takes the focus there.

        Arguments:
        * `window` (`int`):
          The window it is dragged from.
        * `place` (`int`):
          Its place there.
        * `to` (`int`):
          The window it is dropped on.
        * `at` (`int`):
          The place it lands, counted before it leaves.

        Raises:
        * `TabsError`: for the tree tab, glued at the far left of its
          own window (#b08g, #g88t), and the preview tab, glued beside
          it (`T.d~8` #i42).
        """
        # A window keeps its own tree tab, at the far left (#g88t),
        # and its preview beside it.
        holder: TabWindow = self._window(window)
        tab: Tab = self._tab(holder, place)
        target: TabWindow = self._window(to)
        if tab.is_tree():
            raise TabsError("The tree tab stays at the far left.")
        if tab.is_preview():
            raise TabsError("The preview tab stays beside the tree tab.")

        # Out of its place, into the new one.
        focused: Tab = holder.tabs[holder.focus]
        holder.tabs.pop(place)
        if to == window and at > place:
            at -= 1
        at = min(max(at, target.first_free()), len(target.tabs))
        target.tabs.insert(at, tab)

        # Reordered, the focus stays on its tab.
        if to == window:
            holder.focus = holder.tabs.index(focused)
            return

        # Moved, it keeps its eye, as copied (#c33, #c34) and is
        # focused; both windows keep a focus and a view (#b08i).
        target.focus = at
        target.keep_shown()
        if holder.focus > place:
            holder.focus -= 1
        holder.fix_focus()
        holder.keep_shown()

    def move_many(
        self, window: int, nodes: list[str], *, to: int, at: int
    ) -> None:
        """Drop several of a window's tabs onto a window's tab bar
        together, in their order (#c20): within the window they land
        together at `at`, keeping their eyes; to another window they
        show there, the first focused, and the tree tab stays (#c21).

        Arguments:
        * `window` (`int`):
          The window they are dragged from.
        * `nodes` (`list[str]`):
          Their nodes.
        * `to` (`int`):
          The window they are dropped on.
        * `at` (`int`):
          The place they land, counted before they leave.
        """
        holder: TabWindow = self._window(window)
        moving: list[Tab] = [
            tab
            for tab in holder.tabs
            if tab.node in nodes and not tab.is_glued()
        ]
        nodes = [tab.node for tab in moving]

        # Within the window: taken out, put back together.
        if to == window:
            focused: Tab = holder.tabs[holder.focus]
            before: int = sum(
                1
                for place, tab in enumerate(holder.tabs)
                if tab.node in nodes and place < at
            )
            rest: list[Tab] = [
                tab for tab in holder.tabs if tab.node not in nodes
            ]
            glued: int = sum(1 for tab in rest if tab.is_glued())
            landing: int = min(max(at - before, glued), len(rest))
            holder.tabs[:] = rest[:landing] + moving + rest[landing:]
            holder.focus = holder.tabs.index(focused)
            return

        # To another window, one after another, the tree tab left.
        offset: int
        tab: Tab
        for offset, tab in enumerate(moving):
            self.move(window, holder.tabs.index(tab), to=to, at=at + offset)
        target: TabWindow = self._window(to)
        target.focus = min(max(at, 0), len(target.tabs) - 1)

    def to_desktop_many(self, window: int, nodes: list[str]) -> int:
        """Drop several tabs on the desktop: one new window holding them
        all, in order, beside its own hidden tree tab; the tree tab
        stays in its window (#c20, #c21).

        Arguments:
        * `window` (`int`):
          The window they are dragged from.
        * `nodes` (`list[str]`):
          Their nodes.

        Returns:
        * (`int`): The new window's place.
        """
        holder: TabWindow = self._window(window)
        moving: list[str] = [
            tab.node
            for tab in holder.tabs
            if tab.node in nodes and not tab.is_glued()
        ]
        if not moving:
            return self.new_window(tree_eye=True)
        new: int = self.new_window(tree_eye=False)
        self.move_many(window, moving, to=new, at=1)
        return new

    def to_desktop(self, window: int, place: int) -> int:
        """Drop a tab on the desktop: a new window (#b08d).

        The tree tab stays in its window, and the new window has its
        own, showing; another tab moves into the new window, showing
        and focused, beside a hidden tree tab.

        Arguments:
        * `window` (`int`):
          The window it is dragged from.
        * `place` (`int`):
          Its place there.

        Returns:
        * (`int`): The new window's place.
        """
        # The tree tab makes a window with its own, showing.
        holder: TabWindow = self._window(window)
        tab: Tab = self._tab(holder, place)
        if tab.is_tree():
            return self.new_window(tree_eye=True)
        if tab.is_preview():
            raise TabsError("The preview tab stays beside the tree tab.")

        # Another moves into a new window beside its hidden tree.
        new: int = self.new_window(tree_eye=False)
        self.move(window, place, to=new, at=1)
        return new

    def open_at(self, window: int, node: str, *, at: int) -> None:
        """Drop a tree node on a window's tab bar (#a98): its tab opens
        there, or moves there if it has one, showing and focused.

        Arguments:
        * `window` (`int`):
          The window it is dropped on.
        * `node` (`str`):
          The node's path.
        * `at` (`int`):
          The place it lands.

        Raises:
        * `TabsError`: when `node` is the tree's own name.
        """
        # A tab it has moves; it shows, focused, even when reordered.
        if node in (TREE, PREVIEW):
            raise TabsError(f"{node} names no node.")
        holder: TabWindow = self._window(window)
        found: tuple[int, int] | None = self.find(node)
        if found is not None:
            self.move(found[0], found[1], to=window, at=at)
            place: int = next(
                index
                for index, tab in enumerate(holder.tabs)
                if tab.node == node
            )
            self.click_tab(window, place)
            return

        # Else a new tab there, never left of the glued tabs (#g88t).
        at = min(max(at, holder.first_free()), len(holder.tabs))
        holder.tabs.insert(at, Tab(node, True))
        holder.focus = at

    def node_to_desktop(self, node: str) -> int:
        """Drop a tree node on the desktop (#a98): a new window with
        its tab, moved there if it has one, beside a hidden tree tab.

        Arguments:
        * `node` (`str`):
          The node's path.

        Returns:
        * (`int`): The new window's place.
        """
        found: tuple[int, int] | None = self.find(node)
        if found is not None:
            return self.to_desktop(*found)
        new: int = self.new_window(tree_eye=False)
        self.open_at(new, node, at=1)
        return new

    def restore_window(
        self, window: int, tabs: list[Tab], focus: object
    ) -> None:
        """Give a window the tabs a saved layout kept (#b28).

        A node shown in another window already keeps that tab; the
        rest are kept to the rules (one tree tab, one view shown).

        Arguments:
        * `window` (`int`):
          The window's place.
        * `tabs` (`list[Tab]`):
          Its tabs, left to right, the tree's among them.
        * `focus` (`object`):
          The focused tab's place as kept; anything else focuses the
          first.  The tree tab is put first (#g88t).
        """
        # Only nodes without a tab elsewhere; then the focus and an
        # open eye.
        holder: TabWindow = self._window(window)
        elsewhere: set[str] = {
            tab.node
            for number, other in enumerate(self.windows)
            if number != window
            for tab in other.tabs
            if not tab.is_glued()
        }
        kept: list[Tab] = [
            tab for tab in tabs if tab.is_glued() or tab.node not in elsewhere
        ]
        focused: Tab = (
            kept[focus]
            if isinstance(focus, int) and 0 <= focus < len(kept)
            else kept[0]
        )

        # The tree tab first, glued at the far left (#g88t), even in
        # a layout saved before it was; the preview beside it.
        holder.tabs = (
            [tab for tab in kept if tab.is_tree()]
            + [tab for tab in kept if tab.is_preview()][:1]
            + [tab for tab in kept if not tab.is_glued()]
        )
        if focused not in holder.tabs:
            focused = holder.tabs[0]
        holder.focus = holder.tabs.index(focused)
        holder.keep_shown()

    def node_gone(self, node: str) -> Closed | None:
        """Close the tab of a node that went (#b12).

        Arguments:
        * `node` (`str`):
          The node's path.

        Returns:
        * (`Closed | None`): What [Undo] needs to put it back, `None`
          when it had no tab.
        """
        found: tuple[int, int] | None = self.find(node)
        if found is None:
            return None

        # What it was, then closed.
        number, place = found
        holder: TabWindow = self.windows[number]
        closed: Closed = Closed(
            node,
            holder,
            place,
            holder.tabs[place].eye,
            holder.focus == place,
        )
        self.close(number, place)
        return closed

    def node_back(self, closed: Closed, *, fallback: int) -> int:
        """Put back a tab closed by `node_gone()` ([Undo], #b12).

        Arguments:
        * `closed` (`Closed`):
          The tab as it was.
        * `fallback` (`int`):
          The window to use when its own is gone (where [Undo] was
          pressed).

        Returns:
        * (`int`): The place of the window it went back to.

        Raises:
        * `TabsError`: when the node has a tab again.
        """
        # One tab per node (#b08).
        if self.find(closed.node) is not None:
            raise TabsError(f"{closed.node} already has a tab.")

        # In its own window it goes back to its place; in another,
        # right of the focused tab, as a click would put it (#b08b).
        number: int
        holder: TabWindow
        place: int
        if any(window is closed.window for window in self.windows):
            holder = closed.window
            number = self.number(holder)
            place = min(closed.place, len(holder.tabs))
        else:
            number = fallback
            holder = self._window(number)
            place = holder.focus + 1

        # Back in, the focus where it was.
        focused: Tab = holder.tabs[holder.focus]
        holder.tabs.insert(place, Tab(closed.node, closed.eye))
        holder.focus = place if closed.focused else holder.tabs.index(focused)
        return number

    def node_renamed(self, old: str, new: str) -> None:
        """Keep a node's tab when it is renamed or moved (#b12).

        Arguments:
        * `old` (`str`):
          Its old path.
        * `new` (`str`):
          Its new path.
        """
        found: tuple[int, int] | None = self.find(old)
        if found is not None:
            self.windows[found[0]].tabs[found[1]].node = new

    def snapshot(self) -> Snapshot:
        """Return every window's tabs as they are, for [Undo] (#b54).

        Returns:
        * (`Snapshot`): Per window, its tabs (node, eye) and focus.
        """
        return tuple(
            (tuple((tab.node, tab.eye) for tab in holder.tabs), holder.focus)
            for holder in self.windows
        )

    def state(self) -> list[dict[str, object]]:
        """Describe every window's tabs, for MCP and tests.

        Returns:
        * (`list[dict[str, object]]`): Per window, `tabs` (each a
          node, with "(hidden)" after one whose eye is closed) and
          `focus` (the focused tab's node).
        """
        described: list[dict[str, object]] = []
        for holder in self.windows:
            names: list[str] = [
                tab.node if tab.eye else f"{tab.node} (hidden)"
                for tab in holder.tabs
            ]
            described.append(
                {"tabs": names, "focus": holder.tabs[holder.focus].node}
            )
        return described

    def _window(self, window: int) -> TabWindow:
        """Return the window at a place.

        Arguments:
        * `window` (`int`):
          Its place.

        Returns:
        * (`TabWindow`): The window.

        Raises:
        * `TabsError`: when there is none there.
        """
        if not 0 <= window < len(self.windows):
            raise TabsError(f"There is no window {window}.")
        holder: TabWindow = self.windows[window]
        return holder

    @staticmethod
    def _tab(holder: TabWindow, place: int) -> Tab:
        """Return a window's tab at a place.

        Arguments:
        * `holder` (`TabWindow`):
          The window.
        * `place` (`int`):
          The tab's place.

        Returns:
        * (`Tab`): The tab.

        Raises:
        * `TabsError`: when there is none there.
        """
        if not 0 <= place < len(holder.tabs):
            raise TabsError(f"There is no tab {place}.")
        tab: Tab = holder.tabs[place]
        return tab
