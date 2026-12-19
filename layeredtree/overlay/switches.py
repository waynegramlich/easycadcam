"""Layer switches (`T.d~8` #i15, #i16, #i58): one checkbox per layer,
on its top node in the tree, in the layer's colour.  Every
layer can be switched off, one's own too; the names switched off are
kept in the settings (`hidden_layers`).

No Qt here: what a switch is, its colour, and which are off.
"""

from dataclasses import dataclass, field
from pathlib import Path

# The layers switched off, by name (`notes.show_layer()` keeps them).
HIDDEN_LAYERS: set[str] = set()

# What a followed source's layer can be told (MCP's `source_action`).
UPDATE: str = "Update"
REMOVE: str = "Remove"
RENAME: str = "Rename"

# The answers to whether a shop one's shops list is followed
# (`T.was~7` #w69).
FOLLOW: str = "Follow"
DO_NOT_FOLLOW: str = "Don't follow"

# One's own notes layer's name on its switch.
MINE: str = "mine"

# The six colours other layers take in turn (`T.d~8` #h42), and the
# fixed ones: one's own notes' blue, the issues', Internal's.
LAYER_COLORS: tuple[str, ...] = (
    "#d0661c",
    "#2e9e5b",
    "#9b59b6",
    "#c0398a",
    "#1f9eab",
    "#b8860b",
)
FIXED_COLORS: dict[str, str] = {
    MINE: "#3a78e0",
    "Important": "#d03b3b",
    "Other": "#8c7a5b",
    "Internal": "#6f7f8f",
}


# Function `shown()`:
def shown(name: str) -> bool:
    """Return whether a layer is switched on.

    Arguments:
    * `name` (`str`): The layer's name.

    Returns:
    * (`bool`): True unless it is switched off.
    """
    return name not in HIDDEN_LAYERS


# Function `color_of()`:
def color_of(name: str, place: int) -> str:
    """Return a layer's colour: its fixed one, else the palette's by
    its place among the layers that take one in turn.

    Arguments:
    * `name` (`str`): The layer's name.
    * `place` (`int`): Its place among those layers, from 0.

    Returns:
    * (`str`): `#rrggbb`.
    """
    return FIXED_COLORS.get(name, LAYER_COLORS[place % len(LAYER_COLORS)])


# Class `Switch`:
@dataclass(frozen=True, slots=True)
class Switch:
    """One layer's switch, as the row shows it.

    Constructor:
    * `Switch(name, flavor, root, color, url)`

    Attributes:
    * `name` (`str`): The layer's name, the box's words.
    * `flavor` (`str`): Its source's flavor (`layers.Flavor`, or
      the application's).
    * `root` (`Path`): The layer's directory.
    * `color` (`str`): Its colour, `#rrggbb`.
    * `url` (`str`): Where a followed source comes from (its ▾ offers
      Update and Remove); `""` for one that is not followed.
    """

    # Constructor arguments:
    name: str = field(init=True)
    flavor: str = field(init=True)
    root: Path = field(init=True)
    color: str = field(init=True)
    url: str = field(init=True)
