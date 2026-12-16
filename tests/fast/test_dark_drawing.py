"""A diagram's dark drawing (`T.ge~4` #s33, #s35)."""

import colorsys
import unittest
from pathlib import Path

from layeredtree.drawing import diagram_file, diagram_svg
from layeredtree.drawing.diagram_file import Diagram
from layeredtree.drawing.looks import Label


# Function `lightness()`:
def lightness(color: str) -> float:
    """Return a `#rrggbb` colour's lightness, 0 to 1.

    Arguments:
    * `color` (`str`): The colour.

    Returns:
    * (`float`): Its lightness.
    """
    channels: list[float] = [
        int(color[at : at + 2], 16) / 255.0 for at in (1, 3, 5)
    ]
    return colorsys.rgb_to_hls(*channels)[1]


class DarkColorTest(unittest.TestCase):
    """`dark_color()`: the hue kept, the lightness turned around."""

    def test_black_and_white(self) -> None:
        """Black ink becomes near white; white near the dark paper."""
        self.assertAlmostEqual(
            lightness(diagram_svg.dark_color("#000000")), 0.92, places=2
        )
        self.assertAlmostEqual(
            lightness(diagram_svg.dark_color("#ffffff")), 0.12, places=2
        )

    def test_pale_fill_deepens(self) -> None:
        """A pale fill becomes a deep one of the same hue."""
        pale: str = "#dce8ff"
        dark: str = diagram_svg.dark_color(pale)
        self.assertLess(lightness(dark), 0.2)
        hue_before: float = colorsys.rgb_to_hls(
            *(int(pale[at : at + 2], 16) / 255.0 for at in (1, 3, 5))
        )[0]
        hue_after: float = colorsys.rgb_to_hls(
            *(int(dark[at : at + 2], 16) / 255.0 for at in (1, 3, 5))
        )[0]
        self.assertAlmostEqual(hue_before, hue_after, places=2)

    def test_kept(self) -> None:
        """No colour, a name, or nonsense: kept as it is."""
        for color in ("", "red", "#12345", "#gggggg"):
            self.assertEqual(diagram_svg.dark_color(color), color)


class DarkSvgTest(unittest.TestCase):
    """`diagram_svg(dark=True)`: the same marks on the dark paper."""

    def test_paper_and_ink(self) -> None:
        """The light drawing on white, black ink; the dark one on the
        dark paper, its ink turned light, the same shape."""
        diagram: Diagram = Diagram(labels=[Label("Hi", (0.0, 0.0))])
        light: str = diagram_svg.diagram_svg(diagram)
        dark: str = diagram_svg.diagram_svg(diagram, dark=True)
        self.assertIn('fill="white"', light)
        self.assertIn(f'fill="{diagram_svg.DARK_PAPER}"', dark)
        self.assertIn('stroke="#000000"', light)
        self.assertNotIn('stroke="#000000"', dark)
        self.assertIn(f'stroke="{diagram_svg.dark_color("#000000")}"', dark)
        self.assertEqual(light.count("<path"), dark.count("<path"))


class DarkPathTest(unittest.TestCase):
    """`dark_drawing_path()`: beside the light drawing."""

    def test_beside(self) -> None:
        """`_diagrams/a.diagram.toml` draws `a.svg` and `a.dark.svg`."""
        source: Path = Path("/n/_diagrams/a.diagram.toml")
        self.assertEqual(
            diagram_file.dark_drawing_path(source), Path("/n/a.dark.svg")
        )


if __name__ == "__main__":
    unittest.main()
