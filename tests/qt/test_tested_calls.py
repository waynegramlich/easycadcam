"""Tests of `layeredtree.tested_calls`: the shipped list of the exposed
calls `layeredtree`'s own tests name (`T.pr~6` #u05)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import tested_calls
from tests import qt_app  # noqa: F401  # pylint: disable=unused-import

# `layeredtree`'s tests, this file among them.
TESTS: Path = Path(__file__).resolve().parents[1]


class TestedCallsTest(unittest.TestCase):
    """The list is current, and says what the audit counts."""

    def test_list_is_current(self) -> None:
        """The shipped list is the tests' now; else run `python3 -m
        layeredtree.tested_calls`."""
        self.assertEqual(
            tested_calls.TESTED_FILE.read_text(encoding="utf-8"),
            tested_calls.current(TESTS),
            "run `python3 -m layeredtree.tested_calls` at the top",
        )

    def test_named(self) -> None:
        """Called, quoted, a step or a client's `call` counts; a name
        in passing does not."""
        for text in (
            "window_exposed.tree_open(",
            "'tree_open'",
            '"tree_open"',
            "do: tree_open\n",
            "call tree_open x",
        ):
            with self.subTest(text=text):
                self.assertTrue(tested_calls.named("tree_open", text))
        for text in ("tree_open is fine", "do: tree_opened", "x.tree_open("):
            with self.subTest(text=text):
                self.assertFalse(tested_calls.named("tree_open", text))

    def test_route_table_left_out(self) -> None:
        """An audit's route table names calls without calling them."""
        with tempfile.TemporaryDirectory() as scratch:
            top: Path = Path(scratch)
            (top / "test_a.py").write_text(
                'def route(x):\n    return "only_routed"\n'
                "def missing(x):\n    pass\n"
                '"called_here"\n',
                encoding="utf-8",
            )
            (top / "notes.txt").write_text('"in_txt"\n', encoding="utf-8")
            text: str = tested_calls.tests_text([top])
        self.assertEqual(
            tested_calls.tested(
                ["m.only_routed", "m.called_here", "m.in_txt"], text
            ),
            ["m.called_here"],
        )

    def test_read(self) -> None:
        """The list read back; none without a file; a newer format
        refused."""
        with tempfile.TemporaryDirectory() as scratch:
            path: Path = Path(scratch) / "calls.toml"
            self.assertEqual(tested_calls.read(path), frozenset())
            path.write_text(
                tested_calls.toml_text(["b.y", "a.x"]), encoding="utf-8"
            )
            self.assertEqual(tested_calls.read(path), {"a.x", "b.y"})
            text: str = path.read_text(encoding="utf-8")
            self.assertLess(text.index('"a.x"'), text.index('"b.y"'))
            path.write_text('format = "2.0"\ncalls = []\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                tested_calls.read(path)


if __name__ == "__main__":
    unittest.main()
