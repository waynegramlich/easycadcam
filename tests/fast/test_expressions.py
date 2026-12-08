"""Tests for `overlay_tree_gui.expressions`: a view rule's `where`
(`T.g~6` #S8, #k29)."""

import ast
import unittest

from overlay_tree_gui import expressions

# An end mill's values, as its file holds them.
MILL: dict[str, object] = {
    "kind": "end_mill",
    "D": "1/4 in",
    "flutes": 2,
    "end": "square",
    "center_cutting": True,
    "holder": ["r8", "1/4 in"],
}


def inches(text: str) -> float | None:
    """Read "N in" or "N/M in" as millimetres, as a stand-in for the
    application's quantities.

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`float | None`): Millimetres, or `None` when it is not one.
    """
    number: str
    unit: str
    number, _, unit = text.partition(" ")
    if unit != "in":
        return None
    top: str
    bottom: str
    top, _, bottom = number.partition("/")
    try:
        return float(top) / float(bottom or 1) * 25.4
    except ValueError:
        return None


def holds(text: str) -> bool:
    """Return whether `MILL` meets an expression.

    Arguments:
    * `text` (`str`): The expression.

    Returns:
    * (`bool`): Whether it does.
    """
    tree: ast.expr = expressions.parse(text)
    return expressions.evaluate(tree, MILL, inches)


class EvaluateTest(unittest.TestCase):
    """Expressions over an end mill's values."""

    def test_table(self) -> None:
        """Each expression's result."""
        cases: dict[str, bool] = {
            "kind == 'end_mill'": True,
            "kind != 'end_mill'": False,
            "D < '3/8 in'": True,
            "D <= '1/4 in'": True,
            "D > '1/4 in'": False,
            "D == '0.25 in'": True,  # As quantities.
            "'1/8 in' < D < '1/2 in'": True,
            "'1/8 in' < D < '3/16 in'": False,
            "flutes >= 2 and end == 'square'": True,
            "flutes > 2 or end == 'ball'": False,
            "not flutes > 2": True,
            "center_cutting == true": True,
            "center_cutting": True,
            "end in ['square', 'ball']": True,
            "end not in ('square',)": False,
            "coating == 'TiN'": False,  # Missing: false.
            "coating != 'TiN'": False,
            "not coating == 'TiN'": True,
            "D < 3": False,  # A quantity and a number: no order.
            "flutes == '2'": False,
            "end < 'z'": True,  # Texts in their order.
        }
        text: str
        expected: bool
        for text, expected in cases.items():
            with self.subTest(text):
                self.assertIs(holds(text), expected)

    def test_refused(self) -> None:
        """Anything but reading is refused, saying what."""
        cases: dict[str, str] = {
            "open('x')": "Call",
            "D.upper() == 'X'": "Call",
            "flutes + 1 > 2": "BinOp",
            "holder[0] == 'r8'": "Subscript",
            "-flutes < 0": "only `not`",
            "kind ==": "where",
            "x := 1": "where",
            "None == kind": "None",
        }
        text: str
        expected: str
        for text, expected in cases.items():
            with self.subTest(text), self.assertRaises(ValueError) as raised:
                expressions.parse(text)
            self.assertIn(expected, str(raised.exception))


if __name__ == "__main__":
    unittest.main()
