"""The GUI writes the issues layers at each reload (`T.d~8` #S3).

Run alone with `python3 -m unittest tests.qt.test_issue_layers`.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

from scraftcam.program import page_locks
from scraftcam.program.gui.app import App
from scraftcam.program.notes import read_notes
from scraftcam.program.page_copies import copies_home
from scraftcam.program.shops import EXAMPLE_SHOP


class IssueLayersTest(unittest.TestCase):
    """One's own shop checked at every reload, the issues written."""

    def test_written_at_reload(self) -> None:
        """A backup file in one's own shop is an Other issue on its
        directory's page, and goes when the file does; the package's
        issues name their layer."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            shop: Path = top / "scraftcam" / "shops" / "garage"
            shutil.copytree(EXAMPLE_SHOP, shop)
            model: App = App(shop / "shop.toml", None)
            model.settings = top / ".scraftcam" / "settings.toml"
            home: Path = copies_home(model.settings)
            (shop / "tools" / "notes.md~").write_text("x", encoding="utf-8")
            model.reload_tree()
            # Each shop's under its layer's name (`T.d~8` #j52, #j53).
            page: Path = home / "issues/other/garage/tools/README.md"
            texts: list[str] = [note.text for note in read_notes(page)]
            self.assertIn("`notes.md~`: An editor's backup file.", texts)
            # A missing page is Internal, not Other (`T.d~8` #j51); the
            # example shop's apart from the garage's (#j52).
            hss: str = "tools/materials/hss/README.md"
            self.assertEqual(
                [
                    note.text
                    for note in read_notes(home / "internal/garage" / hss)
                ],
                ["No page: `README.md` is missing."],
            )
            self.assertEqual(
                [
                    note.text
                    for note in read_notes(
                        home / "internal/example_shop" / hss
                    )
                ],
                ["In example_shop: No page: `README.md` is missing."],
            )

            (shop / "tools" / "notes.md~").unlink()
            model.reload_tree()
            texts = [note.text for note in read_notes(page)]
            self.assertNotIn("`notes.md~`: An editor's backup file.", texts)

            # The issues' pages are read only: [Edit] greyed, saying
            # why (`T.d~8` #j46); one's own shop's are not.
            self.addCleanup(page_locks.LOCKED_TREES.clear)
            self.assertIn("checker", page_locks.page_lock(page))
            self.assertEqual(page_locks.page_lock(shop / "README.md"), "")

    def test_no_settings_no_issues(self) -> None:
        """A test's App with no settings checks nothing."""
        model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        model.reload_tree()
        self.assertIsNone(model.checker)


if __name__ == "__main__":
    unittest.main()
