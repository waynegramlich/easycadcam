"""Tests for `layeredtree.dir_order`: a directory's order (#c69)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import dir_order
from layeredtree.overrides import override


class OrderTest(unittest.TestCase):
    """Named first, then directories, then files, alphabetical."""

    @override
    def setUp(self) -> None:
        """Make a scratch directory, removed after each test."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def make(self, *names: str) -> None:
        """Make files, and directories for names ending `/`."""
        name: str
        for name in names:
            path: Path = self.top / name
            if name.endswith("/"):
                path.mkdir()
            else:
                path.write_text("x\n", encoding="utf-8", newline="\n")

    def names(self) -> list[str]:
        """Return the entries' names in order."""
        return [entry.name for entry in dir_order.ordered(self.top).entries]

    def test_default(self) -> None:
        """No `_order.toml`: directories first, case ignored."""
        self.make("b.md", "A.md", "c.md", "zoo/", "Guide/", "x.md~", ".#b.md")
        self.assertEqual(
            self.names(), ["Guide", "zoo", "A.md", "b.md", "c.md"]
        )
        self.assertEqual(dir_order.ordered(self.top).problems, ())

    def test_first(self) -> None:
        """Listed names first, in their order; stale ones reported."""
        self.make("a.md", "b.md", "c.md", "guide/", "tools/")
        self.make("_order.toml")
        (self.top / "_order.toml").write_text(
            'first = ["c.md", "tools", "gone.md", "c.md"]\n',
            encoding="utf-8",
            newline="\n",
        )
        self.assertEqual(
            self.names(), ["c.md", "tools", "guide", "a.md", "b.md"]
        )
        self.assertEqual(
            dir_order.ordered(self.top).problems,
            ("`c.md` listed twice", "`gone.md` is not there (stale)"),
        )

    def test_schema_order(self) -> None:
        """`SCHEMA.toml`'s `order` wins over `_order.toml`; neither
        file is an entry (`T.g~6` #S3), nor `SOURCE.toml`."""
        self.make(
            "a.md", "b.md", "c.md", "_order.toml", "SCHEMA.toml", "SOURCE.toml"
        )
        (self.top / "_order.toml").write_text(
            'first = ["c.md"]\n', encoding="utf-8", newline="\n"
        )
        (self.top / "SCHEMA.toml").write_text(
            'format = "1.0"\norder = ["b.md", "gone.md"]\n',
            encoding="utf-8",
            newline="\n",
        )
        self.assertEqual(self.names(), ["b.md", "a.md", "c.md"])
        self.assertEqual(
            dir_order.ordered(self.top).problems,
            ("`gone.md` is not there (stale)",),
        )

    def test_bad_files(self) -> None:
        """A bad `_order.toml` is reported and otherwise ignored."""
        self.make("b.md", "a.md")
        order: Path = self.top / "_order.toml"
        cases: dict[str, str] = {
            "first = [": "unreadable: ",
            'first = "a.md"\n': "`first` is not a list of names",
            'first = ["b.md"]\nlast = []\n': "unknown key `last`",
        }
        text: str
        problem: str
        for text, problem in cases.items():
            order.write_text(text, encoding="utf-8", newline="\n")
            problems: tuple[str, ...] = dir_order.ordered(self.top).problems
            self.assertTrue(problems[0].startswith(problem), problems)
        order.write_text("first = [", encoding="utf-8", newline="\n")
        self.assertEqual(self.names(), ["a.md", "b.md"])


class EditorFilesTest(unittest.TestCase):
    """An editor's lock and backup files are not pages (#a70)."""

    def test_editors_own(self) -> None:
        """Hidden files, `NAME~` and `#NAME#` are left out."""
        for name in (".#basics.md", "basics.md~", "#basics.md#"):
            self.assertTrue(dir_order.editors_own(Path(name)), name)
        self.assertFalse(dir_order.editors_own(Path("basics.md")))


if __name__ == "__main__":
    unittest.main()
