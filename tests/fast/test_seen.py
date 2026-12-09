"""Tests for `overlay_tree_gui.seen`: New and Changed since seen."""

import datetime
import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui.formats import CURRENT
from overlay_tree_gui.seen import Fresh, Seen, seen_path


class SeenTest(unittest.TestCase):
    """A baseline, then New, Changed, and looking."""

    def test_new_changed_and_kept(self) -> None:
        """The first look is the baseline; later arrivals are New,
        edits Changed; looking clears them; the record is kept."""
        with tempfile.TemporaryDirectory() as scratch:
            shop: Path = Path(scratch) / "shop"
            shop.mkdir()
            old: Path = shop / "old.toml"
            old.write_text("a = 1\n")
            file: Path = seen_path(shop, Path(scratch) / "seen")
            seen: Seen = Seen(shop, file)
            self.assertTrue(seen.baseline)
            seen.look([old])
            self.assertEqual(seen.fresh(old), Fresh.SEEN)

            # A new file, an edit; read back from the file.
            new: Path = shop / "new.toml"
            new.write_text("b = 2\n")
            old.write_text("a = 3\n")
            again: Seen = Seen(shop, file)
            self.assertFalse(again.baseline)
            self.assertEqual(again.fresh(new), Fresh.NEW)
            self.assertEqual(again.fresh(old), Fresh.CHANGED)
            self.assertTrue(again.look([new, old]))
            self.assertEqual(again.fresh(new), Fresh.SEEN)

            # Hidden, kept, and shown again (#G7).
            again.set_hidden(new, True)
            self.assertTrue(Seen(shop, file).is_hidden(new))
            again.set_hidden(new, False)
            self.assertFalse(Seen(shop, file).is_hidden(new))

    def test_one_file_for_every_shop(self) -> None:
        """Each shop is a table of one `_seen.toml`, its files' hashes
        with when they were seen; a newer N is not read (#g06a)."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            file: Path = seen_path(top, top / "notes")
            self.assertEqual(file.name, "_seen.toml")
            pages: list[Path] = []
            for name in ("library", "friend"):
                (top / name).mkdir()
                page: Path = top / name / "a.toml"
                page.write_text(name)
                Seen(top / name, file).look([page])
                pages.append(page)
            text: str = file.read_text(encoding="utf-8")
            self.assertIn('[layers."library".files]', text)
            self.assertIn('[layers."friend".files]', text)
            library: Seen = Seen(top / "library", file)
            self.assertEqual(library.fresh(pages[0]), Fresh.SEEN)
            when: datetime.datetime = library.times["a.toml"]
            self.assertIsNotNone(when.tzinfo)
            self.assertEqual(
                Seen(top / "friend", file).fresh(pages[1]), Fresh.SEEN
            )
            file.write_text(
                text.replace(f'format = "{CURRENT}"', 'format = "2.0"')
            )
            self.assertTrue(Seen(top / "library", file).baseline)


if __name__ == "__main__":
    unittest.main()
