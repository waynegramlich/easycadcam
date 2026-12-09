"""Measure where a window's tabs and their regions are, and say where
they disagree (`T.g~6` #b93).

Each tab should span the top of its own region (its open pane, or its
closed strip), edges lined up (#b58, #b66, #b70); the tree's tab,
wider than its squeezed region, is centred over it (#b89).  The
measurements are in the window's own pixels, left to right.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Protocol, cast

from ..packages import require
from ..tabs import Tab, TabWindow

if TYPE_CHECKING:
    from ..gui.tab_bar import TabBar

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtWidgets import QScrollArea, QWidget  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


# Class `Window`:
class Window(Protocol):
    """What is measured of a window (`window.Window`, a `QWidget`).

    Attributes:
    * `preview` (`QWidget`): The [Preview].
    * `tab_bar` (`TabBar`): The tab bar.
    * `tab_holder` (`TabWindow`): The tabs, in order.
    * `tab_panels` (`Mapping[str, QWidget]`): Each open tab's panel,
      by its node.
    * `tree_pane` (`QWidget`): The tree's pane.
    """

    @property
    def preview(self) -> QWidget:
        """The [Preview]."""

    @property
    def tab_bar(self) -> TabBar:
        """The tab bar."""

    @property
    def tab_holder(self) -> TabWindow:
        """The tabs, in order."""

    @property
    def tab_panels(self) -> Mapping[str, QWidget]:
        """Each open tab's panel, by its node."""

    @property
    def tree_pane(self) -> QWidget:
        """The tree's pane."""


# Function `region_of()`:
def region_of(top: Window, tab: Tab) -> QWidget | None:
    """Return a tab's region, as `Window.line_up_tabs()` finds it.

    Arguments:
    * `top` (`Window`): The window.
    * `tab` (`Tab`): One of its tabs.

    Returns:
    * (`QWidget | None`): Its open pane; `None` when its eye is closed
      (a closed tab owns nothing below the bar, `T.g~6` #g42) or it
      has none.
    """
    if not tab.eye:
        return None
    if tab.is_tree():
        return top.tree_pane
    if tab.is_preview():
        return top.preview  # `T.d~8` #i42, #i79.
    return top.tab_panels.get(tab.node)


# Function `left_of()`:
def left_of(top: Window, widget: QWidget) -> int:
    """Return a widget's left edge in its window's pixels.

    Arguments:
    * `top` (`Window`): The window.
    * `widget` (`QWidget`): A widget inside it.

    Returns:
    * (`int`): The left edge.
    """
    # The window is a `QWidget` (`window.Window`).
    return widget.mapTo(cast(QWidget, top), QPoint(0, 0)).x()


# Function `measure()`:
def measure(top: Window) -> list[dict[str, object]]:
    """Measure each tab and its region.

    Arguments:
    * `top` (`Window`): The window.

    Returns:
    * (`list[dict[str, object]]`): Per tab, left to right: its `node`,
      `eye`, `least` width, the tab's `tab` (left, width), its
      region's `region` (left, width, or `None` when it has none or
      it is hidden), and `scrolled`, how far a panel's content is
      scrolled sideways (0 for none).
    """
    measured: list[dict[str, object]] = []
    frames: list[QWidget] = list(top.tab_bar.frames)
    place: int
    tab: Tab
    for place, tab in enumerate(top.tab_holder.tabs):
        # The tab's own frame, if the bar has drawn it.
        frame: QWidget | None = frames[place] if place < len(frames) else None
        tab_span: tuple[int, int] | None = (
            None if frame is None else (left_of(top, frame), frame.width())
        )

        # Its region, shown or not.
        region: QWidget | None = region_of(top, tab)
        region_span: tuple[int, int] | None = (
            None
            if region is None or region.isHidden()
            else (left_of(top, region), region.width())
        )

        # How far its content is scrolled sideways.
        scroller: QScrollArea | None = (
            None if region is None else region.findChild(QScrollArea)
        )
        scrolled: int = (
            0 if scroller is None else scroller.horizontalScrollBar().value()
        )
        measured.append(
            {
                "node": tab.node,
                "eye": tab.eye,
                "least": (
                    top.tab_bar.least_width(place) if frame is not None else 0
                ),
                "tab": tab_span,
                "region": region_span,
                "scrolled": scrolled,
            }
        )
    return measured


# Function `problems()`:
def problems(top: Window) -> list[str]:
    """Say where the window's tabs and views break the rules (`T.g~6`
    #g42): tabs in order without overlapping, each at least its least
    width; an open tab over its view, inside it, its edges lined up
    with it but where a closed neighbour's tab hangs over the view
    (`placed()`); a closed tab with no view.

    Arguments:
    * `top` (`Window`): The window.

    Returns:
    * (`list[str]`): Each problem, empty when there is none.
    """
    found: list[str] = []
    measured: list[dict[str, object]] = measure(top)
    eyes: list[bool] = [tab.eye for tab in top.tab_holder.tabs]
    last_tab: int = -(10**9)
    last_region: int = -(10**9)
    place: int
    item: dict[str, object]
    for place, item in enumerate(measured):
        tab: object = item["tab"]
        region: object = item["region"]
        least: object = item["least"]
        if not isinstance(tab, tuple) or not isinstance(least, int):
            found.append(f"{item['node']}: no tab drawn")
            continue
        if tab[0] < last_tab:
            found.append(f"{item['node']}: tab at {tab[0]} overlaps")
        if tab[1] < least:
            found.append(f"{item['node']}: tab {tab[1]} under {least}")
        last_tab = tab[0] + tab[1]
        if not eyes[place]:
            if region is not None:
                found.append(f"{item['node']}: closed, but a view shows")
            continue
        if not isinstance(region, tuple):
            found.append(f"{item['node']}: open, but no view shows")
            continue
        if region[0] < last_region:
            found.append(f"{item['node']}: view at {region[0]} overlaps")
        last_region = region[0] + region[1]
        trouble: str = placed(
            tab,
            region,
            given_left=place > 0 and not eyes[place - 1],
            given_right=place + 1 < len(eyes) and not eyes[place + 1],
        )
        if trouble:
            found.append(f"{item['node']}: {trouble}")
    return found


# Function `placed()`:
def placed(
    tab: tuple[int, int],
    region: tuple[int, int],
    *,
    given_left: bool,
    given_right: bool,
) -> str:
    """Say how an open tab is not over its view (#b58, `T.g~6` #g42):
    inside it, edges lined up but where a closed neighbour's tab hangs
    over it; the view never narrower than its tab (#c36).

    Arguments:
    * `tab` (`tuple[int, int]`): The tab's left edge and width.
    * `region` (`tuple[int, int]`): Its view's left edge and width.
    * `given_left` (`bool`): Whether the tab on its left is closed,
      hanging over its view.
    * `given_right` (`bool`): Likewise on its right.

    Returns:
    * (`str`): What is wrong, or "".
    """
    tab_end: int = tab[0] + tab[1]
    region_end: int = region[0] + region[1]
    good: bool = (
        region[0] <= tab[0]
        and tab_end <= region_end
        and (tab[0] == region[0] or given_left)
        and (tab_end == region_end or given_right)
    )
    return (
        ""
        if good
        else (
            f"tab at {tab[0]} width {tab[1]}, "
            f"view at {region[0]} width {region[1]}"
        )
    )
