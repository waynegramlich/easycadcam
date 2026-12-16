"""Tests of `layeredtree.layers`: the union of layers (`T.d~8`)."""


# Its set-up is also in `layeredtree`'s `test_layers`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import unittest

import layeredtree
from layeredtree.layers import (
    Layer,
    package_layers,
)

from easycadcam.program import places


class UnionTest(unittest.TestCase):
    """The union by relative path, the first layer first (#h27, #h63)."""

    def test_package(self) -> None:
        """The package ships four read only layers: its Guide, the
        GUI's (`T.g~6` #S8), the example shop, its notes."""
        layers: list[Layer] = package_layers()
        self.assertEqual(
            [layer.root for layer in layers],
            [
                places.GUIDE,
                layeredtree.GUIDE,
                places.EXAMPLE_SHOP,
                places.EXAMPLE_NOTES,
            ],
        )
        self.assertFalse(any(layer.writable for layer in layers))
        self.assertTrue(all(layer.root.is_dir() for layer in layers))


if __name__ == "__main__":
    unittest.main()
