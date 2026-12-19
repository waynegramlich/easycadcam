"""Tests of `layeredtree.layers`: names, and what a source's
`SOURCE.toml` says (`T.d~8`, `T.was~7`)."""

import tempfile
import unittest
from pathlib import Path, PurePosixPath

from layeredtree import formats
from layeredtree.layers import (
    OLD_SOURCE_FILE,
    SOURCE_FILE,
    Flavor,
    Layer,
    Mode,
    SourceFile,
    SourceFileError,
    flavor_of,
    incompatible,
    name_problem,
    path_problem,
    read_source_file,
    source_file_text,
    stricter,
)
from layeredtree.neighbor_links import Published
from layeredtree.overrides import override


class NameTest(unittest.TestCase):
    """Windows' rules for names and paths (#h41, #h47)."""

    def test_names(self) -> None:
        """Bad characters, reserved names, trailing space or dot."""
        for good in ("Drill", "15_64 in drill", "a.b", "conveyor", "lpt"):
            with self.subTest(good=good):
                self.assertEqual(name_problem(good), "")
        for bad in (
            "",
            "a:b",
            'a"b',
            "a?",
            "a*",
            "a|b",
            "a\x01",
            "CON",
            "nul.txt",
            "Com1",
            "x.",
            "x ",
        ):
            with self.subTest(bad=bad):
                self.assertNotEqual(name_problem(bad), "")
        self.assertNotEqual(path_problem(PurePosixPath("a/LPT9/b")), "")
        self.assertNotEqual(path_problem(PurePosixPath("a" * 201)), "")
        self.assertEqual(path_problem(PurePosixPath("tools/drill")), "")


class ModeTest(unittest.TestCase):
    """A workspace asks for less than its source allows (#w30)."""

    def test_stricter(self) -> None:
        """Read-only wins whichever side says it."""
        ro: Mode = Mode.READ_ONLY
        rw: Mode = Mode.READ_WRITE
        self.assertEqual(stricter(rw, rw), rw)
        self.assertEqual(stricter(rw, ro), ro)
        self.assertEqual(stricter(ro, rw), ro)
        self.assertEqual(stricter(ro, ro), ro)

    def test_layer(self) -> None:
        """A layer says whether it is notes and whether it is written."""
        notes: Layer = Layer("n", Path(), Flavor.NOTES, Mode.READ_WRITE)
        tree: Layer = Layer("t", Path(), "tree_example", Mode.READ_ONLY)
        self.assertTrue(notes.notes)
        self.assertTrue(notes.writable)
        self.assertFalse(tree.notes)
        self.assertFalse(tree.writable)


