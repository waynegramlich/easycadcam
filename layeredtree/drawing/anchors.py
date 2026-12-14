"""What a thing in a drawing (a label, an arrow's end) is bound to
(`T.ge~4` #q92, #q96): a corner, an edge, a shape, or nothing; and
how a file says it.  No Qt and nothing of the drawing's, so that the
file reader and `bindings.py` both use it.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import assert_never

# The words that start an anchor's text, never a shape's name.
KEYWORDS: tuple[str, ...] = ("corner", "edge")


# Class `BindingError`:
class BindingError(ValueError):
    """An anchor's text that can not be read."""


# Class `Place`:
class Place(StrEnum):
    """What kind of place an anchor is."""

    NONE = "none"
    CORNER = "corner"
    EDGE = "edge"
    SHAPE = "shape"


# Class `Anchor`:
@dataclass(frozen=True, slots=True)
class Anchor:
    """What a thing is bound to.

    Attributes:
    * `place` (`Place`): What kind of place.
    * `name` (`str`): The corner's (an edge's first corner's) or the
      shape's name; "" for none.
    * `to` (`str`): An edge's other corner's name.
    * `along` (`float`): How far along an edge, 0 at `name`, 1 at
      `to`.

    Constructor:
    * `Anchor(place, name, to, along)`
    """

    # Constructor arguments:
    place: Place = field(init=True, default=Place.NONE)
    name: str = field(init=True, default="")
    to: str = field(init=True, default="")
    along: float = field(init=True, default=0.0)

    # Method `Anchor.text()`:
    def text(self) -> str:
        """Return the anchor as a file says it: "" for none, a shape's
        bare name (as `inside`, `start_on` and `end_on` always were),
        `corner NAME`, or `edge NAME TO ALONG`.

        Returns:
        * (`str`): The text.
        """
        match self.place:
            case Place.NONE:
                return ""
            case Place.SHAPE:
                return self.name
            case Place.CORNER:
                return f"corner {self.name}"
            case Place.EDGE:
                return f"edge {self.name} {self.to} {self.along:g}"
            case _:
                assert_never(self.place)

    # Method `Anchor.parse()`:
    @staticmethod
    def parse(text: str) -> "Anchor":
        """Read an anchor as `text()` writes it.

        Arguments:
        * `text` (`str`): The text.

        Returns:
        * (`Anchor`): The anchor.

        Raises:
        * `BindingError`: When it can not be read.
        """
        words: list[str] = text.split()
        if not words:
            return Anchor()
        if len(words) == 1 and words[0] not in KEYWORDS:
            return Anchor(Place.SHAPE, words[0])
        if words[0] == "corner" and len(words) == 2:
            return Anchor(Place.CORNER, words[1])
        if words[0] == "edge" and len(words) == 4:
            try:
                along: float = float(words[3])
            except ValueError as error:
                raise BindingError(f"Not a fraction: {text!r}.") from error
            if 0.0 <= along <= 1.0:
                return Anchor(Place.EDGE, words[1], words[2], along)
        raise BindingError(f"Not an anchor: {text!r}.")
