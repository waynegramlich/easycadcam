"""scraftcam's own MCP calls (`T.g~6` #j79k): opening a shop (and
the machine that waited for one), a shop's files in an older layout,
and how a tutorial in the outline editor stands.

`ScraftcamApplication.exposed_modules()` names this module, so that
`window_exposed` imports it, which registers its calls.
"""

from pathlib import Path

from overlay_tree_gui.exposed import exposed
from overlay_tree_gui.exposed.exposed import ExposedError
from overlay_tree_gui.gui import window
from overlay_tree_gui.gui.controls import MachineControl
from overlay_tree_gui.gui.narration import NarrationPanel
from overlay_tree_gui.gui.tutorial_mouse import Pointer
from overlay_tree_gui.gui.views import Panel
from overlay_tree_gui.gui.window_exposed import _model, _panel, _window

from ..item_dirs import SHOP_FILE, loose_items
from .outline_editor import OutlineEditor, OutlineView


# Function `open_shop()`:
@exposed.changes
def open_shop(shop: str, remember: bool = True) -> str:
    """Show the shop at `shop` (its directory or its `shop.toml`).

    It is remembered as the shop shown last, for the next start
    (`T.toasl~6.8` #704, #705), unless `remember` is false (a test's
    or the demo's, #718).  The first window's machine (`--program`,
    `--hmi`), waiting for a shop, then starts in it.

    Arguments:
    * `shop` (`str`): The shop's directory or its `shop.toml`.
    * `remember` (`bool`): False to leave the settings alone.

    Returns:
    * (`str`): Its `shop.toml`'s path.

    Raises:
    * `ExposedError`: If it has no `shop.toml`, or the settings can
      not be read or written.
    """
    try:
        file: Path = _model().open_shop(Path(shop), remember=remember)
    except (ValueError, OSError) as error:
        raise ExposedError(str(error)) from error

    # The machine that waited for a shop (#718).
    if window.WAITING:
        control: MachineControl | None = window.WAITING.pop()("")
        if control is not None:
            _window(0).connect_machine(control)
    return str(file)


# Function `shop_layout()`:
@exposed.reads
def shop_layout(shop: str) -> list[str]:
    """List a shop's files still in an older layout (`T.d~8` #d42):
    an item not a directory of its own, a tool not in its kind's
    `instances/`, an item's page not its `README.md`.

    Arguments:
    * `shop` (`str`): The shop's directory.

    Returns:
    * (`list[str]`): Each such file, relative to the shop; none when
      the shop is in the layout of directories
      (`python3 -m scraftcam.program.item_dirs SHOP_DIR` converts it).

    Raises:
    * `ExposedError`: If it is not a shop.
    """
    place: Path = Path(shop).expanduser()
    if not (place / SHOP_FILE).is_file():
        raise ExposedError(f"{shop}: no {SHOP_FILE}, not a shop")
    return [path.relative_to(place).as_posix() for path in loose_items(place)]


# Function `tutorial_state()`:
@exposed.reads
def tutorial_state(window_number: int = 0) -> dict[str, object]:
    """Tell how the tutorial in the current panel stands (`T.d~8`
    #d04): its steps, the drawn mouse and the pointer.

    Arguments:
    * `window_number` (`int`): The window, from 0.

    Returns:
    * (`dict[str, object]`): `title` (or a step's error); `steps`
      (each step's line); `done` (how many have run); `playing`;
      `speed` (as its tooltip says, "1× speed"); `lit` (the mouse's
      parts lit, sorted); `held` (those held); `pointer` (its tip in
      viewport pixels, `None` until a gesture); `pointer_lit`;
      `pixel_scale`; `glide_ms`.

    Raises:
    * `ExposedError`: If no tutorial shows in the current panel.
    """
    panel: Panel = _panel(window_number)
    found: list[NarrationPanel] = panel.findChildren(NarrationPanel)
    editors: list[OutlineEditor] = panel.findChildren(OutlineEditor)
    if not found or not editors:
        raise ExposedError("no tutorial shows in the current panel")
    narration: NarrationPanel = found[0]
    view: OutlineView = editors[0].view
    pointers: list[Pointer] = view.viewport().findChildren(Pointer)
    pointer: Pointer | None = pointers[0] if pointers else None
    return {
        "title": narration.title.text(),
        "steps": [
            narration.lines.item(index).text()
            for index in range(narration.lines.count())
        ],
        "done": narration.player.done,
        "playing": narration.timer.isActive(),
        "speed": narration.speed.toolTip(),
        "lit": sorted(part.value for part in narration.mouse.lit()),
        "held": sorted(part.value for part in narration.mouse.held),
        "pointer": (
            None
            if pointer is None or pointer.isHidden()
            else [pointer.x(), pointer.y()]
        ),
        "pointer_lit": pointer is not None and pointer.lit,
        "pixel_scale": view.pixel_scale,
        "glide_ms": view.glide_ms,
    }
