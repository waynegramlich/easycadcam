"""Measure where a window's tabs and their regions are, and say where
they disagree (`T.g~6` #b93).

Each tab should span the top of its own region (its open pane, or its
closed strip), edges lined up (#b58, #b66, #b70); the tree's tab,
wider than its squeezed region, is centred over it (#b89).  The
measurements are in the window's own pixels, left to right.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, assert_never

from ..packages import require
from ..tabs import Shape, Tab, shapes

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
    """Say where the window's tabs and regions break the rules: tabs
    and regions in order without overlapping, and each tab where its
    shape puts it (`placed()`).

    Arguments:
    * `top` (`Window`): The window.

    Returns:
    * (`list[str]`): Each problem, empty when there is none.
    """
    found: list[str] = []
    measured: list[dict[str, object]] = measure(top)
    found_shapes: list[Shape] = shapes(
        [tab.eye for tab in top.tab_holder.tabs]
    )
    spans: list[tuple[tuple[int, int], tuple[int, int], int] | None] = []
    item: dict[str, object]
    for item in measured:
        tab: object = item["tab"]
        region: object = item["region"]
        least: object = item["least"]
        if (
            isinstance(tab, tuple)
            and isinstance(region, tuple)
            and isinstance(least, int)
        ):
            spans.append((tab, region, least))
        else:
            spans.append(None)
            found.append(f"{item['node']}: no tab drawn or no region shown")

    # Hard: a tab reaching past its region, which others give way to.
    hard: list[bool] = [
        span is not None
        and (
            span[0][0] < span[1][0]
            or span[0][0] + span[0][1] > span[1][0] + span[1][1]
        )
        for span in spans
    ]
    last_tab: int = -(10**9)
    last_region: int = -(10**9)
    place: int
    for place, item in enumerate(measured):
        span: tuple[tuple[int, int], tuple[int, int], int] | None = spans[
            place
        ]
        if span is None:
            continue
        if span[0][0] < last_tab:
            found.append(f"{item['node']}: tab at {span[0][0]} overlaps")
        if span[1][0] < last_region:
            found.append(f"{item['node']}: region at {span[1][0]} overlaps")
        last_tab = span[0][0] + span[0][1]
        last_region = span[1][0] + span[1][1]
        trouble: str = placed(
            span,
            found_shapes[place],
            given_left=place > 0 and hard[place - 1],
            given_right=place + 1 < len(hard) and hard[place + 1],
        )
        if trouble:
            found.append(f"{item['node']}: {trouble}")
    return found


# Function `placed()`:
def placed(
    span: tuple[tuple[int, int], tuple[int, int], int],
    shape: Shape,
    *,
    given_left: bool,
    given_right: bool,
) -> str:
    """Say how a tab is not where its shape puts it (#c06, #c07): a
    stripe at its tab's left, centre or right; a block exactly under
    it; an open view under its tab, edges lined up but where a
    neighbour's tab hangs over it; the squeezed tree's sliver at
    least partly under its tab (#b89, #c08).

    Arguments:
    * `span` (`tuple[...]`): The tab's (left, width), its region's
      (left, width), and the tab's least width.
    * `shape` (`Shape`): What should sit under it.
    * `given_left` (`bool`): Whether the tab on its left hangs over
      its region.
    * `given_right` (`bool`): Likewise on its right.

    Returns:
    * (`str`): What is wrong, or "".
    """
    tab: tuple[int, int] = span[0]
    region: tuple[int, int] = span[1]
    least: int = span[2]
    tab_end: int = tab[0] + tab[1]
    region_end: int = region[0] + region[1]
    said: str = (
        f"{shape} tab at {tab[0]} width {tab[1]}, "
        f"region at {region[0]} width {region[1]}"
    )
    good: bool
    match shape:
        case Shape.LEFT:
            good = region[0] == tab[0] and region_end <= tab_end
        case Shape.RIGHT:
            good = region_end == tab_end and tab[0] <= region[0]
        case Shape.CENTRE:
            good = abs((region[0] + region_end) - (tab[0] + tab_end)) <= 1
        case Shape.BLOCK:
            good = tab == region
        case Shape.OPEN if tab[0] < region[0] or tab_end > region_end:
            good = tab[0] < region_end and region[0] < tab_end
        case Shape.OPEN:
            good = (
                tab[1] >= least
                and (tab[0] == region[0] or given_left)
                and (tab_end == region_end or given_right)
                and region[0] <= tab[0]
                and tab_end <= region_end
            )
        case _:
            assert_never(shape)
    return "" if good else said