class SourceFileTest(unittest.TestCase):
    """`SOURCE.toml`, and the old `_layer.toml` (#w42, #w43, #w65)."""

    @override
    def setUp(self) -> None:
        """A scratch directory for each test."""
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.top: Path = Path(scratch.name)

    def write(self, name: str, text: str) -> None:
        """Write a file at the top."""
        (self.top / name).write_text(text, encoding="utf-8")

    def test_none(self) -> None:
        """Without either file, nothing is said."""
        self.assertIsNone(read_source_file(self.top))

    def test_round_trip(self) -> None:
        """What is written is read back, the name only when given."""
        about: SourceFile = SourceFile(
            "notes",
            formats.Format(1, 2),
            Mode.READ_ONLY,
            "Pat",
            Published("https://a.b/c", {"LT": "https://d.e/f"}),
        )
        text: str = source_file_text(about, "A comment.")
        self.assertTrue(text.startswith("# A comment.\n"))
        self.write(SOURCE_FILE, text)
        self.assertEqual(read_source_file(self.top), about)
        self.write(SOURCE_FILE, source_file_text(SourceFile("guide")))
        self.assertNotIn("name", (self.top / SOURCE_FILE).read_text())
        self.assertEqual(read_source_file(self.top), SourceFile("guide"))

    def test_defaults(self) -> None:
        """A bare flavor is read/write, `flavor_format` 1.0, no name."""
        self.write(SOURCE_FILE, 'format = "1.1"\nflavor = "guide"\n')
        self.assertEqual(
            read_source_file(self.top),
            SourceFile("guide", formats.Format(1, 0), Mode.READ_WRITE, ""),
        )

    def test_old_file(self) -> None:
        """`_layer.toml`'s `kind` is the flavor; `SOURCE.toml` wins."""
        self.write(OLD_SOURCE_FILE, 'format = "1.0"\nkind = "notes"\n')
        found: SourceFile | None = read_source_file(self.top)
        assert found is not None
        self.assertEqual(found.flavor, "notes")
        self.write(SOURCE_FILE, 'format = "1.0"\nflavor = "guide"\n')
        found = read_source_file(self.top)
        assert found is not None
        self.assertEqual(found.flavor, "guide")

    def test_flavor_of(self) -> None:
        """A source's flavor; a guide without a file, or a bad one."""
        self.assertEqual(flavor_of(self.top), "guide")
        self.write(SOURCE_FILE, 'format = "1.0"\nflavor = "notes"\n')
        self.assertEqual(flavor_of(self.top), "notes")
        self.write(SOURCE_FILE, "flavor = ")
        self.assertEqual(flavor_of(self.top), "guide")

    def test_wrong(self) -> None:
        """Each wrong file is refused, saying why."""
        wrong: dict[str, str] = {
            "not toml": "flavor = ",
            "no flavor": 'format = "1.0"\n',
            "empty flavor": 'format = "1.0"\nflavor = ""\n',
            "bad mode": 'format = "1.0"\nflavor = "guide"\nmode = "rw"\n',
            "bad name": 'format = "1.0"\nflavor = "guide"\nname = 3\n',
            "bad flavor_format": (
                'format = "1.0"\nflavor = "guide"\nflavor_format = 1.0\n'
            ),
        }
        why: str
        text: str
        for why, text in wrong.items():
            with self.subTest(why=why):
                self.write(SOURCE_FILE, text)
                with self.assertRaises(SourceFileError) as caught:
                    read_source_file(self.top)
                self.assertIn(SOURCE_FILE, str(caught.exception))
        self.write(
            SOURCE_FILE, 'format = "1.0"\nflavor = "guide"\nmode = "x"\n'
        )
        with self.assertRaises(SourceFileError) as caught:
            read_source_file(self.top)
        self.assertIn('"read-only" or "read/write"', str(caught.exception))
        (self.top / SOURCE_FILE).unlink()
        self.write(OLD_SOURCE_FILE, 'format = "1.0"\n')
        with self.assertRaises(SourceFileError) as caught:
            read_source_file(self.top)
        self.assertIn("`kind`", str(caught.exception))

    def test_incompatible(self) -> None:
        """A flavor known to `layeredtree` or the application, at a
        `flavor_format` of N 1, is compatible (#w27, #w44)."""
        self.assertEqual(incompatible(SourceFile("guide"), ()), "")
        self.assertEqual(incompatible(SourceFile("notes"), ()), "")
        self.assertEqual(incompatible(SourceFile("shop"), ("shop",)), "")
        unknown: str = incompatible(SourceFile("cam"), ("shop",))
        self.assertIn('"cam"', unknown)
        self.assertIn("guide, notes, shop", unknown)
        newer: str = incompatible(
            SourceFile("guide", formats.Format(2, 0)), ()
        )
        self.assertIn('"2.0"', newer)
        self.assertIn(
            '"0.9"',
            incompatible(SourceFile("guide", formats.Format(0, 9)), ()),
        )
        self.assertEqual(
            incompatible(SourceFile("guide", formats.Format(1, 7)), ()), ""
        )


if __name__ == "__main__":
    unittest.main()
