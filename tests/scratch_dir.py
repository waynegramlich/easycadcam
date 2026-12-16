"""A test case with a scratch directory of files (`T.t~5` #S7, as
`easycadcam`'s own: the two sides' tests can not import each other)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.overrides import override


class ScratchDirTest(unittest.TestCase):
    """A test case with a scratch directory, removed after each test.

    Attributes:
    * `top` (`Path`): The scratch directory.
    """

    @override
    def setUp(self) -> None:
        """Make the scratch directory."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)

    def write(self, name: str, text: str) -> Path:
        """Write a scratch file, its directories made as needed.

        Arguments:
        * `name` (`str`): Its path in the scratch directory.
        * `text` (`str`): Its text.

        Returns:
        * (`Path`): Its path.
        """
        target: Path = self.top / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        return target
