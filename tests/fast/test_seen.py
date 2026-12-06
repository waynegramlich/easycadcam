"""Tests for `scraftcam.program.seen`: New and Changed since seen."""

import tempfile
import unittest
from pathlib import Path

from scraftcam.program.seen import Fresh, Seen, seen_path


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


if __name__ == "__main__":
    unittest.main()
