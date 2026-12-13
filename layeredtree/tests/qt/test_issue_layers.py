"""The GUI writes the issues layers at each reload (`T.d~8` #S3).

Run alone with `python3 -m unittest layeredtree.tests.qt.test_issue_layers`.
"""

import unittest

from layeredtree.example import TREE
from layeredtree.gui.app import App


class IssueLayersTest(unittest.TestCase):
    """One's own shop checked at every reload, the issues written."""

    def test_no_settings_no_issues(self) -> None:
        """A test's App with no settings checks nothing."""
        model: App = App(TREE / "tree.toml", None)
        model.reload_tree()
        self.assertIsNone(model.checker)


if __name__ == "__main__":
    unittest.main()
