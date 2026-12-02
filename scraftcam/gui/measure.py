"""Measure where a window's tabs and their regions are, and say where
they disagree (`T.g~6` #b93).

Each tab should span the top of its own region (its open pane, or its
closed strip), edges lined up (#b58, #b66, #b70); the tree's tab,
wider than its squeezed region, is centred over it (#b89).  The
measurements are in the window's own pixels, left to right.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..packages import require
from ..tabs import TREE, Tab

if TYPE_CHECKING:
    from .window import Window

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtWidgets import QScrollArea, QWidget  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


# Function `region_of()`:
def region_of(top: Window, tab: Tab) -> QWidget | None:
    """Return a tab's region, as `Window.line_up_tabs()` finds it.

    Arguments:
    * `top` (`Window`): The window.
    * `tab` (`Tab`): One of its tabs.

    Returns:
    * (`QWidget | None`): Its open pane, or its strip when its eye is
      closed; `None` when it has none.
    """
    if not tab.eye:
        return top.strips.get(tab.node)
    if tab.is_tree():
        return top.tree_pane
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
    return widget.mapTo(top, QPoint(0, 0)).x()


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
    """Say where the window's tabs and regions disagree.

    Arguments:
    * `top` (`Window`): The window.

    Returns:
    * (`list[str]`): Each disagreement, empty when there is none.
    """
    found: list[str] = []
    measured: list[dict[str, object]] = measure(top)
    last_tab: int = -(10**9)
    last_region: int = -(10**9)

    # The tree's place when its region is narrower than its tab.
    squeezed: int = next(
        (
            place
            for place, item in enumerate(measured)
            if item["node"] == TREE
            and isinstance(item["region"], tuple)
            and isinstance(item["least"], int)
            and item["region"][1] < item["least"]
        ),
        -2,
    )
    place: int
    item: dict[str, object]
    for place, item in enumerate(measured):
        tab: object = item["tab"]
        region: object = item["region"]
        if not isinstance(tab, tuple) or not isinstance(region, tuple):
            found.append(f"{item['node']}: no tab drawn or no region shown")
            continue

        # In order: no tab or region overlaps the one before it.
        if tab[0] < last_tab:
            found.append(f"{item['node']}: tab at {tab[0]} overlaps")
        if region[0] < last_region:
            found.append(f"{item['node']}: region at {region[0]} overlaps")
        last_tab = tab[0] + tab[1]
        last_region = region[0] + region[1]

        # Over its region, as its width allows.
        trouble: str = misplaced(
            tab,
            region,
            item["least"] if isinstance(item["least"], int) else 0,
            beside_squeezed=abs(place - squeezed) == 1,
        )
        if trouble:
            found.append(f"{item['node']}: {trouble}")
    return found


# Function `misplaced()`:
def misplaced(
    tab: tuple[int, int],
    region: tuple[int, int],
    least: int,
    *,
    beside_squeezed: bool,
) -> str:
    """Say how a tab is not where its region puts it.

    Arguments:
    * `tab` (`tuple[int, int]`): The tab's left edge and width.
    * `region` (`tuple[int, int]`): Its region's left edge and width.
    * `least` (`int`): The tab's least width.
    * `beside_squeezed` (`bool`): Whether the tab is beside the
      tree, squeezed or closed narrower than its own tab.

    Returns:
    * (`str`): What is wrong, or "".
    """
    tab_end: int = tab[0] + tab[1]
    region_end: int = region[0] + region[1]

    # Wide enough: the tab exactly over its region, or, beside a
    # squeezed tree, within it, moved aside (#b89).
    if region[1] >= least:
        within: bool = region[0] <= tab[0] and tab_end <= region_end
        if tab == region or (within and beside_squeezed):
            return ""
        return (
            f"tab at {tab[0]} width {tab[1]}, "
            f"region at {region[0]} width {region[1]}"
        )

    # Squeezed: the region lies within the tab (#b89).
    if tab[0] <= region[0] and region_end <= tab_end:
        return ""
    return (
        f"squeezed region at {region[0]} width {region[1]} is outside "
        f"its tab at {tab[0]} width {tab[1]}"
    )
