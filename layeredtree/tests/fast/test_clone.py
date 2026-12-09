"""A clone's `.clone.toml` and where its state goes (`T.g~6` #m25)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import clone


class CloneTest(unittest.TestCase):
    """`clone.read()` and `clone.state_directory()`."""

    def test_no_file(self) -> None:
        """No file: no clone, the state in the cache."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            self.assertIsNone(clone.read(top))
            cache: Path = top / ".cache"
            self.assertEqual(clone.state_directory(top, cache), cache)

    def test_file(self) -> None:
        """A file: its side and port; the state in the clone."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / clone.CLONE_FILE).write_text(
                'side = "easycadcam"\nport = 8767\nstate = ".state"\n',
                encoding="utf-8",
            )
            self.assertEqual(
                clone.read(top), clone.Clone("easycadcam", 8767, ".state")
            )
            self.assertEqual(
                clone.state_directory(top, top / ".cache"), top / ".state"
            )

    def test_bad(self) -> None:
        """A bad file says what is wrong."""
        cases: dict[str, type[Exception]] = {
            "side = 3\nport = 1\n": TypeError,
            'side = "a"\nport = "x"\n': TypeError,
            'side = "a b"\nport = 1\n': ValueError,
            'side = "a"\nport = 70000\n': ValueError,
            'side = "a"\nport = 1\nstate = "/abs"\n': ValueError,
            "side = [\n": ValueError,
        }
        text: str
        error: type[Exception]
        for text, error in cases.items():
            with self.subTest(text=text), tempfile.TemporaryDirectory() as t:
                (Path(t) / clone.CLONE_FILE).write_text(text, encoding="utf-8")
                with self.assertRaises(error):
                    clone.read(Path(t))


if __name__ == "__main__":
    unittest.main()
