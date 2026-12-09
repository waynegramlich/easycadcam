"""`format = "N.M"` in `_order.toml` and `_copies.toml` (`T.d~8`)."""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui.copies import (
    COPIES,
    ORIGIN_FIELDS,
    Origin,
    copies_text,
    origins,
)
from overlay_tree_gui.dir_order import first_names
from overlay_tree_gui.formats import CURRENT


class OrderFormatTest(unittest.TestCase):
    """A directory's `_order.toml` is read by its format."""

    def test_formats(self) -> None:
        """Ours and a newer M are read; another N is refused."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            order: Path = top / "_order.toml"
            for shown, names in (
                ("", ["b"]),
                ('format = "1.0"\n', ["b"]),
                ('format = "1.5"\n', ["b"]),
                ('format = "2.0"\n', []),
            ):
                with self.subTest(shown=shown):
                    order.write_text(f'{shown}first = ["b"]\n')
                    found: list[str]
                    problems: list[str]
                    found, problems = first_names(top)
                    self.assertEqual(found, names)
                    self.assertEqual(bool(problems), not names)


class CopiesFormatTest(unittest.TestCase):
    """A shop's `_copies.toml` says its format, and is read by it."""

    def test_formats(self) -> None:
        """Written with ours; another N is not read."""
        origin: Origin = Origin(*[f"x{n}" for n in range(len(ORIGIN_FIELDS))])
        text: str = copies_text({origin.path: origin})
        self.assertIn(f'format = "{CURRENT}"\n', text)
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / COPIES).write_text(text)
            self.assertEqual(origins(top), {origin.path: origin})
            (top / COPIES).write_text(
                text.replace(f'format = "{CURRENT}"', 'format = "2.0"')
            )
            self.assertEqual(origins(top), {})


if __name__ == "__main__":
    unittest.main()
