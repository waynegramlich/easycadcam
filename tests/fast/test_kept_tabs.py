"""Tests of `layeredtree/kept_tabs.py`: the drawing editors' tab order
and mode kept between runs (`T.ge~4` #q63, #q73)."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import kept_tabs
from layeredtree.overrides import override


class KeptTabsTest(unittest.TestCase):
    """Keeping and reading back, per editor kind."""

    @override
    def setUp(self) -> None:
        """Keep into a scratch file."""
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.file: Path = Path(scratch.name) / "state" / "editor_tabs.toml"
        keeping = mock.patch.object(kept_tabs, "FILE", self.file)
        keeping.start()
        self.addCleanup(keeping.stop)

    def test_nothing_kept(self) -> None:
        """With no file, nothing is kept."""
        self.assertEqual(kept_tabs.kept("diagram"), ([], ""))

    def test_kinds_apart(self) -> None:
        """Each kind keeps its own; keeping one leaves the other."""
        kept_tabs.keep("diagram", ["View", "Draw"], "Draw")
        kept_tabs.keep("mechdraw", ['Odd "name"', "Draw"], 'Odd "name"')
        kept_tabs.keep("diagram", ["Draw", "View"], "View")
        self.assertEqual(kept_tabs.kept("diagram"), (["Draw", "View"], "View"))
        self.assertEqual(
            kept_tabs.kept("mechdraw"),
            (['Odd "name"', "Draw"], 'Odd "name"'),
        )
        self.assertTrue(self.file.read_text().startswith('format = "1.0"'))

    def test_broken(self) -> None:
        """A broken file, or a broken entry, keeps nothing."""
        self.file.parent.mkdir(parents=True)
        cases: list[tuple[str, tuple[list[str], str]]] = [
            ("not = [toml", ([], "")),
            ('diagram = "flat"', ([], "")),
            ("[diagram]\norder = 3", ([], "")),
            ('[diagram]\nfocus = 7\norder = ["A"]', ([], "")),
            ('[diagram]\norder = ["A"]', (["A"], "")),
        ]
        text: str
        wanted: tuple[list[str], str]
        for text, wanted in cases:
            with self.subTest(text=text):
                self.file.write_text(text, encoding="utf-8")
                self.assertEqual(kept_tabs.kept("diagram"), wanted)

    def test_off(self) -> None:
        """With `FILE` `None` (the suites), nothing is written."""
        with mock.patch.object(kept_tabs, "FILE", None):
            kept_tabs.keep("diagram", ["A"], "A")
            self.assertEqual(kept_tabs.kept("diagram"), ([], ""))
        self.assertFalse(self.file.exists())

    def test_unwritable(self) -> None:
        """An unwritable place keeps nothing, quietly."""
        self.file.parent.parent.joinpath("state").write_text("a file")
        kept_tabs.keep("diagram", ["A"], "A")
        self.assertEqual(kept_tabs.kept("diagram"), ([], ""))


if __name__ == "__main__":
    unittest.main()
