"""A test case with a scratch directory of files, for the document
tests (`T.d~8`)."""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui.overrides import override


class ScratchDirTest(unittest.TestCase):
    """A test case with a scratch directory, removed after each test.

    Attributes:
    * `top` (`Path`):
      The scratch directory.
    """

    @override
    def setUp(self) -> None:
        """Make the scratch directory."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def write(self, name: str, text: str) -> Path:
        """Write a scratch file, making its directories.

        Arguments:
        * `name` (`str`):
          Its path in the scratch directory.
        * `text` (`str`):
          Its text.

        Returns:
        * (`Path`): its path.
        """
        path: Path = self.top / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path
